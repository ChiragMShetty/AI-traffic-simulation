from flask import Flask, render_template, Response, jsonify, request
import cv2
import numpy as np
import json
import time
from utils.object_tracker import ObjectTracker
from utils.video_processor import VideoProcessor
import threading
from collections import defaultdict, deque
import os
from datetime import datetime, timedelta

app = Flask(__name__)

# Optimized model configuration
MODEL_PATHS = {
    1: {
        0: "best.pt",
        1: "best.pt", 
        2: "best.pt"
    },
    2: {
        0: "best.pt",
        1: "best.pt",
        2: "best.pt"
    }
}

# Video paths configuration
VIDEO_PATHS = {
    1: [
        "static/videos/junction1/video1.mp4",
        "static/videos/junction1/video2.mp4", 
        "static/videos/junction1/video3.mp4"
    ],
    2: [
        "static/videos/junction2/video1.mp4",
        "static/videos/junction2/video2.mp4",
        "static/videos/junction2/video3.mp4"
    ]
}

# Create video directories if they don't exist
os.makedirs('static/videos/junction1', exist_ok=True)
os.makedirs('static/videos/junction2', exist_ok=True)

# Create dummy video files if they don't exist
for junction_id, videos in VIDEO_PATHS.items():
    for video_path in videos:
        if not os.path.exists(video_path):
            print(f"📁 Creating directory for: {os.path.dirname(video_path)}")
            os.makedirs(os.path.dirname(video_path), exist_ok=True)
            print(f"⚠️ Video file not found: {video_path}")
            print("🔄 System will use simulation mode")

# Global variables for tracking with enhanced data structure
junction_data = {
    1: {
        'detections': deque(maxlen=100),  # Reduced for performance
        'traffic_status': 'Calculating...',
        'busiest_camera': 'Camera 1',
        'avg_objects': 0,
        'total_vehicles_today': 0,
        'peak_hour': 'N/A',
        'last_update': time.time(),
        'camera_data': {
            0: {
                'detections': deque(maxlen=100),  # Reduced
                'current_objects': 0, 
                'traffic_status': 'Calculating...', 
                'peak_count': 0, 
                'total_vehicles': 0,
                'vehicles_per_minute': 0,
                'hourly_data': defaultdict(int),
                'last_update': time.time()
            },
            1: {
                'detections': deque(maxlen=100),  # Reduced
                'current_objects': 0, 
                'traffic_status': 'Calculating...', 
                'peak_count': 0, 
                'total_vehicles': 0,
                'vehicles_per_minute': 0,
                'hourly_data': defaultdict(int),
                'last_update': time.time()
            },
            2: {
                'detections': deque(maxlen=100),  # Reduced
                'current_objects': 0, 
                'traffic_status': 'Calculating...', 
                'peak_count': 0, 
                'total_vehicles': 0,
                'vehicles_per_minute': 0,
                'hourly_data': defaultdict(int),
                'last_update': time.time()
            }
        }
    },
    2: {
        'detections': deque(maxlen=100),  # Reduced
        'traffic_status': 'Calculating...',
        'busiest_camera': 'Camera 1',
        'avg_objects': 0,
        'total_vehicles_today': 0,
        'peak_hour': 'N/A',
        'last_update': time.time(),
        'camera_data': {
            0: {
                'detections': deque(maxlen=100),  # Reduced
                'current_objects': 0, 
                'traffic_status': 'Calculating...', 
                'peak_count': 0, 
                'total_vehicles': 0,
                'vehicles_per_minute': 0,
                'hourly_data': defaultdict(int),
                'last_update': time.time()
            },
            1: {
                'detections': deque(maxlen=100),  # Reduced
                'current_objects': 0, 
                'traffic_status': 'Calculating...', 
                'peak_count': 0, 
                'total_vehicles': 0,
                'vehicles_per_minute': 0,
                'hourly_data': defaultdict(int),
                'last_update': time.time()
            },
            2: {
                'detections': deque(maxlen=100),  # Reduced
                'current_objects': 0, 
                'traffic_status': 'Calculating...', 
                'peak_count': 0, 
                'total_vehicles': 0,
                'vehicles_per_minute': 0,
                'hourly_data': defaultdict(int),
                'last_update': time.time()
            }
        }
    }
}

global_stats = {
    'total_vehicles': 0,
    'busiest_junction': 'Junction 1',
    'peak_traffic_time': datetime.now().strftime("%H:%M:%S"),
    'avg_traffic_level': 'Medium',
    'system_performance': 'Optimal',
    'avg_processing_fps': 30  # Increased target FPS
}

# Initialize object trackers for each camera
object_trackers = {}
for junction_id in [1, 2]:
    for camera_index in [0, 1, 2]:
        try:
            model_path = MODEL_PATHS[junction_id][camera_index]
            object_trackers[(junction_id, camera_index)] = ObjectTracker(model_path)
            print(f"✅ Created tracker for Junction {junction_id}, Camera {camera_index}")
        except Exception as e:
            print(f"❌ Failed to create tracker for Junction {junction_id}, Camera {camera_index}: {e}")
            # Create a fallback tracker
            object_trackers[(junction_id, camera_index)] = ObjectTracker('yolov8n.pt')

# Initialize video processor with video paths
video_processor = VideoProcessor(object_trackers, VIDEO_PATHS)

def calculate_peak_hour(junction_id):
    """Calculate peak traffic hour for a junction"""
    hourly_counts = defaultdict(int)
    current_hour = datetime.now().hour
    
    # Analyze last 6 hours of data for performance
    for detection in junction_data[junction_id]['detections']:
        if 'timestamp' in detection:
            try:
                hour = int(detection['timestamp'].split(':')[0])
                hourly_counts[hour] += detection.get('count', 0)
            except (ValueError, IndexError):
                continue
    
    if hourly_counts:
        peak_hour = max(hourly_counts, key=hourly_counts.get)
        return f"{peak_hour}:00 - {peak_hour+1}:00"
    return f"{current_hour}:00 - {current_hour+1}:00"

def update_global_stats():
    """Update global statistics in real-time"""
    total_vehicles = 0
    junction_totals = {}
    junction_activities = {}
    
    for junction_id, data in junction_data.items():
        junction_total = data['total_vehicles_today']
        total_vehicles += junction_total
        junction_totals[junction_id] = junction_total
        
        # Calculate junction activity (recent detections)
        if data['detections']:
            detections_list = list(data['detections'])
            recent_detections = detections_list[-5:] if len(detections_list) >= 5 else detections_list  # Reduced window
            if recent_detections:
                junction_activities[junction_id] = sum(d.get('count', 0) for d in recent_detections) / len(recent_detections)
            else:
                junction_activities[junction_id] = 0
        else:
            junction_activities[junction_id] = 0
        
        # Update peak hour
        data['peak_hour'] = calculate_peak_hour(junction_id)
    
    # Determine busiest junction based on activity
    if junction_activities:
        busiest_junction_id = max(junction_activities, key=junction_activities.get)
        global_stats['busiest_junction'] = f"Junction {busiest_junction_id}"
    else:
        global_stats['busiest_junction'] = "Junction 1"
    
    global_stats['total_vehicles'] = total_vehicles
    global_stats['peak_traffic_time'] = datetime.now().strftime("%H:%M:%S")
    
    # Calculate average traffic level
    if total_vehicles > 500:
        global_stats['avg_traffic_level'] = "High"
    elif total_vehicles > 200:
        global_stats['avg_traffic_level'] = "Medium"
    else:
        global_stats['avg_traffic_level'] = "Low"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/global_stats')
def get_global_stats():
    update_global_stats()
    return jsonify(global_stats)

@app.route('/api/junction/<int:junction_id>')
def get_junction_data(junction_id):
    if junction_id in junction_data:
        # Update junction statistics
        data = junction_data[junction_id].copy()
        
        # Calculate average objects from recent detections
        if data['detections']:
            detections_list = list(data['detections'])
            recent_detections = detections_list[-20:] if len(detections_list) >= 20 else detections_list  # Reduced
            if recent_detections:
                avg_objects = sum(d.get('count', 0) for d in recent_detections) / len(recent_detections)
                data['avg_objects'] = round(avg_objects, 1)
            else:
                data['avg_objects'] = 0
        else:
            data['avg_objects'] = 0
        
        # Convert deque to list for JSON serialization
        data['detections'] = [{
            'timestamp': d.get('timestamp', ''),
            'count': d.get('count', 0),
            'time': d.get('time', time.time())
        } for d in data['detections']]
        
        for cam_idx, cam_data in data['camera_data'].items():
            cam_data['detections'] = [{
                'timestamp': d.get('timestamp', ''),
                'count': d.get('count', 0),
                'time': d.get('time', time.time())
            } for d in cam_data['detections']]
            
        return jsonify(data)
    return jsonify({'error': 'Junction not found'}), 404

@app.route('/api/junction/<int:junction_id>/camera/<int:camera_index>')
def get_camera_data(junction_id, camera_index):
    if (junction_id in junction_data and 
        camera_index in junction_data[junction_id]['camera_data']):
        data = junction_data[junction_id]['camera_data'][camera_index].copy()
        data['detections'] = [{
            'timestamp': d.get('timestamp', ''),
            'count': d.get('count', 0),
            'time': d.get('time', time.time())
        } for d in data['detections']]
        return jsonify(data)
    return jsonify({'error': 'Camera not found'}), 404

@app.route('/video_feed/junction/<int:junction_id>/camera/<int:camera_index>')
def video_feed(junction_id, camera_index):
    # Start processing for this camera
    video_processor.set_processing_flag(junction_id, camera_index, True)
    return Response(
        video_processor.generate_frames(junction_id, camera_index, junction_data),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )

@app.route('/api/start_processing/<int:junction_id>/<int:camera_index>')
def start_processing(junction_id, camera_index):
    video_processor.set_processing_flag(junction_id, camera_index, True)
    return jsonify({'status': 'started'})

@app.route('/video_feed_raw/junction/<int:junction_id>/camera/<int:camera_index>')
def video_feed_raw(junction_id, camera_index):
    # Start processing for raw feed
    video_processor.set_processing_flag(junction_id, camera_index, True)
    return Response(
        video_processor.generate_raw_frames(junction_id, camera_index),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )

@app.route('/api/stop_processing/<int:junction_id>/<int:camera_index>')
def stop_processing(junction_id, camera_index):
    video_processor.set_processing_flag(junction_id, camera_index, False)
    return jsonify({'status': 'stopped'})

@app.route('/api/system_status')
def system_status():
    """Return system performance status"""
    return jsonify({
        'global_stats': global_stats,
        'active_cameras': sum(1 for flag in video_processor.processing_flags.values() if flag),
        'total_junctions': len(junction_data)
    })

@app.route('/open_simulation')
def open_simulation():
    import webbrowser
    path = r"D:\Old_Data\Roboflow\traffic-simulation-de\index.html"
    webbrowser.open(path)
    return "opened"
@app.route('/download_csv/junction/<int:junction_id>')
def download_csv(junction_id):
    if junction_id not in junction_data:
        return "Invalid junction ID", 404

    import csv
    from io import StringIO
    from flask import make_response

    data = junction_data[junction_id]
    output = StringIO()
    writer = csv.writer(output)

    # CSV HEADER
    writer.writerow([
        "Timestamp",
        "Total Vehicles Today",
        "Current Vehicles (All Cameras)",
        "Traffic Status"
    ])

    # Calculate current vehicles (sum of all cameras)
    current_total = sum(
        cam["current_objects"] for cam in data["camera_data"].values()
    )

    # Write each detection entry
    for entry in data["detections"]:
        writer.writerow([
            entry.get("timestamp", ""),
            data.get("total_vehicles_today", 0),
            current_total,
            data.get("traffic_status", "Calculating...")
        ])

    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = f"attachment; filename=junction_{junction_id}_traffic.csv"
    response.headers["Content-Type"] = "text/csv"
    return response

if __name__ == '__main__':
    print("🚀 Starting TrafficVision Pro Server...")
    print("📍 Access the application at: http://localhost:5000")
    print("🔑 Username: admin, Password: 123456")
    print("📹 Note: System will use simulation mode if video files are not found")
    app.run(debug=True, host='0.0.0.0', port=5000, threaded=True)