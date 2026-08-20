from __future__ import annotations

import heapq
import math
from collections import defaultdict

from services.sample_data import RELIEF_CAMPS, ROUTE_EDGES, ROUTE_NODES


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def recommend_route(start: str, destination: str) -> dict:
    if start not in ROUTE_NODES or destination not in ROUTE_NODES:
        raise ValueError("Unknown route point")

    graph: dict[str, list[tuple[str, float, float]]] = defaultdict(list)
    for a, b, distance, penalty in ROUTE_EDGES:
        graph[a].append((b, distance, penalty))
        graph[b].append((a, distance, penalty))

    pq = [(0.0, 0.0, start, [start])]
    best = {start: 0.0}

    while pq:
        cost, distance, node, path = heapq.heappop(pq)
        if node == destination:
            coords = [ROUTE_NODES[name] for name in path]
            risk_score = max(0.0, cost - distance)
            risk_level = "LOW" if risk_score < 2 else "MEDIUM" if risk_score < 6 else "HIGH"
            eta_min = max(3, round((distance / 25.0) * 60))
            return {
                "start": start,
                "destination": destination,
                "path": path,
                "coordinates": coords,
                "distance_km": round(distance, 2),
                "estimated_time_min": eta_min,
                "risk_level": risk_level,
                "note": "AI/GIS-assisted route recommendation. Not a guaranteed safe route.",
            }
        if cost > best.get(node, float("inf")):
            continue
        for nxt, edge_distance, penalty in graph[node]:
            new_cost = cost + edge_distance + penalty
            if new_cost < best.get(nxt, float("inf")):
                best[nxt] = new_cost
                heapq.heappush(pq, (new_cost, distance + edge_distance, nxt, path + [nxt]))

    raise ValueError("No verified safe route available. Follow official emergency instructions.")


def nearest_relief_camp(latitude: float, longitude: float) -> dict | None:
    candidates = [c for c in RELIEF_CAMPS if c["status"] in {"OPEN", "LIMITED"} and c["risk_level"] == "LOW"]
    if not candidates:
        return None
    ranked = sorted(
        candidates,
        key=lambda c: haversine_km(latitude, longitude, c["latitude"], c["longitude"]),
    )
    camp = dict(ranked[0])
    camp["distance_km"] = round(haversine_km(latitude, longitude, camp["latitude"], camp["longitude"]), 2)
    return camp
