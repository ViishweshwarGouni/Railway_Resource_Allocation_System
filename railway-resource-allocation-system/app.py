"""
app.py  —  Railway Resource Allocation System
Streamlit dashboard for synthetic railway optimisation.
"""

import os, sys
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from data_generator import generate_all
from optimizer import RailwayOptimizer

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Railway Resource Allocation System",
    page_icon="🚆",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=Inter:wght@300;400;500&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.hero {
    background: linear-gradient(135deg, #0a0f1e 0%, #0d2137 50%, #091a2f 100%);
    border-radius: 18px; padding: 2.5rem 3rem; margin-bottom: 2rem;
    border: 1px solid rgba(34,211,238,0.2);
    box-shadow: 0 0 60px rgba(34,211,238,0.08);
}
.hero-title {
    font-family: 'Syne', sans-serif; font-size: 2.8rem;
    font-weight: 800; color: #fff; margin: 0 0 0.3rem;
}
.hero-title span { color: #22d3ee; }
.hero-sub { color: #64748b; font-size: 1rem; font-weight: 300; }
.tag {
    display: inline-block; background: rgba(34,211,238,0.1);
    border: 1px solid rgba(34,211,238,0.3); color: #22d3ee;
    border-radius: 20px; padding: 0.2rem 0.75rem;
    font-size: 0.75rem; margin: 0.3rem 0.2rem 0 0;
}
.kpi {
    background: linear-gradient(135deg, #0d2137, #0a1628);
    border: 1px solid rgba(34,211,238,0.2); border-radius: 14px;
    padding: 1.2rem 1.5rem; text-align: center;
    box-shadow: 0 4px 20px rgba(0,0,0,0.3);
}
.kpi .val { font-family:'Syne',sans-serif; font-size:2rem; color:#22d3ee; display:block; font-weight:700; }
.kpi .lbl { font-size:0.75rem; color:#64748b; text-transform:uppercase; letter-spacing:.07em; }
.sec { font-family:'Syne',sans-serif; font-size:1.4rem; font-weight:700;
       color:#0f172a; border-left:4px solid #22d3ee; padding-left:.75rem; margin:1.8rem 0 1rem; }
.stButton > button {
    background: linear-gradient(135deg,#0891b2,#22d3ee) !important;
    color:#0a0f1e !important; border:none !important; border-radius:10px !important;
    font-weight:700 !important; width:100%; font-size:.95rem !important;
}
div[data-testid="stMetricValue"] { color:#0891b2 !important; }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🚆 Configuration")
    st.markdown("---")
    sim_days  = st.slider("Simulation Days",  7, 60, 30)
    n_trains  = st.slider("Trains per Day",  20, 80, 48)
    n_plat    = st.slider("Platforms",        6, 20, 12)
    n_tracks  = st.slider("Tracks",          10, 40, 20)
    daily_pax = st.slider("Daily Passengers (k)", 20, 200, 85) * 1000
    buf_min   = st.slider("Conflict Buffer (min)", 1, 10, 3)
    st.markdown("---")
    run_btn   = st.button("🚀 Run Optimisation", use_container_width=True)

# ── Session State ─────────────────────────────────────────────────────────────
for k in ["ran","schedule","platforms","tracks","passengers",
          "track_report","cf_before","cf_after","kpis"]:
    if k not in st.session_state:
        st.session_state[k] = None
st.session_state.setdefault("ran", False)

# ── Run ───────────────────────────────────────────────────────────────────────
if run_btn:
    with st.spinner("Generating synthetic data & running optimiser…"):
        import data_generator as dg
        dg.NUM_TRAINS      = n_trains
        dg.NUM_PLATFORMS   = n_plat
        dg.NUM_TRACKS      = n_tracks
        dg.DAILY_PASSENGERS = daily_pax

        sched, plat, trk, pax, _ = generate_all(sim_days)
        opt = RailwayOptimizer(sched, plat, trk, pax)
        sched_opt, trk_rpt, cf_b, cf_a, kpis = opt.run()

        st.session_state.update({
            "ran": True, "schedule": sched_opt, "platforms": plat,
            "tracks": trk, "passengers": pax,
            "track_report": trk_rpt, "cf_before": cf_b,
            "cf_after": cf_a, "kpis": kpis,
        })
    st.success("✅ Optimisation complete!")

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <h1 class="hero-title">🚆 Railway <span>Resource Allocation</span> System</h1>
  <p class="hero-sub">AI-driven platform assignment · Track balancing · Conflict resolution · Passenger analytics</p>
  <div>
    <span class="tag">Synthetic Data</span><span class="tag">Priority Scheduling</span>
    <span class="tag">Greedy Allocation</span><span class="tag">Conflict Detection</span>
    <span class="tag">Real-time KPIs</span>
  </div>
</div>
""", unsafe_allow_html=True)

if not st.session_state["ran"]:
    st.info("👈 Configure parameters and click **Run Optimisation** to begin.")

    st.markdown("### 📐 System Parameters")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("🚂 Trains",      n_trains)
    c2.metric("🛤️ Platforms",   n_plat)
    c3.metric("🔀 Tracks",      n_tracks)
    c4.metric("👥 Daily Pax",   f"{daily_pax:,}")

    st.markdown("### 🧠 Approach")
    st.markdown("""
    | Step | Method | Goal |
    |------|--------|------|
    | 1. Data Generation | Synthetic realistic datasets | No real/confidential data used |
    | 2. Platform Allocation | Priority-based greedy assignment | Match train type to platform type |
    | 3. Track Balancing | Least-utilised-first assignment | Prevent bottlenecks |
    | 4. Conflict Resolution | Buffer-gap injection | Eliminate schedule clashes |
    | 5. KPI Dashboard | Real-time metrics | Measure efficiency gains |
    """)
    st.stop()

# ── Tabs ──────────────────────────────────────────────────────────────────────
t1,t2,t3,t4,t5,t6 = st.tabs([
    "📊 KPI Dashboard","🕐 Schedule","🛤️ Platforms","🔀 Tracks",
    "⚠️ Conflicts","👥 Passengers"
])

kpis     = st.session_state["kpis"]
schedule = st.session_state["schedule"]
plat     = st.session_state["platforms"]
tracks   = st.session_state["tracks"]
pax      = st.session_state["passengers"]
trk_rpt  = st.session_state["track_report"]
cf_b     = st.session_state["cf_before"]
cf_a     = st.session_state["cf_after"]
PAL      = px.colors.qualitative.Bold

# ══════════════════════════════════════════════
# TAB 1 – KPI DASHBOARD
# ══════════════════════════════════════════════
with t1:
    k = kpis
    r1 = st.columns(4)
    r1[0].metric("Total Trains",       f"{k['total_trains']:,}")
    r1[1].metric("On-Time %",          f"{k['on_time_pct']}%")
    r1[2].metric("Avg Delay",          f"{k['avg_delay_min']} min")
    r1[3].metric("Avg Load Factor",    f"{k['avg_load_factor']}%")

    r2 = st.columns(4)
    r2[0].metric("Total Passengers",   f"{k['total_passengers']:,}")
    r2[1].metric("Conflicts Resolved", f"{k['conflicts_resolved']}")
    r2[2].metric("High-Risk Tracks",   f"{k['high_risk_tracks']}")
    r2[3].metric("Peak Hour",          f"{k['peak_hour']}:00")

    st.markdown("---")
    c1, c2 = st.columns(2)

    with c1:
        st.markdown('<p class="sec">Train Type Distribution</p>', unsafe_allow_html=True)
        tc = schedule["train_type"].value_counts().reset_index()
        tc.columns = ["Type","Count"]
        st.plotly_chart(px.pie(tc, names="Type", values="Count",
            color_discrete_sequence=PAL, template="plotly_white",
            hole=0.45, title="Trains by Type"), use_container_width=True)

    with c2:
        st.markdown('<p class="sec">Conflict Reduction</p>', unsafe_allow_html=True)
        fig = go.Figure(go.Bar(
            x=["Before Optimisation","After Optimisation"],
            y=[k["conflicts_before"], k["conflicts_after"]],
            marker_color=["#ef4444","#22d3ee"],
            text=[k["conflicts_before"], k["conflicts_after"]],
            textposition="outside"
        ))
        fig.update_layout(template="plotly_white", title="Schedule Conflicts")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown('<p class="sec">Daily Load Factor Trend</p>', unsafe_allow_html=True)
    daily = schedule.groupby("date")["load_factor"].mean().reset_index()
    daily.columns = ["Date","Avg Load Factor"]
    st.plotly_chart(px.line(daily, x="Date", y="Avg Load Factor",
        template="plotly_white", markers=True,
        color_discrete_sequence=["#22d3ee"],
        title="Average Train Load Factor Over Time"), use_container_width=True)

# ══════════════════════════════════════════════
# TAB 2 – SCHEDULE
# ══════════════════════════════════════════════
with t2:
    st.markdown('<p class="sec">Optimised Train Schedule</p>', unsafe_allow_html=True)

    # Filters
    col1, col2, col3 = st.columns(3)
    type_filter  = col1.multiselect("Train Type", schedule["train_type"].unique().tolist(),
                                    default=schedule["train_type"].unique().tolist())
    route_filter = col2.multiselect("Route",      schedule["route"].unique().tolist(),
                                    default=schedule["route"].unique().tolist()[:4])
    dates        = sorted(schedule["date"].unique())
    date_filter  = col3.select_slider("Date", options=dates, value=(dates[0], dates[-1]))

    mask = (
        schedule["train_type"].isin(type_filter) &
        schedule["route"].isin(route_filter) &
        (schedule["date"] >= date_filter[0]) &
        (schedule["date"] <= date_filter[1])
    )
    filtered = schedule[mask]

    m1,m2,m3 = st.columns(3)
    m1.metric("Filtered Trains",   f"{len(filtered):,}")
    m2.metric("Avg Delay (min)",   f"{filtered['delay_minutes'].mean():.1f}")
    m3.metric("Avg Passengers",    f"{int(filtered['passengers'].mean()):,}")

    # Gantt-style chart (sample 1 day)
    st.markdown("**Platform Gantt — Day 1**")
    day1 = schedule[schedule["date"] == dates[0]].head(60)
    fig = px.timeline(
        day1, x_start="arrival_time", x_end="departure_time",
        y="assigned_platform", color="train_type",
        color_discrete_sequence=PAL, template="plotly_white",
        title="Platform Occupation Timeline",
        labels={"assigned_platform":"Platform"}
    )
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Schedule Table**")
    show_cols = ["train_id","train_type","route","date","arrival_time",
                 "departure_time","delay_minutes","passengers","assigned_platform","assigned_track"]
    st.dataframe(filtered[show_cols].head(300), use_container_width=True, height=380)

    csv = filtered.to_csv(index=False)
    st.download_button("⬇️ Download Schedule CSV", csv, "optimised_schedule.csv","text/csv")

# ══════════════════════════════════════════════
# TAB 3 – PLATFORMS
# ══════════════════════════════════════════════
with t3:
    st.markdown('<p class="sec">Platform Allocation Analysis</p>', unsafe_allow_html=True)
    st.dataframe(plat, use_container_width=True)

    usage = schedule["assigned_platform"].value_counts().reset_index()
    usage.columns = ["platform_id","trains_assigned"]
    usage = usage.merge(plat[["platform_id","platform_type"]], on="platform_id")

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(px.bar(usage.sort_values("trains_assigned", ascending=True),
            x="trains_assigned", y="platform_id", orientation="h",
            color="platform_type", template="plotly_white",
            title="Trains Assigned per Platform", color_discrete_sequence=PAL),
            use_container_width=True)
    with c2:
        st.plotly_chart(px.pie(usage, names="platform_type", values="trains_assigned",
            color_discrete_sequence=PAL, template="plotly_white", hole=0.4,
            title="Load Share by Platform Type"), use_container_width=True)

    st.markdown('<p class="sec">Platform Utilisation Heatmap</p>', unsafe_allow_html=True)
    heat = schedule.groupby(["assigned_platform",
                              pd.to_datetime(schedule["arrival_time"]).dt.hour]
                            )["train_id"].count().reset_index()
    heat.columns = ["Platform","Hour","Trains"]
    fig_h = px.density_heatmap(heat, x="Hour", y="Platform", z="Trains",
        color_continuous_scale="Blues", template="plotly_white",
        title="Platform Load by Hour of Day")
    st.plotly_chart(fig_h, use_container_width=True)

# ══════════════════════════════════════════════
# TAB 4 – TRACKS
# ══════════════════════════════════════════════
with t4:
    st.markdown('<p class="sec">Track Utilisation & Balancing</p>', unsafe_allow_html=True)
    st.dataframe(trk_rpt.style.background_gradient(subset=["assigned_trains"],cmap="Blues"),
                 use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(px.bar(trk_rpt, x="track_id", y="assigned_trains",
            color="bottleneck_risk",
            color_discrete_map={"Low":"#22d3ee","Medium":"#f59e0b","High":"#ef4444"},
            template="plotly_white", title="Trains Assigned per Track"),
            use_container_width=True)
    with c2:
        orig = tracks[["track_id","utilization_pct","bottleneck_risk"]].copy()
        orig["source"] = "Before"
        new = trk_rpt[["track_id","utilization_pct","bottleneck_risk"]].copy() if "utilization_pct" in trk_rpt.columns else orig.copy()
        new["source"] = "After"
        st.plotly_chart(px.box(tracks, y="utilization_pct", color="track_type",
            template="plotly_white", color_discrete_sequence=PAL,
            title="Track Utilisation Distribution"),
            use_container_width=True)

    st.markdown('<p class="sec">Maintenance Score vs Utilisation</p>', unsafe_allow_html=True)
    st.plotly_chart(px.scatter(tracks, x="utilization_pct", y="maintenance_score",
        color="track_type", size_max=15,
        color_discrete_sequence=PAL, template="plotly_white",
        hover_data=["track_id","bottleneck_risk"],
        title="Track Health vs Utilisation"), use_container_width=True)

# ══════════════════════════════════════════════
# TAB 5 – CONFLICTS
# ══════════════════════════════════════════════
with t5:
    st.markdown('<p class="sec">Conflict Detection & Resolution</p>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    c1.metric("Conflicts Before", len(cf_b) if cf_b is not None else 0)
    c2.metric("Conflicts After",  len(cf_a) if cf_a is not None else 0)
    resolved = (len(cf_b) - len(cf_a)) if (cf_b is not None and cf_a is not None) else 0
    c3.metric("Resolved",         resolved)

    if cf_b is not None and len(cf_b):
        st.markdown("**Conflicts Before Optimisation**")
        sev_colors = {"Critical":"#ef4444","High":"#f59e0b","Medium":"#3b82f6"}
        sev_df = cf_b["severity"].value_counts().reset_index()
        sev_df.columns = ["severity", "count"]
        st.plotly_chart(px.bar(
            sev_df, x="severity", y="count", color="severity",
            color_discrete_map=sev_colors, template="plotly_white",
            title="Conflicts by Severity"), use_container_width=True)
        st.dataframe(cf_b.head(100), use_container_width=True)
    else:
        st.success("✅ No conflicts detected after optimisation!")

    if cf_a is not None and len(cf_a):
        st.markdown("**Remaining Conflicts (require manual review)**")
        st.dataframe(cf_a, use_container_width=True)

# ══════════════════════════════════════════════
# TAB 6 – PASSENGERS
# ══════════════════════════════════════════════
with t6:
    st.markdown('<p class="sec">Passenger Volume Analytics</p>', unsafe_allow_html=True)

    daily_pax_df = pax.groupby("date")["passengers"].sum().reset_index()
    st.plotly_chart(px.area(daily_pax_df, x="date", y="passengers",
        template="plotly_white", color_discrete_sequence=["#22d3ee"],
        title="Daily Passenger Volume"), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        hourly = pax.groupby("hour")["passengers"].mean().reset_index()
        st.plotly_chart(px.bar(hourly, x="hour", y="passengers",
            color="passengers", color_continuous_scale="Blues",
            template="plotly_white", title="Avg Hourly Passenger Distribution"),
            use_container_width=True)
    with c2:
        dow = pax.groupby("day_of_week")["passengers"].mean().reset_index()
        order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
        dow["day_of_week"] = pd.Categorical(dow["day_of_week"], categories=order, ordered=True)
        dow = dow.sort_values("day_of_week")
        st.plotly_chart(px.bar(dow, x="day_of_week", y="passengers",
            color_discrete_sequence=["#0891b2"],
            template="plotly_white", title="Avg Passengers by Day of Week"),
            use_container_width=True)

    wk_comp = pax.groupby("is_weekend")["passengers"].mean().reset_index()
    wk_comp["Type"] = wk_comp["is_weekend"].map({True:"Weekend",False:"Weekday"})
    c3, c4 = st.columns(2)
    c3.metric("Avg Weekday Passengers", f"{int(wk_comp[wk_comp['Type']=='Weekday']['passengers'].values[0]):,}")
    c4.metric("Avg Weekend Passengers", f"{int(wk_comp[wk_comp['Type']=='Weekend']['passengers'].values[0]):,}")

    st.plotly_chart(px.box(pax, x="day_of_week", y="passengers", color="is_weekend",
        color_discrete_map={True:"#f59e0b",False:"#22d3ee"},
        template="plotly_white", title="Passenger Distribution by Day",
        category_orders={"day_of_week":order}), use_container_width=True)