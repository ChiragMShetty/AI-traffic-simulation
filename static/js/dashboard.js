// Dashboard specific functionality dashboard.js
let globalJunctionComparisonChart = null;
let trafficTrendChart = null;
let peakTimeChart = null;
let junctionMiniCharts = {1: null, 2: null};
let dashboardUpdateInterval = null;

function initializeDashboard() {
  updateGlobalStats();
  renderGlobalJunctionComparisonChart();
  renderTrafficTrendChart();
  renderPeakTimeAnalysisChart();
  startDashboardUpdates();
}

async function updateGlobalStats() {
  try {
    const stats = await fetchGlobalStats();
    if (stats) {
      animateCounter('globalTotalVehicles', stats.total_vehicles);
      
      const busiestElement = document.getElementById('globalBusiestJunction');
      if (busiestElement) {
        busiestElement.textContent = stats.busiest_junction || "Junction 1";
      }
      
      const avgElement = document.getElementById('globalAvgTrafficLevel');
      if (avgElement) {
        avgElement.textContent = stats.avg_traffic_level || "Medium";
      }
      
      const peakElement = document.getElementById('globalPeakTrafficTime');
      if (peakElement) {
        peakElement.textContent = stats.peak_traffic_time || new Date().toLocaleTimeString();
      }
    }
  } catch (error) {
    console.error('Error updating global stats:', error);
  }
}

function renderGlobalJunctionComparisonChart() {
  const ctx = document.getElementById('junctionComparisonChart').getContext('2d');
  
  if (globalJunctionComparisonChart) {
    globalJunctionComparisonChart.destroy();
  }

  globalJunctionComparisonChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: ['Junction 1', 'Junction 2'],
      datasets: [{
        label: 'Total Vehicles',
        data: [0, 0],
        backgroundColor: ['#3b82f6', '#06b6d4'],
        borderColor: ['#3b82f6', '#06b6d4'],
        borderWidth: 1,
        borderRadius: 4,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 500 },
      plugins: { 
        legend: { display: false },
        tooltip: {
          backgroundColor: '#1a1a1a',
          titleColor: '#ffffff',
          bodyColor: '#a1a1aa',
        }
      },
      scales: {
        y: { 
          beginAtZero: true, 
          title: {
            display: true,
            text: 'Total Vehicles',
            color: '#a1a1aa'
          },
          ticks: { color: '#a1a1aa' }, 
          grid: { color: '#2a2a2a' } 
        },
        x: { 
          ticks: { color: '#a1a1aa' }, 
          grid: { color: '#2a2a2a' } 
        }
      }
    }
  });
}

function renderTrafficTrendChart() {
  const ctx = document.getElementById('trafficTrendChart').getContext('2d');
  
  if (trafficTrendChart) {
    trafficTrendChart.destroy();
  }

  // Sample data for last hour
  const labels = [];
  const now = new Date();
  for (let i = 59; i >= 0; i--) {
    const time = new Date(now.getTime() - i * 60000);
    labels.push(time.getHours() + ':' + (time.getMinutes() < 10 ? '0' : '') + time.getMinutes());
  }

  trafficTrendChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: labels,
      datasets: [
        {
          label: 'Junction 1',
          data: Array(60).fill(0).map(() => Math.floor(Math.random() * 30) + 5),
          borderColor: '#3b82f6',
          backgroundColor: 'rgba(59, 130, 246, 0.1)',
          borderWidth: 2,
          fill: true,
          tension: 0.4,
        },
        {
          label: 'Junction 2',
          data: Array(60).fill(0).map(() => Math.floor(Math.random() * 30) + 5),
          borderColor: '#06b6d4',
          backgroundColor: 'rgba(6, 182, 212, 0.1)',
          borderWidth: 2,
          fill: true,
          tension: 0.4,
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'top',
          labels: { color: '#a1a1aa' }
        },
        tooltip: {
          mode: 'index',
          intersect: false,
          backgroundColor: '#1a1a1a',
          titleColor: '#ffffff',
          bodyColor: '#a1a1aa',
        }
      },
      scales: {
        x: {
          title: {
            display: true,
            text: 'Time (Last 60 Minutes)',
            color: '#a1a1aa'
          },
          ticks: { color: '#a1a1aa', maxTicksLimit: 10 },
          grid: { color: '#2a2a2a' }
        },
        y: {
          beginAtZero: true,
          title: {
            display: true,
            text: 'Vehicle Count',
            color: '#a1a1aa'
          },
          ticks: { color: '#a1a1aa' },
          grid: { color: '#2a2a2a' }
        }
      },
      interaction: {
        intersect: false,
        mode: 'nearest'
      }
    }
  });
}

function renderPeakTimeAnalysisChart() {
  const ctx = document.getElementById('peakTimeAnalysisChart').getContext('2d');
  
  if (peakTimeChart) {
    peakTimeChart.destroy();
  }

  // Peak hours analysis (sample data)
  const hours = Array.from({length: 24}, (_, i) => i + ':00');
  const peakData = hours.map(hour => {
    const hourNum = parseInt(hour);
    // Simulate peak traffic during 8-10 AM and 5-7 PM
    if ((hourNum >= 8 && hourNum <= 10) || (hourNum >= 17 && hourNum <= 19)) {
      return Math.floor(Math.random() * 40) + 30;
    } else {
      return Math.floor(Math.random() * 20) + 5;
    }
  });

  peakTimeChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: hours,
      datasets: [{
        label: 'Average Vehicles',
        data: peakData,
        backgroundColor: hours.map((_, i) => {
          const hour = parseInt(hours[i]);
          if ((hour >= 8 && hour <= 10) || (hour >= 17 && hour <= 19)) {
            return '#ef4444'; // Red for peak hours
          } else if (hour >= 11 && hour <= 16) {
            return '#f59e0b'; // Yellow for moderate hours
          } else {
            return '#22c55e'; // Green for off-peak
          }
        }),
        borderColor: '#1a1a1a',
        borderWidth: 1,
        borderRadius: 4,
      }]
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
          title: {
            display: true,
            text: 'Time of Day',
            color: '#a1a1aa'
          },
          ticks: { color: '#a1a1aa', maxTicksLimit: 12 },
          grid: { color: '#2a2a2a' }
        },
        y: {
          beginAtZero: true,
          title: {
            display: true,
            text: 'Vehicle Count',
            color: '#a1a1aa'
          },
          ticks: { color: '#a1a1aa' },
          grid: { color: '#2a2a2a' }
        }
      }
    }
  });
}

function startDashboardUpdates() {
  // Clear existing interval
  if (dashboardUpdateInterval) {
    clearInterval(dashboardUpdateInterval);
  }

  // Unified updates every 2 seconds
  dashboardUpdateInterval = setInterval(async () => {
    await updateGlobalStats();
    
    // Update junction cards
    for (let junctionId of [1, 2]) {
      try {
        const data = await fetchJunctionData(junctionId);
        if (data) {
          updateJunctionCard(junctionId, data);
          updateGlobalChart(junctionId, data.total_vehicles_today || 0);
        }
      } catch (error) {
        console.error(`Error updating junction ${junctionId}:`, error);
      }
    }
  }, 2000);
}

function updateJunctionCard(junctionId, data) {
  // Update total vehicles instead of average objects
  const totalVehicles = data.total_vehicles_today || 0;
  animateCounter(`junction${junctionId}AvgObjects`, totalVehicles);
  
  const statusEl = document.getElementById(`junction${junctionId}TrafficStatus`);
  if (statusEl) {
    statusEl.textContent = data.traffic_status || "Calculating...";
    statusEl.className = `status-indicator ${getStatusClass(data.traffic_status)}`;
  }

  const busiestElement = document.getElementById(`junction${junctionId}BusiestCamera`);
  if (busiestElement) {
    busiestElement.textContent = data.busiest_camera || "Camera 1";
  }

  renderJunctionMiniChart(junctionId, data);
}

function updateGlobalChart(junctionId, totalVehicles) {
  if (globalJunctionComparisonChart) {
    const index = junctionId - 1;
    globalJunctionComparisonChart.data.datasets[0].data[index] = totalVehicles;
    globalJunctionComparisonChart.update('none');
  }
}

function renderJunctionMiniChart(junctionId, data) {
  const ctx = document.getElementById(`junction${junctionId}MiniChart`).getContext('2d');
  
  // Use actual detection data if available, otherwise use sample data
  let chartData, labels;
  
  if (data.detections && data.detections.length > 0) {
    const recentDetections = data.detections.slice(-10);
    chartData = recentDetections.map(d => d.count || 0);
    labels = recentDetections.map((_, i) => `T-${9-i}`);
  } else {
    // Sample data
    chartData = [8, 12, 15, 10, 18, 14, 16, 11, 13, 9];
    labels = ['T-9', 'T-8', 'T-7', 'T-6', 'T-5', 'T-4', 'T-3', 'T-2', 'T-1', 'Now'];
  }

  if (junctionMiniCharts[junctionId]) {
    junctionMiniCharts[junctionId].destroy();
  }

  junctionMiniCharts[junctionId] = new Chart(ctx, {
    type: 'line',
    data: {
      labels: labels,
      datasets: [{
        label: 'Vehicles',
        data: chartData,
        borderColor: junctionId == 1 ? '#3b82f6' : '#06b6d4',
        backgroundColor: junctionId == 1 ? 'rgba(59, 130, 246, 0.1)' : 'rgba(6, 182, 212, 0.1)',
        borderWidth: 2,
        fill: true,
        tension: 0.4,
        pointRadius: 2,
        pointBackgroundColor: junctionId == 1 ? '#3b82f6' : '#06b6d4'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 300 },
      plugins: { 
        legend: { display: false }, 
        tooltip: { enabled: false } 
      },
      scales: {
        x: { 
          display: true,
          ticks: { color: '#a1a1aa', maxTicksLimit: 5 }
        },
        y: { 
          display: true, 
          beginAtZero: true,
          ticks: { color: '#a1a1aa', maxTicksLimit: 4 }
        }
      }
    }
  });
}

// Stop dashboard updates when leaving
function stopDashboardUpdates() {
  if (dashboardUpdateInterval) {
    clearInterval(dashboardUpdateInterval);
    dashboardUpdateInterval = null;
  }
}