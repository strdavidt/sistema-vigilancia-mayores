import cv2
from ultralytics import YOLO
import mediapipe as mp
import numpy as np
import time

# --- CONFIGURACIÓN ---
video_source = "https://www.shutterstock.com/shutterstock/videos/3394135869/preview/stock-footage-asian-caregiver-helping-senior-male-from-falling-on-the-ground-at-home-elderly-older-patient.webm"

# Cargar el modelo YOLOv8
model = YOLO('yolov8s.pt')
PERSON_CLASS_ID = 0

# Inicializar MediaPipe Pose
mp_pose = mp.solutions.pose
pose = mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)
mp_drawing = mp.solutions.drawing_utils

# --- PARÁMETROS DE DETECCIÓN DE CAÍDAS ---
# Umbral de velocidad vertical (cambio en 'y' por fotograma). Ajustable.
VELOCITY_THRESHOLD = 7.0 
# Tiempo en segundos que una persona debe estar en el suelo para confirmar una caída.
TIME_ON_GROUND_THRESHOLD = 1.5

# Diccionario para almacenar el estado de cada persona rastreada
person_states = {}

# --- ABRIR VIDEO ---
cap = cv2.VideoCapture(video_source)
if not cap.isOpened():
    print(f"Error: No se pudo abrir la fuente de video: {video_source}")
    exit()

print("Presiona 'q' para salir.")

# --- BUCLE PRINCIPAL ---
while True:
    success, frame = cap.read()
    if not success:
        break

    # 1. Detección y seguimiento con YOLOv8
    results_track = model.track(frame, persist=True, classes=[PERSON_CLASS_ID])

    if results_track[0].boxes.id is not None:
        boxes = results_track[0].boxes.xyxy.cpu().numpy().astype(int)
        track_ids = results_track[0].boxes.id.cpu().numpy().astype(int)

        for box, track_id in zip(boxes, track_ids):
            x1, y1, x2, y2 = box
            
            # Inicializar el estado si es una nueva persona
            if track_id not in person_states:
                person_states[track_id] = {
                    'last_hip_y': None,
                    'is_falling': False,
                    'fall_start_time': None,
                    'fall_alert_sent': False
                }

            # 2. Extracción del esqueleto con MediaPipe Pose
            person_roi = frame[y1:y2, x1:x2]
            if person_roi.size == 0: continue
            
            rgb_roi = cv2.cvtColor(person_roi, cv2.COLOR_BGR2RGB)
            results_pose = pose.process(rgb_roi)

            if results_pose.pose_landmarks:
                landmarks = results_pose.pose_landmarks.landmark
                
                # Obtener coordenadas de caderas y hombros
                left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
                right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
                center_hip_y = (left_hip.y + right_hip.y) / 2 * (y2 - y1) # Coordenada 'y' en píxeles
                
                left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
                right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
                
                # 3. Lógica de Detección de Caídas
                state = person_states[track_id]

                # Regla 1: Calcular velocidad vertical
                vertical_velocity = 0
                if state['last_hip_y'] is not None:
                    vertical_velocity = center_hip_y - state['last_hip_y']
                state['last_hip_y'] = center_hip_y
                
                if vertical_velocity > VELOCITY_THRESHOLD and not state['is_falling']:
                    print(f"ALERTA PRELIMINAR [Persona #{track_id}]: Movimiento rápido hacia abajo detectado (Velocidad: {vertical_velocity:.2f})")
                    state['is_falling'] = True
                    state['fall_start_time'] = time.time()
                    state['fall_alert_sent'] = False

                if state['is_falling']:
                    # Regla 2: Verificar postura horizontal
                    torso_height = abs(left_shoulder.y - left_hip.y)
                    torso_width = abs(left_shoulder.x - right_shoulder.x)
                    is_horizontal = torso_width > torso_height
                    
                    if is_horizontal:
                        # Regla 3: Verificar tiempo en el suelo
                        if (time.time() - state['fall_start_time']) >= TIME_ON_GROUND_THRESHOLD:
                            if not state['fall_alert_sent']:
                                print(f"¡¡¡ALERTA CONFIRMADA [Persona #{track_id}]: CAÍDA DETECTADA!!!")
                                # AQUÍ LLAMARÍAS A TU FUNCIÓN DE NOTIFICACIÓN
                                state['fall_alert_sent'] = True
                    else:
                        # Si se levanta antes de confirmar, resetea el estado
                        state['is_falling'] = False
                        state['last_hip_y'] = None

            # Visualización
            color = (0, 0, 255) if person_states[track_id]['fall_alert_sent'] else (0, 255, 0)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            label = f"Persona #{track_id}"
            cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            if person_states[track_id]['fall_alert_sent']:
                cv2.putText(frame, "CAIDA DETECTADA!", (x1, y2 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)


    # Mostrar el resultado final
    cv2.imshow("Detector de Caidas", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

# --- LIMPIEZA ---
cap.release()
cv2.destroyAllWindows()
print("Sistema detenido.")