from scipy.optimize import minimize
from aero_engine import calculate_segment_energy


def optimize_route_speeds(
    segments: list[dict],
    max_total_time_min: float,
    baseline_speed_kmh: float = 90.0
) -> dict:
    """
    Finds the optimal speed (km/h) for each road segment to minimize total energy
    while arriving within `max_total_time_min` and obeying segment speed limits.
    """
    def total_energy_objective(speeds):
        total_wh = 0.0
        for i, seg in enumerate(segments):
            res = calculate_segment_energy(
                car_speed_kmh=speeds[i],
                wind_speed_kmh=seg["wind_speed_kmh"],
                wind_deg=seg["wind_deg"],
                car_heading_deg=seg["car_heading_deg"],
                distance_km=seg["distance_km"],
                slope_rad=seg.get("slope_rad", 0.0),
                temp_c=seg.get("temp_c", 25.0),
                elevation_m=seg.get("elevation_m", 500.0)
            )
            total_wh += res["total_energy_wh"]
        return total_wh / 1000.0

    def time_budget_constraint(speeds):
        total_time_min = sum(
            (seg["distance_km"] / speeds[i]) * 60.0
            for i, seg in enumerate(segments)
        )
        return max_total_time_min - total_time_min

    bounds = [(seg["min_speed_kmh"], seg["max_speed_kmh"]) for seg in segments]

    initial_speeds = [
        min(max(baseline_speed_kmh, seg["min_speed_kmh"]), seg["max_speed_kmh"])
        for seg in segments
    ]

    result = minimize(
        fun=total_energy_objective,
        x0=initial_speeds,
        method="SLSQP",
        bounds=bounds,
        constraints={"type": "ineq", "fun": time_budget_constraint},
        options={"ftol": 1e-8, "maxiter": 300}
    )

    if not result.success:
        raise RuntimeError(f"Optimization failed: {result.message}")

    optimal_speeds = [round(float(v), 2) for v in result.x]
    optimized_energy = round(float(result.fun) * 1000.0, 2)

    return {
        "optimal_speeds_kmh": optimal_speeds,
        "optimized_total_energy_wh": optimized_energy
    }
