// Junction view functionality junction.js
let junctionTrendChart = null;
let junctionDistributionChart = null;
let junctionUpdateInterval = null;

function openJunction(id) {
  window.currentJunctionId = id;

  document.getElementById("mainDashboard").classList.add("hidden");
  document.getElementById("junctionView").classList.remove("hidden");
  document.getElementById("junctionTitle").textContent = "Junction " + id;

  document.getElementById("junctionMainVideo").src = `/video_feed/junction/${id}/camera/0`;

  const cameraCardsGrid = document.getElementById("cameraCardsGrid");
  cameraCardsGrid.innerHTML = "";

  for (let i = 0; i < 3; i++) {
    const cameraCard = createCameraCard(id, i);
    cameraCardsGrid.appendChild(cameraCard);
    startProcessing(id, i);
  }

  startJunctionUpdates(id);
  renderJunctionCharts(id);
}


function createCameraCard(junctionId, cameraIndex) {
  const cameraCard = document.createElement("div");
  cameraCard.className = "glass-card junction-card p-4 enhanced-card";
  cameraCard.onclick = () => openCameraView(junctionId, cameraIndex);
  cameraCard.innerHTML = `
    <div class="video-container mb-4">
      <img src="/video_feed/junction/${junctionId}/camera/${cameraIndex}" alt="Camera ${cameraIndex + 1}">
    </div>
    <div class="text-center">
      <h4 class="text-lg font-semibold mb-2 flex items-center justify-center gap-2">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 002 2v8a2 2 0 002 2z"></path>
        </svg>
        Camera ${cameraIndex + 1}
      </h4>
      <div class="flex justify-between items-center text-sm mb-2">
        <span class="text-secondary">Current:</span>
        <span id="junctionCam${cameraIndex}ObjectCount" class="font-semibold text-accent-blue">0</span>
      </div>
      <div class="flex justify-between items-center text-sm mb-2">
        <span class="text-secondary">Total:</span>
        <span id="junctionCam${cameraIndex}TotalCount" class="font-semibold text-accent-cyan">0</span>
      </div>
      <div id="junctionCam${cameraIndex}TrafficStatus" class="status-indicator calculating">
        <div class="pulse-dot"></div>
        Calculating...
      </div>
    </div>
  `;
  return cameraCard;
}

function startJunctionUpdates(junctionId) {
  // Clear existing interval
  if (junctionUpdateInterval) {
    clearInterval(junctionUpdateInterval);
  }

  // Unified updates every 2 seconds
  junctionUpdateInterval = setInterval(async () => {
    try {
      const data = await fetchJunctionData(junctionId);
      if (data) {
        updateJunctionViewStats(junctionId, data);
        updateCameraCards(junctionId, data);
        updateJunctionCharts(junctionId, data);
      }
    } catch (error) {
      console.error('Error updating junction view:', error);
    }
  }, 2000);
}

function updateJunctionViewStats(junctionId, data) {
  // Calculate total vehicles from all cameras
  const totalVehicles = data.total_vehicles_today || 0;
  animateCounter('junctionTotalDetections', totalVehicles);

  const statusEl = document.getElementById('junctionTrafficClassification');
  if (statusEl) {
    statusEl.textContent = data.traffic_status || "Calculating...";
    statusEl.className = `status-indicator ${getStatusClass(data.traffic_status)}`;
  }

  const busiestElement = document.getElementById('junctionBusiestCameraDetail');
  if (busiestElement) {
    busiestElement.textContent = data.busiest_camera || "Camera 1";
  }

  // Calculate average vehicles per minute
  let avgVehiclesPerMin = 0;
  if (data.detections && data.detections.length > 0) {
    const totalDetections = data.detections.reduce((sum, entry) => sum + (entry.count || 0), 0);
    const timeSpanMinutes = data.detections.length * 0.5 / 60; // Assuming 2-second intervals
    avgVehiclesPerMin = timeSpanMinutes > 0 ? Math.round(totalDetections / timeSpanMinutes) : 0;
  }
  animateCounter('junctionAvgDetectionsPerMin', avgVehiclesPerMin);
}

function updateCameraCards(junctionId, data) {
  for (let i = 0; i < 3; i++) {
    const camData = data.camera_data[i];
    if (camData) {
      // Current vehicles (visible in current frame)
      animateCounter(`junctionCam${i}ObjectCount`, camData.current_objects || 0);
      
      // Total vehicles (unique count through entire video)
      animateCounter(`junctionCam${i}TotalCount`, camData.total_vehicles || 0);
      
      const statusEl = document.getElementById(`junctionCam${i}TrafficStatus`);
      if (statusEl) {
        statusEl.textContent = camData.traffic_status || "Calculating...";
        statusEl.className = `status-indicator ${getStatusClass(camData.traffic_status)}`;
      }
    }
  }
}

function renderJunctionCharts(junctionId) {
  const trendCtx = document.getElementById('junctionDetectionsTrendChart').getContext('2d');
  const distributionCtx = document.getElementById('junctionTrafficDistributionChart').getContext('2d');

  // Initialize trend chart with empty data
  junctionTrendChart = new Chart(trendCtx, {
    type: 'line',
    data: {
      labels: [],
      datasets: [{
        label: 'Vehicles Detected',
        data: [],
        borderColor: '#3b82f6',
        backgroundColor: 'rgba(59, 130, 246, 0.1)',
        borderWidth: 2,
        fill: true,
        tension: 0.4,
        pointRadius: 3,
        pointBackgroundColor: '#3b82f6'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 300 },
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
          ticks: { color: '#a1a1aa' }, 
          grid: { color: '#2a2a2a' },
          title: {
            display: true,
            text: 'Time',
            color: '#a1a1aa'
          }
        },
        y: { 
          beginAtZero: true, 
          ticks: { color: '#a1a1aa' }, 
          grid: { color: '#2a2a2a' },
          title: {
            display: true,
            text: 'Vehicle Count',
            color: '#a1a1aa'
          }
        }
      }
    }
  });

  // Initialize distribution chart
  junctionDistributionChart = new Chart(distributionCtx, {
    type: 'doughnut',
    data: {
      labels: ['Low Traffic', 'Medium Traffic', 'High Traffic'],
      datasets: [{
        data: [1, 1, 1],
        backgroundColor: ['#22c55e', '#f59e0b', '#ef4444'],
        borderColor: '#1a1a1a',
        borderWidth: 2,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { color: '#a1a1aa' }
        }
      }
    }
  });
}

function updateJunctionCharts(junctionId, data) {
  if (!junctionTrendChart || !junctionDistributionChart) return;

  // Update trend chart with actual data
  if (data.detections && data.detections.length > 0) {
    const recentDetections = data.detections.slice(-20);
    const labels = recentDetections.map(entry => {
      const time = new Date();
      if (entry.timestamp) {
        const [hours, minutes, seconds] = entry.timestamp.split(':');
        time.setHours(hours, minutes, seconds);
      }
      return time.toLocaleTimeString();
    });
    const trendData = recentDetections.map(entry => entry.count || 0);

    junctionTrendChart.data.labels = labels;
    junctionTrendChart.data.datasets[0].data = trendData;
    junctionTrendChart.update('none');
  }

  // Update distribution chart with actual traffic patterns
  if (data.detections && data.detections.length > 0) {
    const counts = data.detections.map(d => d.count || 0);
    const lowTraffic = counts.filter(count => count <= 15).length;
    const mediumTraffic = counts.filter(count => count > 15 && count <= 25).length;
    const highTraffic = counts.filter(count => count > 25).length;

    junctionDistributionChart.data.datasets[0].data = [lowTraffic, mediumTraffic, highTraffic];
    junctionDistributionChart.update('none');
  }
}

// Stop junction updates when leaving
function stopJunctionUpdates() {
  if (junctionUpdateInterval) {
    clearInterval(junctionUpdateInterval);
    junctionUpdateInterval = null;
  }
}