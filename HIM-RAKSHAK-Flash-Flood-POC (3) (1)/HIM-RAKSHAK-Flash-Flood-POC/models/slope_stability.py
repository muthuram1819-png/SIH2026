"""
Flash Flood Prediction System - Geotechnical Slope Stability & Landslide Trigger Model
Couples Infinite Slope Limit Equilibrium with transient hydrologic infiltration and pore-water pressure.
"""

import math
from typing import Dict

class SlopeStabilityModel:
    def __init__(self,
                 cohesion_kpa: float = 12.0,
                 friction_angle_deg: float = 32.0,
                 soil_unit_weight_kn_m3: float = 18.5,
                 soil_depth_m: float = 2.2,
                 water_unit_weight_kn_m3: float = 9.81):
        """
        Geotechnical parameters for typical Himalayan weathered phyllite / schist regolith.
        """
        self.c_prime = cohesion_kpa
        self.phi_prime_rad = math.radians(friction_angle_deg)
        self.gamma_soil = soil_unit_weight_kn_m3
        self.z = soil_depth_m
        self.gamma_water = water_unit_weight_kn_m3

    def calculate_factor_of_safety(self, slope_deg: float, soil_moisture_vwc: float,
                                   antecedent_rainfall_72h_mm: float) -> Dict[str, any]:
        """
        Computes Factor of Safety (Fs) and Landslide Probability.
        :param slope_deg: Slope inclination in degrees (from DEM)
        :param soil_moisture_vwc: Volumetric Water Content (0.05 to 0.50) from IoT node
        :param antecedent_rainfall_72h_mm: Cumulative 3-day rainfall
        """
        theta_rad = math.radians(max(slope_deg, 1.0))
        
        # Estimate saturation ratio m = hw / z based on VWC and antecedent precipitation
        # Field capacity ~0.25, Saturated VWC ~0.48
        saturation_fraction = min(max((soil_moisture_vwc - 0.15) / (0.45 - 0.15), 0.0), 1.0)
        # Surcharge from intense rainfall adds dynamic pore pressure
        rain_pressure_boost = min(antecedent_rainfall_72h_mm / 250.0, 0.35)
        m = min(saturation_fraction + rain_pressure_boost, 1.0)
        
        cos_theta = math.cos(theta_rad)
        sin_theta = math.sin(theta_rad)
        
        # Resisting Forces (Shear Strength along slip surface)
        effective_normal_stress = (self.gamma_soil * self.z - self.gamma_water * m * self.z) * (cos_theta ** 2)
        shear_strength = self.c_prime + max(effective_normal_stress, 0.0) * math.tan(self.phi_prime_rad)
        
        # Driving Forces (Gravitational Shear Stress)
        shear_stress = self.gamma_soil * self.z * sin_theta * cos_theta
        
        fs = shear_strength / max(shear_stress, 0.001)
        
        # Classify Hazard Status
        if fs < 1.0:
            status = "CRITICAL_FAILURE_IMMINENT"
            risk_score = 95.0 + min((1.0 - fs) * 50.0, 5.0)
        elif fs < 1.25:
            status = "HIGH_UNSTABLE"
            risk_score = 75.0 + (1.25 - fs) * 80.0
        elif fs < 1.5:
            status = "MODERATE_WARNING"
            risk_score = 45.0 + (1.5 - fs) * 120.0
        else:
            status = "STABLE"
            risk_score = max(10.0, 45.0 - (fs - 1.5) * 20.0)
            
        return {
            "slope_degrees": slope_deg,
            "saturation_ratio_m": round(m, 3),
            "factor_of_safety": round(fs, 3),
            "stability_status": status,
            "landslide_risk_score": round(min(risk_score, 100.0), 1)
        }

if __name__ == "__main__":
    model = SlopeStabilityModel()
    res_dry = model.calculate_factor_of_safety(slope_deg=36.0, soil_moisture_vwc=0.20, antecedent_rainfall_72h_mm=10)
    res_wet = model.calculate_factor_of_safety(slope_deg=36.0, soil_moisture_vwc=0.45, antecedent_rainfall_72h_mm=180)
    print(f"Dry Slope (36°): Fs={res_dry['factor_of_safety']} ({res_dry['stability_status']})")
    print(f"Saturated Slope (36° + 180mm rain): Fs={res_wet['factor_of_safety']} ({res_wet['stability_status']})")
