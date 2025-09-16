import firebase_admin
from firebase_admin import credentials, firestore
import os

ruta_base = os.path.dirname(os.path.abspath(__file__))
ruta_credencial = os.path.join(ruta_base, '..', 'credenciales', 'firebase_admin_sdk.json')

cred = credentials.Certificate(os.path.normpath(ruta_credencial))

if not firebase_admin._apps:
    firebase_admin.initialize_app(cred)

# Crear la conexión a Firestore
db = firestore.client()
