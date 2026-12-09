from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from live_data import build_real_route_segments
from optimizer import optimize_route_speeds
from aero_engine import calculate_segment_energy

app = FastAPI(title="AeroDrive Optimization API")


class RouteRequest(BaseModel):
    start_lat: float
    start_lon: float
    end_lat: float
    end_lon: float
    baseline_speed_kmh: float = 90.0
    min_speed_kmh: float = 60.0
    max_speed_kmh: float = 110.0
    mass_kg: float = 1600.0
    c_d: float = 0.23
    area_m2: float = 2.22


@app.get("/")
def health_check():
    return {"status": "AeroDrive API is live"}


@app.post("/optimize")
def optimize_trip(req: RouteRequest):
    try:
        segments = build_real_route_segments(
            start=(req.start_lat, req.start_lon),
            end=(req.end_lat, req.end_lon),
            chunk_km=5.0
        )
        for seg in segments:
            seg["min_speed_kmh"] = req.min_speed_kmh
            seg["max_speed_kmh"] = req.max_speed_kmh

        total_dist_km = sum(s["distance_km"] for s in segments)
        target_time_min = (total_dist_km / req.baseline_speed_kmh) * 60.0

        baseline_wh = sum(
            calculate_segment_energy(
                car_speed_kmh=req.baseline_speed_kmh,
                wind_speed_kmh=s["wind_speed_kmh"],
                wind_deg=s["wind_deg"],
                car_heading_deg=s["car_heading_deg"],
                distance_km=s["distance_km"],
                slope_rad=s["slope_rad"],
                temp_c=s["temp_c"],
                elevation_m=s["elevation_m"],
                mass=req.mass_kg,
                c_d=req.c_d,
                area=req.area_m2
            )["total_energy_wh"]
            for s in segments
        )

        opt = optimize_route_speeds(
            segments,
            max_total_time_min=target_time_min,
            baseline_speed_kmh=req.baseline_speed_kmh
        )
        saved_wh = baseline_wh - opt["optimized_total_energy_wh"]
        saved_pct = (saved_wh / baseline_wh) * 100.0 if baseline_wh > 0 else 0.0

        segment_details = [
            {
                "segment_num": idx + 1,
                "distance_km": round(s["distance_km"], 2),
                "heading_deg": round(s["car_heading_deg"], 1),
                "wind_speed_kmh": s["wind_speed_kmh"],
                "recommended_speed_kmh": opt["optimal_speeds_kmh"][idx]
            }
            for idx, s in enumerate(segments)
        ]

        return {
            "total_distance_km": round(total_dist_km, 2),
            "target_time_min": round(target_time_min, 2),
            "baseline_energy_wh": round(baseline_wh, 2),
            "optimized_energy_wh": opt["optimized_total_energy_wh"],
            "energy_saved_wh": round(saved_wh, 2),
            "energy_saved_pct": round(saved_pct, 2),
            "next_segment_speed_kmh": opt["optimal_speeds_kmh"][0],
            "segments": segment_details
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
