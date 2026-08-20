from __future__ import annotations

import os
import base64
import binascii
from typing import Literal
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ai.flood_classifier import analyze_image
from database.db import execute, fetch_all, init_db
from services.route_service import nearest_relief_camp, recommend_route
from services.sample_data import (
    ALERTS,
    BLOCKED_ROADS,
    DEMO_CENTER,
    HOSPITALS,
    RELIEF_CAMPS,
    RISK_ZONES,
    ROUTE_NODES,
)
from services.weather_service import get_weather

APP_MODE = os.getenv("RESQTWIN_MODE", "demo").lower()
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_UPLOAD_BYTES = 8 * 1024 * 1024

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="RESQTWIN AI API",
    version="0.1.0",
    description="AI-assisted disaster intelligence and decision support prototype.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SafeRouteRequest(BaseModel):
    start: str
    destination: str


class SOSRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    message: str = "Emergency assistance requested"


class ReportRequest(BaseModel):
    disaster_type: str
    description: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    image_name: str | None = None
    image_base64: str | None = None


def is_demo(mode: str | None = None) -> bool:
    return (mode or APP_MODE).lower() == "demo"


def risk_from_analysis(flooded: bool, confidence: float, rainfall_mm: float = 42.0) -> str:
    score = (50 if flooded else 0) + confidence * 30 + min(rainfall_mm, 100) * 0.2
    if score >= 75:
        return "CRITICAL"
    if score >= 55:
        return "HIGH"
    if score >= 35:
        return "MEDIUM"
    return "LOW"


@app.get("/health")
def health():
    return {
        "status": "online",
        "mode": APP_MODE,
        "message": "AI-assisted disaster intelligence and decision support.",
    }


@app.get("/api/disaster-status")
def disaster_status():
    reports = fetch_all("SELECT COUNT(*) AS n FROM reports")[0]["n"]
    sos = fetch_all("SELECT COUNT(*) AS n FROM sos_requests WHERE status='URGENT'")[0]["n"]
    return {
        "disaster": "Flood",
        "status": "MONITORING",
        "current_risk": "HIGH",
        "affected_area_km2": 4.8,
        "high_risk_zones": sum(1 for z in RISK_ZONES if z["risk"] == "HIGH"),
        "blocked_roads": len(BLOCKED_ROADS),
        "available_relief_camps": sum(1 for c in RELIEF_CAMPS if c["status"] == "OPEN"),
        "active_sos": sos,
        "citizen_reports": reports,
        "disclaimer": "Prototype AI-assisted risk assessment; not a scientifically validated emergency prediction.",
    }


@app.get("/api/risk-zones")
def risk_zones():
    return {"center": DEMO_CENTER, "zones": RISK_ZONES, "blocked_roads": BLOCKED_ROADS}


@app.get("/api/relief-camps")
def relief_camps(latitude: float | None = None, longitude: float | None = None):
    payload = {"items": RELIEF_CAMPS}
    if latitude is not None and longitude is not None:
        payload["recommended"] = nearest_relief_camp(latitude, longitude)
    return payload


@app.get("/api/hospitals")
def hospitals():
    return {"items": HOSPITALS}


@app.get("/api/weather")
async def weather(
    latitude: float = Query(DEMO_CENTER["lat"], ge=-90, le=90),
    longitude: float = Query(DEMO_CENTER["lng"], ge=-180, le=180),
    mode: Literal["demo", "live"] | None = None,
):
    return await get_weather(latitude, longitude, is_demo(mode))


@app.get("/api/alerts")
def alerts():
    sos = fetch_all("SELECT * FROM sos_requests ORDER BY id DESC LIMIT 5")
    dynamic = [
        {
            "id": f"sos-{row['id']}",
            "severity": "CRITICAL",
            "title": "NEW SOS ALERT",
            "message": f"Emergency request at {row['latitude']:.4f}, {row['longitude']:.4f}",
        }
        for row in sos
    ]
    return {"items": dynamic + ALERTS}


@app.get("/api/route-points")
def route_points():
    return {"items": [{"name": name, "coordinates": coords} for name, coords in ROUTE_NODES.items()]}


@app.post("/api/safe-route")
def safe_route(body: SafeRouteRequest):
    try:
        return recommend_route(body.start, body.destination)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/analyze-image")
async def analyze(
    file: UploadFile = File(...),
    mode: Literal["demo", "live"] | None = Query(None),
):
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG, and WebP images are accepted.")
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Image is too large. Maximum size is 8 MB.")

    try:
        result = analyze_image(data, is_demo(mode))
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    flooded = "flood" in result["label"].lower() and "non" not in result["label"].lower()
    risk = risk_from_analysis(flooded, result["confidence"])
    return {
        "disaster_type": "FLOOD",
        "detected": flooded,
        "confidence": result["confidence"],
        "risk_level": risk,
        "affected_area_km2": 4.8 if flooded else 0.0,
        "recommended_action": "Evacuate marked high-risk zone and follow official instructions." if flooded else "Continue monitoring official alerts.",
        "analysis_engine": result["engine"],
        "is_demo": result["is_demo"],
        "disclaimer": "AI-assisted disaster intelligence and decision support. Not a guaranteed prediction.",
    }


@app.post("/api/report")
def create_report(body: ReportRequest):
    stored_name = body.image_name
    if body.image_base64:
        try:
            encoded = body.image_base64.split(",", 1)[-1]
            image_bytes = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise HTTPException(status_code=400, detail="Invalid base64 report image") from exc
        if len(image_bytes) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Report image is too large. Maximum size is 8 MB.")
        uploads = Path(__file__).resolve().parent / "uploads"
        uploads.mkdir(exist_ok=True)
        safe_name = f"report_{abs(hash((body.latitude, body.longitude, len(image_bytes))))}.jpg"
        (uploads / safe_name).write_bytes(image_bytes)
        stored_name = safe_name

    report_id = execute(
        "INSERT INTO reports(disaster_type, description, latitude, longitude, image_name) VALUES (?, ?, ?, ?, ?)",
        (body.disaster_type, body.description, body.latitude, body.longitude, stored_name),
    )
    return {"id": report_id, "status": "Submitted", "image_name": stored_name}


@app.get("/api/reports")
def reports():
    return {"items": fetch_all("SELECT * FROM reports ORDER BY id DESC")}


@app.post("/api/sos")
def create_sos(body: SOSRequest):
    sos_id = execute(
        "INSERT INTO sos_requests(latitude, longitude, message) VALUES (?, ?, ?)",
        (body.latitude, body.longitude, body.message),
    )
    return {
        "id": sos_id,
        "status": "URGENT",
        "message": "SOS stored in RESQTWIN AI. Prototype does not automatically contact emergency services.",
    }


@app.get("/api/sos")
def sos_list():
    return {"items": fetch_all("SELECT * FROM sos_requests ORDER BY id DESC")}
