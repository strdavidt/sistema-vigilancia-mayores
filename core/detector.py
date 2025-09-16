from ultralytics import YOLO
import cv2
import time
from core.eventos import EventDetector
from app import bd_config  # Asegura la inicialización de Firebase, DB, etc.
from core.notificaciones import send_push_notification


class VideoAnalyzer:
    def __init__(self, source=0, user_token=None):
        self.model = YOLO("yolov8n.pt")
        self.source = source
        self.event_detector = EventDetector()
        self.active_events = []  # Eventos activos recientes
        self.user_token = user_token

    def start_detection(self):
        cap = cv2.VideoCapture(self.source)

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            results = self.model(frame)
            boxes = results[0].boxes

            person_mask = boxes.cls == 0  # Solo personas (clase 0)
            person_boxes = boxes[person_mask]
            results[0].boxes = person_boxes

            annotated_frame = results[0].plot()
            new_events = self.event_detector.detect_events([results[0]])
            current_time = time.time()

            for event in new_events:
                if not any(e["type"] == event["type"] for e in self.active_events):
                    self.active_events.append({
                        "type": event["type"],
                        "timestamp": current_time
                    })

                    if self.user_token:
                        if event["type"] == "fall":
                            send_push_notification(
                                token=self.user_token,
                                title="Alerta de Caída",
                                body="Se ha detectado una posible caída.",
                                extra_data={
                                    "type": "fall",
                                    "route": "alert_screen"
                                }
                            )
                            print("✅ Notificación de caída enviada.")
                        elif event["type"] == "exit":
                            send_push_notification(
                                token=self.user_token,
                                title="Persona ausente",
                                body="La persona ha salido del área de monitoreo.",
                                extra_data={
                                    "type": "exit",
                                    "route": "alert_screen"
                                }
                            )
                            print("✅ Notificación de salida enviada.")

            # Filtra eventos antiguos (3s)
            self.active_events = [
                e for e in self.active_events if current_time - e["timestamp"] < 3
            ]

            # Mostrar eventos en pantalla
            y_offset = 30
            for e in self.active_events:
                if e["type"] == "fall":
                    text = "CAIDA DETECTADA"
                    color = (0, 0, 255)
                elif e["type"] == "exit":
                    text = "LA PERSONA SALIO DE LA VISTA"
                    color = (0, 165, 255)
                else:
                    continue

                cv2.putText(annotated_frame, text, (10, y_offset),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
                y_offset += 40

            cv2.imshow("Monitoreo", annotated_frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()