from ultralytics import YOLO

VEHICLE_CLASSES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}

class VehicleDetector:
    def __init__(self, model_path="models/yolo11l.pt"):
        self.model = YOLO(model_path)

    def detect(self,large_frame):
        return self.model(
            large_frame,
            classes=list(VEHICLE_CLASSES.keys()),
            verbose=False,
            conf=0.05,
            imgsz=1280,
            device=0
        )[0]