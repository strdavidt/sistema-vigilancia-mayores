import time
from datetime import datetime

class EventDetector:
    def __init__(self):
        self.last_positions = {}
        self.fall_timers = {}
        self.disappear_timers = {}

    def detect_events(self, results):
        events = []
        current_ids = []

        for i, (person, conf) in enumerate(zip(results[0].boxes.xyxy, results[0].boxes.conf)):
            if conf < 0.5:
                continue

            x1, y1, x2, y2 = person[:4]
            w = x2 - x1
            h = y2 - y1
            aspect_ratio = w / h
            image_height = results[0].orig_shape[0]

            person_id = f"p{i}"
            center_y = (y1 + y2) / 2
            current_ids.append(person_id)

            start_time = self.fall_timers.get(person_id, time.time())
            elapsed = time.time() - start_time

            # 1. Caída horizontal (aspect ratio alto)
            fall_horizontal = aspect_ratio > 1.3

            # 2. Caída frontal o hacia la cámara (persona se ve muy pequeña en altura y baja en la imagen)
            fall_frontal = h < 0.3 * image_height and center_y > 0.6 * image_height

            if fall_horizontal or fall_frontal:
                if elapsed > 2:
                    events.append({
                        "type": "fall",
                        "id": person_id,
                        "center_y": center_y
                    })
                self.fall_timers[person_id] = start_time
            else:
                self.fall_timers.pop(person_id, None)

            self.last_positions[person_id] = (x1, y1, x2, y2)

        now = datetime.now()
        hour = now.hour

        for person_id in list(self.last_positions.keys()):
            if person_id not in current_ids:
                if 7 <= hour < 21:
                    if person_id not in self.disappear_timers:
                        self.disappear_timers[person_id] = time.time()
                    else:
                        elapsed = time.time() - self.disappear_timers[person_id]
                        if elapsed > 1200:
                            events.append({
                                "type": "exit",
                                "id": person_id
                            })
                            self.last_positions.pop(person_id, None)
                            self.disappear_timers.pop(person_id, None)
                            self.fall_timers.pop(person_id, None)
                else:
                    self.disappear_timers.pop(person_id, None)
            else:
                self.disappear_timers.pop(person_id, None)

        return events
