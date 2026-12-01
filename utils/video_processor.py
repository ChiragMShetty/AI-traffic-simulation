import cv2
import numpy as np
import time
from datetime import datetime
import base64
import threading
import random
import os
from collections import deque

class VideoProcessor:
    def __init__(self, object_trackers, video_paths):
        self.object_trackers = object_trackers
        self.video_paths = video_paths
        self.video_captures = {}
        self.frame_cache = {}
        self.cache_lock = threading.Lock()
        self.last_total_vehicles = {}
        self.processing_flags = {}
        self.frame_timestamps = {}
        self.last_frame_time = {}
        self.performance_stats = {}
        self.last_processed_time = {}
        
    def set_processing_flag(self, junction_id, camera_index, value):
        key = (junction_id, camera_index)
        self.processing_flags[key] = value
        
    def get_processing_flag(self, junction_id, camera_index):
        key = (junction_id, camera_index)
        return self.processing_flags.get(key, False)
        
    def get_video_capture(self, junction_id, camera_index, is_raw=False):
        key = (junction_id, camera_index, 'raw' if is_raw else 'processed')
        
        if key not in self.video_captures:
            try:
                video_path = self.video_paths[junction_id][camera_index]
                
                if not os.path.exists(video_path):
                    print(f"❌ Video file not found: {video_path}")
                    return self._create_dummy_capture()
                
                cap = cv2.VideoCapture(video_path)
                
                if cap.isOpened() and cap.get(cv2.CAP_PROP_FRAME_COUNT) > 0:
                    original_fps = cap.get(cv2.CAP_PROP_FPS)
                    if original_fps <= 0:
                        original_fps = 25
                    
                    # Optimized video capture settings
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 2)
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    
                    self.video_captures[key] = {
                        'cap': cap,
                        'fps': original_fps,
                        'frame_delay': 1.0 / original_fps if original_fps > 0 else 1.0/25,
                        'dummy': False,
                        'video_path': video_path,
                        'current_position': 0,
                        'last_frame_time': time.time()
                    }
                    print(f"✅ Loaded video: {video_path} (FPS: {original_fps})")
                else:
                    print(f"❌ Cannot open video: {video_path}")
                    return self._create_dummy_capture()
            except Exception as e:
                print(f"❌ Error opening video: {e}")
                return self._create_dummy_capture()
                
        return self.video_captures[key]
    
    def _create_dummy_capture(self):
        return {
            'cap': None,
            'fps': 25,
            'frame_delay': 1.0/25,
            'dummy': True
        }
    
    def _create_dummy_frame(self, junction_id, camera_index, frame_count):
        """Create realistic dummy frame with moving vehicles"""
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Road background
        cv2.rectangle(frame, (0, 150), (640, 330), (50, 50, 50), -1)
        cv2.rectangle(frame, (0, 330), (640, 480), (100, 100, 100), -1)
        
        # Lane markings
        for j in range(0, 640, 40):
            cv2.rectangle(frame, (j, 235), (j+20, 245), (255, 255, 255), -1)
        
        # Simulate different traffic patterns
        if camera_index == 0:
            vehicles = [
                {'x': (frame_count * 5) % 700 - 60, 'y': 180, 'w': 60, 'h': 40, 'color': (0, 255, 0)},
                {'x': 400 - (frame_count * 4) % 500, 'y': 250, 'w': 60, 'h': 40, 'color': (255, 0, 0)},
                {'x': (frame_count * 3) % 650 - 80, 'y': 190, 'w': 80, 'h': 50, 'color': (0, 0, 255)},
                {'x': (frame_count * 6) % 750 - 40, 'y': 270, 'w': 40, 'h': 20, 'color': (0, 255, 255)},
            ]
        elif camera_index == 1:
            vehicles = [
                {'x': (frame_count * 4) % 700 - 60, 'y': 180, 'w': 60, 'h': 40, 'color': (0, 255, 0)},
                {'x': 500 - (frame_count * 3) % 600, 'y': 250, 'w': 60, 'h': 40, 'color': (255, 0, 0)},
                {'x': (frame_count * 7) % 800 - 40, 'y': 270, 'w': 40, 'h': 20, 'color': (0, 255, 255)},
            ]
        else:
            vehicles = [
                {'x': (frame_count * 6) % 800 - 60, 'y': 180, 'w': 60, 'h': 40, 'color': (0, 255, 0)},
                {'x': (frame_count * 8) % 850 - 40, 'y': 270, 'w': 40, 'h': 20, 'color': (0, 255, 255)},
            ]
        
        # Draw vehicles
        for vehicle in vehicles:
            x, y, w, h, color = vehicle['x'], vehicle['y'], vehicle['w'], vehicle['h'], vehicle['color']
            if 0 <= x < 640:
                if w == 40:
                    cv2.circle(frame, (int(x) + 20, int(y)), 10, color, -1)
                    cv2.circle(frame, (int(x) + 40, int(y)), 10, color, -1)
                else:
                    cv2.rectangle(frame, (int(x), int(y)), (int(x) + w, int(y) + h), color, -1)
                    cv2.rectangle(frame, (int(x) + 15, int(y) + 5), (int(x) + w - 15, int(y) + h - 20), (0, 0, 0), -1)
        
        # Info text
        cv2.putText(frame, f'Junction {junction_id} Camera {camera_index + 1}', 
                  (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame, 'Traffic Simulation - AI Processing', 
                  (30, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(frame, f'Frame: {frame_count}', 
                  (30, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        
        return frame
    
    def generate_frames(self, junction_id, camera_index, junction_data):
        """REAL-TIME frame generation - Process EVERY frame efficiently"""
        tracker = self.object_trackers.get((junction_id, camera_index))
        if not tracker:
            yield self._generate_error_frame("Model not loaded")
            return

        video_info = self.get_video_capture(junction_id, camera_index, is_raw=False)
        if not video_info:
            yield self._generate_error_frame("Video not available")
            return

        frame_count = 0
        consecutive_failures = 0
        max_failures = 3
        
        # Performance tracking
        perf_key = (junction_id, camera_index)
        self.performance_stats[perf_key] = {'frame_count': 0, 'start_time': time.time()}
        self.last_processed_time[perf_key] = time.time()

        while self.get_processing_flag(junction_id, camera_index):
            frame_start_time = time.time()
            frame = None
            
            try:
                if video_info.get('dummy') or video_info['cap'] is None:
                    # Use simulation with proper timing
                    current_time = time.time()
                    frame = self._create_dummy_frame(junction_id, camera_index, frame_count)
                    detections, current_count, total_vehicles = tracker.simulate_detection()
                    processed_frame = self._add_stats_overlay(frame, current_count, total_vehicles, tracker.get_vehicles_per_minute())
                    consecutive_failures = 0
                    
                    # Update data
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    vehicles_per_minute = tracker.get_vehicles_per_minute()
                    self._update_junction_data(junction_id, camera_index, 
                                             current_count, total_vehicles, 
                                             vehicles_per_minute, timestamp, junction_data)
                else:
                    # REAL VIDEO PROCESSING - Process EVERY frame
                    success, frame = video_info['cap'].read()
                    
                    if not success:
                        consecutive_failures += 1
                        if consecutive_failures >= max_failures:
                            print("🔄 Restarting video...")
                            video_info['cap'].release()
                            time.sleep(0.1)
                            video_info['cap'] = cv2.VideoCapture(video_info['video_path'])
                            if video_info['cap'].isOpened():
                                success, frame = video_info['cap'].read()
                                consecutive_failures = 0
                                print("✅ Video restarted")
                            else:
                                video_info['dummy'] = True
                                continue
                        else:
                            time.sleep(0.01)
                            continue
                    
                    if success and frame is not None:
                        consecutive_failures = 0
                        
                        # FAST DETECTION - Process every frame but optimize detection
                        detection_start = time.time()
                        
                        try:
                            # Use optimized detection that processes EVERY frame
                            detections, current_count, total_vehicles = tracker.fast_detect_objects(frame)
                            
                            # Fast annotation - only draw if we have detections
                            if len(detections) > 0:
                                processed_frame = self._draw_fast_detections(frame.copy(), detections)
                            else:
                                processed_frame = frame
                            
                            # Add stats overlay
                            vehicles_per_minute = tracker.get_vehicles_per_minute()
                            processed_frame = self._add_stats_overlay(
                                processed_frame, current_count, total_vehicles, vehicles_per_minute
                            )
                            
                            detection_time = time.time() - detection_start
                            
                            # Update performance stats
                            if frame_count % 60 == 0:
                                fps = frame_count / (time.time() - self.performance_stats[perf_key]['start_time'])
                                print(f"📊 Junction {junction_id} Cam {camera_index}: {fps:.1f} FPS, Detection: {detection_time:.3f}s, Vehicles: {current_count}")
                                
                            # Update data in real-time
                            timestamp = datetime.now().strftime("%H:%M:%S")
                            self._update_junction_data(junction_id, camera_index, 
                                                     current_count, total_vehicles, 
                                                     vehicles_per_minute, timestamp, junction_data)
                                
                        except Exception as e:
                            print(f"❌ Detection error: {e}")
                            # Fallback to basic frame with current stats
                            current_count = tracker.get_current_count()
                            total_vehicles = tracker.get_total_vehicles()
                            vehicles_per_minute = tracker.get_vehicles_per_minute()
                            processed_frame = self._add_stats_overlay(
                                frame, current_count, total_vehicles, vehicles_per_minute
                            )
                    else:
                        continue

                frame_count += 1
                self.performance_stats[perf_key]['frame_count'] = frame_count
                self.last_processed_time[perf_key] = time.time()
                
                # Encode and yield frame immediately
                ret, buffer = cv2.imencode('.jpg', processed_frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                if ret:
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                
                # Maintain video timing - but don't skip frames
                processing_time = time.time() - frame_start_time
                sleep_time = max(0, video_info['frame_delay'] - processing_time)
                if sleep_time > 0:
                    time.sleep(sleep_time)
                else:
                    # If processing is too slow, warn but don't skip frames
                    if frame_count % 30 == 0:
                        print(f"⚠️ Processing slow: {processing_time:.3f}s (target: {video_info['frame_delay']:.3f}s) - But processing ALL frames")
                
            except Exception as e:
                print(f"❌ Error in frame generation: {e}")
                consecutive_failures += 1
                time.sleep(0.01)
                
                if consecutive_failures >= max_failures:
                    video_info['dummy'] = True

    def _draw_fast_detections(self, frame, detections):
        """Fast drawing of detections - optimized for performance"""
        for detection in detections:
            track_id = detection['track_id']
            bbox = detection['bbox']
            class_name = detection['class_name']
            confidence = detection['confidence']
            
            x1, y1, w, h = bbox
            x2, y2 = x1 + w, y1 + h
            
            # Choose color based on class
            if 'car' in class_name.lower():
                color = (0, 255, 0)  # Green
            elif 'truck' in class_name.lower() or 'bus' in class_name.lower():
                color = (0, 0, 255)  # Red
            else:
                color = (255, 255, 0)  # Cyan
            
            # Draw bounding box
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)
            
            # Draw label with track ID
            label = f"{class_name} {track_id}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
            cv2.rectangle(frame, (int(x1), int(y1) - label_size[1] - 5), 
                         (int(x1) + label_size[0], int(y1)), color, -1)
            cv2.putText(frame, label, (int(x1), int(y1) - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return frame

    def generate_raw_frames(self, junction_id, camera_index):
        """Real-time raw frame generation"""
        video_info = self.get_video_capture(junction_id, camera_index, is_raw=True)
        if not video_info:
            yield self._generate_error_frame("Raw video not available")
            return
        
        frame_count = 0
        consecutive_failures = 0
        max_failures = 3
        
        while self.get_processing_flag(junction_id, camera_index):
            frame_start_time = time.time()
            frame = None
            
            try:
                if video_info.get('dummy') or video_info['cap'] is None:
                    frame = self._create_dummy_frame(junction_id, camera_index, frame_count)
                    frame = self._add_raw_overlay(frame)
                    consecutive_failures = 0
                else:
                    success, frame = video_info['cap'].read()
                    
                    if not success:
                        consecutive_failures += 1
                        if consecutive_failures >= max_failures:
                            video_info['cap'].release()
                            time.sleep(0.1)
                            video_info['cap'] = cv2.VideoCapture(video_info['video_path'])
                            if video_info['cap'].isOpened():
                                success, frame = video_info['cap'].read()
                                consecutive_failures = 0
                            else:
                                video_info['dummy'] = True
                                continue
                        else:
                            time.sleep(0.01)
                            continue
                    
                    if success and frame is not None:
                        consecutive_failures = 0
                        frame = self._add_raw_overlay(frame)
                    else:
                        continue
                
                frame_count += 1
                
                # Encode and yield immediately
                ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                if ret:
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                
                # Maintain exact timing for raw video
                processing_time = time.time() - frame_start_time
                sleep_time = max(0, video_info['frame_delay'] - processing_time)
                if sleep_time > 0:
                    time.sleep(sleep_time)
                
            except Exception as e:
                print(f"❌ Error in raw frame generation: {e}")
                consecutive_failures += 1
                time.sleep(0.01)

    def _add_raw_overlay(self, frame):
        """Minimal overlay for raw video"""
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (300, 80), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        cv2.putText(frame, 'LIVE FEED - ORIGINAL', (20, 35), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame, 'No AI Processing', (20, 65), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
        
        return frame
    
    def _add_stats_overlay(self, frame, current_count, total_vehicles, vehicles_per_minute):
        """Optimized stats overlay"""
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (350, 130), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        # Current vehicles
        cv2.putText(frame, f'Current: {current_count}', (20, 35), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        
        # Total vehicles
        cv2.putText(frame, f'Total: {total_vehicles}', (20, 65), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        
        # Vehicles per minute
        cv2.putText(frame, f'Rate: {vehicles_per_minute}/min', (20, 95), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        
        # Traffic status
        status = self._get_traffic_status(current_count)
        color = (0, 255, 0) if status == "Low Traffic" else (0, 255, 255) if status == "Medium Traffic" else (0, 0, 255)
        cv2.putText(frame, f'Status: {status}', (20, 120), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        # Timestamp
        cv2.putText(frame, datetime.now().strftime("%H:%M:%S"), (450, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return frame

    def _update_junction_data(self, junction_id, camera_index, current_count, total_vehicles, vehicles_per_minute, timestamp, junction_data):
        """Fast and accurate data updates"""
        try:
            current_time = time.time()
            
            # Update camera data
            camera_data = junction_data[junction_id]['camera_data'][camera_index]
            
            # Add detection record for EVERY frame
            camera_data['detections'].append({
                'timestamp': timestamp, 
                'count': current_count,
                'time': current_time
            })
            
            # Keep only recent detections
            if len(camera_data['detections']) > 60:
                camera_data['detections'] = deque(list(camera_data['detections'])[-60:], maxlen=60)
            
            # Update current objects (visible in current frame)
            camera_data['current_objects'] = current_count
            
            # Update total vehicles (unique count - never decreases)
            if total_vehicles > camera_data['total_vehicles']:
                camera_data['total_vehicles'] = total_vehicles
            
            # Update vehicles per minute
            camera_data['vehicles_per_minute'] = vehicles_per_minute
            
            # Update peak count
            if current_count > camera_data['peak_count']:
                camera_data['peak_count'] = current_count
            
            # Update traffic status
            camera_data['traffic_status'] = self._get_traffic_status(current_count)
            camera_data['last_update'] = current_time
            
            # Update junction-level data
            junction_data[junction_id]['detections'].append({
                'timestamp': timestamp, 
                'count': current_count,
                'time': current_time
            })
            
            # Keep junction detections manageable
            if len(junction_data[junction_id]['detections']) > 100:
                junction_data[junction_id]['detections'] = deque(list(junction_data[junction_id]['detections'])[-100:], maxlen=100)
            
            # Update junction total (sum of all cameras' total vehicles)
            junction_total = sum(cam['total_vehicles'] for cam in junction_data[junction_id]['camera_data'].values())
            junction_data[junction_id]['total_vehicles_today'] = junction_total
            
            # Calculate real-time average for junction
            if junction_data[junction_id]['detections']:
                detections_list = list(junction_data[junction_id]['detections'])
                recent_detections = detections_list[-20:] if len(detections_list) >= 20 else detections_list
                if recent_detections:
                    avg_objects = sum(d['count'] for d in recent_detections) / len(recent_detections)
                    junction_data[junction_id]['avg_objects'] = round(avg_objects, 1)
                else:
                    junction_data[junction_id]['avg_objects'] = 0
            
            # Update busiest camera in real-time
            self._update_busiest_camera(junction_id, junction_data)
            
            # Update junction traffic status based on current detection
            if junction_data[junction_id]['detections']:
                last_count = junction_data[junction_id]['detections'][-1]['count']
                junction_data[junction_id]['traffic_status'] = self._get_traffic_status(last_count)
            
            junction_data[junction_id]['last_update'] = current_time
            
        except Exception as e:
            print(f"❌ Error updating junction data: {e}")

    def _get_traffic_status(self, count):
        if count > 12: return "High Traffic"
        elif count > 6: return "Medium Traffic"
        else: return "Low Traffic"
    
    def _update_busiest_camera(self, junction_id, junction_data):
        """Update which camera has the most activity"""
        max_activity = -1
        busiest_camera = 'Camera 1'
        
        for cam_idx, cam_data in junction_data[junction_id]['camera_data'].items():
            if cam_data['detections']:
                detections_list = list(cam_data['detections'])
                recent_detections = detections_list[-10:] if len(detections_list) >= 10 else detections_list
                if recent_detections:
                    avg_detections = sum(d['count'] for d in recent_detections) / len(recent_detections)
                    if avg_detections > max_activity:
                        max_activity = avg_detections
                        busiest_camera = f"Camera {cam_idx + 1}"
        
        junction_data[junction_id]['busiest_camera'] = busiest_camera
    
    def _generate_error_frame(self, message):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(frame, message, (150, 200), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.putText(frame, "Using simulation mode", (100, 250), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        ret, buffer = cv2.imencode('.jpg', frame)
        return b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n'