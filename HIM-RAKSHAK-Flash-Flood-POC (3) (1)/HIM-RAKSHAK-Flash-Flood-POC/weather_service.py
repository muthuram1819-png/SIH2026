import json
from urllib.request import urlopen
from urllib.parse import urlencode
from datetime import datetime



class WeatherService:

    def __init__(self):
        self.base_url = "https://api.open-meteo.com/v1/forecast"

    def get_live_weather(self, latitude, longitude):

        params = {
            "latitude": latitude,
            "longitude": longitude,
            "hourly": (
                "rain,"
                "precipitation,"
                "precipitation_probability,"
                "soil_moisture_0_to_1cm"
            ),
            "timezone": "Asia/Kolkata",
            "forecast_days": 2
        }

        url = self.base_url + "?" + urlencode(params)

        try:
            with urlopen(url, timeout=10) as response:
                data = json.loads(response.read().decode("utf-8"))

            hourly = data["hourly"]

            times = hourly["time"]
            rain = hourly["rain"]
            precipitation = hourly["precipitation"]
            probability = hourly["precipitation_probability"]
            soil_moisture = hourly["soil_moisture_0_to_1cm"]

            now = datetime.now()
            current_hour = now.strftime("%Y-%m-%dT%H:00")

            if current_hour in times:
                index = times.index(current_hour)
            else:
                index = 0

            current_rain = rain[index]

            next_3_hours_rain = sum(
                rain[index + 1:index + 4]
            )

            next_3_probability = probability[index + 1:index + 4]

            if next_3_probability:
                avg_probability = (
                    sum(next_3_probability)
                    / len(next_3_probability)
                )
            else:
                avg_probability = 0

            current_soil_moisture = soil_moisture[index]

            return {
                "success": True,
                "source": "Open-Meteo Forecast API",

                "location": {
                    "latitude": data["latitude"],
                    "longitude": data["longitude"],
                    "elevation_m": data.get("elevation")
                },

                "time": times[index],
                "current_rain_mm": current_rain,
                "current_precipitation_mm": precipitation[index],
                "forecast_rain_next_3h_mm": round(next_3_hours_rain, 2),
                "forecast_probability_percent": round(avg_probability, 1),
                "soil_moisture_vwc": current_soil_moisture
            }

        except Exception as error:
            return {
                "success": False,
                "error": str(error)
            }