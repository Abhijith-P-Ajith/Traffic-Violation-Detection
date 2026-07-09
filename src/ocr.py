import easyocr
import cv2

reader = easyocr.Reader(["en"], gpu=True)

def read_plate(image):
    if image is None or image.size == 0:
        return None
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    gray = cv2.resize(
        gray,
        None,
        fx=2,
        fy=2,
        interpolation=cv2.INTER_CUBIC
    )

    results = reader.readtext(
        gray,
        detail=0,
        paragraph=True
    )
    if results:
        return " ".join(results).upper().replace(" ", "")
    return None