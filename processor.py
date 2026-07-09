import os
import sys
import cv2
import subprocess
import json
import numpy as np
import supervision as sv

sys.path.insert(0, "src")

from detector import VehicleDetector
from tracker import VehicleTracker
from speed import SpeedEstimator
from plate import PlateDetector
from helmet import HelmetDetector
from ocr import read_plate
from rules import RuleEngine

SPEED_LIMIT_KMH = 60


def convert(obj):
    if isinstance(obj, (np.integer,)):
        return int(obj)

    if isinstance(obj, (np.floating,)):
        return round(float(obj), 1)

    if isinstance(obj, np.ndarray):
        return obj.tolist()


def process_video(VIDEO_IN, VIDEO_OUT):

    M = np.array([
        [-1.1095,    -1.9203,    935.81],
        [-0.12666,   -5.4464,   1204.6],
        [-0.0008514, -0.0093024,   1.0]
    ])

    PIXELS_PER_METER = 10

    os.makedirs(
        "D:\\traffic_system\\output",
        exist_ok=True
    )

    os.makedirs(
        "D:\\traffic_system\\violations\\crops",
        exist_ok=True
    )

    # Load video
    cap = cv2.VideoCapture(VIDEO_IN)

    fps = cap.get(cv2.CAP_PROP_FPS)

    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    total_frames = int(
        cap.get(cv2.CAP_PROP_FRAME_COUNT)
    )

    out = cv2.VideoWriter(
        VIDEO_OUT,
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (W, H)
    )

    # Init modules
    detector = VehicleDetector()

    tracker = VehicleTracker()

    speed_est = SpeedEstimator(
        M,
        PIXELS_PER_METER,
        fps,
        frame_h=H,
        frame_w=W
    )

    plate_det = PlateDetector()

    helmet_det = HelmetDetector()

    rules = RuleEngine(
        speed_limit=SPEED_LIMIT_KMH
    )

    best_crops = {}
    helmet_violation_positions = []
    
    # Process frames
    frame_idx = 0

    print(
        f"Processing {total_frames} frames at {fps} fps..."
    )

    print("-" * 50)

    while cap.isOpened():

        ret, frame = cap.read()

        if not ret:
            break

        original_frame = frame.copy()

        result = detector.detect(frame)

        detections = sv.Detections.from_ultralytics(
            result
        )

        detections = tracker.update(
            detections
        )

        if len(detections) == 0:

            frame = speed_est.draw_lines(frame)

            out.write(frame)

            frame_idx += 1

            continue

        vehicle_boxes = detections.xyxy
        track_ids = detections.tracker_id
        
        if frame_idx % 100 == 0:
            print("Track IDs:", track_ids)
            
        
        class_ids = detections.class_id

        plate_det.detect_and_crop(
            original_frame,
            vehicle_boxes,
            track_ids
        )

        for i, tid in enumerate(track_ids):
            if int(tid) in rules.violations:
                continue

            if tid is None:
               continue
            cx = int(
                (vehicle_boxes[i][0] +
                 vehicle_boxes[i][2]) / 2
            )

            cy = int(
                (vehicle_boxes[i][1] +
                 vehicle_boxes[i][3]) / 2
            )

            speed_est.update(
                tid,
                cx,
                cy,
                frame_idx
            )

            speed = speed_est.get_speed(tid)
            vx1, vy1, vx2, vy2 = map(
                int,
                vehicle_boxes[i]
            )

            crop_area = (
                (vx2 - vx1) *
                (vy2 - vy1)
            )

            vehicle_crop = original_frame[
                vy1:vy2,
                vx1:vx2
            ]
            if vehicle_crop.size > 0:

                if (
                    tid not in best_crops
                    or
                    crop_area >
                    best_crops[tid]["area"]
                ):

                    best_crops[tid] = {
                    "area": crop_area,
                    "crop": vehicle_crop.copy()
                }

            has_helmet = True

            if class_ids[i] == 3:
                
                has_helmet = helmet_det.check(
                    original_frame ,
                    vehicle_boxes[i]
                )
               
            vtype = result.names[class_ids[i]]
            if class_ids[i] == 3 and not has_helmet:

                duplicate = False

                for px, py in helmet_violation_positions:

                    if abs(cx - px) < 100 and abs(cy - py) < 100:
                        duplicate = True
                        break

                if duplicate:
                    continue

                helmet_violation_positions.append((cx, cy))

            violation = rules.check(
                tid,
                vtype,
                speed,
                has_helmet
            )

            if violation:
                
                print(
                    f"VIOLATION -> ID:{tid} "
                    f"BOX:{vehicle_boxes[i]}"
                )

                vx1, vy1, vx2, vy2 = map(
                    int,
                    vehicle_boxes[i]
                )

                pad = 30

                cx1 = max(0, vx1 - pad)
                cy1 = max(0, vy1 - pad)
                cx2 = min(W, vx2 + pad)
                cy2 = min(H, vy2 + pad)

                if (
                    tid in best_crops
                    and
                    rules.violations[int(tid)]["crop_path"] is None
                ):

                    crop_path = (
                        "D:\\traffic_system\\violations\\crops\\"
                        f"offender_{int(tid)}.jpg"
                    )

                    cv2.imwrite(
                        crop_path,
                        best_crops[tid]["crop"]
                    )

                    rules.add_crop(
                        tid,
                        crop_path
                    )
                crop_img = plate_det.get_crop(
                    tid
                )

                if crop_img is not None:

                    plate_text = read_plate(
                        crop_img
                    )

                    plate_path = plate_det.save_crop(
                        tid
                    )

                    rules.add_plate(
                        tid,
                        plate_text,
                        plate_path
                    )

            x1, y1, x2, y2 = map(
                int,
                vehicle_boxes[i]
            )

            is_vio = int(tid) in rules.violations

            color = (
                (0, 0, 255)
                if is_vio
                else (0, 255, 0)
            )

            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                color,
                2
            )
            speed_text = (
               f"{speed:.1f} km/h"
               if speed is not None
               else "Calculating..."
            )

            if is_vio:

                label = (
                    f"#{tid} {vtype} VIOLATION"
                )

            else:

                label = (
                    f"#{tid} {vtype} {speed_text}"
                )

            cv2.putText(
                frame,
                label,
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )

        frame = speed_est.draw_lines(frame)

        out.write(frame)

        frame_idx += 1

        if frame_idx % 100 == 0:

            pct = (
                frame_idx /
                total_frames
            ) * 100

            print(
                f"{frame_idx}/{total_frames} "
                f"({pct:.0f}%)"
            )

    cap.release()
    out.release()
    print("Converting video to H264...")

    subprocess.run([
        "ffmpeg",
        "-y",
        "-i",
        VIDEO_OUT,
        "-vcodec",
        "libx264",
        "-acodec",
        "aac",
        "-loglevel",
        "quiet",
        "output/result_h264.mp4"
    ])

    print("Conversion complete.")

    report = rules.report()

    with open(
        "violations/violations.json",
        "w"
    ) as f:

        json.dump(
            report,
            f,
            indent=2,
            default=convert
        )

    print("-" * 50)

    print(
        f"Done. {frame_idx} frames processed."
    )

    print(
        f"Violations: {len(report)}"
    )

    return report