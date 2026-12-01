import cv2
import numpy as np
from ultralytics import YOLO
from collections import defaultdict
import torch
import time
import random

class ObjectTracker:
    def __init__(self, model_path='yolov8n.pt'):
        print(f"🚀 Loading FAST YOLOv8 model: {model_path}")
        try:
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
            print(f"💻 Using device: {self.device}")
            
            # Load model with optimization for speed
            self.model = YOLO(model_path)
            self.model.to(self.device)
            
            # Optimized model settings for real-time processing
            self.model.overrides['conf'] = 0.4
            self.model.overrides['iou'] = 0.5
            self.model.overrides['agnostic_nms'] = False
            self.model.overrides['max_det'] = 50
            
            self.track_history = defaultdict(lambda: [])
            self.vehicle_classes = [2, 3, 5, 7]  # car, motorcycle, bus, truck
            self.counted_objects = set()
            self.frame_count = 0
            self.total_vehicles_counted = 0
            self.current_count = 0
            self.last_track_ids = set()
            
            # Performance optimization
            self.conf_threshold = 0.4
            self.iou_threshold = 0.5
            self.processing_size = (640, 480)  # Fixed size for consistency
            
            # Traffic analytics
            self.last_reset_time = time.time()
            self.vehicles_per_minute = 0
            self.minute_vehicle_counts = []
            self.last_minute_update = time.time()
            self.vehicle_timestamps = {}
            
            print(f"✅ FAST YOLOv8 model loaded: {model_path}")
            
        except Exception as e:
            print(f"❌ Error loading model {model_path}: {e}")
            self.model = YOLO('yolov8n.pt')
            self.model.to(self.device)
    
    def fast_detect_objects(self, frame):
        """Ultra-fast detection method that processes EVERY frame efficiently"""
        self.frame_count += 1
        
        try:
            if frame is None or frame.size == 0:
                return [], 0, self.total_vehicles_counted
            
            # Fast resize to consistent size for better performance
            if frame.shape[1] != self.processing_size[0] or frame.shape[0] != self.processing_size[1]:
                processing_frame = cv2.resize(frame, self.processing_size)
            else:
                processing_frame = frame
            
            # Run YOLOv8 tracking with optimized parameters
            results = self.model.track(
                processing_frame, 
                persist=True, 
                classes=self.vehicle_classes, 
                verbose=False,
                conf=self.conf_threshold,
                iou=self.iou_threshold,
                imgsz=640,
                half=True if self.device == 'cuda' else False,
                tracker="bytetrack.yaml",
                augment=False,
            )
            
            detections = []
            current_track_ids = set()
            current_time = time.time()
            
            if results and len(results) > 0:
                result = results[0]
                
                if result.boxes is not None and len(result.boxes) > 0:
                    boxes = result.boxes.xyxy.cpu().numpy()
                    confidences = result.boxes.conf.cpu().numpy()
                    class_ids = result.boxes.cls.cpu().numpy().astype(int)
                    
                    if result.boxes.id is not None:
                        track_ids = result.boxes.id.cpu().numpy().astype(int)
                    else:
                        track_ids = np.arange(len(boxes))
                    
                    for i, (box, track_id, confidence, class_id) in enumerate(zip(boxes, track_ids, confidences, class_ids)):
                        if confidence > self.conf_threshold:
                            x1, y1, x2, y2 = box
                            
                            # Scale coordinates back to original frame
                            if processing_frame.shape != frame.shape:
                                scale_x = frame.shape[1] / processing_frame.shape[1]
                                scale_y = frame.shape[0] / processing_frame.shape[0]
                                x1, x2 = x1 * scale_x, x2 * scale_x
                                y1, y2 = y1 * scale_y, y2 * scale_y
                            
                            w, h = x2 - x1, y2 - y1
                            
                            detections.append({
                                'track_id': int(track_id),
                                'class_id': int(class_id),
                                'class_name': self.model.names[class_id],
                                'confidence': float(confidence),
                                'bbox': [float(x1), float(y1), float(w), float(h)]
                            })
                            
                            current_track_ids.add(int(track_id))
                            
                            # Count unique objects (never decrease total)
                            if track_id not in self.counted_objects:
                                self.counted_objects.add(track_id)
                                self.total_vehicles_counted += 1
                                self.vehicle_timestamps[track_id] = current_time
                    
                    self.current_count = len(current_track_ids)
                    self.last_track_ids = current_track_ids
            
            # Update vehicles per minute calculation
            self._update_vehicles_per_minute(current_time)
                
            return detections, self.current_count, self.total_vehicles_counted
            
        except Exception as e:
            print(f"❌ Error in fast object detection: {e}")
            # Return last known values on error
            return [], self.current_count, self.total_vehicles_counted
    
    def detect_objects(self, frame):
        """Main detection method - uses fast detection"""
        return self.fast_detect_objects(frame)
    
    def _update_vehicles_per_minute(self, current_time):
        """Accurate vehicles per minute calculation"""
        if not hasattr(self, 'minute_vehicle_counts'):
            self.minute_vehicle_counts = []
            self.last_minute_update = current_time
        
        # Store vehicle count every second for minute averaging
        time_diff = current_time - self.last_minute_update
        
        if time_diff >= 1.0:
            self.minute_vehicle_counts.append({
                'timestamp': current_time,
                'count': self.current_count
            })
            self.last_minute_update = current_time
            
            # Keep only data from last 3 minutes
            three_minutes_ago = current_time - 180
            self.minute_vehicle_counts = [
                data for data in self.minute_vehicle_counts 
                if data['timestamp'] >= three_minutes_ago
            ]
        
        # Calculate vehicles per minute (proper average)
        if len(self.minute_vehicle_counts) > 0:
            # Use weighted average based on recency
            total_weight = 0
            weighted_sum = 0
            
            for data in self.minute_vehicle_counts:
                # More recent data has higher weight
                recency = 1.0 - ((current_time - data['timestamp']) / 180.0)
                weight = max(0.1, recency)
                weighted_sum += data['count'] * weight
                total_weight += weight
            
            if total_weight > 0:
                weighted_avg = weighted_sum / total_weight
                self.vehicles_per_minute = int(weighted_avg * 60)
            else:
                self.vehicles_per_minute = self.current_count * 2
        else:
            # Fallback calculation
            self.vehicles_per_minute = self.current_count * 2
    
    def get_current_count(self):
        """Get current object count (visible in current frame)"""
        return self.current_count
    
    def get_total_vehicles(self):
        """Get total vehicles counted (unique count - never decreases)"""
        return self.total_vehicles_counted
    
    def get_vehicles_per_minute(self):
        """Get vehicles per minute rate"""
        return self.vehicles_per_minute
    
    def simulate_detection(self):
        """Realistic simulation for testing"""
        self.frame_count += 1
        
        # Realistic traffic patterns
        time_factor = (self.frame_count % 300) / 300.0
        
        # Peak hours simulation
        if 100 < (self.frame_count % 300) < 200:  # Peak traffic
            base_traffic = random.randint(4, 8)
            new_vehicle_chance = 0.3
        else:  # Normal traffic
            base_traffic = random.randint(2, 5)
            new_vehicle_chance = 0.15
        
        # Simulate new vehicles appearing
        new_vehicles = 0
        for i in range(3):
            if random.random() < new_vehicle_chance:
                new_vehicles += 1
        
        # Add new vehicles to total count
        for i in range(new_vehicles):
            track_id = self.frame_count * 100 + i
            if track_id not in self.counted_objects:
                self.counted_objects.add(track_id)
                self.total_vehicles_counted += 1
        
        # Current count varies realistically
        variation = random.randint(-1, 2)
        self.current_count = max(1, base_traffic + variation)
        
        # Update analytics
        current_time = time.time()
        self._update_vehicles_per_minute(current_time)
        
        # Create simulated detections
        detections = []
        for i in range(self.current_count):
            detections.append({
                'track_id': i + self.frame_count * 10,
                'class_id': random.choice([2, 3, 5, 7]),
                'class_name': random.choice(['car', 'motorcycle', 'bus', 'truck']),
                'confidence': random.uniform(0.6, 0.9),
                'bbox': [random.uniform(0, 600), random.uniform(0, 400), 
                        random.uniform(50, 100), random.uniform(30, 60)]
            })
        
        return detections, self.current_count, self.total_vehicles_counted

    def reset_counter(self):
        """Reset counters for testing"""
        self.counted_objects.clear()
        self.total_vehicles_counted = 0
        self.current_count = 0
        self.frame_count = 0
        self.last_track_ids.clear()
        self.last_reset_time = time.time()
        self.minute_vehicle_counts.clear()
        self.vehicles_per_minute = 0
        self.vehicle_timestamps.clear()
        print("🔄 Object tracker counters reset")