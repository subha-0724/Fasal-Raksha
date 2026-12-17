
from pathlib import Path
from ultralytics import YOLO


MODEL_PATH = (
    Path(__file__).parent
    / "weights"
    / "yolov8n.pt"
)

model = YOLO(str(MODEL_PATH))


# Animal classes supported by the COCO model
WILDLIFE_CLASSES = {
    "bird",
    "cat",
    "dog",
    "horse",
    "sheep",
    "cow",
    "elephant",
    "bear",
    "zebra",
    "giraffe",
}


def detect_wildlife(image_path: str):
    results = model.predict(
        source=image_path,
        conf=0.40,
        verbose=False
    )

    detections = []

    for result in results:
        for box in result.boxes:
            class_id = int(box.cls[0])
            label = model.names[class_id]
            confidence = float(box.conf[0])

            if label in WILDLIFE_CLASSES:
                detections.append({
                  "label": label,
                  "confidence": round(confidence, 4),
                  "bounding_box": {
                        "x1": round(float(box.xyxy[0][0]), 2),
                        "y1": round(float(box.xyxy[0][1]), 2),
                        "x2": round(float(box.xyxy[0][2]), 2),
                        "y2": round(float(box.xyxy[0][3]), 2)
                  }
                })

    return detections

def analyze_wildlife_image(image_path: str):
    detections = detect_wildlife(image_path)

    return {
        "image": Path(image_path).name,
        "wildlife_detected": len(detections) > 0,
        "total_detections": len(detections),
        "detections": detections
    }
