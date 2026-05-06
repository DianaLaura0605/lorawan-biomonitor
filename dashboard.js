// MedSense Dashboard — WebSocket client + Chart.js live plots

const WS_URL    = "ws://localhost:8765";
const MAX_PTS   = 60;   // data points shown per chart
const LOG_MAX   = 50;

// ── Chart factory ─────────────────────────────────────────────────────────
function makeChart(id, label, color, yMin, yMax) {
  const ctx = document.getElementById(id).getContext("2d");
  return new Chart(ctx, {
    type: "line",
    data: {
      labels: [],
      datasets: [{
        label,
        data: [],
        borderColor: color,
        borderWidth: 1.5,
        pointRadius: 0,
        tension: 0.3,
        fill: false,
      }]
    },
    options: {
      animation: false,
      responsive: true,
      maintainAspectRatio: true,
      scales: {
        x: { display: false },
        y: {
          min: yMin, max: yMax,
          grid: { color: "rgba(255,255,255,0.05)" },
          ticks: { color: "#8b949e", font: { size: 11 } },
        }
      },
      plugins: { legend: { display: false } },
    }
  });
}

const charts = {
  hr:   makeChart("chart-hr",   "Heart rate", "#2f81f7", 30, 200),
  spo2: makeChart("chart-spo2", "SpO2",       "#3fb950", 80, 100),
  temp: makeChart("chart-temp", "Temp",       "#d29922", 35, 42),
};

// ── Update helpers ────────────────────────────────────────────────────────
function pushPoint(chart, label, value) {
  const d = chart.data;
  d.labels.push(label);
  d.datasets[0].data.push(value);
  if (d.labels.length > MAX_PTS) {
    d.labels.shift();
    d.datasets[0].data.shift();
  }
  chart.update("none");
}

function setMetric(id, value, unit, alert = false) {
  document.getElementById(`val-${id}`).textContent =
    value !== null ? value : "—";
  const card = document.getElementById(`card-${id}`);
  card.classList.toggle("alert", alert);
}

function updateAlerts(alerts) {
  const list = document.getElementById("alerts-list");
  list.innerHTML = "";
  if (!alerts || alerts.length === 0) {
    list.innerHTML = `<li class="no-alert">No active alerts</li>`;
    return;
  }
  const labels = {
    LEAD_OFF:               "ECG lead disconnected",
    ALERT_HR:               "Heart rate out of range",
    ALERT_SPO2:             "SpO2 below threshold",
    ALERT_TEMP:             "Fever detected",
    THRESHOLD_HR:           "Heart rate: threshold exceeded",
    THRESHOLD_SPO2_CRITICAL:"SpO2 critical (<90%)",
    THRESHOLD_SPO2_LOW:     "SpO2 low (<94%)",
    THRESHOLD_FEVER:        "Fever (>38.5°C)",
    THRESHOLD_TEMP_ELEVATED:"Temperature elevated",
    HR_ZSCORE:              "Heart rate: statistical outlier",
    SPO2_ZSCORE:            "SpO2: statistical outlier",
    TEMP_ZSCORE:            "Temperature: statistical outlier",
    TREND_SPO2_DECLINING:   "SpO2 declining trend",
    TREND_TEMP_RISING:      "Temperature rising trend",
  };
  for (const a of alerts) {
    const li = document.createElement("li");
    li.textContent = labels[a] ?? a;
    list.appendChild(li);
  }
}

function addLog(data) {
  const log = document.getElementById("event-log");
  const li  = document.createElement("li");
  const time = data.datetime?.slice(11, 19) ?? "—";
  li.textContent = `${time}  HR=${data.heart_rate} bpm | SpO2=${data.spo2}% | ${data.temp_c}°C`;
  log.prepend(li);
  while (log.children.length > LOG_MAX) log.lastChild.remove();
}

// ── WebSocket ─────────────────────────────────────────────────────────────
let ws;

function connect() {
  const badge = document.getElementById("conn-badge");
  badge.textContent = "Connecting…";
  badge.className = "status-badge";

  ws = new WebSocket(WS_URL);

  ws.onopen = () => {
    badge.textContent = "Connected";
    badge.className = "status-badge connected";
  };

  ws.onclose = () => {
    badge.textContent = "Disconnected — retrying…";
    badge.className = "status-badge disconnected";
    setTimeout(connect, 3000);
  };

  ws.onerror = () => ws.close();

  ws.onmessage = (event) => {
    let data;
    try { data = JSON.parse(event.data); }
    catch { return; }

    const ts = data.datetime?.slice(11, 19) ?? "";
    const hasAlerts = data.alerts && data.alerts.length > 0;

    setMetric("hr",   data.heart_rate,         "bpm",  hasAlerts && data.alerts.some(a => a.includes("HR")));
    setMetric("spo2", data.spo2?.toFixed(1),   "%",    hasAlerts && data.alerts.some(a => a.includes("SPO2")));
    setMetric("temp", data.temp_c?.toFixed(2), "°C",   hasAlerts && data.alerts.some(a => a.includes("TEMP")));
    setMetric("rssi", data.rssi,               "dBm",  false);

    pushPoint(charts.hr,   ts, data.heart_rate);
    pushPoint(charts.spo2, ts, data.spo2);
    pushPoint(charts.temp, ts, data.temp_c);

    updateAlerts(data.alerts);
    addLog(data);
  };
}

// ── CSV export ────────────────────────────────────────────────────────────
const logData = [];

function exportCSV() {
  const header = "datetime,heart_rate_bpm,spo2_pct,temp_c,rssi_dbm,alerts\n";
  const rows = logData.map(d =>
    [d.datetime, d.heart_rate, d.spo2, d.temp_c, d.rssi, (d.alerts ?? []).join("|")].join(",")
  ).join("\n");
  const blob = new Blob([header + rows], { type: "text/csv" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `medsense_${new Date().toISOString().slice(0,10)}.csv`;
  a.click();
}

// Store data for export
const _origOnMessage = ws?.onmessage;
function hookExportLog(data) { if (logData.length < 10000) logData.push(data); }

// Start
connect();
