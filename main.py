import os
import base64
import sys
import cv2
import json
import numpy as np
import supervision as sv

sys.path.insert(0, "src")

from detector import VehicleDetector
from tracker  import VehicleTracker
from speed    import SpeedEstimator
from plate    import PlateDetector
from helmet   import HelmetDetector
from ocr      import read_plate
from rules    import RuleEngine

# ── Config ────────────────────────────────────────────────────
VIDEO_IN        = "D:\\traffic_system\\input\\Highway-2.mp4"
VIDEO_OUT       = "D:\\traffic_system\\output\\result.mp4"
SPEED_LIMIT_KMH = 60

M = np.array([
    [-1.1095,    -1.9203,    935.81],
    [-0.12666,   -5.4464,   1204.6 ],
    [-0.0008514, -0.0093024,   1.0 ]
])
PIXELS_PER_METER = 10

os.makedirs("D:\\traffic_system\\output",           exist_ok=True)
os.makedirs("D:\\traffic_system\\violations\\crops", exist_ok=True)

# ── Load video ────────────────────────────────────────────────
cap          = cv2.VideoCapture(VIDEO_IN)
fps          = cap.get(cv2.CAP_PROP_FPS)
W            = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
H            = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

out = cv2.VideoWriter(
    VIDEO_OUT,
    cv2.VideoWriter_fourcc(*"mp4v"),
    fps, (W, H)
)

# ── Init modules ──────────────────────────────────────────────
detector   = VehicleDetector()
tracker    = VehicleTracker()
speed_est  = SpeedEstimator(M, PIXELS_PER_METER, fps, frame_h=H, frame_w=W)
plate_det  = PlateDetector()
helmet_det = HelmetDetector()
rules      = RuleEngine(speed_limit=SPEED_LIMIT_KMH)

# ── Process frames ────────────────────────────────────────────
frame_idx = 0
print(f"Processing {total_frames} frames at {fps} fps...")
print("-" * 50)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    original_frame = frame.copy()

    result = detector.detect(frame)
    detections = sv.Detections.from_ultralytics(result)
    detections = tracker.update(detections)

    if len(detections) == 0:
        frame = speed_est.draw_lines(frame)
        out.write(frame)
        frame_idx += 1
        continue

    vehicle_boxes = detections.xyxy
    track_ids     = detections.tracker_id
    class_ids     = detections.class_id

    plate_det.detect_and_crop(original_frame,vehicle_boxes,track_ids)

    for i, tid in enumerate(track_ids):
        if tid is None:
            continue

        cx = int((vehicle_boxes[i][0] + vehicle_boxes[i][2]) / 2)
        cy = int((vehicle_boxes[i][1] + vehicle_boxes[i][3]) / 2)

        speed_est.update(tid, cx, cy, frame_idx)
        speed = speed_est.get_speed(tid)

        has_helmet = True
        if class_ids[i] == 3:
            has_helmet = helmet_det.check(frame, vehicle_boxes[i])

        vtype     = result.names[class_ids[i]]
        violation = rules.check(tid, vtype, speed, has_helmet)

        if violation:
            vx1, vy1, vx2, vy2 = map(int, vehicle_boxes[i])
            pad = 30

            cx1 = max(0, vx1 - pad)
            cy1 = max(0, vy1 - pad)
            cx2 = min(W, vx2 + pad)
            cy2 = min(H, vy2 + pad)

            v_crop = original_frame[cy1:cy2, cx1:cx2]
            if v_crop.size > 0:
                crop_path = f"D:\\traffic_system\\violations\\crops\\offender_{int(tid)}.jpg"
                cv2.imwrite(crop_path, v_crop)
                rules.add_crop(tid, crop_path)

            crop_img = plate_det.get_crop(tid)
            if crop_img is not None:
                plate_text = read_plate(crop_img)
                plate_path = plate_det.save_crop(tid)
                rules.add_plate(tid, plate_text, plate_path)

        x1, y1, x2, y2 = map(int, vehicle_boxes[i])
        is_vio = int(tid) in rules.violations
        color  = (0, 0, 255) if is_vio else (0, 255, 0)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        spd_str = f"{float(speed):.1f} km/h" if speed else "..."
        label   = f"#{tid} {vtype} {spd_str}"
        if is_vio:
            label += " !"

        (tw, th), _ = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
        cv2.rectangle(frame,
                      (x1, y1-th-8), (x1+tw+4, y1), color, -1)
        cv2.putText(frame, label, (x1+2, y1-4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

        if is_vio:
            v = rules.violations.get(int(tid), {})
            for j, off in enumerate(v.get("offences", [])):
                cv2.putText(frame, f"! {off}",
                            (x1, y2+18+j*18),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.45, (0, 0, 255), 2)

    frame = speed_est.draw_lines(frame)
    out.write(frame)
    frame_idx += 1

    if frame_idx % 100 == 0:
        pct = (frame_idx / total_frames) * 100
        print(f"  {frame_idx}/{total_frames} ({pct:.0f}%)")

cap.release()
out.release()

# ── Save report ───────────────────────────────────────────────
report = rules.report()

def convert(obj):
    if isinstance(obj, (np.integer,)): return int(obj)
    if isinstance(obj, (np.floating,)): return round(float(obj), 1)
    if isinstance(obj, np.ndarray): return obj.tolist()

with open("violations/violations.json", "w") as f:
    json.dump(report, f, indent=2, default=convert)

print("-" * 50)
print(f"Done. {frame_idx} frames processed.")
print(f"Violations: {len(report)}")
print(json.dumps(report, indent=2, default=convert))