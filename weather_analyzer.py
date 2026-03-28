import requests
import json
import os
from collections import defaultdict
import tkinter as tk
from tkinter import messagebox, ttk

# ------------------ CONSTANTS ------------------
API_KEY = ""
FAV_FILE = "fav_cities.json"

# ------------------ FILE SETUP ------------------
if not os.path.exists(FAV_FILE):
    with open(FAV_FILE, "w") as f:
        json.dump([], f)

# ------------------ FAVORITES ------------------
def load_favorites():
    with open(FAV_FILE) as f:
        return json.load(f)

def save_favorite(city):
    data = load_favorites()
    if city not in data:
        data.append(city)
        with open(FAV_FILE, "w") as f:
            json.dump(data, f, indent=2)
        return True
    return False

def delete_favorite(city):
    data = load_favorites()
    if city in data:
        data.remove(city)
        with open(FAV_FILE, "w") as f:
            json.dump(data, f, indent=2)
        return True
    return False

# ------------------ LOCATION ------------------
def get_lat_lon(city):
    try:
        res = requests.get(
            "https://api.openweathermap.org/geo/1.0/direct",
            params={"q": city, "limit": 1, "appid": API_KEY},
            timeout=5
        ).json()
        if res:
            return res[0]["lat"], res[0]["lon"]
    except:
        pass
    return None, None

# ------------------ WEATHER LOGIC ------------------
def fetch_weather(city):
    lat, lon = get_lat_lon(city)
    if lat is None:
        return "❌ City not found."

    try:
        current = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"lat": lat, "lon": lon, "units": "metric", "appid": API_KEY},
            timeout=5
        ).json()

        forecast = requests.get(
            "https://api.openweathermap.org/data/2.5/forecast",
            params={"lat": lat, "lon": lon, "units": "metric", "appid": API_KEY},
            timeout=5
        ).json()
    except:
        return "❌ Network error."

    if current.get("cod") != 200:
        return "❌ Failed to fetch weather."

    output = []
    output.append("🌍 CURRENT WEATHER\n")
    output.append(f"City: {city}")
    output.append(f"Temperature: {current['main']['temp']} °C")
    output.append(f"Feels Like: {current['main']['feels_like']} °C")
    output.append(f"Weather: {current['weather'][0]['description'].title()}")
    output.append(f"Humidity: {current['main']['humidity']} %")
    output.append(f"Wind Speed: {current['wind']['speed']} m/s\n")

    if "list" not in forecast:
        return "\n".join(output) + "\n❌ Forecast unavailable."

    daily = defaultdict(lambda: {"high": -999, "low": 999, "rain": 0})

    for item in forecast["list"]:
        date = item["dt_txt"].split()[0]
        daily[date]["high"] = max(daily[date]["high"], item["main"]["temp_max"])
        daily[date]["low"] = min(daily[date]["low"], item["main"]["temp_min"])
        daily[date]["rain"] += item.get("rain", {}).get("3h", 0)

    output.append("📅 5-DAY FORECAST\n")

    highs, lows, rains = [], [], []
    for d in sorted(daily.keys())[:5]:
        v = daily[d]
        output.append(
            f"{d} → High {v['high']:.1f}°C | Low {v['low']:.1f}°C | Rain {v['rain']:.1f} mm"
        )
        highs.append(v["high"])
        lows.append(v["low"])
        rains.append(v["rain"])

    output.append("\n📊 TRENDS")
    output.append(f"Avg High: {sum(highs)/len(highs):.1f} °C")
    output.append(f"Avg Low: {sum(lows)/len(lows):.1f} °C")
    output.append(f"Total Rainfall: {sum(rains):.1f} mm")

    return "\n".join(output)

# ------------------ GUI ------------------
def open_gui():
    root = tk.Tk()
    root.title("Weather Analyzer")
    root.geometry("920x650")

    # City input
    tk.Label(root, text="Enter City (Delhi,IN)", font=("Arial", 12)).pack(pady=5)
    city_entry = tk.Entry(root, width=35, font=("Arial", 12))
    city_entry.pack()

    # Buttons
    btn_frame = tk.Frame(root)
    btn_frame.pack(pady=10)

    # Main layout
    main_frame = tk.Frame(root)
    main_frame.pack(fill="both", expand=True)

    # Favorites panel
    fav_frame = tk.Frame(main_frame)
    fav_frame.pack(side="left", padx=10, fill="y")

    tk.Label(fav_frame, text="⭐ Favorites", font=("Arial", 12, "bold")).pack()

    fav_list = tk.Listbox(fav_frame, width=25, height=25)
    fav_list.pack(pady=5)

    def refresh_favorites():
        fav_list.delete(0, tk.END)
        for c in load_favorites():
            fav_list.insert(tk.END, c)

    refresh_favorites()

    # Output panel
    output_frame = tk.Frame(main_frame)
    output_frame.pack(side="right", fill="both", expand=True)

    output_box = tk.Text(output_frame, wrap="word")
    output_box.pack(fill="both", expand=True)

    def show_weather(city):
        output_box.delete("1.0", tk.END)
        output_box.insert(tk.END, fetch_weather(city))

    def get_weather_gui():
        city = city_entry.get().strip()
        if not city:
            messagebox.showwarning("Input Error", "Enter city name")
            return
        show_weather(city)

    def save_city_gui():
        city = city_entry.get().strip()
        if not city:
            return
        if save_favorite(city):
            refresh_favorites()
            messagebox.showinfo("Saved", f"{city} saved to favorites")
        else:
            messagebox.showinfo("Info", f"{city} already exists")
        show_weather(city)

    def delete_city_gui():
        sel = fav_list.curselection()
        if not sel:
            return
        city = fav_list.get(sel[0])
        if delete_favorite(city):
            refresh_favorites()
            messagebox.showinfo("Deleted", f"{city} removed")

    def fav_selected(event):
        sel = fav_list.curselection()
        if sel:
            show_weather(fav_list.get(sel[0]))

    fav_list.bind("<<ListboxSelect>>", fav_selected)

    ttk.Button(btn_frame, text="Get Weather", command=get_weather_gui).grid(row=0, column=0, padx=10)
    ttk.Button(btn_frame, text="Save Favorite", command=save_city_gui).grid(row=0, column=1, padx=10)
    ttk.Button(btn_frame, text="Delete Favorite", command=delete_city_gui).grid(row=0, column=2, padx=10)

    root.mainloop()

# ------------------ MAIN ------------------
if __name__ == "__main__":
    API_KEY = input("Enter OpenWeatherMap API key: ").strip()
    if not API_KEY:
        print("❌ API key required!")
    else:
        open_gui()
