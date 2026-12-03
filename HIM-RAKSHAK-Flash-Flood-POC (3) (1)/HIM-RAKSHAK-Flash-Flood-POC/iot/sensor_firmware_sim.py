"""
Flash Flood Prediction System - IoT Edge Sensor Telemetry & Packet Packing
Simulates low-power hill sensor node (Ultrasonic/Radar Water Level, TDR Soil Moisture,
Tipping Bucket Rain Gauge, and MEMS Slope Inclinometer) with LoRaWAN binary payload formatting.
"""

import struct
import time
import random
from typing import Dict, Tuple

class HillIoTSensorNode:
    def __init__(self, node_id: str, elevation_m: float, stream_bed_elev_m: float):
        self.node_id = node_id
        self.elevation_m = elevation_m
        self.stream_bed_elev_m = stream_bed_elev_m
        
        # State variables
        self.water_depth_m = 0.8
        self.soil_vwc = 0.22
        self.rainfall_acc_mm = 0.0
        self.tilt_x_deg = 0.1
        self.tilt_y_deg = 0.05
        self.battery_mv = 4150 # LiFePO4 3.2V / LiPo 4.2V
        self.sequence_num = 0

    def sample_environment(self, rain_intensity_mm_per_hr: float, stream_surge_m_per_hr: float) -> Dict[str, float]:
        """
        Simulates physical sensor acquisition cycle (e.g. Every 60 seconds or event-driven).
        """
        self.sequence_num += 1
        # Rainfall increment in 1 min
        rain_step = (rain_intensity_mm_per_hr / 60.0) + random.uniform(0.0, 0.05)
        self.rainfall_acc_mm += rain_step
        
        # Soil moisture increases with rain infiltration
        self.soil_vwc = min(0.48, self.soil_vwc + (rain_step * 0.0025))
        
        # Water depth dynamic
        self.water_depth_m = max(0.2, self.water_depth_m + (stream_surge_m_per_hr / 60.0) + random.uniform(-0.02, 0.02))
        
        # Slope creep tilt increases if soil is near saturation (>0.40) and high rain
        if self.soil_vwc > 0.38:
            self.tilt_x_deg += random.uniform(0.02, 0.15)
            self.tilt_y_deg += random.uniform(0.01, 0.08)
            
        # Battery drain simulation (low power)
        self.battery_mv = max(3300, self.battery_mv - 1)
        
        return {
            "node_id": self.node_id,
            "seq": self.sequence_num,
            "water_depth_m": round(self.water_depth_m, 2),
            "soil_vwc": round(self.soil_vwc, 3),
            "rainfall_acc_mm": round(self.rainfall_acc_mm, 2),
            "tilt_x_deg": round(self.tilt_x_deg, 2),
            "tilt_y_deg": round(self.tilt_y_deg, 2),
            "battery_mv": self.battery_mv
        }

    def pack_lorawan_binary_payload(self, telemetry: Dict[str, float]) -> bytes:
        """
        Encodes telemetry into ultra-compact 12-byte binary payload for LoRaWAN (865-867 MHz IN865 band).
        Byte structure:
        - UInt16 (2B): Water Depth (cm) -> 0 - 65535 cm
        - UInt16 (2B): Soil Moisture VWC * 1000 -> 0 - 1000
        - UInt16 (2B): Rainfall Acc (0.1 mm resolution)
        - Int16  (2B): Tilt Angle X (* 100)
        - Int16  (2B): Tilt Angle Y (* 100)
        - UInt16 (2B): Battery mV
        Total = 12 Bytes! Low airtime (<30ms at SF7), high battery life (2+ years).
        """
        water_cm = int(telemetry["water_depth_m"] * 100)
        vwc_scaled = int(telemetry["soil_vwc"] * 1000)
        rain_scaled = int(telemetry["rainfall_acc_mm"] * 10)
        tilt_x_scaled = int(telemetry["tilt_x_deg"] * 100)
        tilt_y_scaled = int(telemetry["tilt_y_deg"] * 100)
        bat_mv = int(telemetry["battery_mv"])
        
        packed = struct.pack(">HHHHhH", water_cm, vwc_scaled, rain_scaled, tilt_x_scaled, tilt_y_scaled, bat_mv)
        return packed

    @staticmethod
    def unpack_lorawan_payload(raw_bytes: bytes) -> Dict[str, float]:
        """
        Decodes on the Gateway / Cloud ingestion server.
        """
        unpacked = struct.unpack(">HHHHhH", raw_bytes)
        return {
            "water_depth_m": unpacked[0] / 100.0,
            "soil_vwc": unpacked[1] / 1000.0,
            "rainfall_acc_mm": unpacked[2] / 10.0,
            "tilt_x_deg": unpacked[3] / 100.0,
            "tilt_y_deg": unpacked[4] / 100.0,
            "battery_mv": unpacked[5]
        }

if __name__ == "__main__":
    node = HillIoTSensorNode("IOT-UK-MANDAKINI-01", elevation_m=1980.0, stream_bed_elev_m=1975.5)
    sample = node.sample_environment(rain_intensity_mm_per_hr=60.0, stream_surge_m_per_hr=1.4)
    print("Edge Telemetry Sample:", sample)
    packed_bytes = node.pack_lorawan_binary_payload(sample)
    print(f"LoRaWAN Packed Bytes ({len(packed_bytes)} bytes): {packed_bytes.hex()}")
    decoded = HillIoTSensorNode.unpack_lorawan_payload(packed_bytes)
    print("Decoded on Server:", decoded)
