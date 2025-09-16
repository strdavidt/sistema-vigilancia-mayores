# core/notificaciones.py

from firebase_admin import messaging

def send_push_notification(token, title, body, extra_data=None):
    """
    Envía una notificación push combinada (notification + data).
    Su única responsabilidad es enviar el mensaje a FCM.
    """
    data_payload = {
        "title": title,
        "body": body,
    }
    if extra_data:
        data_payload.update({k: str(v) for k, v in extra_data.items()})

    message = messaging.Message(
        notification=messaging.Notification(title=title, body=body),
        data=data_payload,
        token=token,
    )

    try:
        response = messaging.send(message)
        print(f"✅ Notificación enviada con ID: {response}")
    except Exception as e:
        print(f"❌ Error al enviar notificación: {e}")