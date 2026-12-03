"""
Flash Flood Prediction System - OASIS CAP v1.2 & NDMA SACHET Compatible Alert Generator
Generates standard Common Alerting Protocol (CAP) XML and JSON alert payloads
for multi-channel dissemination (NDMA SACHET, Cell Broadcast, LoRa Sirens, SMS/IVRS).
"""

import datetime
import uuid
import json
from typing import Dict, List

class CAPAlertGenerator:
    def __init__(self, sender_id: str = "IN-UK-SDMA-EOC-SYSTEM", sender_name: str = "State Disaster Management Authority"):
        self.sender_id = sender_id
        self.sender_name = sender_name

    def generate_cap_alert(self, ward_data: Dict[str, any],
                           boundary_polygon_coords: List[List[float]]) -> Dict[str, any]:
        """
        Builds ITU-T X.1303 / OASIS CAP v1.2 Alert.
        """
        now = datetime.datetime.now(datetime.timezone.utc)
        expires = now + datetime.timedelta(minutes=max(ward_data.get("lead_time_minutes", 60) + 120, 180))
        
        identifier = f"CAP-IN-FFW-{uuid.uuid4().hex[:10].upper()}"
        alert_level = ward_data.get("alert_level", "YELLOW")
        
        severity_map = {
            "RED": "Extreme",
            "ORANGE": "Severe",
            "YELLOW": "Moderate",
            "GREEN": "Minor"
        }
        urgency_map = {
            "RED": "Immediate",
            "ORANGE": "Expected",
            "YELLOW": "Future",
            "GREEN": "Past"
        }
        certainty_map = {
            "RED": "Observed",
            "ORANGE": "Likely",
            "YELLOW": "Possible",
            "GREEN": "Unlikely"
        }
        
        poly_str = " ".join([f"{lat},{lon}" for lon, lat in boundary_polygon_coords])
        
        hindi_headline = f"चेतावनी: {ward_data.get('ward_name')} में अचानक बाढ़ एवं भूस्खलन का खतरा" if alert_level in ["RED", "ORANGE"] else f"सलाह: {ward_data.get('ward_name')} में जलस्तर निगरानी"
        
        cap_payload = {
            "identifier": identifier,
            "sender": self.sender_id,
            "sent": now.isoformat(),
            "status": "Actual",
            "msgType": "Alert",
            "scope": "Public",
            "info": [
                {
                    "language": "en-IN",
                    "category": "Met",
                    "event": "Flash Flood & Debris Flow Warning",
                    "responseType": "Evacuate" if alert_level == "RED" else "Prepare",
                    "urgency": urgency_map.get(alert_level, "Expected"),
                    "severity": severity_map.get(alert_level, "Moderate"),
                    "certainty": certainty_map.get(alert_level, "Likely"),
                    "eventCode": [{"valueName": "SAME", "value": "FFW"}],
                    "expires": expires.isoformat(),
                    "senderName": self.sender_name,
                    "headline": f"ALERT: Flash Flood & Landslide Warning for {ward_data.get('ward_name')}",
                    "description": (
                        f"Multi-source predictive model has detected rapid runoff upstream. "
                        f"Estimated Peak Discharge: {ward_data.get('peak_discharge_m3_s')} m3/s. "
                        f"Slope Factor of Safety: {ward_data.get('factor_of_safety')} ({ward_data.get('slope_status')}). "
                        f"Estimated Actionable Lead Time: {ward_data.get('lead_time_minutes')} minutes."
                    ),
                    "instruction": ward_data.get("action_recommendation", "Move to higher ground immediately."),
                    "area": {
                        "areaDesc": f"{ward_data.get('ward_name')} (Ward ID: {ward_data.get('ward_id')})",
                        "polygon": poly_str,
                        "geocode": [{"valueName": "LGD_CODE", "value": ward_data.get("ward_id")}]
                    }
                },
                {
                    "language": "hi-IN",
                    "category": "Met",
                    "event": "आकस्मिक बाढ़ एवं भूस्खलन चेतावनी",
                    "responseType": "Evacuate" if alert_level == "RED" else "Prepare",
                    "urgency": urgency_map.get(alert_level, "Expected"),
                    "severity": severity_map.get(alert_level, "Moderate"),
                    "certainty": certainty_map.get(alert_level, "Likely"),
                    "headline": hindi_headline,
                    "description": f"पहाड़ी जलधाराओं में तीव्र जल प्रवाह व भूस्खलन की संभावना। अनुमानित समय: {ward_data.get('lead_time_minutes')} मिनट।",
                    "instruction": "कृपया तुरंत सुरक्षित ऊंचे राहत शिविरों में प्रस्थान करें और नदी तल से दूर रहें।",
                    "area": {
                        "areaDesc": ward_data.get("ward_name"),
                        "polygon": poly_str
                    }
                }
            ]
        }
        return cap_payload

if __name__ == "__main__":
    generator = CAPAlertGenerator()
    dummy_ward = {
        "ward_id": "UK-RUD-002",
        "ward_name": "Gaurikund Ward 2",
        "alert_level": "RED",
        "lead_time_minutes": 45,
        "peak_discharge_m3_s": 240.5,
        "factor_of_safety": 0.92,
        "slope_status": "CRITICAL_FAILURE_IMMINENT",
        "action_recommendation": "Evacuate to High School Shelter via North Ridge Road."
    }
    coords = [[79.032, 30.654], [79.038, 30.658], [79.041, 30.651], [79.032, 30.654]]
    alert = generator.generate_cap_alert(dummy_ward, coords)
    print("Generated CAP Alert (JSON):")
    print(json.dumps(alert, indent=2))
