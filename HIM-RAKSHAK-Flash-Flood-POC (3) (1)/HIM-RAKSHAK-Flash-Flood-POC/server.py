"""
HIM-RAKSHAK: Complete Full-Stack Backend API Server & Early Warning Simulator
Serves the Interactive Web Dashboard and provides REST API endpoints for:
- Multi-source Hydrological & Geotechnical Risk Inference
- Dynamic Hazard-Aware Evacuation Routing
- OASIS CAP v1.2 / NDMA SACHET Standard Alert Generation
- IoT LoRa Gateway Telemetry Processing
"""

import sys
import os
import json
import time
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from weather_service import WeatherService

# Import model modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from models.hydrological_model import HydrologicalCatchmentModel
from models.slope_stability import SlopeStabilityModel

from models.risk_fusion_engine import WardRiskAssessmentEngine
from models.evacuation_router import build_default_mandakini_network
from src.cap_alert_generator import CAPAlertGenerator
from iot.lora_gateway_server import LoRaGatewayConcentrator
from iot.sensor_firmware_sim import HillIoTSensorNode

PORT = 8080
DASHBOARD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard")

# Global in-memory state
gateway = LoRaGatewayConcentrator()
evac_network = build_default_mandakini_network()
cap_generator = CAPAlertGenerator()

weather_service = WeatherService()

# Wards Database
WARDS_DATA = [
    {
        "id": "UK-RUD-01",
        "name": "Gaurikund Riverside Ward 1",
        "pop": 2150,
        "area": 6.8,
        "slope": 36.5,
        "bank_h": 3.5,
        "stream_dist": 25.0,
        "hist_events": 4,
        "coords": [[79.022, 30.650], [79.025, 30.662], [79.038, 30.660], [79.035, 30.648], [79.022, 30.650]]
    },
    {
        "id": "UK-RUD-02",
        "name": "Sonprayag Confluence Ward",
        "pop": 3400,
        "area": 11.2,
        "slope": 31.0,
        "bank_h": 4.2,
        "stream_dist": 35.0,
        "hist_events": 3,
        "coords": [[78.990, 30.622], [78.995, 30.638], [79.012, 30.635], [79.008, 30.618], [78.990, 30.622]]
    },
    {
        "id": "UK-RUD-03",
        "name": "Guptkashi Ridge Ward 3",
        "pop": 4800,
        "area": 14.5,
        "slope": 22.0,
        "bank_h": 6.5,
        "stream_dist": 250.0,
        "hist_events": 1,
        "coords": [[79.062, 30.515], [79.068, 30.535], [79.088, 30.532], [79.082, 30.512], [79.062, 30.515]]
    },
    {
        "id": "UK-RUD-04",
        "name": "Triyuginarayan Upper Ward",
        "pop": 1620,
        "area": 9.4,
        "slope": 41.0,
        "bank_h": 5.0,
        "stream_dist": 180.0,
        "hist_events": 5,
        "coords": [[78.970, 30.638], [78.975, 30.655], [78.992, 30.652], [78.988, 30.635], [78.970, 30.638]]
    }
]


class HimRakshakAPIHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DASHBOARD_DIR, **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/status":
            self.send_json_response({
                "system": "HIM-RAKSHAK Early Warning Platform",
                "version": "2.4-Production",
                "status": "OPERATIONAL",
                "active_gateways": 1,
                "monitored_catchments": 4,
                "current_time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            })
        elif parsed.path == "/api/wards":
            self.send_json_response({"wards": WARDS_DATA})
        elif parsed.path == "/api/weather":


            weather_data = weather_service.get_live_weather(
                latitude=30.6603,
                longitude=79.0327
            )

            self.send_json_response(weather_data)
        else:
            # Serve dashboard static files
            super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else "{}"
        
        try:
            params = json.loads(body)
        except Exception:
            params = {}

        if parsed.path == "/api/simulate":
            rain_mm_h = float(params.get("rainfall", 15.0))
            soil_pct = float(params.get("soil_moisture", 22.0))
            stream_lvl_m = float(params.get("stream_water_level", 1.2))
            tilt_deg = float(params.get("slope_tilt_rate", 0.05))
            
            soil_vwc = soil_pct / 100.0

            # 1. Hydrological Peak Discharge & Hydrograph
            hydro_model = HydrologicalCatchmentModel(
                catchment_id="BASIN-MANDAKINI-UPPER",
                area_sq_km=35.0,
                curve_number=78.0,
                slope_percent=34.0,
                stream_length_km=8.5
            )
            hydro_res = hydro_model.generate_hydrograph(
                [rain_mm_h * 0.35, rain_mm_h * 0.65, rain_mm_h * 0.4],
                soil_moisture_vwc=soil_vwc
            )

            # 2. Geotechnical Slope Stability (Fs)
            slope_model = SlopeStabilityModel()
            slope_res = slope_model.calculate_factor_of_safety(
                slope_deg=36.0,
                soil_moisture_vwc=soil_vwc,
                antecedent_rainfall_72h_mm=rain_mm_h * 2.2
            )
            if tilt_deg > 0.4:
                slope_res["factor_of_safety"] = round(max(0.6, slope_res["factor_of_safety"] - (tilt_deg * 0.2)), 2)
                if slope_res["factor_of_safety"] < 1.0:
                    slope_res["stability_status"] = "CRITICAL_FAILURE_IMMINENT"

            # 3. Ward Assessments
            ward_evaluations = []
            max_risk = 0.0
            primary_alert_ward = None

            for w in WARDS_DATA:
                engine = WardRiskAssessmentEngine(
                    ward_id=w["id"],
                    ward_name=w["name"],
                    population=w["pop"],
                    area_sq_km=w["area"],
                    slope_deg=w["slope"],
                    stream_dist_m=w["stream_dist"],
                    historical_hazard_count=w["hist_events"],
                    critical_facilities_count=2
                )
                res = engine.evaluate_risk(
                    forecast_rain_1h_mm=rain_mm_h,
                    forecast_rain_3h_mm=rain_mm_h * 2.0,
                    iot_stream_water_level_m=stream_lvl_m,
                    stream_bank_height_m=w["bank_h"],
                    iot_soil_moisture_vwc=soil_vwc,
                    iot_tilt_deg=tilt_deg,
                    upstream_cloudburst_detected=(rain_mm_h >= 75.0),
                    upstream_distance_km=12.0
                )
                ward_evaluations.append(res)
                if res["composite_risk_index"] > max_risk:
                    max_risk = res["composite_risk_index"]
                    primary_alert_ward = res

            # 4. Dynamic Evacuation Route Calculation
            evac_res = evac_network.find_safe_evacuation_route(
                start_node_id="NODE_GAURIKUND_MARKET",
                stream_water_level_m=stream_lvl_m,
                stream_bank_height_m=3.5,
                slope_factor_of_safety=slope_res["factor_of_safety"]
            )

            # 5. Composite Output
            self.send_json_response({
                "hydrology": hydro_res,
                "geotechnical": slope_res,
                "wards": ward_evaluations,
                "primary_risk_level": "RED" if max_risk >= 75 else ("ORANGE" if max_risk >= 50 else ("YELLOW" if max_risk >= 30 else "GREEN")),
                "max_risk_index": max_risk,
                "evacuation_route": evac_res,
                "lead_time_minutes": primary_alert_ward["lead_time_minutes"] if primary_alert_ward else 45
            })

        elif parsed.path == "/api/cap/generate":
            ward_info = params.get("ward", {
                "ward_id": "UK-RUD-01",
                "ward_name": "Gaurikund Riverside Ward 1",
                "alert_level": "RED",
                "lead_time_minutes": 38,
                "peak_discharge_m3_s": 185.0,
                "factor_of_safety": 0.88,
                "slope_status": "CRITICAL_FAILURE_IMMINENT",
                "action_recommendation": "Evacuate to Rudra Inter-College via Ridge Trail immediately."
            })
            poly = WARDS_DATA[0]["coords"]
            cap_payload = cap_generator.generate_cap_alert(ward_info, poly)
            self.send_json_response(cap_payload)
        else:
            self.send_error(404, "Endpoint Not Found")

    def send_json_response(self, data: dict, status_code: int = 200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def start_server():
    server = HTTPServer(("0.0.0.0", PORT), HimRakshakAPIHandler)
    print(f"===========================================================")
    print(f"   HIM-RAKSHAK EARLY WARNING SERVER STARTED ON PORT {PORT}")
    print(f"   Dashboard UI: http://localhost:{PORT}")
    print(f"   API Endpoints: /api/status, /api/weather, /api/simulate, /api/cap/generate")
    print(f"===========================================================")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        server.server_close()


if __name__ == "__main__":
    start_server()
