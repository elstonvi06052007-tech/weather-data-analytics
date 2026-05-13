"""
Load and aggregate `dataset.xlsx` for the analytics dashboard.
Column names from Excel may include encoding quirks; we normalize by position.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

# Path to workbook relative to this package directory (project root)
DATA_PATH = Path(__file__).resolve().parent / "dataset.xlsx"


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Rename columns to stable ASCII identifiers regardless of Excel encoding."""
    if len(df.columns) < 7:
        raise ValueError("dataset.xlsx: expected at least 7 columns")
    names = list(df.columns)
    out = df.rename(
        columns={
            names[0]: "date",
            names[1]: "city",
            names[2]: "temp_c",
            names[3]: "humidity",
            names[4]: "wind_kmh",
            names[5]: "rain_mm",
            names[6]: "condition",
        }
    )
    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    out = out.dropna(subset=["date"])
    for col in ("temp_c", "humidity", "wind_kmh", "rain_mm"):
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out["condition"] = out["condition"].astype(str).str.strip()
    out["city"] = out["city"].astype(str).str.strip()
    return out.sort_values("date").reset_index(drop=True)


def load_weather_dataframe() -> pd.DataFrame:
    """Read Excel into a cleaned dataframe."""
    if not DATA_PATH.is_file():
        raise FileNotFoundError(f"Missing dataset: {DATA_PATH}")
    raw = pd.read_excel(DATA_PATH)
    return _normalize_columns(raw)


def _last_n_calendar_days(df: pd.DataFrame, n: int) -> tuple[pd.DataFrame, pd.Timestamp, pd.Timestamp]:
    end = pd.Timestamp(df["date"].max()).normalize()
    start = end - pd.Timedelta(days=n - 1)
    dn = df["date"].dt.normalize()
    mask = (dn >= start) & (dn <= end)
    return df.loc[mask].copy(), start, end


def _prior_n_calendar_days(df: pd.DataFrame, n: int, before: pd.Timestamp) -> pd.DataFrame:
    end = (before - pd.Timedelta(days=1)).normalize()
    start = end - pd.Timedelta(days=n - 1)
    dn = df["date"].dt.normalize()
    mask = (dn >= start) & (dn <= end)
    return df.loc[mask].copy()


def condition_to_icon(condition: str) -> str:
    """Bootstrap Icons classes for the recent-weather table."""
    c = (condition or "").lower()
    if "sun" in c and "storm" not in c:
        return "bi-sun-fill text-warning"
    if "cloud" in c:
        return "bi-clouds-fill text-secondary"
    if "rain" in c:
        return "bi-cloud-rain-heavy-fill text-primary"
    if "storm" in c:
        return "bi-cloud-lightning-rain-fill text-danger"
    if "fog" in c or "haz" in c:
        return "bi-cloud-fog2-fill text-muted"
    if "wind" in c:
        return "bi-wind text-info"
    return "bi-cloud-sun-fill text-info"


def _daily_spark(frame: pd.DataFrame, col: str) -> list[float]:
    """One value per calendar day in *frame* (already last-week slice), sorted."""
    if frame.empty:
        return [0.0] * 7
    g = (
        frame.groupby(frame["date"].dt.normalize(), as_index=False)[col]
        .mean()
        .sort_values("date")
    )
    vals = [round(float(x), 1) for x in g[col] if pd.notna(x)]
    while len(vals) < 7:
        vals.append(vals[-1] if vals else 0.0)
    return vals[:7]


def build_dashboard_payload(df: pd.DataFrame | None = None) -> dict:
    """
    Build JSON-serializable structures for Chart.js and Jinja templates.
    """
    if df is None:
        df = load_weather_dataframe()

    last_week_df, w_start, w_end = _last_n_calendar_days(df, 7)
    prev_week_df = _prior_n_calendar_days(df, 7, w_start)

    def mean_safe(frame: pd.DataFrame, col: str) -> float:
        s = frame[col].dropna()
        return float(s.mean()) if len(s) else 0.0

    def sum_safe(frame: pd.DataFrame, col: str) -> float:
        s = frame[col].dropna()
        return float(s.sum()) if len(s) else 0.0

    avg_temp = mean_safe(df, "temp_c")
    avg_hum = mean_safe(df, "humidity")
    avg_wind = mean_safe(df, "wind_kmh")

    lw_temp = mean_safe(last_week_df, "temp_c")
    pw_temp = mean_safe(prev_week_df, "temp_c")
    lw_hum = mean_safe(last_week_df, "humidity")
    pw_hum = mean_safe(prev_week_df, "humidity")
    lw_rain = sum_safe(last_week_df, "rain_mm")
    pw_rain = sum_safe(prev_week_df, "rain_mm")
    lw_wind = mean_safe(last_week_df, "wind_kmh")
    pw_wind = mean_safe(prev_week_df, "wind_kmh")

    if len(prev_week_df) == 0:
        delta_temp_abs = delta_hum_pp = delta_rain_abs = delta_wind_abs = 0.0
    else:
        delta_temp_abs = round(lw_temp - pw_temp, 1)
        delta_hum_pp = round(lw_hum - pw_hum, 1)
        delta_rain_abs = round(lw_rain - pw_rain, 1)
        delta_wind_abs = round(lw_wind - pw_wind, 1)

    # Daily min/max for line chart (last 7 days in dataset)
    daily = (
        last_week_df.groupby(last_week_df["date"].dt.normalize(), as_index=False)
        .agg(max_temp=("temp_c", "max"), min_temp=("temp_c", "min"))
        .sort_values("date")
    )
    trend_labels = [d.strftime("%a %d") for d in daily["date"]]
    trend_max = [round(float(x), 1) if pd.notna(x) else 0 for x in daily["max_temp"]]
    trend_min = [round(float(x), 1) if pd.notna(x) else 0 for x in daily["min_temp"]]

    # Rainfall totals by calendar month (full dataset)
    dfm = df.copy()
    dfm["month"] = dfm["date"].dt.month
    monthly = dfm.groupby("month", as_index=False)["rain_mm"].sum().sort_values("month")
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    rain_by_month = [0.0] * 12
    for _, row in monthly.iterrows():
        m = int(row["month"])
        if 1 <= m <= 12:
            rain_by_month[m - 1] = round(float(row["rain_mm"]), 1)

    # Condition distribution (last 120 records like reference “Total 120 Days”)
    tail120 = df.tail(120)
    cond_counts = tail120["condition"].value_counts()
    cond_labels = cond_counts.index.tolist()
    cond_values = [int(v) for v in cond_counts.values]

    # Heatmap: weekday (Mon–Sun) × month → mean temperature
    dfx = df.copy()
    dfx["weekday"] = dfx["date"].dt.dayofweek  # 0=Mon in pandas Monday=0
    dfx["month_num"] = dfx["date"].dt.month
    pivot = dfx.pivot_table(index="weekday", columns="month_num", values="temp_c", aggfunc="mean")
    weekdays = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    heat_matrix: list[list[float | None]] = []
    for wi in range(7):
        row: list[float | None] = []
        for mi in range(1, 13):
            val = None
            if wi in pivot.index and mi in pivot.columns:
                v = pivot.loc[wi, mi]
                if pd.notna(v):
                    val = round(float(v), 1)
            row.append(val)
        heat_matrix.append(row)
    heat_x_labels = month_labels
    heat_y_labels = weekdays

    flat_vals = [v for row in heat_matrix for v in row if v is not None]
    heat_min = round(min(flat_vals), 1) if flat_vals else 0.0
    heat_max = round(max(flat_vals), 1) if flat_vals else 1.0
    heat_rng = (heat_max - heat_min) or 1.0

    def cell_bg(v: float | None) -> str:
        if v is None:
            return "#f1f5f9"
        p = (v - heat_min) / heat_rng
        p = max(0.0, min(1.0, p))
        h = 210 - p * 170
        s = 68 + p * 12
        l = 90 - p * 40
        return f"hsl({h:.0f},{s:.0f}%,{l:.0f}%)"

    heat_colors = [[cell_bg(v) for v in row] for row in heat_matrix]

    # Recent table (most recent 12 rows)
    tail = df.sort_values("date", ascending=False).head(12)
    table_rows = []
    for _, r in tail.iterrows():
        cond = str(r["condition"])
        table_rows.append(
            {
                "date": r["date"].strftime("%Y-%m-%d"),
                "location": r["city"],
                "avg_temp": round(float(r["temp_c"]), 1) if pd.notna(r["temp_c"]) else None,
                "humidity": int(r["humidity"]) if pd.notna(r["humidity"]) else None,
                "rainfall": round(float(r["rain_mm"]), 1) if pd.notna(r["rain_mm"]) else None,
                "wind": round(float(r["wind_kmh"]), 1) if pd.notna(r["wind_kmh"]) else None,
                "condition": cond,
                "condition_icon": condition_to_icon(cond),
            }
        )

    # Sparkline series: daily avg temp for last 7 days (same window as KPI)
    spark_temps = _daily_spark(last_week_df, "temp_c")
    spark_hum = _daily_spark(last_week_df, "humidity")
    spark_rain = _daily_spark(last_week_df, "rain_mm")
    spark_wind = _daily_spark(last_week_df, "wind_kmh")

    gauge_humidity = round(mean_safe(last_week_df, "humidity"), 1)

    def comfort_label(h: float) -> str:
        if h < 40:
            return "Dry air"
        if h < 55:
            return "Comfortable"
        if h < 70:
            return "Moderate"
        if h < 80:
            return "Humid"
        return "Very humid"

    payload = {
        "kpi": {
            "avg_temp_c": round(avg_temp, 1),
            "avg_humidity": round(avg_hum, 1),
            "weekly_rain_mm": round(lw_rain, 1),
            "avg_wind_kmh": round(avg_wind, 1),
            "delta_temp_abs": delta_temp_abs,
            "delta_hum_pp": delta_hum_pp,
            "delta_rain_abs": delta_rain_abs,
            "delta_wind_abs": delta_wind_abs,
            "spark_temp": spark_temps,
            "spark_humidity": spark_hum,
            "spark_rain": spark_rain,
            "spark_wind": spark_wind,
        },
        "date_range_label": f"{w_start.strftime('%b %d')} - {w_end.strftime('%b %d, %Y')}",
        "temp_trend": {"labels": trend_labels, "max": trend_max, "min": trend_min},
        "rain_monthly": {"labels": month_labels, "values": rain_by_month},
        "conditions": {
            "labels": cond_labels,
            "values": cond_values,
            "total_days": int(cond_counts.sum()) if len(cond_counts) else 0,
        },
        "gauge": {"humidity": gauge_humidity, "comfort": comfort_label(gauge_humidity)},
        "heatmap": {
            "xLabels": heat_x_labels,
            "yLabels": heat_y_labels,
            "matrix": heat_matrix,
            "min": heat_min,
            "max": heat_max,
            "colors": heat_colors,
        },
        "table": table_rows,
    }
    return payload


def dashboard_json_for_template(payload: dict) -> str:
    """Safe JSON for embedding in <script type=\"application/json\">."""
    return json.dumps(payload)
