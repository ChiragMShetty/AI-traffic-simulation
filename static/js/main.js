// ===================================
// TrafficVision Pro - Main Application Logic
// Enhanced with smooth animations
// ===================================

let currentJunctionId = null;
let currentCameraIndex = null;
let performanceMonitor = null;

// Update current time
function updateCurrentTime() {
  const now = new Date();
  const timeString = now.toLocaleTimeString();
  const timeElement = document.getElementById('currentTime');
  if (timeElement) {
    timeElement.textContent = timeString;
  }
}

// Update time every second
setInterval(updateCurrentTime, 1000);
updateCurrentTime();

// ENHANCED: Counter update with smooth animation
function updateCounter(elementId, newValue) {
  const element = document.getElementById(elementId);
  if (element) {
    element.classList.add('counter-value');
    element.textContent = newValue;
  }
}

// ENHANCED: Smooth counter animation for important metrics
function animateCounter(elementId, targetValue) {
  const element = document.getElementById(elementId);
  if (!element) return;

  const currentValue = parseInt(element.textContent.replace(/[^0-9]/g, '')) || 0;
  if (currentValue === targetValue) return;

  const duration = 800; // Animation duration in ms
  const steps = 30; // Number of steps
  const stepValue = (targetValue - currentValue) / steps;
  const stepDuration = duration / steps;

  let currentStep = 0;

  const interval = setInterval(() => {
    currentStep++;
    const newValue = Math.round(currentValue + (stepValue * currentStep));

    if (currentStep >= steps) {
      element.textContent = targetValue;
      clearInterval(interval);
    } else {
      element.textContent = newValue;
    }
  }, stepDuration);
}

// ENHANCED: Login functionality with smooth transitions
document.getElementById('loginForm').addEventListener('submit', function (event) {
  event.preventDefault();
  const username = document.getElementById('username').value;
  const password = document.getElementById('password').value;
  const loginError = document.getElementById('loginError');
  const loginPage = document.getElementById('loginPage');
  const mainDashboard = document.getElementById('mainDashboard');

  if (username === 'admin' && password === '123456') {
    // Smooth fade out login page
    loginPage.style.opacity = '0';
    loginPage.style.transform = 'scale(0.95)';
    loginPage.style.transition = 'all 0.5s ease';

    setTimeout(() => {
      loginPage.classList.add('hidden');
      mainDashboard.classList.remove('hidden');
      mainDashboard.style.opacity = '0';
      mainDashboard.style.transform = 'translateY(20px)';

      // Smooth fade in dashboard
      setTimeout(() => {
        mainDashboard.style.transition = 'all 0.6s ease';
        mainDashboard.style.opacity = '1';
        mainDashboard.style.transform = 'translateY(0)';
      }, 50);

      loginError.classList.add('hidden');

      // Start performance monitoring
      startPerformanceMonitoring();
      initializeDashboard();
    }, 500);
  } else {
    loginError.classList.remove('hidden');
    // Add shake animation
    const loginContainer = document.querySelector('.login-container');
    loginContainer.classList.add('shake');
    setTimeout(() => loginContainer.classList.remove('shake'), 500);
  }
});

// Performance monitoring
function startPerformanceMonitoring() {
  if (performanceMonitor) {
    clearInterval(performanceMonitor);
  }

  performanceMonitor = setInterval(async () => {
    try {
      const response = await fetch('/api/system_status');
      const status = await response.json();
      updatePerformanceIndicators(status);
    } catch (error) {
      console.error('Performance monitoring error:', error);
    }
  }, 5000); // Check every 5 seconds
}

// Update performance indicators
function updatePerformanceIndicators(status) {
  const statusIndicator = document.querySelector('.status-indicator');
  if (statusIndicator && status.global_stats) {
    const systemStatus = status.global_stats.system_performance;
    const avgFps = status.global_stats.avg_processing_fps;

    statusIndicator.textContent = `System ${systemStatus} (${avgFps} FPS)`;
    statusIndicator.className = `status-indicator ${systemStatus === 'Optimal' ? 'status-low' :
        systemStatus === 'Good' ? 'status-medium' :
          systemStatus === 'Slow' ? 'status-high' :
            'status-high'
      }`;
  }
}

// Navigation functions
function backToDashboard() {
  document.getElementById("junctionView").classList.add("hidden");
  document.getElementById("mainDashboard").classList.remove("hidden");
  stopAllProcessing();
  startPerformanceMonitoring();
  initializeDashboard();
}

function backToJunctionView() {
  document.getElementById("cameraView").classList.add("hidden");
  document.getElementById("junctionView").classList.remove("hidden");
  if (currentJunctionId !== null && currentCameraIndex !== null) {
    stopCameraProcessing(currentJunctionId, currentCameraIndex);
  }
  currentCameraIndex = null;
}

// API calls with error handling and retry
async function fetchWithRetry(url, retries = 3, delay = 1000) {
  for (let i = 0; i < retries; i++) {
    try {
      const response = await fetch(url);
      if (response.ok) {
        return await response.json();
      }
    } catch (error) {
      console.error(`Attempt ${i + 1} failed:`, error);
      if (i < retries - 1) {
        await new Promise(resolve => setTimeout(resolve, delay * (i + 1)));
      }
    }
  }
  throw new Error(`Failed to fetch ${url} after ${retries} attempts`);
}

async function fetchGlobalStats() {
  try {
    return await fetchWithRetry('/api/global_stats');
  } catch (error) {
    console.error('Error fetching global stats:', error);
    return null;
  }
}

async function fetchJunctionData(junctionId) {
  try {
    return await fetchWithRetry(`/api/junction/${junctionId}`);
  } catch (error) {
    console.error(`Error fetching junction ${junctionId} data:`, error);
    return null;
  }
}

async function fetchCameraData(junctionId, cameraIndex) {
  try {
    return await fetchWithRetry(`/api/junction/${junctionId}/camera/${cameraIndex}`);
  } catch (error) {
    console.error('Error fetching camera data:', error);
    return null;
  }
}

async function startProcessing(junctionId, cameraIndex) {
  try {
    await fetch(`/api/start_processing/${junctionId}/${cameraIndex}`);
  } catch (error) {
    console.error('Error starting processing:', error);
  }
}

async function stopProcessing(junctionId, cameraIndex) {
  try {
    await fetch(`/api/stop_processing/${junctionId}/${cameraIndex}`);
  } catch (error) {
    console.error('Error stopping processing:', error);
  }
}

function stopAllProcessing() {
  if (currentJunctionId !== null) {
    for (let i = 0; i < 3; i++) {
      stopProcessing(currentJunctionId, i);
    }
  }
}

function stopCameraProcessing(junctionId, cameraIndex) {
  stopProcessing(junctionId, cameraIndex);
}

// Traffic status helpers
function getTrafficStatus(count) {
  if (count > 12) return "High Traffic";
  else if (count > 6) return "Medium Traffic";
  else return "Low Traffic";
}

function getStatusClass(status) {
  if (status === "High Traffic") return "status-high";
  else if (status === "Medium Traffic") return "status-medium";
  else return "status-low";
}

// Utility function for format numbers
function formatNumber(num) {
  if (num >= 1000000) {
    return (num / 1000000).toFixed(1) + 'M';
  } else if (num >= 1000) {
    return (num / 1000).toFixed(1) + 'K';
  }
  return num.toString();
}

// Handle page visibility changes
document.addEventListener('visibilitychange', function () {
  if (document.hidden) {
    if (performanceMonitor) {
      clearInterval(performanceMonitor);
    }
  } else {
    if (document.getElementById('mainDashboard') &&
      !document.getElementById('mainDashboard').classList.contains('hidden')) {
      startPerformanceMonitoring();
    }
  }
});

// Error boundary for video feeds
function handleVideoError(videoElement, junctionId, cameraIndex, isRaw = false) {
  videoElement.onerror = function () {
    console.log(`Video feed error for Junction ${junctionId}, Camera ${cameraIndex}`);
    setTimeout(() => {
      videoElement.src = isRaw ?
        `/video_feed_raw/junction/${junctionId}/camera/${cameraIndex}?t=${Date.now()}` :
        `/video_feed/junction/${junctionId}/camera/${cameraIndex}?t=${Date.now()}`;
    }, 2000);
  };
}

// Initialize video feeds with error handling
function initializeVideoFeed(elementId, junctionId, cameraIndex, isRaw = false) {
  const videoElement = document.getElementById(elementId);
  if (videoElement) {
    const src = isRaw ?
      `/video_feed_raw/junction/${junctionId}/camera/${cameraIndex}` :
      `/video_feed/junction/${junctionId}/camera/${cameraIndex}`;

    videoElement.src = src;
    handleVideoError(videoElement, junctionId, cameraIndex, isRaw);
  }
}

// Digital Simulation Navigation
function openDigitalSimulation() {
  window.open('../traffic-simulation-de/index.html', '_blank');
}