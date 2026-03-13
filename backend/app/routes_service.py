import httpx
import math
import uuid
import random
import json
from typing import List, Tuple
from app.config import settings

OSRM_PUBLIC_URL = "http://router.project-osrm.org"
ORS_PUBLIC_URL = "https://api.openrouteservice.org"


def _route_difficulty(distance_km: float, elevation_m: int) -> str:
    difficulty_score = distance_km + (elevation_m / 100) * 1.5
    if difficulty_score < 5:
        return "easy"
    if difficulty_score < 10:
        return "medium"
    return "hard"


def _is_valid_distance(distance_km: float, target_km: int, tolerance: float = 0.12) -> bool:
    min_distance = target_km * (1 - tolerance)
    max_distance = target_km * (1 + tolerance)
    return min_distance <= distance_km <= max_distance


def _route_signature(coordinates: List[List[float]]) -> str:
    if not coordinates:
        return ""

    sample_size = min(20, len(coordinates))
    step = max(1, len(coordinates) // sample_size)
    sampled = coordinates[::step][:sample_size]
    rounded = [[round(c[0], 4), round(c[1], 4)] for c in sampled]
    return json.dumps(rounded)


def _estimate_duration_min(distance_km: float, elevation_m: int, pace_min_per_km: float) -> float:
    base_minutes = distance_km * pace_min_per_km
    elevation_penalty = elevation_m * 0.006
    return round(base_minutes + elevation_penalty, 1)


def generate_loop_waypoints(lat: float, lng: float, target_km: float, num_points: int = 4) -> List[Tuple[float, float]]:
    """Genera waypoints en círculo para crear un loop"""
    total_distance = target_km * 1000
    radius = (total_distance / 2) / (2 * math.pi)
    
    waypoints = []
    
    for i in range(num_points):
        angle = (2 * math.pi * i) / num_points
        variation = random.uniform(0.85, 1.15)
        r = radius * variation
        
        lat_offset = (r / 111000) * math.cos(angle)
        lng_offset = (r / (111000 * math.cos(lat * math.pi / 180))) * math.sin(angle)
        
        waypoints.append((lat + lat_offset, lng + lng_offset))
    
    return waypoints


async def generate_routes(
    lat: float,
    lng: float,
    distance_km: int,
    pace_min_per_km: float | None = None,
) -> List[dict]:
    effective_pace = pace_min_per_km or settings.DEFAULT_RUNNING_PACE_MIN_PER_KM

    routes = await generate_ors_round_trip_routes(lat, lng, distance_km, effective_pace)
    if routes:
        return routes[:5]

    routes = await generate_osrm_routes(lat, lng, distance_km, effective_pace)
    if routes:
        return routes[:5]

    return generate_demo_routes(lat, lng, distance_km, effective_pace)


async def generate_ors_round_trip_routes(
    lat: float,
    lng: float,
    distance_km: int,
    pace_min_per_km: float,
) -> List[dict]:
    print("*"*10)
    api_key = (settings.ORS_API_KEY or "").strip()
    if not api_key or api_key == "your-ors-api-key-here":
        return []

    routes = []
    seen_signatures = set()
    target_meters = distance_km * 1000

    async with httpx.AsyncClient(timeout=8.0) as client:
        for attempt in range(6):
            points = 3 + (attempt % 3)
            seed = random.randint(1, 10000000)

            payload = {
                "coordinates": [[lng, lat]],
                "elevation": False,
                "instructions": False,
                "options": {
                    "round_trip": {
                        "length": target_meters,
                        "points": points,
                        "seed": seed,
                    }
                },
            }

            try:
                response = await client.post(
                    f"{ORS_PUBLIC_URL}/v2/directions/foot-walking/geojson",
                    headers={"Authorization": api_key},
                    json=payload,
                )

                if response.status_code in (401, 403):
                    break

                if response.status_code == 429:
                    break

                if response.status_code != 200:
                    continue

                data = response.json()
                features = data.get("features", [])
                if not features:
                    continue

                feature = features[0]
                geometry = feature.get("geometry", {})
                coordinates = geometry.get("coordinates", [])
                properties = feature.get("properties", {})
                summary = properties.get("summary", {})

                if not coordinates:
                    continue

                distance = summary.get("distance", 0) / 1000
                duration = summary.get("duration", 0) / 60

                if not _is_valid_distance(distance, distance_km):
                    continue

                signature = _route_signature(coordinates)
                if signature in seen_signatures:
                    continue
                seen_signatures.add(signature)

                elevation = await get_elevation(coordinates)
                estimated_duration = _estimate_duration_min(distance, elevation, pace_min_per_km)

                routes.append({
                    "id": str(uuid.uuid4()),
                    "distance_km": round(distance, 2),
                    "elevation_m": elevation,
                    "duration_min": estimated_duration if estimated_duration > 0 else round(duration, 1),
                    "difficulty": _route_difficulty(distance, elevation),
                    "geometry": json.dumps({"type": "Feature", "geometry": geometry}),
                    "source": "ors",
                })

                if len(routes) >= 5:
                    break
            except Exception:
                break

    return routes


async def generate_osrm_routes(
    lat: float,
    lng: float,
    distance_km: int,
    pace_min_per_km: float,
) -> List[dict]:
    routes = []
    seen_signatures = set()
    
    for attempt in range(15):
        num_waypoints = random.randint(3, 5)
        waypoints = generate_loop_waypoints(lat, lng, distance_km, num_waypoints)
        
        coords_string = ";".join([f"{lng},{lat}" for lat, lng in waypoints])
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                url = f"{OSRM_PUBLIC_URL}/route/v1/foot/{coords_string}"
                params = {
                    "overview": "full",
                    "geometries": "geojson",
                    "steps": "false"
                }
                
                response = await client.get(url, params=params)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("routes"):
                        route = data["routes"][0]
                        geometry = route.get("geometry", {})
                        distance = route.get("distance", 0) / 1000
                        duration = route.get("duration", 0) / 60
                        
                        if not _is_valid_distance(distance, distance_km):
                            continue
                        
                        coords = geometry.get("coordinates", [])
                        elevation = await get_elevation(coords)
                        estimated_duration = _estimate_duration_min(distance, elevation, pace_min_per_km)
                        
                        signature = _route_signature(coords)
                        if signature in seen_signatures:
                            continue
                        seen_signatures.add(signature)

                        routes.append({
                            "id": str(uuid.uuid4()),
                            "distance_km": round(distance, 2),
                            "elevation_m": elevation,
                            "duration_min": estimated_duration if estimated_duration > 0 else round(duration, 1),
                            "difficulty": _route_difficulty(distance, elevation),
                            "geometry": json.dumps({"type": "Feature", "geometry": geometry}),
                            "source": "osrm",
                        })
                        
                        if len(routes) >= 5:
                            break
        except Exception:
            continue

    return routes[:5]


async def get_elevation(coordinates: List[List[float]]) -> int:
    if not coordinates:
        return 0
    
    try:
        sample_size = min(20, len(coordinates))
        step = max(1, len(coordinates) // sample_size)
        sampled = coordinates[::step]
        
        locations = "|".join([f"{coord[1]},{coord[0]}" for coord in sampled])
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"https://api.opentopodata.org/v1/srtm90m?locations={locations}"
            )
            
            if response.status_code == 200:
                data = response.json()
                results = data.get("results", [])
                
                elevations = [r.get("elevation", 0) for r in results if r.get("elevation") is not None]
                
                if len(elevations) >= 2:
                    total_elevation = sum(
                        max(0, elevations[i] - elevations[i-1])
                        for i in range(1, len(elevations))
                    )
                    return int(total_elevation)
    except Exception as e:
        print(f"Error getting elevation: {e}")
    
    return 0


def generate_demo_routes(
    lat: float,
    lng: float,
    distance_km: int,
    pace_min_per_km: float,
) -> List[dict]:
    routes = []
    
    for i in range(5):
        variation = (i - 2) * 0.3
        distance = distance_km + variation
        elevation = 50 + (i * 30)
        duration = _estimate_duration_min(distance, elevation, pace_min_per_km)
        
        routes.append({
            "id": str(uuid.uuid4()),
            "distance_km": round(distance, 2),
            "elevation_m": elevation,
            "duration_min": round(duration, 1),
            "difficulty": _route_difficulty(distance, elevation),
            "geometry": f"demo_route_{i}",
            "source": "demo",
        })
    
    return routes
