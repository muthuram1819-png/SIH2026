"""
Flash Flood Prediction System - Hydrological Runoff & Hydrograph Engine
Couples SCS Curve Number (SCS-CN) rainfall-runoff calculation with Unit Hydrograph
and Kinematic Wave stream routing to estimate peak discharge (Q_peak) and time-to-peak (T_p).
"""

import math
from typing import Dict, List

class HydrologicalCatchmentModel:
    def __init__(self, catchment_id: str, area_sq_km: float, curve_number: float,
                 slope_percent: float, stream_length_km: float):
        self.catchment_id = catchment_id
        self.area_sq_km = area_sq_km
        self.curve_number = curve_number
        self.slope_percent = slope_percent
        self.stream_length_km = stream_length_km
        
        # Potential Maximum Retention (S) in mm: S = (25400 / CN) - 254
        self.S = (25400.0 / self.curve_number) - 254.0
        self.I_a = 0.15 * self.S 
        
        # Time of Concentration (T_c) using Kirpich formula (hours)
        L_m = stream_length_km * 1000.0
        S_m_per_m = max(slope_percent / 100.0, 0.01)
        self.time_of_concentration_hr = 0.01947 * (L_m ** 0.77) * (S_m_per_m ** -0.385)
        self.time_to_peak_hr = 0.6 * self.time_of_concentration_hr + 0.35

    def adjust_cn_for_antecedent_moisture(self, soil_moisture_vwc: float) -> float:
        cn_ii = self.curve_number
        if soil_moisture_vwc < 0.20:
            return (4.2 * cn_ii) / (10 - 0.058 * cn_ii)
        elif soil_moisture_vwc > 0.35:
            return (23 * cn_ii) / (10 + 0.13 * cn_ii)
        else:
            return cn_ii

    def calculate_direct_runoff(self, rainfall_mm: float, soil_moisture_vwc: float) -> float:
        adj_cn = self.adjust_cn_for_antecedent_moisture(soil_moisture_vwc)
        S_adj = (25400.0 / adj_cn) - 254.0
        Ia_adj = 0.15 * S_adj
        
        if rainfall_mm <= Ia_adj:
            return 0.0
        
        q_depth = ((rainfall_mm - Ia_adj) ** 2) / (rainfall_mm - Ia_adj + S_adj)
        return float(q_depth)

    def generate_hydrograph(self, rainfall_timeseries_mm: List[float],
                            soil_moisture_vwc: float) -> Dict[str, any]:
        total_precip = sum(rainfall_timeseries_mm)
        runoff_depth_mm = self.calculate_direct_runoff(total_precip, soil_moisture_vwc)
        
        # Peak discharge Q_p (m³/s) = 0.208 * A * Q / T_p
        q_peak_cumecs = (0.208 * self.area_sq_km * runoff_depth_mm) / max(self.time_to_peak_hr, 0.25)
        
        # Hydrograph time steps (0 to 3.5 * T_p)
        steps_count = 25
        max_t = max(self.time_to_peak_hr * 3.5, 4.0)
        time_steps = [round(i * (max_t / (steps_count - 1)), 2) for i in range(steps_count)]
        discharge_curve = []
        for t in time_steps:
            if t <= self.time_to_peak_hr:
                q = q_peak_cumecs * (t / max(self.time_to_peak_hr, 0.01))
            else:
                decay = math.exp(-1.5 * (t - self.time_to_peak_hr) / max(self.time_to_peak_hr, 0.01))
                q = q_peak_cumecs * decay
            discharge_curve.append(round(float(q), 2))
            
        bankfull_threshold = self.area_sq_km * 22.0
        is_overflow = q_peak_cumecs > bankfull_threshold
        inundation_depth_est_m = max(0.0, (q_peak_cumecs - bankfull_threshold) / (self.stream_length_km * 35.0 + 10.0))

        return {
            "catchment_id": self.catchment_id,
            "total_rainfall_mm": round(total_precip, 1),
            "runoff_depth_mm": round(runoff_depth_mm, 2),
            "peak_discharge_m3_s": round(q_peak_cumecs, 2),
            "time_to_peak_hours": round(self.time_to_peak_hr, 2),
            "bankfull_threshold_m3_s": round(bankfull_threshold, 2),
            "overflow_detected": is_overflow,
            "estimated_inundation_depth_m": round(inundation_depth_est_m, 2),
            "hydrograph_timestamps_hr": time_steps,
            "hydrograph_discharge": discharge_curve
        }

if __name__ == "__main__":
    model = HydrologicalCatchmentModel("WARD-UK-CHAMOLI-04", 14.5, 78.0, 38.0, 5.2)
    res = model.generate_hydrograph([25.0, 45.0, 20.0], soil_moisture_vwc=0.40)
    print("Hydrological Model Test:")
    print(f"Peak Discharge: {res['peak_discharge_m3_s']} m3/s, Time to Peak: {res['time_to_peak_hours']} hrs, Overflow: {res['overflow_detected']}")
