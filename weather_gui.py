import threading
import tkinter as tk

import requests


# ---------------------------------------------------------------------------
# Weather / location logic
# ---------------------------------------------------------------------------

def get_location_by_ip():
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
        return None
    except requests.RequestException:
        return None


def get_location_by_city(city_name):
    """Search for a city using Open-Meteo geocoding API and return location info."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": city_name, "count": 1, "language": "en", "format": "json"}
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        results = data.get("results")
        if not results:
            return None
        r = results[0]
        return {
            "city": r.get("name", city_name),
            "region": r.get("admin1", ""),
            "country": r.get("country", ""),
            "lat": r["latitude"],
            "lon": r["longitude"],
        }
    except requests.RequestException:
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
    except requests.RequestException:
        return None


def interpret_weather_code(code):
    """Convert WMO weather code to a human-readable description + emoji."""
    codes = {
        0: ("Clear Sky", "☀️"),
        1: ("Mainly Clear", "🌤️"),
        2: ("Partly Cloudy", "⛅"),
        3: ("Overcast", "☁️"),
        45: ("Foggy", "🌫️"),
        48: ("Icy Fog", "🌫️"),
        51: ("Light Drizzle", "🌦️"),
        53: ("Moderate Drizzle", "🌦️"),
        55: ("Dense Drizzle", "🌧️"),
        61: ("Slight Rain", "🌧️"),
        63: ("Moderate Rain", "🌧️"),
        65: ("Heavy Rain", "🌧️"),
        71: ("Slight Snow", "🌨️"),
        73: ("Moderate Snow", "❄️"),
        75: ("Heavy Snow", "❄️"),
        77: ("Snow Grains", "❄️"),
        80: ("Slight Showers", "🌦️"),
        81: ("Moderate Showers", "🌧️"),
        82: ("Violent Showers", "⛈️"),
        85: ("Slight Snow Showers", "🌨️"),
        86: ("Heavy Snow Showers", "🌨️"),
        95: ("Thunderstorm", "⛈️"),
        96: ("Thunderstorm + Hail", "⛈️"),
        99: ("Thunderstorm + Heavy Hail", "⛈️"),
    }
    return codes.get(code, (f"Unknown (code {code})", "🌡️"))


def wind_direction_label(degrees):
    """Convert wind direction in degrees to a compass label."""
    directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    return directions[round(degrees / 45) % 8]


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------

BG_COLOR     = "#1a1025"   # deep dark plum
CARD_COLOR   = "#2b1d35"   # rich dark purple-brown
ACCENT_COLOR = "#ff6b6b"   # warm coral-red
ACCENT2_COLOR = "#ff9a5c"  # sunset orange
TEXT_COLOR   = "#ffe8d6"   # warm off-white
MUTED_COLOR  = "#c49a8a"   # muted warm taupe
BTN_COLOR    = "#e05c5c"   # coral button
BTN_HOVER    = "#c94f4f"   # darker coral hover
INPUT_BG     = "#3a2545"   # deep purple input
INPUT_FG     = "#ffe8d6"   # warm text
ERROR_COLOR  = "#ff4757"   # bright red error
DIVIDER_COLOR = "#4a2f3a"  # muted plum divider


class WeatherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Weezer")
        self.resizable(False, False)
        self.configure(bg=BG_COLOR)
        self._center_window(440, 720)
        self._build_ui()

    def _center_window(self, w, h):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        # ---- Title ----
        title_frame = tk.Frame(self, bg=BG_COLOR)
        title_frame.pack(fill="x", pady=(24, 4))

        tk.Label(
            title_frame,
            text="Weezer",
            font=("Segoe UI", 20, "bold"),
            bg=BG_COLOR, fg=ACCENT_COLOR,
        ).pack()

        tk.Label(
            title_frame,
            text="Current location forecast",
            font=("Segoe UI", 10),
            bg=BG_COLOR, fg=MUTED_COLOR,
        ).pack()

        # ---- Manual location search ----
        search_frame = tk.Frame(self, bg=BG_COLOR)
        search_frame.pack(fill="x", padx=30, pady=(16, 0))

        tk.Label(
            search_frame,
            text="Search city:",
            font=("Segoe UI", 9),
            bg=BG_COLOR, fg=MUTED_COLOR,
        ).pack(anchor="w")

        input_row = tk.Frame(search_frame, bg=BG_COLOR)
        input_row.pack(fill="x", pady=(4, 0))

        self.city_entry = tk.Entry(
            input_row,
            font=("Segoe UI", 11),
            bg=INPUT_BG, fg=INPUT_FG,
            insertbackground=INPUT_FG,
            relief="flat",
            bd=0,
        )
        self.city_entry.pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 8))
        self.city_entry.bind("<Return>", lambda e: self._fetch_by_city())

        self.search_btn = tk.Button(
            input_row,
            text="Search",
            font=("Segoe UI", 10, "bold"),
            bg=BTN_COLOR, fg="white",
            activebackground=BTN_HOVER, activeforeground="white",
            relief="flat", cursor="hand2",
            padx=14, pady=6,
            command=self._fetch_by_city,
        )
        self.search_btn.pack(side="left")

        # ---- Divider with "or" ----
        or_frame = tk.Frame(self, bg=BG_COLOR)
        or_frame.pack(fill="x", padx=30, pady=(10, 0))

        tk.Frame(or_frame, bg=DIVIDER_COLOR, height=1).pack(side="left", fill="x", expand=True)
        tk.Label(or_frame, text="  or  ", font=("Segoe UI", 9),
                 bg=BG_COLOR, fg=MUTED_COLOR).pack(side="left")
        tk.Frame(or_frame, bg=DIVIDER_COLOR, height=1).pack(side="left", fill="x", expand=True)

        # ---- Auto-detect button ----
        self.btn = tk.Button(
            self,
            text="Use My Location",
            font=("Segoe UI", 11, "bold"),
            bg=BTN_COLOR, fg="white",
            activebackground=BTN_HOVER, activeforeground="white",
            relief="flat", cursor="hand2",
            padx=20, pady=8,
            command=self._fetch_by_ip,
        )
        self.btn.pack(pady=(10, 4))

        # ---- Status label ----
        self.status_var = tk.StringVar(value="Search a city or use your current location")
        self.status_label = tk.Label(
            self,
            textvariable=self.status_var,
            font=("Segoe UI", 9),
            bg=BG_COLOR, fg=MUTED_COLOR,
        )
        self.status_label.pack()

        # ---- Weather card ----
        self.card = tk.Frame(self, bg=CARD_COLOR, bd=0, relief="flat")
        self.card.pack(fill="x", padx=30, pady=(14, 20))

        # Location name (inside card, top)
        self.location_var = tk.StringVar(value="")
        tk.Label(
            self.card,
            textvariable=self.location_var,
            font=("Segoe UI", 12, "bold"),
            bg=CARD_COLOR, fg=ACCENT_COLOR,
        ).pack(pady=(14, 0))

        # Emoji
        self.emoji_var = tk.StringVar(value="")
        tk.Label(
            self.card,
            textvariable=self.emoji_var,
            font=("Segoe UI Emoji", 44),
            bg=CARD_COLOR,
        ).pack(pady=(4, 0))

        # Condition
        self.condition_var = tk.StringVar(value="")
        tk.Label(
            self.card,
            textvariable=self.condition_var,
            font=("Segoe UI", 14, "bold"),
            bg=CARD_COLOR, fg=TEXT_COLOR,
        ).pack()

        # Temperature
        self.temp_var = tk.StringVar(value="")
        tk.Label(
            self.card,
            textvariable=self.temp_var,
            font=("Segoe UI", 36, "bold"),
            bg=CARD_COLOR, fg=ACCENT2_COLOR,
        ).pack(pady=(4, 0))

        # Feels like
        self.feels_var = tk.StringVar(value="")
        tk.Label(
            self.card,
            textvariable=self.feels_var,
            font=("Segoe UI", 10),
            bg=CARD_COLOR, fg=MUTED_COLOR,
        ).pack()

        # Divider
        tk.Frame(self.card, bg=DIVIDER_COLOR, height=1).pack(fill="x", padx=20, pady=12)

        # Humidity + Wind row
        details_frame = tk.Frame(self.card, bg=CARD_COLOR)
        details_frame.pack(fill="x", padx=20, pady=(0, 20))
        details_frame.columnconfigure(0, weight=1)
        details_frame.columnconfigure(1, weight=1)

        self.humidity_var = tk.StringVar(value="")
        self.wind_var = tk.StringVar(value="")

        self._detail_col(details_frame, "Humidity", self.humidity_var, 0)
        self._detail_col(details_frame, "Wind", self.wind_var, 1)

    def _detail_col(self, parent, title, var, col):
        frame = tk.Frame(parent, bg=CARD_COLOR)
        frame.grid(row=0, column=col, padx=10, pady=8, sticky="nsew")
        tk.Label(frame, text=title, font=("Segoe UI", 9),
                 bg=CARD_COLOR, fg=MUTED_COLOR).pack()
        tk.Label(frame, textvariable=var, font=("Segoe UI", 13, "bold"),
                 bg=CARD_COLOR, fg=TEXT_COLOR).pack(pady=(2, 0))

    # ------------------------------------------------------------------
    # Fetch logic
    # ------------------------------------------------------------------

    def _set_loading(self):
        self.btn.config(state="disabled", text="Loading...")
        self.search_btn.config(state="disabled")
        self.status_label.config(fg=MUTED_COLOR)

    def _reset_buttons(self):
        self.btn.config(state="normal", text="Use My Location")
        self.search_btn.config(state="normal")

    def _fetch_by_ip(self):
        self._set_loading()
        self.status_var.set("Detecting your location...")
        threading.Thread(target=self._worker, args=(None,), daemon=True).start()

    def _fetch_by_city(self):
        city = self.city_entry.get().strip()
        if not city:
            self.status_var.set("Please enter a city name.")
            self.status_label.config(fg=ERROR_COLOR)
            return
        self._set_loading()
        self.status_var.set(f'Searching for "{city}"...')
        threading.Thread(target=self._worker, args=(city,), daemon=True).start()

    def _worker(self, city_name):
        if city_name:
            location = get_location_by_city(city_name)
            if not location:
                self.after(0, self._show_error, f'City "{city_name}" not found. Try a different name.')
                return
        else:
            location = get_location_by_ip()
            if not location:
                self.after(0, self._show_error, "Could not detect location. Check your connection.")
                return

        self.after(0, self.status_var.set, "Fetching weather data...")

        weather = get_weather(location["lat"], location["lon"])
        if not weather:
            self.after(0, self._show_error, "Could not fetch weather data. Try again.")
            return

        self.after(0, self._update_ui, location, weather)

    def _update_ui(self, location, weather):
        current = weather.get("current", {})

        temp        = current.get("temperature_2m", "N/A")
        feels_like  = current.get("apparent_temperature", "N/A")
        humidity    = current.get("relative_humidity_2m", "N/A")
        wind_speed  = current.get("wind_speed_10m", "N/A")
        wind_dir    = current.get("wind_direction_10m", None)
        weather_code = current.get("weather_code", None)

        condition, emoji = interpret_weather_code(weather_code) if weather_code is not None else ("N/A", "🌡️")
        wind_label = wind_direction_label(wind_dir) if wind_dir is not None else ""

        # Build location string
        parts = [location["city"]]
        if location.get("region"):
            parts.append(location["region"])
        if location.get("country"):
            parts.append(location["country"])
        loc_str = "📍 " + ", ".join(parts)

        self.location_var.set(loc_str)
        self.emoji_var.set(emoji)
        self.condition_var.set(condition)
        self.temp_var.set(f"{temp}°C")
        self.feels_var.set(f"Feels like {feels_like}°C")
        self.humidity_var.set(f"{humidity}%")
        self.wind_var.set(f"{wind_speed} km/h {wind_label}")

        self.status_var.set("Last updated successfully")
        self.status_label.config(fg=MUTED_COLOR)
        self._reset_buttons()

    def _show_error(self, message):
        self.status_var.set(message)
        self.status_label.config(fg=ERROR_COLOR)
        self._reset_buttons()


if __name__ == "__main__":
    app = WeatherApp()
    app.mainloop()
