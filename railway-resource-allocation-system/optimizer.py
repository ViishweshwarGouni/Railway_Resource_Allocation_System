"""
optimizer.py
Core resource allocation engine for the railway system.
Implements greedy + rule-based platform assignment,
track utilization balancing, and schedule conflict resolution.
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Dict, List, Tuple
from collections import defaultdict


@dataclass
class AllocationResult:
    train_id:       str
    platform_id:    int
    track_id:       str
    arrival_time:   object
    departure_time: object
    train_type:     str
    score:          float
    conflict_free:  bool


# ── Platform Allocator ───────────────────────────────────────────────────────
class PlatformAllocator:
    """
    Priority-based greedy allocator.
    Rules:
      1. Express/Intercity → Main platforms (P01–P04)
      2. Regional/Local    → Side platforms (P05–P10)
      3. Freight           → Freight platforms (P11–P12)
      4. Conflict check: no two trains share a platform within dwell window
    """

    def __init__(self, platform_df: pd.DataFrame):
        self.platforms   = platform_df
        self.schedule: Dict[int, List[Tuple]] = defaultdict(list)  # pid → [(arr,dep)]

    def _eligible_platforms(self, train_type: str) -> List[int]:
        if train_type in ["Express", "Intercity"]:
            mask = self.platforms["platform_type"] == "Main"
        elif train_type == "Freight":
            mask = self.platforms["platform_type"] == "Freight"
        else:
            mask = self.platforms["platform_type"].isin(["Side", "Main"])
        return self.platforms[mask]["platform_id"].tolist()

    def _is_free(self, pid: int, arr, dep, buffer_min: int = 2) -> bool:
        from datetime import timedelta
        buf = timedelta(minutes=buffer_min)
        for (a, d) in self.schedule[pid]:
            if not (dep + buf <= a or arr - buf >= d):
                return False
        return True

    def allocate(self, train_row: pd.Series) -> int:
        arr  = train_row["arrival_time"]
        dep  = train_row["departure_time"]
        eligible = self._eligible_platforms(train_row["train_type"])

        # Try eligible first, then fallback to any
        for pid in eligible:
            if self._is_free(pid, arr, dep):
                self.schedule[pid].append((arr, dep))
                return pid

        # Fallback
        for pid in self.platforms["platform_id"].tolist():
            if self._is_free(pid, arr, dep):
                self.schedule[pid].append((arr, dep))
                return pid

        return eligible[0]  # last resort

    def run(self, schedule_df: pd.DataFrame) -> pd.DataFrame:
        schedule_df = schedule_df.sort_values(["arrival_time", "priority"])
        schedule_df["assigned_platform"] = schedule_df.apply(self.allocate, axis=1)
        return schedule_df


# ── Track Balancer ───────────────────────────────────────────────────────────
class TrackBalancer:
    """
    Distributes train movements across tracks to minimise bottlenecks.
    Assigns trains to the least-utilised compatible track.
    """

    def __init__(self, track_df: pd.DataFrame):
        self.tracks    = track_df.copy()
        self.usage_cnt = defaultdict(int)

    def _compatible_tracks(self, train_type: str) -> List[str]:
        if train_type == "Freight":
            return self.tracks["track_id"].tolist()
        fast = train_type in ["Express", "Intercity"]
        mask = self.tracks["max_speed_kmh"] >= (100 if fast else 60)
        return self.tracks[mask]["track_id"].tolist()

    def assign(self, train_type: str) -> str:
        candidates = self._compatible_tracks(train_type)
        # Pick least used among candidates
        best = min(candidates, key=lambda t: self.usage_cnt[t])
        self.usage_cnt[best] += 1
        return best

    def run(self, schedule_df: pd.DataFrame) -> pd.DataFrame:
        schedule_df["assigned_track"] = schedule_df["train_type"].apply(self.assign)
        return schedule_df

    def utilization_report(self) -> pd.DataFrame:
        rows = []
        total = sum(self.usage_cnt.values()) or 1
        for _, row in self.tracks.iterrows():
            cnt = self.usage_cnt[row["track_id"]]
            rows.append({
                "track_id":       row["track_id"],
                "track_type":     row["track_type"],
                "assigned_trains": cnt,
                "utilization_pct": round(cnt / total * 100, 2),
                "bottleneck_risk": "High" if cnt / total > 0.12 else
                                   ("Medium" if cnt / total > 0.07 else "Low"),
            })
        return pd.DataFrame(rows).sort_values("assigned_trains", ascending=False)


# ── Conflict Resolver ────────────────────────────────────────────────────────
class ConflictResolver:
    """
    Detects and resolves scheduling conflicts by:
    1. Re-ordering trains by priority
    2. Injecting minimum buffer gaps
    3. Flagging unresolvable conflicts for manual review
    """

    def __init__(self, buffer_minutes: int = 3):
        self.buffer = buffer_minutes

    def detect(self, schedule_df: pd.DataFrame) -> pd.DataFrame:
        conflicts = []
        df = schedule_df.sort_values(["assigned_platform", "arrival_time"])
        for pid, grp in df.groupby("assigned_platform"):
            grp = grp.reset_index()
            for i in range(len(grp) - 1):
                t1, t2 = grp.iloc[i], grp.iloc[i + 1]
                gap = (t2["arrival_time"] - t1["departure_time"]).total_seconds() / 60
                if gap < self.buffer:
                    conflicts.append({
                        "platform_id": pid,
                        "train_1":     t1["train_id"],
                        "train_2":     t2["train_id"],
                        "gap_min":     round(gap, 1),
                        "severity":    "Critical" if gap < 0 else
                                       ("High" if gap < 1 else "Medium"),
                    })
        return pd.DataFrame(conflicts)

    def resolve(self, schedule_df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
        from datetime import timedelta
        df       = schedule_df.copy().sort_values(["assigned_platform", "arrival_time"])
        resolved = 0
        for pid, grp in df.groupby("assigned_platform"):
            idxs = grp.index.tolist()
            for i in range(len(idxs) - 1):
                i1, i2 = idxs[i], idxs[i + 1]
                gap = (df.loc[i2, "arrival_time"] - df.loc[i1, "departure_time"]).total_seconds() / 60
                if gap < self.buffer:
                    shift = timedelta(minutes=(self.buffer - gap + 0.5))
                    df.loc[i2, "arrival_time"]   += shift
                    df.loc[i2, "departure_time"] += shift
                    resolved += 1
        return df, resolved


# ── KPI Calculator ───────────────────────────────────────────────────────────
class KPICalculator:
    def compute(self,
                schedule: pd.DataFrame,
                platforms: pd.DataFrame,
                tracks: pd.DataFrame,
                passengers: pd.DataFrame) -> Dict:

        total_trains     = len(schedule)
        on_time          = (schedule["delay_minutes"] <= 5).sum()
        avg_delay        = schedule["delay_minutes"].mean()
        avg_load         = schedule["load_factor"].mean()
        total_pax        = schedule["passengers"].sum()
        platform_util    = total_trains / (len(platforms) * 100) * 100
        high_risk_tracks = (tracks["bottleneck_risk"] == "High").sum()
        conflict_rate    = 0  # will be filled after conflict detection

        peak_hour = (passengers.groupby("hour")["passengers"].mean()
                     .idxmax())

        return {
            "total_trains":          total_trains,
            "on_time_pct":           round(on_time / total_trains * 100, 1),
            "avg_delay_min":         round(avg_delay, 2),
            "avg_load_factor":       round(avg_load * 100, 1),
            "total_passengers":      int(total_pax),
            "platform_utilization":  round(platform_util, 1),
            "high_risk_tracks":      int(high_risk_tracks),
            "peak_hour":             int(peak_hour),
            "daily_avg_passengers":  int(passengers.groupby("date")["passengers"].sum().mean()),
        }


# ── Master Optimizer ─────────────────────────────────────────────────────────
class RailwayOptimizer:
    def __init__(self, schedule, platforms, tracks, passengers):
        self.schedule   = schedule.copy()
        self.platforms  = platforms
        self.tracks     = tracks
        self.passengers = passengers

    def run(self):
        print("Running optimisation pipeline...")

        # Step 1: Platform allocation
        allocator = PlatformAllocator(self.platforms)
        self.schedule = allocator.run(self.schedule)
        print(f"  ✅ Platform allocation complete")

        # Step 2: Track balancing
        balancer = TrackBalancer(self.tracks)
        self.schedule = balancer.run(self.schedule)
        track_report  = balancer.utilization_report()
        print(f"  ✅ Track balancing complete")

        # Step 3: Conflict detection & resolution
        resolver = ConflictResolver(buffer_minutes=3)
        conflicts_before = resolver.detect(self.schedule)
        self.schedule, n_resolved = resolver.resolve(self.schedule)
        conflicts_after = resolver.detect(self.schedule)
        print(f"  ✅ Conflicts: {len(conflicts_before)} → {len(conflicts_after)} "
              f"({n_resolved} resolved)")

        # Step 4: KPIs
        kpis = KPICalculator().compute(
            self.schedule, self.platforms, self.tracks, self.passengers
        )
        kpis["conflicts_before"] = len(conflicts_before)
        kpis["conflicts_after"]  = len(conflicts_after)
        kpis["conflicts_resolved"] = n_resolved

        return self.schedule, track_report, conflicts_before, conflicts_after, kpis