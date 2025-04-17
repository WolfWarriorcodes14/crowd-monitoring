import cv2
import numpy as np
import torch
import time
import json
import os
from ultralytics import YOLO
from collections import deque


class CrowdMonitoringApp:
    def __init__(self, video_path="tester.mp4", model_path="yolov9c.pt", json_file="heatmap_data.json",
                 orientation="default"):
        self.cap = cv2.VideoCapture(video_path)
        if not self.cap.isOpened():
            print(f"❌ Error: Could not open video file: {video_path}")
            return

        if not os.path.exists(model_path):
            print(f"❌ Error: YOLO model file '{model_path}' not found!")
            return

        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = YOLO(model_path).to(self.device)
        self.json_file = json_file
        self.crowd_history = deque(maxlen=50)
        self.orientation = orientation  # Set orientation here: "default", "flipped_horizontally", "flipped_vertically", "rotated_180"

    def save_heatmap_json(self, centers):
        """Save pedestrian center points in JSON format for heatmap.js with different orientations."""
        frame_width = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        frame_height = self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)

        if self.orientation == "default":
            heatmap_data = [{"x": int(x), "y": int(y), "value": 1} for x, y in centers]
        elif self.orientation == "flipped_horizontally":
            heatmap_data = [{"x": int(frame_width - x), "y": int(y), "value": 1} for x, y in centers]
        elif self.orientation == "flipped_vertically":
            heatmap_data = [{"x": int(x), "y": int(frame_height - y), "value": 1} for x, y in centers]
        elif self.orientation == "rotated_180":
            heatmap_data = [{"x": int(frame_width - x), "y": int(frame_height - y), "value": 1} for x, y in centers]
        else:
            print("⚠️ Invalid orientation! Using default.")
            heatmap_data = [{"x": int(x), "y": int(y), "value": 1} for x, y in centers]

        with open(self.json_file, "w") as f:
            json.dump({"data": heatmap_data}, f)

    def update(self):
        while self.cap.isOpened():
            start_time = time.time()

            ret, frame = self.cap.read()
            if not ret:
                print("⚠️ Video ended or error reading frame.")
                break

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.model(frame_rgb, conf=0.25, classes=[0])

            boxes = results[0].boxes.xyxy.cpu().numpy() if results and results[0].boxes is not None else np.array([])
            num_people = len(boxes)
            self.crowd_history.append(num_people)

            predicted_size = int(np.mean(list(self.crowd_history)[-3:])) if len(self.crowd_history) >= 3 else num_people
            print(f"👥 Current Count: {num_people}, 📈 Predicted: {predicted_size}")

            centers = np.array([(int((x1 + x2) / 2), int((y1 + y2) / 2)) for x1, y1, x2, y2 in boxes])

            # Save live heatmap JSON with the chosen orientation
            self.save_heatmap_json(centers)

            # Draw detected pedestrians
            for center in centers:
                cv2.circle(frame, center, 5, (0, 255, 0), -1)

            # Display frame with detections
            cv2.imshow("Crowd Monitoring (Live JSON)", frame)

            elapsed_time = time.time() - start_time
            delay = max(0, 0.1 - elapsed_time)  # Control frame rate (~10 FPS)
            time.sleep(delay)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                print("🛑 Exiting program...")
                break

        self.cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    app = CrowdMonitoringApp(
        orientation="default")  # Change to "flipped_horizontally", "flipped_vertically", or "rotated_180"
    app.update()
