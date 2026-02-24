"""
FastAPI application for the RouteSync logistics optimizer.
"""

from __future__ import annotations

import math
import random
from typing import List, Optional, Any, Dict

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from solver import RouteOptimizer
from ai_agent import parse_user_intent, generate_driver_briefing
from data_loader import get_delivery_points, sample_delivery_points

load_dotenv()

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="GenAI Logistics - Route Optimization API",
    description="Transportation and Routing optimization system powered by OR-Tools and Google Gemini",
    version="0.1.0",
)

# CORS configuration for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------


class Location(BaseModel):
    lat: float
    lng: float


class OptimizeRouteRequest(BaseModel):
    locations: List[Location] = []
    vehicle_count: int = 1
    user_prompt: Optional[str] = None


class RouteSolutionResponse(BaseModel):
    vehicle_id: int
    stops: List[int]
    distance: float


class TrafficPoint(BaseModel):
    count_point_id: int
    lat: float
    lng: float
    road_name: str
    road_type: str
    local_authority_name: str
    traffic_volume: int


class OptimizeRouteResponse(BaseModel):
    routes: List[RouteSolutionResponse]
    total_distance: float
    status: str
    ai_parsed_intent: Optional[dict] = None
    traffic_data: Optional[List[TrafficPoint]] = None
    ai_briefing: Optional[str] = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _euclidean_distance(a: Location, b: Location) -> float:
    """Return the Euclidean distance between two lat/lng points."""
    DEG_TO_M = 111_320  # ~1 degree latitude in metres

    dlat = (b.lat - a.lat) * DEG_TO_M
    dlng = (b.lng - a.lng) * DEG_TO_M * math.cos(math.radians((a.lat + b.lat) / 2))

    return math.sqrt(dlat**2 + dlng**2)


def _build_distance_matrix(locations: List[Location]) -> List[List[int]]:
    """Build a symmetric distance matrix (integer metres) from locations."""
    n = len(locations)
    matrix: List[List[int]] = []
    for i in range(n):
        row: List[int] = []
        for j in range(n):
            if i == j:
                row.append(0)
            else:
                row.append(int(_euclidean_distance(locations[i], locations[j])))
        matrix.append(row)
    return matrix


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.get("/")
async def root():
    return {"message": "GenAI Logistics API is running"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.get("/delivery-points")
def list_delivery_points():
    """Return all available delivery points from the traffic dataset."""
    points = get_delivery_points()
    return {"count": len(points), "points": points}


@app.post("/optimize-route", response_model=OptimizeRouteResponse)
def optimize_route(payload: OptimizeRouteRequest) -> OptimizeRouteResponse:
    """Accept locations + vehicle count, return optimized route(s).

    Strictly uses data_loader to sample real points if no locations provided.
    """
    
    # 0. Setup & Defaults
    locations = list(payload.locations)
    vehicle_count = payload.vehicle_count
    ai_intent: Optional[dict] = None
    traffic_points: Optional[List[Dict[str, Any]]] = None

    print(f"DEBUG: Incoming request. Prompt: '{payload.user_prompt}'")

    # 1. AI Intent Parsing (Updates vehicle_count)
    if payload.user_prompt:
        ai_intent = parse_user_intent(payload.user_prompt)
        
        # Connect AI vehicle count
        if ai_intent and "vehicle_count" in ai_intent:
            parsed_count = ai_intent["vehicle_count"]
            print(f"DEBUG: AI parsed vehicle_count = {parsed_count}")
            vehicle_count = parsed_count
        
    # 2. Force Data Loading (if no locations provided)
    if len(locations) < 2:
        print("DEBUG: No locations provided. Sampling from traffic_loader...")
        
        # Randomly choose 5-10 points
        num_points = random.randint(5, 10)
        
        # STRICT: Get points from loader
        sampled = sample_delivery_points(n=num_points)
        
        if not sampled or len(sampled) < 2:
            print("ERROR: data_loader returned insufficient points.")
            # Raise error instead of mocking
            from fastapi import HTTPException
            raise HTTPException(
                status_code=404, 
                detail="No traffic data available in the selected region. Check data_loader bounds or parquet file."
            )
            
        print(f"DEBUG: Successfully sampled {len(sampled)} points from traffic data.")
        
        # Convert to Location objects
        locations = [Location(lat=p["lat"], lng=p["lng"]) for p in sampled]
        traffic_points = sampled

    # 3. Solve VRP
    print(f"DEBUG: Solving VRP with {vehicle_count} vehicles and {len(locations)} locations.")
    distance_matrix = _build_distance_matrix(locations)

    optimizer = RouteOptimizer(
        distance_matrix=distance_matrix,
        num_vehicles=vehicle_count,
        depot=0,
    )
    result = optimizer.solve(time_limit_seconds=10)

    # 4. Briefing & Response
    traffic_response = None
    ai_briefing = None
    
    if traffic_points:
        traffic_response = [TrafficPoint(**p) for p in traffic_points]
        
        # Generate briefing
        briefing_input = [
            {"road_name": p["road_name"], "traffic_volume": p["traffic_volume"]}
            for p in traffic_points
        ]
        ai_briefing = generate_driver_briefing(briefing_input)

    return OptimizeRouteResponse(
        routes=[
            RouteSolutionResponse(
                vehicle_id=r.vehicle_id,
                stops=r.stops,
                distance=r.distance,
            )
            for r in result.routes
        ],
        total_distance=result.total_distance,
        status=result.status,
        ai_parsed_intent=ai_intent,
        traffic_data=traffic_response,
        ai_briefing=ai_briefing,
    )
