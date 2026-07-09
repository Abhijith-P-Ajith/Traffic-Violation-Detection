import numpy as np
import cv2
from collections import defaultdict

class SpeedEstimator:
    def __init__(self, M, pixels_per_meter, fps,
                 frame_h=720, frame_w=1280,
                 line_a_ratio=0.40, line_b_ratio=0.65):
        self.M           = M
        self.ppm         = pixels_per_meter
        self.fps         = fps
        self.frame_w     = frame_w
        self.frame_h     = frame_h
        self.cross_times = defaultdict(dict)
        self.speeds      = {}

        self.line_a_y = int(frame_h * line_a_ratio)
        self.line_b_y = int(frame_h * line_b_ratio)

        pt_a = cv2.perspectiveTransform(
            np.float32([[[frame_w // 2, self.line_a_y]]]), M)[0][0]
        pt_b = cv2.perspectiveTransform(
            np.float32([[[frame_w // 2, self.line_b_y]]]), M)[0][0]
        self.real_dist_m = np.linalg.norm(pt_b - pt_a) / pixels_per_meter
        print(f"[SpeedEstimator] Tripwire gap = {self.real_dist_m:.2f} m")

    def update(self, track_id, cx, cy, frame_idx):
        if cy >= self.line_a_y and "A" not in self.cross_times[track_id]:
            self.cross_times[track_id]["A"] = frame_idx
        if (cy >= self.line_b_y
                and "A" in self.cross_times[track_id]
                and "B" not in self.cross_times[track_id]):
            self.cross_times[track_id]["B"] = frame_idx
            dt = (frame_idx - self.cross_times[track_id]["A"]) / self.fps
            if dt > 0:
                self.speeds[track_id] = round(
                    (self.real_dist_m / dt) * 3.6, 1)

    def get_speed(self, track_id):
        return self.speeds.get(track_id, None)

    def draw_lines(self, frame):
        cv2.line(frame, (0, self.line_a_y),
                 (self.frame_w, self.line_a_y), (0, 220, 120), 2)
        cv2.line(frame, (0, self.line_b_y),
                 (self.frame_w, self.line_b_y), (160, 100, 255), 2)
        cv2.putText(frame, "Line A", (10, self.line_a_y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 220, 120), 2)
        cv2.putText(frame, "Line B", (10, self.line_b_y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (160, 100, 255), 2)
        return frame