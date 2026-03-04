import httpx
import math
import uuid
import random
import json
from typing import List, Tuple
from app.config import settings

OSRM_PUBLIC_URL = "http://router.project-osrm.org"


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


async def generate_routes(lat: float, lng: float, distance_km: int) -> List[dict]:
    routes = []
    target_distance = distance_km * 1000
    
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
                        
                        if distance < distance_km * 0.8 or distance > distance_km * 1.2:
                            continue
                        
                        coords = geometry.get("coordinates", [])
                        elevation = await get_elevation(coords)
                        
                        difficulty_score = distance + (elevation / 100) * 1.5
                        if difficulty_score < 5:
                            difficulty = "easy"
                        elif difficulty_score < 10:
                            difficulty = "medium"
                        else:
                            difficulty = "hard"
                        
                        routes.append({
                            "id": str(uuid.uuid4()),
                            "distance_km": round(distance, 2),
                            "elevation_m": elevation,
                            "duration_min": round(duration, 1),
                            "difficulty": difficulty,
                            "geometry": json.dumps({"type": "Feature", "geometry": geometry})
                        })
                        
                        if len(routes) >= 5:
                            break
        except Exception as e:
            print(f"Error attempt {attempt}: {e}")
            continue
    
    if not routes:
        return generate_demo_routes(lat, lng, distance_km)
    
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


def generate_demo_routes(lat: float, lng: float, distance_km: int) -> List[dict]:
    routes = []
    
    for i in range(5):
        variation = (i - 2) * 0.3
        distance = distance_km + variation
        elevation = 50 + (i * 30)
        duration = distance * 6
        
        difficulty_score = distance + (elevation / 100) * 1.5
        if difficulty_score < 5:
            difficulty = "easy"
        elif difficulty_score < 10:
            difficulty = "medium"
        else:
            difficulty = "hard"
        
        routes.append({
            "id": str(uuid.uuid4()),
            "distance_km": round(distance, 2),
            "elevation_m": elevation,
            "duration_min": round(duration, 1),
            "difficulty": difficulty,
            "geometry": f"demo_route_{i}"
        })
    
    return routes
