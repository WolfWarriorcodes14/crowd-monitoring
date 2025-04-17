import cv2
import numpy as np
import torch
from ultralytics import YOLO
from sklearn.cluster import DBSCAN
from flask import *

def initialize_video_capture(video_path, width=800, height=600):
    """Initialize video capture and set resolution."""
    cap = cv2.VideoCapture(video_path)
    cap.set(3, width)
    cap.set(4, height)
    return cap


def initialize_heatmap(frame):
    """Initialize a heatmap with the same dimensions as the frame."""
    return np.zeros(frame.shape[:2], dtype=np.float32)


def load_yolo_model(device):
    """Load YOLOv8 model onto the specified device (CPU or GPU)."""
    model = YOLO("yolov8x.pt").to(device)
    print(f"Using device: {device}")
    return model


def detect_pedestrians(frame, model, conf_threshold=0.5):
    """Detect pedestrians in the frame using YOLOv8."""
    results = model.predict(frame, conf=conf_threshold, classes=[0], verbose=False)
    boxes = results[0].boxes.xyxy.cpu().numpy()
    confidences = results[0].boxes.conf.cpu().numpy()
    return boxes, confidences


def get_pedestrian_centers(boxes):
    """Extract the centers of detected pedestrian bounding boxes."""
    return np.array([[(xmin + xmax) // 2, (ymin + ymax) // 2] for xmin, ymin, xmax, ymax in boxes.astype(int)])


def cluster_pedestrians(centers, eps=75, min_samples=2):
    """Cluster pedestrians using DBSCAN."""
    return DBSCAN(eps=eps, min_samples=min_samples).fit(centers).labels_ if len(centers) > 0 else np.array([])


def update_heatmap(heatmap, centers, labels, decay_factor=0.98, base_intensity=5, radius=40, min_cluster_size=3):
    """Update the heatmap based on pedestrian clusters with natural fading."""
    # Decay the heatmap to create a fading effect
    heatmap *= decay_factor

    # Add heat to clusters
    for cluster_id in np.unique(labels):
        if cluster_id == -1:  # Skip noise points
            continue
        cluster_centers = centers[labels == cluster_id]
        if len(cluster_centers) >= min_cluster_size:
            # Calculate the mean center of the cluster
            mean_center = np.mean(cluster_centers, axis=0).astype(int)
            # Adjust intensity based on cluster size
            intensity = base_intensity * len(cluster_centers)
            # Add heat to the heatmap around the mean center
            cv2.circle(heatmap, tuple(mean_center), radius, intensity, -1)

    # Ensure the heatmap doesn't drop to zero instantly
    heatmap[heatmap < 0.1] = 0  # Set very small values to 0 to avoid noise
    return heatmap


def process_heatmap(heatmap, blur_kernel=(75, 75), blur_passes=3):
    """Process the heatmap with multiple Gaussian blur passes for smoother transitions."""
    heatmap_blurred = heatmap.copy()
    for _ in range(blur_passes):
        heatmap_blurred = cv2.GaussianBlur(heatmap_blurred, blur_kernel, 0)
    # Normalize heatmap values to 0-255
    heatmap_norm = cv2.normalize(heatmap_blurred, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    # Apply a custom color map for smoother transitions
    return cv2.applyColorMap(heatmap_norm, cv2.COLORMAP_JET)


def create_heatmap_only_window(heatmap_colored, frame):
    """Create a black background with only the heatmap displayed."""
    return cv2.addWeighted(np.zeros_like(frame), 0.6, heatmap_colored, 0.4, 0)


class ClusterCircle:
    """Class to store and manage cluster circles."""

    def __init__(self, centroid, radius, persistence=10):
        self.centroid = centroid
        self.radius = radius
        self.persistence = persistence  # Number of frames to persist after cluster is gone
        self.frames_since_last_update = 0

    def update(self, new_centroid, new_radius):
        """Update the circle with new centroid and radius."""
        self.centroid = new_centroid
        self.radius = new_radius
        self.frames_since_last_update = 0  # Reset persistence counter

    def decay(self):
        """Decay the circle's persistence."""
        self.frames_since_last_update += 1

    def should_remove(self):
        """Check if the circle should be removed."""
        return self.frames_since_last_update >= self.persistence


def draw_cluster_circles(frame, active_clusters):
    """Draw circles around clusters based on their spread."""
    for cluster in active_clusters:
        centroid = tuple(map(int, cluster.centroid))
        radius = int(cluster.radius)
        # Draw the circle around the cluster
        cv2.circle(frame, centroid, radius, (255, 255, 0), 2)  # Cyan circle


def update_cluster_circles(active_clusters, centers, labels, max_persistence=30):
    """Update the list of active cluster circles."""
    # Update existing clusters
    updated_clusters = []
    for cluster in active_clusters:
        cluster.decay()
        if not cluster.should_remove():
            updated_clusters.append(cluster)

    # Add new clusters
    for cluster_id in np.unique(labels):
        if cluster_id == -1:  # Skip noise points
            continue
        cluster_centers = centers[labels == cluster_id]
        if len(cluster_centers) >= 3:  # Need at least 3 points to define a cluster
            # Calculate the centroid of the cluster
            centroid = np.mean(cluster_centers, axis=0)
            # Calculate the radius as the maximum distance from the centroid to any point in the cluster
            radius = np.max(np.linalg.norm(cluster_centers - centroid, axis=1))
            # Check if this cluster already exists
            existing_cluster = None
            for cluster in updated_clusters:
                if np.linalg.norm(cluster.centroid - centroid) < 50:  # Threshold for matching clusters
                    existing_cluster = cluster
                    break
            if existing_cluster:
                existing_cluster.update(centroid, radius)
            else:
                updated_clusters.append(ClusterCircle(centroid, radius, persistence=max_persistence))

    return updated_clusters


def display_windows(frame, heatmap_colored, heatmap_only, boxes, active_clusters, centers):
    """Display the original frame with heatmap overlay and the heatmap-only window."""
    for i, (xmin, ymin, xmax, ymax) in enumerate(boxes.astype(int)):
        cv2.rectangle(frame, (xmin, ymin), (xmax, ymax), (0, 255, 0), 2)  # Draw bounding box
        cv2.circle(frame, tuple(centers[i]), 5, (0, 0, 255), -1)  # Draw center point
    # Draw circles around clusters
    draw_cluster_circles(frame, active_clusters)
    # Blend heatmap over the original frame
    final_output = cv2.addWeighted(frame, 0.6, heatmap_colored, 0.4, 0)
    cv2.imshow("Crowd Heatmap Overlay", final_output)
    cv2.imshow("Heatmap Only", heatmap_only)


def detect_pedestrians_heatmap():
    """Main function for pedestrian detection and heatmap visualization."""
    cap = initialize_video_capture("tester.mp4")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_yolo_model(device)
    ret, frame = cap.read()
    heatmap = initialize_heatmap(frame)
    active_clusters = []  # List to store active cluster circles

    while ret:
        boxes, _ = detect_pedestrians(frame, model)
        centers = get_pedestrian_centers(boxes)
        labels = cluster_pedestrians(centers, eps=50, min_samples=2)
        heatmap = update_heatmap(heatmap, centers, labels, decay_factor=0.98, radius=50, min_cluster_size=3)
        heatmap_colored = process_heatmap(heatmap, blur_kernel=(75, 75), blur_passes=3)
        heatmap_only = create_heatmap_only_window(heatmap_colored, frame)
        # Update and draw cluster circles
        active_clusters = update_cluster_circles(active_clusters, centers, labels, max_persistence=10)
        display_windows(frame, heatmap_colored, heatmap_only, boxes, active_clusters, centers)
        if cv2.waitKey(1) & 0xFF == ord("q"):  # Exit on 'q' key press
            break
        ret, frame = cap.read()

    cap.release()
    cv2.destroyAllWindows()


detect_pedestrians_heatmap()
