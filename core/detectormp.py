# core/detector.py

import cv2
import mediapipe as mp
import time
from datetime import datetime, timezone
from app import bd_config
from core.notificaciones import send_push_notification

class VideoAnalyzer:
    """
    Clase que encapsula toda la lógica para la detección de caídas y ausencias.
    """
    def __init__(self, source=0, user_token=None):
        """
        Inicializa el analizador de video.
        :param source: La fuente de video (0 para webcam, o ruta/URL a un video).
        :param user_token: Token del dispositivo para enviar notificaciones.
        """
     
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.mp_dibujo = mp.solutions.drawing_utils


        self.UMBRAL_VELOCIDAD = 0.20
        self.UMBRAL_TIEMPO_SUELO = 1.2
        self.UMBRAL_AUSENCIA_MINUTOS = 20.0
        self.UMBRAL_AUSENCIA_SEGUNDOS = self.UMBRAL_AUSENCIA_MINUTOS * 60

        self.tiempo_ultima_vez_visto = time.time()
        self.persona_visible = False
        self.esta_cayendo = False
        self.tiempo_inicio_caida = None
        self.ultima_posicion_y = None
        self.alerta_caida_enviada = False
        self.alerta_ausencia_enviada = False
        
        self.fuente_video = source
        self.captura = cv2.VideoCapture(self.fuente_video)
        self.user_token = user_token

    def _guardar_historial_alerta(self, titulo, mensaje, tipo):
        """Guarda un registro de la alerta directamente en Firestore."""
        try:
            historial_data = {
                'titulo': titulo,
                'cuerpo': mensaje,
                'tipo': tipo,
                'timestamp': datetime.now(timezone.utc)
            }

            bd_config.db.collection('historial_notificaciones').add(historial_data)
            print(f"✅ Registro de alerta '{tipo}' guardado en Firestore.")
        except Exception as e:
            print(f"❌ Error al guardar el historial en Firestore: {e}")

    def _gestionar_alerta(self, titulo, mensaje, tipo):
        """
        Orquesta el guardado en la BD y el envío de la notificación push.
        """
        print(f"--- GENERANDO ALERTA ({tipo.upper()}) ---")
        
        self._guardar_historial_alerta(titulo, mensaje, tipo)

        extra_data = {
            "type": tipo,
            "route": "alert_screen"
        }
        send_push_notification(
            token=self.user_token,
            title=titulo,
            body=mensaje,
            extra_data=extra_data
        )
    def _procesar_fotograma(self, fotograma):
        """
        Procesa un único fotograma para detectar caídas o ausencias.
        """
        imagen_rgb = cv2.cvtColor(fotograma, cv2.COLOR_BGR2RGB)
        imagen_rgb.flags.writeable = False
        resultados = self.pose.process(imagen_rgb)
        imagen_rgb.flags.writeable = True
        imagen_bgr = cv2.cvtColor(imagen_rgb, cv2.COLOR_RGB2BGR)

        if resultados.pose_landmarks:
            self.persona_visible = True
            self.alerta_ausencia_enviada = False
            self.tiempo_ultima_vez_visto = time.time()

            puntos_referencia = resultados.pose_landmarks.landmark
            self.mp_dibujo.draw_landmarks(
                imagen_bgr, resultados.pose_landmarks, self.mp_pose.POSE_CONNECTIONS,
                self.mp_dibujo.DrawingSpec(color=(245, 117, 66), thickness=2, circle_radius=2),
                self.mp_dibujo.DrawingSpec(color=(245, 66, 230), thickness=2, circle_radius=2))

            #caída
            centro_cadera_y = (puntos_referencia[self.mp_pose.PoseLandmark.LEFT_HIP.value].y + 
                               puntos_referencia[self.mp_pose.PoseLandmark.RIGHT_HIP.value].y) / 2
            
            velocidad_vertical = 0
            if self.ultima_posicion_y is not None:
                velocidad_vertical = centro_cadera_y - self.ultima_posicion_y
            self.ultima_posicion_y = centro_cadera_y

            hombro_y = (puntos_referencia[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].y + 
                        puntos_referencia[self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y) / 2
            ancho_torso = abs(puntos_referencia[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].x - 
                              puntos_referencia[self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value].x)
            altura_torso = abs(hombro_y - centro_cadera_y)
            esta_horizontal = ancho_torso > altura_torso

            if velocidad_vertical < self.UMBRAL_VELOCIDAD and not self.esta_cayendo:
                self.esta_cayendo = True
                self.tiempo_inicio_caida = time.time()
                self.alerta_caida_enviada = False

            if self.esta_cayendo:
                if esta_horizontal and not self.alerta_caida_enviada:
                    if (time.time() - self.tiempo_inicio_caida) >= self.UMBRAL_TIEMPO_SUELO:
                        cv2.putText(imagen_bgr, "CAIDA DETECTADA!", (50, 50), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
                        self._gestionar_alerta(
                            titulo="¡Alerta de Seguridad!",
                            mensaje="Se ha detectado una posible caída.",
                            tipo='caida'
                        )
                        self.alerta_caida_enviada = True

                if not esta_horizontal:
                    self.esta_cayendo = False
                    self.ultima_posicion_y = None
        else:
            if self.persona_visible:
                self.ultima_posicion_y = None
                self.esta_cayendo = False
                self.persona_visible = False
                self.tiempo_ultima_vez_visto = time.time()

            tiempo_desde_ultima_vez = time.time() - self.tiempo_ultima_vez_visto
            
            if tiempo_desde_ultima_vez > self.UMBRAL_AUSENCIA_SEGUNDOS and not self.alerta_ausencia_enviada:
                self._gestionar_alerta(
                    titulo="¡Alerta de Ausencia!",
                    mensaje=f"La persona ha estado fuera de vista por más de {self.UMBRAL_AUSENCIA_MINUTOS} minutos.",
                    tipo='ausencia'
                )
                self.alerta_ausencia_enviada = True

            if not self.persona_visible and not self.alerta_ausencia_enviada:
                tiempo_restante = self.UMBRAL_AUSENCIA_SEGUNDOS - tiempo_desde_ultima_vez
                cv2.putText(imagen_bgr, f"Alerta de ausencia en {tiempo_restante:.0f}s", (50, 50), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
        
        return imagen_bgr

    def start_detection(self):
        """
        Inicia el bucle principal de detección y visualización de video.
        """
        if not self.captura.isOpened():
            print(f"Error: No se pudo abrir la fuente de video: {self.fuente_video}")
            return

        print("Iniciando sistema de detección...")
        while self.captura.isOpened():
            exito, fotograma = self.captura.read()
            if not exito:
                print("Fin del video o error al leer el fotograma.")
                break
            
            # Procesa el fotograma actual
            fotograma_procesado = self._procesar_fotograma(fotograma)
            
            # Muestra el resultado
            cv2.imshow('Detector de Caidas y Ausencia', fotograma_procesado)

            if cv2.waitKey(5) & 0xFF == ord('q'):
                break

        self.captura.release()
        cv2.destroyAllWindows()
        print("Sistema detenido.")