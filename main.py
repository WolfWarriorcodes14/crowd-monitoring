import cv2
import numpy as np
import torch
from ultralytics import YOLO


def detect_pedestrians_heatmap():
    cap = cv2.VideoCapture("crowdsamplescaled.mp4")  # Open webcam
    cap.set(3, 800)  # Width
    cap.set(4, 600)  # Height

    device = "cuda" if torch.cuda.is_available() else "cpu"  # Use GPU if available
    print(f"Using device: {device}")

    model = YOLO("yolov8x.pt").to(device)  # Load YOLOv8 model onto GPU

    # Initialize heatmap
    isTrue, frame = cap.read()
    frame_height, frame_width, _ = frame.shape
    heatmap = np.zeros((frame_height, frame_width), dtype=np.float32)

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to capture frame")
            break

        # Run YOLO model on GPU
        results = model.predict(
            frame, conf=0.25, classes=[0], device=device, verbose=False
        )
        boxes = results[0].boxes.xyxy.cpu().numpy()

        # Decay heatmap to create a smooth fading effect
        heatmap *= 0.9  # Lower value = faster fade, higher = slower memory fade

        # Increase heatmap intensity in detected areas
        for box in boxes:
            xmin, ymin, xmax, ymax = map(int, box)
            heatmap[ymin:ymax, xmin:xmax] += 5  # Increase effect

        # **🔥 Heatmap Processing 🔥**
        # Apply Gaussian blur to smooth the heatmap
        heatmap_blurred = cv2.GaussianBlur(heatmap, (35, 35), 0)

        # Normalize heatmap values to 0-255
        heatmap_norm = cv2.normalize(
            heatmap_blurred, None, 0, 255, cv2.NORM_MINMAX
        ).astype(np.uint8)

        # Apply COLORMAP_JET for smooth color transitions
        heatmap_colored = cv2.applyColorMap(heatmap_norm, cv2.COLORMAP_JET)

        # Blend heatmap over the original frame
        final_output = cv2.addWeighted(frame, 0.6, heatmap_colored, 0.4, 0)

        # Show the video with real-time heatmap
        cv2.imshow("Crowd Heatmap", final_output)

        if cv2.waitKey(1) & 0xFF == ord("q"):  # Press 'q' to exit
            break

    cap.release()
    cv2.destroyAllWindows()


detect_pedestrians_heatmap()
