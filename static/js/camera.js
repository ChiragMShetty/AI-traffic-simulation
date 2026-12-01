/* camera.js — TrafficVision Pro
   Handles:
   - Opening a camera view
   - Raw feed + AI feed
   - Current vehicles (live)
   - Total vehicles (unique count)
   - Peak count
   - Per-minute average
   - Charts for trend + distribution
   - Clean interval handling
*/

let cameraUpdateInterval = null;
let cameraCharts = {
  trend: null,
  distribution: null,
  hourly: null
};

function openCameraView(junctionId, cameraIndex) {
  currentJunctionId = junctionId;
  currentCameraIndex = cameraIndex;

  // Switch UI
  document.getElementById("junctionView").classList.add("hidden");
  document.getElementById("cameraView").classList.remove("hidden");

  document.getElementById("cameraTitle").textContent =
    `Junction ${junctionId} • Camera ${cameraIndex + 1}`;

  // Set Live Feeds
  document.getElementById("cameraRawVideo").src =
    `/video_feed_raw/junction/${junctionId}/camera/${cameraIndex}`;

  document.getElementById("cameraAnnotatedVideo").src =
    `/video_feed/junction/${junctionId}/camera/${cameraIndex}`;

  // Start data updates
  startCameraUpdates(junctionId, cameraIndex);

  // Render camera charts
  renderCameraCharts(junctionId, cameraIndex);
}

/* -------------------- CAMERA UPDATES -------------------- */

function startCameraUpdates(junctionId, cameraIndex) {
  // Avoid duplicate pollers
  if (cameraUpdateInterval) {
    clearInterval(cameraUpdateInterval);
    cameraUpdateInterval = null;
  }

  cameraUpdateInterval = setInterval(async () => {
    try {
      const data = await fetchCameraData(junctionId, cameraIndex);
      if (!data) return;

      updateCameraViewStats(data);
      updateCameraCharts(data);
    } catch (err) {
      console.error("Camera update error:", err);
    }
  }, 1500);
}

/* -------------------- CAMERA STATS -------------------- */

function updateCameraViewStats(data) {
  // CURRENT VEHICLES (per detection frame)
  animateCounter("cameraCurrentObjects", data.current_objects ?? 0);

  // STATUS
  const statusEl = document.getElementById("cameraTrafficStatus");
  if (statusEl) {
    statusEl.textContent = data.traffic_status ?? "Calculating...";
    statusEl.className = `status-indicator ${getStatusClass(
      data.traffic_status
    )}`;
  }

  // PEAK COUNT
  animateCounter("cameraPeakCount", data.peak_count ?? 0);

  // AVG PER MINUTE
  let avgPerMinute = 0;
  if (data.detections && data.detections.length > 3) {
    const total = data.detections.reduce((s, d) => s + (d.count || 0), 0);
    const entries = data.detections.length;

    // Calculate average per minute based on detection intervals
    const timeSpanMinutes = entries * 0.5 / 60; // 2-second intervals
    avgPerMinute = timeSpanMinutes > 0 ? (total / timeSpanMinutes).toFixed(1) : 0;
  }
  animateCounter("cameraAvgPerMinute", avgPerMinute);

  // TOTAL VEHICLES (unique IDs across whole day) - Never decreases
  animateCounter("cameraTotalVehicleCount", data.total_vehicles ?? 0);
}

/* -------------------- CAMERA CHARTS -------------------- */

function renderCameraCharts(junctionId, cameraIndex) {
  // Trend Chart
  const detectionsCtx = document
    .getElementById("cameraDetectionsOverTimeChart")
    .getContext("2d");

  // Distribution Chart
  const distributionCtx = document
    .getElementById("cameraTrafficDistributionChart")
    .getContext("2d");

  // Hourly Analysis Chart
  const hourlyCtx = document
    .getElementById("cameraHourlyAnalysisChart")
    .getContext("2d");

  // Initialize with empty data that will be updated in real-time
  const initialLabels = Array.from({length: 20}, (_, i) => `T-${19-i}`);
  const initialData = Array(20).fill(0);

  // Trend Chart
  cameraCharts.trend = new Chart(detectionsCtx, {
    type: "line",
    data: {
      labels: initialLabels,
      datasets: [
        {
          label: "Vehicles Detected",
          data: initialData,
          borderColor: "#8b5cf6",
          backgroundColor: "rgba(139,92,246,0.1)",
          borderWidth: 2,
          fill: true,
          tension: 0.4,
          pointRadius: 3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { 
        legend: { display: false },
        tooltip: {
          backgroundColor: '#1a1a1a',
          titleColor: '#ffffff',
          bodyColor: '#a1a1aa',
        }
      },
      scales: {
        x: { 
          ticks: { color: "#a1a1aa" }, 
          grid: { color: "#2a2a2a" },
          title: {
            display: true,
            text: 'Time',
            color: '#a1a1aa'
          }
        },
        y: {
          beginAtZero: true,
          ticks: { color: "#a1a1aa" },
          grid: { color: "#2a2a2a" },
          title: {
            display: true,
            text: 'Vehicle Count',
            color: '#a1a1aa'
          }
        },
      },
    },
  });

  // Distribution Chart
  cameraCharts.distribution = new Chart(distributionCtx, {
    type: "doughnut",
    data: {
      labels: ["Low Traffic", "Medium Traffic", "High Traffic"],
      datasets: [
        {
          data: [33, 33, 34],
          backgroundColor: ["#22c55e", "#f59e0b", "#ef4444"],
          borderColor: "#1a1a1a",
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { 
          labels: { color: "#a1a1aa" }, 
          position: "bottom" 
        },
      },
    },
  });

  // Hourly Analysis Chart
  const hours = Array.from({length: 24}, (_, i) => `${i}:00`);
  const sampleHourlyData = hours.map(hour => {
    const hourNum = parseInt(hour);
    if ((hourNum >= 7 && hourNum <= 9) || (hourNum >= 16 && hourNum <= 19)) {
      return Math.floor(Math.random() * 40) + 20; // Peak hours
    } else {
      return Math.floor(Math.random() * 20) + 5; // Off-peak
    }
  });

  cameraCharts.hourly = new Chart(hourlyCtx, {
    type: "bar",
    data: {
      labels: hours,
      datasets: [
        {
          label: "Average Vehicles",
          data: sampleHourlyData,
          backgroundColor: hours.map((_, i) => {
            const hour = parseInt(hours[i]);
            if ((hour >= 7 && hour <= 9) || (hour >= 16 && hour <= 19)) {
              return "#ef4444"; // Red for peak
            } else if (hour >= 10 && hour <= 15) {
              return "#f59e0b"; // Yellow for moderate
            } else {
              return "#22c55e"; // Green for off-peak
            }
          }),
          borderColor: "#1a1a1a",
          borderWidth: 1,
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#1a1a1a',
          titleColor: '#ffffff',
          bodyColor: '#a1a1aa',
        }
      },
      scales: {
        x: {
          ticks: { color: "#a1a1aa", maxTicksLimit: 12 },
          grid: { color: "#2a2a2a" },
          title: {
            display: true,
            text: 'Hour of Day',
            color: '#a1a1aa'
          }
        },
        y: {
          beginAtZero: true,
          ticks: { color: "#a1a1aa" },
          grid: { color: "#2a2a2a" },
          title: {
            display: true,
            text: 'Vehicle Count',
            color: '#a1a1aa'
          }
        },
      },
    },
  });
}

function updateCameraCharts(data) {
  if (!cameraCharts.trend || !cameraCharts.distribution) return;

  // Update trend chart
  if (data.detections && data.detections.length > 0) {
    const recentDetections = data.detections.slice(-20);
    const trendData = recentDetections.map(entry => entry.count || 0);
    const labels = recentDetections.map((_, i) => `T-${19-i}`);

    cameraCharts.trend.data.labels = labels;
    cameraCharts.trend.data.datasets[0].data = trendData;
    cameraCharts.trend.update('none');
  }

  // Update distribution chart
  if (data.detections && data.detections.length > 0) {
    const counts = data.detections.map(d => d.count || 0);
    const lowTraffic = counts.filter(count => count <= 5).length;
    const mediumTraffic = counts.filter(count => count > 5 && count <= 12).length;
    const highTraffic = counts.filter(count => count > 25).length;

    cameraCharts.distribution.data.datasets[0].data = [lowTraffic, mediumTraffic, highTraffic];
    cameraCharts.distribution.update('none');
  }
}

/* -------------------- API HELPERS -------------------- */

async function fetchCameraData(junctionId, cameraIndex) {
  try {
    const response = await fetch(
      `/api/junction/${junctionId}/camera/${cameraIndex}`
    );
    return await response.json();
  } catch (error) {
    console.error("Error fetching camera data:", error);
    return null;
  }
}

/* -------------------- NAVIGATION -------------------- */

function backToJunctionView() {
  document.getElementById("cameraView").classList.add("hidden");
  document.getElementById("junctionView").classList.remove("hidden");

  // Stop camera poller
  if (cameraUpdateInterval) {
    clearInterval(cameraUpdateInterval);
    cameraUpdateInterval = null;
  }

  // Stop processing
  if (currentJunctionId !== null && currentCameraIndex !== null) {
    stopCameraProcessing(currentJunctionId, currentCameraIndex);
  }

  // Destroy charts
  if (cameraCharts.trend) {
    cameraCharts.trend.destroy();
    cameraCharts.trend = null;
  }
  if (cameraCharts.distribution) {
    cameraCharts.distribution.destroy();
    cameraCharts.distribution = null;
  }
  if (cameraCharts.hourly) {
    cameraCharts.hourly.destroy();
    cameraCharts.hourly = null;
  }

  currentCameraIndex = null;
}