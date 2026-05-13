/**
 * Dashboard Chart.js wiring — reads JSON from #dash-payload.
 */
(function () {
  "use strict";

  const ChartDefaults = {
    color: "#64748b",
    borderColor: "#e2e8f0",
    font: { family: "'Inter', system-ui, sans-serif" },
  };

  function readPayload() {
    const el = document.getElementById("dash-payload");
    if (!el || !el.textContent) return null;
    try {
      return JSON.parse(el.textContent);
    } catch (e) {
      console.error("Invalid dashboard JSON", e);
      return null;
    }
  }

  function miniLine(canvasId, series, color) {
    const el = document.getElementById(canvasId);
    if (!el) return;
    const ctx = el.getContext("2d");
    const labels = series.map((_, i) => i);
    const lo = Math.min(...series);
    const hi = Math.max(...series);
    const pad = lo === hi ? 1 : (hi - lo) * 0.15;
    new Chart(ctx, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            data: series,
            borderColor: color,
            backgroundColor: color + "22",
            fill: true,
            tension: 0.35,
            pointRadius: 0,
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: { enabled: false } },
        scales: {
          x: { display: false },
          y: { display: false, min: lo - pad, max: hi + pad },
        },
      },
    });
  }

  function initCharts(data) {
    if (typeof Chart === "undefined") return;

    Chart.defaults.color = ChartDefaults.color;
    Chart.defaults.borderColor = ChartDefaults.borderColor;
    Chart.defaults.font.family = ChartDefaults.font.family;

    const k = data.kpi;
    miniLine("sparkTemp", k.spark_temp, "#f97316");
    miniLine("sparkHum", k.spark_humidity, "#3b82f6");
    miniLine("sparkRain", k.spark_rain, "#8b5cf6");
    miniLine("sparkWind", k.spark_wind, "#22c55e");

    const tt = document.getElementById("chartTempTrend");
    if (tt) {
      new Chart(tt.getContext("2d"), {
        type: "line",
        data: {
          labels: data.temp_trend.labels,
          datasets: [
            {
              label: "Max Temperature",
              data: data.temp_trend.max,
              borderColor: "#f97316",
              backgroundColor: "rgba(249, 115, 22, 0.08)",
              fill: true,
              tension: 0.35,
              borderWidth: 2,
              pointRadius: 3,
            },
            {
              label: "Min Temperature",
              data: data.temp_trend.min,
              borderColor: "#3b82f6",
              backgroundColor: "rgba(59, 130, 246, 0.06)",
              fill: true,
              tension: 0.35,
              borderWidth: 2,
              pointRadius: 3,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: "top", align: "end", labels: { boxWidth: 12 } } },
          scales: {
            x: { grid: { display: false } },
            y: { grid: { color: "#f1f5f9" }, ticks: { callback: (v) => v + "°C" } },
          },
        },
      });
    }

    const br = document.getElementById("chartRainBars");
    if (br) {
      new Chart(br.getContext("2d"), {
        type: "bar",
        data: {
          labels: data.rain_monthly.labels,
          datasets: [
            {
              label: "Rainfall (mm)",
              data: data.rain_monthly.values,
              backgroundColor: "#3b82f6",
              borderRadius: 6,
              maxBarThickness: 28,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { grid: { display: false } },
            y: { grid: { color: "#f1f5f9" }, beginAtZero: true },
          },
        },
      });
    }

    const dn = document.getElementById("chartConditionDonut");
    if (dn) {
      const palette = ["#fbbf24", "#94a3b8", "#3b82f6", "#f97316", "#a855f7", "#22c55e", "#64748b"];
      new Chart(dn.getContext("2d"), {
        type: "doughnut",
        data: {
          labels: data.conditions.labels,
          datasets: [
            {
              data: data.conditions.values,
              backgroundColor: data.conditions.labels.map((_, i) => palette[i % palette.length]),
              borderWidth: 0,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: "62%",
          plugins: {
            legend: { position: "right", labels: { boxWidth: 10, font: { size: 11 } } },
          },
        },
      });
    }

    const gg = document.getElementById("chartGauge");
    if (gg) {
      const h = data.gauge.humidity;
      const rest = Math.max(0, 100 - h);
      new Chart(gg.getContext("2d"), {
        type: "doughnut",
        data: {
          datasets: [
            {
              data: [h, rest],
              backgroundColor: ["#3b82f6", "#e2e8f0"],
              borderWidth: 0,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          circumference: 180,
          rotation: 270,
          cutout: "78%",
          plugins: { legend: { display: false }, tooltip: { enabled: false } },
        },
      });
    }
  }

  function initSidebar() {
    const btn = document.querySelector("[data-wa-sidebar-toggle]");
    const side = document.querySelector(".wa-sidebar");
    const bd = document.querySelector(".wa-backdrop");
    if (!btn || !side) return;

    function close() {
      side.classList.remove("wa-sidebar--open");
      bd && bd.classList.remove("show");
    }
    function open() {
      side.classList.add("wa-sidebar--open");
      bd && bd.classList.add("show");
    }

    btn.addEventListener("click", () => {
      if (side.classList.contains("wa-sidebar--open")) close();
      else open();
    });
    bd &&
      bd.addEventListener("click", () => {
        close();
      });
    window.addEventListener("resize", () => {
      if (window.innerWidth >= 992) close();
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initSidebar();
    const data = readPayload();
    if (data) initCharts(data);
  });
})();
