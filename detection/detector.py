from libreyolo import LibreYOLO

class ObjDetector:
    def __init__(self, model_path='LibreYOLO9t.pt', confidence=0.5):
        self.model=LibreYOLO(model_path)
        self.confidence = confidence

    def detect(self, frame):
        result = self.model(frame, conf=self.confidence)
        detected_objects=[]
        for box in result.boxes:
            class_id = int(box.cls)
            confidence = float(box.conf)
            x1, y1, x2, y2 = map(int, box.xyxy.tolist())
            detected_objects.append({
                'class_id': class_id,
                'class_name': result.names[class_id],
                'confidence': confidence,
                'bbox': (x1, y1, x2, y2)
            })
        return detected_objects
