"""
Flash Flood Prediction System - Multi-Source Risk Fusion & Lead Time Engine
Synthesizes Satellite, IMD Radar, IoT Telemetry, Hydrology, and Geotechnical Slope data
to produce Hyper-Local (Ward/Village level) Early Warning Alerts with Lead Time.
"""

from typing import Dict, List
try:
    from .hydrological_model import HydrologicalCatchmentModel
    from .slope_stability import SlopeStabilityModel
except ImportError:
    from hydrological_model import HydrologicalCatchmentModel
    from slope_stability import SlopeStabilityModel

class WardRiskAssessmentEngine:
    def __init__(self, ward_id: str, ward_name: str, population: int,
                 area_sq_km: float, slope_deg: float, stream_dist_m: float,
                 historical_hazard_count: int, critical_facilities_count: int):
        self.ward_id = ward_id
        self.ward_name = ward_name
        self.population = population
        self.area_sq_km = area_sq_km
        self.slope_deg = slope_deg
        self.stream_dist_m = stream_dist_m
        self.historical_hazard_count = historical_hazard_count
        self.critical_facilities = critical_facilities_count
        
        self.hydro_model = HydrologicalCatchmentModel(
            catchment_id=ward_id,
            area_sq_km=area_sq_km,
            curve_number=76.0 if slope_deg > 25 else 68.0,
            slope_percent=slope_deg * 1.8,
            stream_length_km=max(math.sqrt(area_sq_km) * 1.5, 1.0) if 'math' in globals() else 3.5
        )
        self.slope_model = SlopeStabilityModel()

    def evaluate_risk(self,
                      forecast_rain_1h_mm: float,
                      forecast_rain_3h_mm: float,
                      iot_stream_water_level_m: float,
                      stream_bank_height_m: float,
                      iot_soil_moisture_vwc: float,
                      iot_tilt_deg: float,
                      upstream_cloudburst_detected: bool,
                      upstream_distance_km: float) -> Dict[str, any]:
        """
        Executes multi-source fusion.
        """
        # 1. Hydrological Peak Discharge calculation
        hydro_res = self.hydro_model.generate_hydrograph(
            [forecast_rain_1h_mm * 0.4, forecast_rain_1h_mm * 0.6, max(0.0, forecast_rain_3h_mm - forecast_rain_1h_mm)],
            iot_soil_moisture_vwc
        )
        
        # 2. Geotechnical Slope Stability (Fs)
        slope_res = self.slope_model.calculate_factor_of_safety(
            slope_deg=self.slope_deg,
            soil_moisture_vwc=iot_soil_moisture_vwc,
            antecedent_rainfall_72h_mm=forecast_rain_3h_mm * 1.8
        )
        
        # 3. Stream Overtopping Risk (0 to 100)
        water_freeboard_m = stream_bank_height_m - iot_stream_water_level_m
        if water_freeboard_m <= 0:
            stream_risk = 100.0
        elif water_freeboard_m < 0.5:
            stream_risk = 85.0 + (0.5 - water_freeboard_m) * 30.0
        elif water_freeboard_m < 1.5:
            stream_risk = 50.0 + (1.5 - water_freeboard_m) * 35.0
        else:
            stream_risk = max(5.0, 50.0 - (water_freeboard_m - 1.5) * 15.0)
            
        # 4. Multi-Criteria Composite Risk Index (CRI: 0-100)
        # Weights: Hydro Discharge Overflow (30%), IoT Stream Freeboard (25%), 
        # Slope Stability (20%), Soil Saturation (15%), Historical Vulnerability (10%)
        hydro_weight = 0.30
        stream_weight = 0.25
        slope_weight = 0.20
        soil_weight = 0.15
        hist_weight = 0.10
        
        hydro_score = 90.0 if hydro_res["overflow_detected"] else min(100.0, (hydro_res["peak_discharge_m3_s"] / max(hydro_res["bankfull_threshold_m3_s"], 1.0)) * 70.0)
        soil_score = min(100.0, max(0.0, (iot_soil_moisture_vwc - 0.15) / 0.30 * 100.0))
        hist_score = min(100.0, self.historical_hazard_count * 15.0)
        
        cri = (hydro_weight * hydro_score +
               stream_weight * stream_risk +
               slope_weight * slope_res["landslide_risk_score"] +
               soil_weight * soil_score +
               hist_weight * hist_score)
               
        if upstream_cloudburst_detected:
            cri = min(100.0, cri * 1.25 + 15.0)
            
        cri = round(cri, 1)
        
        # 5. Alert Level Determination
        if cri >= 75.0 or hydro_res["overflow_detected"] or slope_res["factor_of_safety"] < 1.05:
            alert_level = "RED" # Evacuate immediately
            alert_title = "CRITICAL FLASH FLOOD & LANDSLIDE WARNING"
            action_desc = "Initiate immediate village evacuation to designated high-ground shelters. Sound local LoRa sirens."
        elif cri >= 55.0 or slope_res["factor_of_safety"] < 1.3:
            alert_level = "ORANGE" # Prepare for Evacuation
            alert_title = "SEVERE WEATHER & FLASH FLOOD WATCH"
            action_desc = "Mobilize NDRF/SDRF teams, alert low-lying stream households, clear drainage bottlenecks."
        elif cri >= 35.0:
            alert_level = "YELLOW" # Be Updated
            alert_title = "MODERATE RUNOFF ADVISORY"
            action_desc = "Monitor IoT stream gauges, restrict riverbed movements, check slope sensor tilt telemetry."
        else:
            alert_level = "GREEN" # Normal
            alert_title = "NORMAL CONDITIONS"
            action_desc = "Routine monitoring active. No imminent hazard detected."
            
        # 6. Actionable Lead Time Calculation
        # Hilly wave celerity v ~ sqrt(g * depth) * 1.5 ~ 3.5 to 6.0 m/s (12 to 22 km/h)
        stream_velocity_kmh = 16.0 
        if upstream_cloudburst_detected and upstream_distance_km > 0:
            lead_time_minutes = int((upstream_distance_km / stream_velocity_kmh) * 60.0)
        else:
            # Based on time-to-peak hydrograph
            lead_time_minutes = int(hydro_res["time_to_peak_hours"] * 60.0)
            
        lead_time_minutes = max(15, min(lead_time_minutes, 360))
        
        return {
            "ward_id": self.ward_id,
            "ward_name": self.ward_name,
            "composite_risk_index": cri,
            "alert_level": alert_level,
            "alert_title": alert_title,
            "action_recommendation": action_desc,
            "lead_time_minutes": lead_time_minutes,
            "peak_discharge_m3_s": hydro_res["peak_discharge_m3_s"],
            "factor_of_safety": slope_res["factor_of_safety"],
            "slope_status": slope_res["stability_status"],
            "soil_saturation_percent": round(iot_soil_moisture_vwc * 100.0, 1),
            "water_freeboard_m": round(water_freeboard_m, 2),
            "estimated_inundation_m": hydro_res["estimated_inundation_depth_m"],
            "population_at_risk": int(self.population * (cri / 100.0) if cri > 50 else 0)
        }

if __name__ == "__main__":
    import math
    ward = WardRiskAssessmentEngine("UK-RUD-002", "Gaurikund Ward 2", population=1850,
                                    area_sq_km=8.4, slope_deg=34.0, stream_dist_m=45.0,
                                    historical_hazard_count=4, critical_facilities_count=2)
    eval_res = ward.evaluate_risk(
        forecast_rain_1h_mm=65.0,
        forecast_rain_3h_mm=110.0,
        iot_stream_water_level_m=3.8,
        stream_bank_height_m=4.2,
        iot_soil_moisture_vwc=0.44,
        iot_tilt_deg=1.8,
        upstream_cloudburst_detected=True,
        upstream_distance_km=12.5
    )
    print("Multi-Source Fusion Assessment:")
    for k, v in eval_res.items():
        print(f"  {k}: {v}")
