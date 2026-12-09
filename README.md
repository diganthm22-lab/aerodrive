# aerodrive
# AeroDrive

Physics-informed vehicle speed optimization system built with a Python/FastAPI backend and an MIT App Inventor mobile front end.

## How It Works
1. **Route & Environmental Data:** Fetches route geometry from OSRM and elevation/weather data from Open-Meteo across highway segments.
2. **Physics Engine (`aero_engine.py`):** Models aerodynamic drag (with air density from temperature and elevation), rolling resistance, and road grade.
3. **Constrained Optimization (`optimizer.py`):** Uses `scipy.optimize.minimize` (`SLSQP`) to find segment speeds that minimize energy use while meeting the trip time budget and speed bounds.
4. **API & Mobile App (`api_server.py` + MIT App Inventor):** Serves optimization results over HTTP JSON to the mobile interface.

## Running the Server
```bash
uvicorn api_server:app --host 0.0.0.0 --port 8000 --reload
