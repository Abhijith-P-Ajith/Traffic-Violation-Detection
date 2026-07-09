import cv2
from ultralytics import YOLO


class HelmetDetector:

    def __init__(
        self,
        model_path="D:\\traffic_system\\models\\helmet2_v1.pt"
    ):

        self.model = YOLO(model_path)

    def check(
        self,
        frame,
        bike_box
    ):

        x1, y1, x2, y2 = map(
            int,
            bike_box
        )

        pad = 30

        x1 = max(0, x1 - pad)
        y1 = max(0, y1 - pad)
        x2 = min(frame.shape[1], x2 + pad)
        y2 = min(frame.shape[0], y2 + pad)

        crop = frame[
            y1:y2,
            x1:x2
        ]

        if crop.size == 0:

            print(
                "EMPTY HELMET CROP"
            )

            return True

        crop = cv2.resize(
            crop,
            (640, 640),
            interpolation=cv2.INTER_CUBIC
        )

        results = self.model(
            crop,
            imgsz=640,
            verbose=False,
            conf=0.20,
            device=0
        )[0]

        found_without_helmet = False
        found_with_helmet = False

        for box in results.boxes:

            label = self.model.names[
                int(box.cls[0])
            ]

            if label == "Without Helmet":

                found_without_helmet = True

            elif label == "With Helmet":

                found_with_helmet = True

        if found_without_helmet:
            print("NO HELMET")
             
            cv2.imwrite(
                f"debug_nohelmet_{x1}_{y1}.jpg",
                crop
            )

            return False

        if found_with_helmet:
            
           return True

        return True