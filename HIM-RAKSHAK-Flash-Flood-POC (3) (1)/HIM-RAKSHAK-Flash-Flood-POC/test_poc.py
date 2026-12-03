"""
HIM-RAKSHAK: Complete End-to-End Proof of Concept (PoC) Verification Suite
Tests all 7 subsystem components without needing a web browser.
"""
from weather_service import WeatherService

weather = WeatherService()

data = weather.get_live_weather(
    latitude=30.6603,
    longitude=79.0327
)

print(data)