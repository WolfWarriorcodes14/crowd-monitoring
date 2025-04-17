from flask import Flask, jsonify, send_from_directory, request
import os
import cv2
import numpy as np
import torch
from ultralytics import YOLO
from collections import deque
from threading import Thread, Lock
import time
import json

app = Flask(__name__, static_folder='../frontend/build', static_url_path='/')

# Configs
MODEL_PATH = "yolov9c.pt"
MODE = "NO_FLIP"
CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600

# Globals
device = "cuda" if torch.cuda.is_available() else "cpu"
model = None
latest_heatmap = {"max": 5, "min": 0, "data": []}
AVAILABLE_CAMERAS = []
current_camera_index = None
monitoring_thread = None
thread_lock = Lock()
crowd_history = deque(maxlen=50)


def list_available_cameras(max_devices=10):
    available = []
    for index in range(max_devices):
        cap = cv2.VideoCapture(index)
        if cap.read()[0]:
            available.append(index)
        cap.release()
    return available


@app.route('/api/cameras', methods=['GET'])
def get_camera_count():
    return jsonify({"count": len(AVAILABLE_CAMERAS)})


@app.route('/api/switch_camera/<int:index>', methods=['POST'])
def switch_camera(index):
    global current_camera_index, monitoring_thread

    if index < 0 or index >= len(AVAILABLE_CAMERAS):
        return jsonify({"error": "Invalid camera index"}), 400

    def start_new_monitoring_thread():
        global monitoring_thread
        thread = Thread(target=run_crowd_monitoring, args=(index,), daemon=True)
        thread.start()
        monitoring_thread = thread

    with thread_lock:
        current_camera_index = index
        start_new_monitoring_thread()

    return jsonify({"success": True, "camera_index": index})


@app.route('/api/heatmap', methods=['GET'])
def get_heatmap():
    return jsonify(latest_heatmap)


@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        username = data.get("username")
        password = data.get("password")

        if not username or not password:
            return jsonify({"error": "Username and password required"}), 400

        users_file_path = os.path.abspath(
            os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frontend', 'data', 'users.json'))

        # LOGGING PATH FOR DEBUGGING
        print(f"🔍 Looking for users.json at: {users_file_path}")
        print(f"👤 Received login for: {username}")

        with open(users_file_path, "r") as f:
            users = json.load(f)

        if username in users and users[username] == password:
            return jsonify({"success": True, "user": username}), 200
        else:
            return jsonify({"error": "Invalid username or password"}), 401

    except Exception as e:
        print("🔥 Login error:", e)
        return jsonify({"error": "Internal server error"}), 500


def process_centers(centers, frame_height, frame_width):
    heatmap_data = []
    for x, y in centers:
        if MODE == "Y_FLIP":
            flipped_y, flipped_x = frame_height - y, x
        elif MODE == "NO_FLIP":
            flipped_y, flipped_x = y, x
        elif MODE == "XY_FLIP":
            flipped_y, flipped_x = frame_height - y, frame_width - x
        elif MODE == "X_FLIP":
            flipped_y, flipped_x = y, frame_width - x
        else:
            flipped_y, flipped_x = y, x

        flipped_x = max(0, min(frame_width, flipped_x))
        flipped_y = max(0, min(frame_height, flipped_y))
        scaled_x = int(flipped_x * (CANVAS_WIDTH / frame_width))
        scaled_y = int(flipped_y * (CANVAS_HEIGHT / frame_height))
        heatmap_data.append({"x": scaled_x, "y": scaled_y, "value": 1})

    return {"max": 5, "min": 0, "data": heatmap_data}


def run_crowd_monitoring(camera_index):
    global model, latest_heatmap

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        print(f"❌ Could not open camera {camera_index}")
        return

    if not os.path.exists(MODEL_PATH):
        print(f"❌ YOLO model not found at {MODEL_PATH}")
        return

    if model is None:
        model = YOLO(MODEL_PATH).to(device)

    print(f"🎥 Monitoring started on camera {camera_index}")

    while cap.isOpened():
        with thread_lock:
            if current_camera_index != camera_index or current_camera_index is None:
                print(f"🛑 Stopping camera {camera_index}")
                break

        ret, frame = cap.read()
        if not ret:
            break

        frame_height, frame_width = frame.shape[:2]
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = model(frame_rgb, conf=0.25, classes=[0])

        boxes = results[0].boxes.xyxy.cpu().numpy() if results and results[0].boxes is not None else np.array([])
        num_people = len(boxes)
        crowd_history.append(num_people)

        centers = [(int((x1 + x2) / 2), int((y1 + y2) / 2)) for x1, y1, x2, y2 in boxes]
        latest_heatmap = process_centers(centers, frame_height, frame_width)

        time.sleep(0.1)

    cap.release()
    cv2.destroyAllWindows()


@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_react(path):
    if path != "" and os.path.exists(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, 'index.html')


if __name__ == '__main__':
    AVAILABLE_CAMERAS = list_available_cameras()
    if AVAILABLE_CAMERAS:
        current_camera_index = 0
        Thread(target=run_crowd_monitoring, args=(0,), daemon=True).start()
    else:
        print("❌ No cameras found.")
    app.run(debug=False, port=8080)
