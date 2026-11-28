from datetime import datetime, timedelta

from weather_api import HOURLY_VARIABLES, get_forecast

params = {
    "latitude": -0.091702,
    "longitude": 34.767956,
    "past_days": 30,
    "forecast_days": 0,
    "hourly": ",".join(HOURLY_VARIABLES)
}
response = get_forecast(params)
response.raise_for_status()
weather_data = response.json()
hourly = weather_data["hourly"]
times = hourly["time"]
expected_count = params["past_days"] * 24
if len(times) != expected_count:
    raise ValueError(f"Expected {expected_count} hourly timestamps, got {len(times)}.")

timestamps = [datetime.fromisoformat(time) for time in times]
if any(later - earlier != timedelta(hours=1)
       for earlier, later in zip(timestamps, timestamps[1:])):
    raise ValueError("Weather timestamps are not consecutive hours.")

for variable in HOURLY_VARIABLES:
    values = hourly[variable]
    if len(values) != expected_count or any(
        type(value) not in (int, float) for value in values
    ):
        raise ValueError(f"Expected {expected_count} numeric values for {variable}.")

print("API connection successful")
print("HTTP status:", response.status_code)
print("Content-Type:", response.headers["Content-Type"])
print("Latitude:", weather_data["latitude"])
print("Longitude:", weather_data["longitude"])
print("Hourly observations retrieved:", len(times))
print("First five timestamps:", times[:5])
print("Last timestamp:", times[-1])
