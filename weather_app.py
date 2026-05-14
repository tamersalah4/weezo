import requests


def get_location():
    """Detect current location using IP geolocation."""
    try:
        response = requests.get("http://ip-api.com/json/", timeout=10)
        response.raise_for_status()
        data = response.json()
        if data.get("status") == "success":
            return {
                "city": data.get("city", "Unknown"),
                "region": data.get("regionName", "Unknown"),
                "country": data.get("country", "Unknown"),
                "lat": data["lat"],
                "lon": data["lon"],
            }
        else:
            print("Could not determine location from IP.")
            return None
    except requests.RequestException as e:
        print(f"Error detecting location: {e}")
        return None


def get_weather(lat, lon):
    """Fetch current weather from Open-Meteo API."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": [
            "temperature_2m",
            "relative_humidity_2m",
            "apparent_temperature",
            "weather_code",
            "wind_speed_10m",
            "wind_direction_10m",
        ],
        "wind_speed_unit": "kmh",
        "timezone": "auto",
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"Error fetching weather data: {e}")
        return None


def interpret_weather_code(code):
    """Convert WMO weather code to a human-readable description."""
    codes = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Foggy",
        48: "Icy fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Slight snow",
        73: "Moderate snow",
        75: "Heavy snow",
        77: "Snow grains",
        80: "Slight showers",
        81: "Moderate showers",
        82: "Violent showers",
        85: "Slight snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with slight hail",
        99: "Thunderstorm with heavy hail",
    }
    return codes.get(code, f"Unknown condition (code {code})")


def wind_direction_label(degrees):
    """Convert wind direction in degrees to a compass label."""
    directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    index = round(degrees / 45) % 8
    return directions[index]


def display_weather(location, weather):
    """Print a formatted weather report."""
    current = weather.get("current", {})

    temp = current.get("temperature_2m", "N/A")
    feels_like = current.get("apparent_temperature", "N/A")
    humidity = current.get("relative_humidity_2m", "N/A")
    wind_speed = current.get("wind_speed_10m", "N/A")
    wind_dir = current.get("wind_direction_10m", None)
    weather_code = current.get("weather_code", None)
    condition = interpret_weather_code(weather_code) if weather_code is not None else "N/A"
    wind_label = wind_direction_label(wind_dir) if wind_dir is not None else "N/A"

    print("\n" + "=" * 42)
    print("         Current Weather Report")
    print("=" * 42)
    print(f"  Location  : {location['city']}, {location['region']}, {location['country']}")
    print(f"  Condition : {condition}")
    print(f"  Temp      : {temp} C  (Feels like {feels_like} C)")
    print(f"  Humidity  : {humidity}%")
    print(f"  Wind      : {wind_speed} km/h {wind_label}")
    print("=" * 42 + "\n")


def main():
    print("Detecting your location...")
    location = get_location()
    if not location:
        print("Unable to detect location. Exiting.")
        return

    print(f"Location detected: {location['city']}, {location['region']}, {location['country']}")
    print("Fetching weather data...")

    weather = get_weather(location["lat"], location["lon"])
    if not weather:
        print("Unable to fetch weather data. Exiting.")
        return

    display_weather(location, weather)


if __name__ == "__main__":
    main()
