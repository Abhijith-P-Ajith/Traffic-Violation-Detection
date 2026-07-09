import cv2
from ultralytics import YOLO

class PlateDetector:
    def __init__(self, model_path="D:\\traffic_system\\models\\plate.pt"):
        self.model = YOLO(model_path)
        self.crops = {}
        print(f"[Plate] Classes: {self.model.names}")

    def detect_and_crop(self, frame, vehicle_boxes, track_ids):

        # Upscale frame to help detect tiny plates
        large_frame = cv2.resize(
            frame,
            None,
            fx=2,
            fy=2,
            interpolation=cv2.INTER_CUBIC
        )

        results = self.model(
            large_frame,
            verbose=False,
            conf=0.15,
            imgsz=1280,
            device=0
        )[0]

        for pb in results.boxes:

            # Coordinates from enlarged image
            px1, py1, px2, py2 = map(int, pb.xyxy[0])

            # Convert back to original frame coordinates
            px1 //= 2
            py1 //= 2
            px2 //= 2
            py2 //= 2

            for vbox, tid in zip(vehicle_boxes, track_ids):

                vx1, vy1, vx2, vy2 = map(int, vbox)

                if px1 >= vx1 and py1 >= vy1 and px2 <= vx2 and py2 <= vy2:

                    pad = 10

                    px1 = max(0, px1 - pad)
                    py1 = max(0, py1 - pad)
                    px2 = min(frame.shape[1], px2 + pad)
                    py2 = min(frame.shape[0], py2 + pad)

                    crop = frame[py1:py2, px1:px2]

                    if crop.size > 0:
                        self.crops[tid] = crop

                    break

            cv2.rectangle(
                frame,
                (px1, py1),
                (px2, py2),
                (0, 255, 255),
                2
            )

        return frame

    def save_crop(self, track_id):
        if track_id in self.crops:
            path = f"violations/crops/plate_{track_id}.jpg"
            cv2.imwrite(path, self.crops[track_id])
            return path
        return None

    def get_crop(self, track_id):
        return self.crops.get(track_id, None)