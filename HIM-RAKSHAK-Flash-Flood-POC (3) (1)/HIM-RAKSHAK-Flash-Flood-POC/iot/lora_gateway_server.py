"""
HIM-RAKSHAK: Mountain LoRaWAN Gateway & Ingestion Service
Decodes compact 12-byte telemetry packets from ESP32/STM32 mountain nodes.
Executes Kalman noise filtering and sudden surge detection (dh/dt > 0.5m/10min).
"""

import time
import struct
from typing import Dict, List, Optional
try:
    from .sensor_firmware_sim import HillIoTSensorNode
except ImportError:
    from sensor_firmware_sim import HillIoTSensorNode

class SimpleKalmanFilter:
    def __init__(self, process_noise: float = 0.01, measurement_noise: float = 0.1, estimated_error: float = 1.0, initial_value: float = 1.0):
        self.q = process_noise
        self.r = measurement_noise
        self.p = estimated_error
        self.x = initial_value

    def update(self, measurement: float) -> float:
        # Prediction
        self.p = self.p + self.q
        # Measurement update
        k = self.p / (self.p + self.r)
        self.x = self.x + k * (measurement - self.x)
        self.p = (1.0 - k) * self.p
        return self.x

class LoRaGatewayConcentrator:
    def __init__(self, gateway_id: str = "GW-UK-MANDAKINI-RIDGE-01", elevation_m: float = 2450.0):
        self.gateway_id = gateway_id
        self.elevation_m = elevation_m
        self.filters: Dict[str, SimpleKalmanFilter] = {}
        self.telemetry_history: Dict[str, List[dict]] = {}
        self.active_nodes = set()

    def process_incoming_lora_packet(self, node_id: str, raw_12byte_payload: bytes, rssi_dbm: int = -85, snr_db: float = 8.5) -> Dict[str, any]:
        """
        Unpacks and validates LoRa binary payload.
        """
        decoded = HillIoTSensorNode.unpack_lorawan_payload(raw_12byte_payload)
        now_epoch = time.time()
        
        # Initialize filter if first time seen
        if node_id not in self.filters:
            self.filters[node_id] = SimpleKalmanFilter(initial_value=decoded["water_depth_m"])
            self.telemetry_history[node_id] = []
            self.active_nodes.add(node_id)
            
        filtered_water_depth = self.filters[node_id].update(decoded["water_depth_m"])
        
        # Calculate rate of rise dh/dt
        history = self.telemetry_history[node_id]
        dh_dt_m_per_hr = 0.0
        if history:
            prev_entry = history[-1]
            dt_sec = max(1.0, now_epoch - prev_entry["timestamp"])
            dh = filtered_water_depth - prev_entry["water_depth_m"]
            dh_dt_m_per_hr = (dh / dt_sec) * 3600.0
            
        # Surge alert flag (dh/dt > 1.2 m/hr or tilt > 0.5 deg)
        surge_detected = dh_dt_m_per_hr > 1.2 or decoded["tilt_x_deg"] > 0.8
        
        record = {
            "node_id": node_id,
            "timestamp": now_epoch,
            "raw_water_depth_m": decoded["water_depth_m"],
            "filtered_water_depth_m": round(filtered_water_depth, 2),
            "soil_vwc": decoded["soil_vwc"],
            "rainfall_acc_mm": decoded["rainfall_acc_mm"],
            "tilt_x_deg": decoded["tilt_x_deg"],
            "tilt_y_deg": decoded["tilt_y_deg"],
            "battery_mv": decoded["battery_mv"],
            "rssi_dbm": rssi_dbm,
            "snr_db": snr_db,
            "dh_dt_m_per_hr": round(dh_dt_m_per_hr, 2),
            "surge_alarm": surge_detected
        }
        
        history.append(record)
        if len(history) > 100:
            history.pop(0)
            
        return record

    def get_latest_node_state(self, node_id: str) -> Optional[dict]:
        history = self.telemetry_history.get(node_id, [])
        return history[-1] if history else None


if __name__ == "__main__":
    gw = LoRaGatewayConcentrator()
    node = HillIoTSensorNode("IOT-UK-MANDAKINI-01", elevation_m=1980.0, stream_bed_elev_m=1975.5)
    
    print("Simulating LoRa Packet Stream...")
    for i in range(3):
        sample = node.sample_environment(rain_intensity_mm_per_hr=50.0, stream_surge_m_per_hr=1.5)
        raw_pkt = node.pack_lorawan_binary_payload(sample)
        processed = gw.process_incoming_lora_packet("IOT-UK-MANDAKINI-01", raw_pkt)
        print(f"Pkt {i+1}: Water={processed['filtered_water_depth_m']}m, Soil={processed['soil_vwc']*100}%, Surge={processed['surge_alarm']}, dh/dt={processed['dh_dt_m_per_hr']} m/h")
