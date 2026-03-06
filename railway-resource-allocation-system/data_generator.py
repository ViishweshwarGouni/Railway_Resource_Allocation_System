"""
data_generator.py
Generates synthetic but realistic railway operational data.
All data is fictional — no real railway network is referenced.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random

random.seed(42)
np.random.seed(42)

# ── Constants ────────────────────────────────────────────────────────────────
NUM_TRAINS     = 48
NUM_PLATFORMS  = 12
NUM_TRACKS     = 20
DAILY_PASSENGERS = 85_000
SIMULATION_DAYS  = 30
STATION_NAME     = "Central Metro Station"

TRAIN_TYPES = {
    "Express":      {"speed": 120, "capacity": 600, "dwell_min": 3,  "priority": 1},
    "Intercity":    {"speed": 100, "capacity": 450, "dwell_min": 4,  "priority": 2},
    "Regional":     {"speed":  80, "capacity": 350, "dwell_min": 5,  "priority": 3},
    "Local":        {"speed":  60, "capacity": 250, "dwell_min": 6,  "priority": 4},
    "Freight":      {"speed":  50, "capacity":   0, "dwell_min": 15, "priority": 5},
}

PLATFORM_TYPES = {
    "Main":    {"length": 400, "covered": True,  "accessibility": True},
    "Side":    {"length": 300, "covered": True,  "accessibility": True},
    "Freight": {"length": 500, "covered": False, "accessibility": False},
}

ROUTES = [
    "North Line", "South Line", "East Line", "West Line",
    "Central Loop", "Airport Express", "Coastal Route", "Mountain Pass"
]


# ── 1. Train Schedule ────────────────────────────────────────────────────────
def generate_train_schedule(days: int = SIMULATION_DAYS) -> pd.DataFrame:
    records = []
    base_date = datetime(2024, 1, 1)

    for day in range(days):
        date = base_date + timedelta(days=day)
        is_weekend = date.weekday() >= 5
        n_trains = int(NUM_TRAINS * (0.75 if is_weekend else 1.0))

        # Spread trains across 05:00–23:00
        for t in range(n_trains):
            train_type = random.choices(
                list(TRAIN_TYPES.keys()),
                weights=[15, 20, 25, 30, 10], k=1
            )[0]
            info = TRAIN_TYPES[train_type]

            hour   = random.choices(range(5, 23), weights=_hour_weights(), k=1)[0]
            minute = random.randint(0, 59)
            arr    = date + timedelta(hours=hour, minutes=minute)
            dwell  = info["dwell_min"] + random.randint(-1, 5)
            dep    = arr + timedelta(minutes=dwell)

            delay  = max(0, np.random.exponential(3))  # realistic delay dist
            load   = min(1.0, np.random.beta(2, 2) * (1.3 if not is_weekend else 0.9))

            records.append({
                "train_id":        f"TR{day:02d}{t:03d}",
                "train_type":      train_type,
                "route":           random.choice(ROUTES),
                "date":            date.date(),
                "arrival_time":    arr,
                "departure_time":  dep,
                "dwell_minutes":   dwell,
                "delay_minutes":   round(delay, 1),
                "capacity":        info["capacity"],
                "load_factor":     round(load, 3),
                "passengers":      int(info["capacity"] * load),
                "priority":        info["priority"],
                "is_weekend":      is_weekend,
            })

    return pd.DataFrame(records)


# ── 2. Platform Allocation ───────────────────────────────────────────────────
def generate_platform_data() -> pd.DataFrame:
    platforms = []
    for i in range(1, NUM_PLATFORMS + 1):
        ptype = "Freight" if i > 10 else ("Main" if i <= 4 else "Side")
        info  = PLATFORM_TYPES[ptype]
        platforms.append({
            "platform_id":    i,
            "platform_name":  f"P{i:02d}",
            "platform_type":  ptype,
            "length_m":       info["length"],
            "covered":        info["covered"],
            "accessibility":  info["accessibility"],
            "daily_capacity": 120 if ptype == "Main" else (80 if ptype == "Side" else 40),
            "maintenance_day": random.choice(["Monday", "Tuesday", "Wednesday",
                                              "Thursday", "Friday", "Saturday", "Sunday"]),
        })
    return pd.DataFrame(platforms)


# ── 3. Track Utilization ─────────────────────────────────────────────────────
def generate_track_data(schedule_df: pd.DataFrame) -> pd.DataFrame:
    tracks = []
    for i in range(1, NUM_TRACKS + 1):
        ttype   = "Main" if i <= 8 else ("Passing" if i <= 14 else "Siding")
        max_spd = 120 if ttype == "Main" else (80 if ttype == "Passing" else 40)
        util    = np.random.beta(3, 2) * (0.9 if ttype == "Main" else 0.6)
        tracks.append({
            "track_id":          f"TK{i:02d}",
            "track_type":        ttype,
            "max_speed_kmh":     max_spd,
            "length_km":         round(random.uniform(5, 50), 1),
            "utilization_pct":   round(util * 100, 1),
            "maintenance_score": round(random.uniform(60, 100), 1),
            "bottleneck_risk":   "High" if util > 0.85 else ("Medium" if util > 0.65 else "Low"),
            "last_maintained":   (datetime(2024,1,1) - timedelta(days=random.randint(0,180))).date(),
        })
    return pd.DataFrame(tracks)


# ── 4. Passenger Volume ──────────────────────────────────────────────────────
def generate_passenger_data(days: int = SIMULATION_DAYS) -> pd.DataFrame:
    records = []
    base_date = datetime(2024, 1, 1)
    for day in range(days):
        date = base_date + timedelta(days=day)
        is_weekend = date.weekday() >= 5
        base = DAILY_PASSENGERS * (0.65 if is_weekend else 1.0)

        for hour in range(5, 23):
            w = _hour_weights()[hour - 5]
            vol = int(base * w / sum(_hour_weights()) * np.random.uniform(0.9, 1.1))
            records.append({
                "date":        date.date(),
                "hour":        hour,
                "is_weekend":  is_weekend,
                "passengers":  vol,
                "day_of_week": date.strftime("%A"),
            })
    return pd.DataFrame(records)


# ── 5. Conflict & Allocation Log ─────────────────────────────────────────────
def generate_conflict_data(schedule_df: pd.DataFrame, platform_df: pd.DataFrame) -> pd.DataFrame:
    conflicts = []
    grouped = schedule_df.groupby("date")
    for date, grp in grouped:
        grp = grp.sort_values("arrival_time")
        for i in range(len(grp) - 1):
            t1, t2 = grp.iloc[i], grp.iloc[i+1]
            gap = (t2["arrival_time"] - t1["departure_time"]).total_seconds() / 60
            if gap < 5:
                conflicts.append({
                    "date":       date,
                    "train_1":    t1["train_id"],
                    "train_2":    t2["train_id"],
                    "gap_minutes": round(gap, 1),
                    "severity":   "Critical" if gap < 0 else ("High" if gap < 2 else "Medium"),
                    "resolved":   random.choice([True, True, False]),
                })
    return pd.DataFrame(conflicts)


# ── Helper ───────────────────────────────────────────────────────────────────
def _hour_weights():
    """Realistic passenger demand curve: morning + evening peaks."""
    return [1,1,2,3,8,10,6,4,3,3,4,6,10,9,6,4,3,2]  # 18 values for hours 5..22


# ── Main ─────────────────────────────────────────────────────────────────────
def generate_all(days: int = SIMULATION_DAYS):
    print("Generating synthetic railway datasets...")
    schedule  = generate_train_schedule(days)
    platforms = generate_platform_data()
    tracks    = generate_track_data(schedule)
    passengers = generate_passenger_data(days)
    conflicts  = generate_conflict_data(schedule, platforms)

    print(f"  ✅ Schedule:   {len(schedule):,} records")
    print(f"  ✅ Platforms:  {len(platforms)} platforms")
    print(f"  ✅ Tracks:     {len(tracks)} tracks")
    print(f"  ✅ Passengers: {len(passengers):,} hourly records")
    print(f"  ✅ Conflicts:  {len(conflicts):,} detected")
    return schedule, platforms, tracks, passengers, conflicts


if __name__ == "__main__":
    generate_all()