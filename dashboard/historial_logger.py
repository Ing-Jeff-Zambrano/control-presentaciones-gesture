# dashboard/historial_logger.py
import os
import json
import time
from datetime import datetime

BASE_DIR = os.path.dirname(__file__)
HIST_FILE = os.path.join(BASE_DIR, "historial_data.json")

# Variables en memoria para la sesión actual
_sesion_activa = None
_gestos = 0

def _leer_historial():
    """Lee el historial completo del archivo JSON"""
    if not os.path.exists(HIST_FILE):
        return []
    try:
        with open(HIST_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def _guardar_historial(data):
    """Guarda toda la lista de sesiones"""
    with open(HIST_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def iniciar_sesion():
    """Inicia una nueva sesión de uso"""
    global _sesion_activa, _gestos
    _sesion_activa = time.time()
    _gestos = 0
    print("[Historial] Sesión iniciada")

def registrar_evento(evento, gx, gz, accion):
    """Registra cada gesto"""
    global _gestos
    _gestos += 1

    # Guarda también un pequeño log por gesto
    data = _leer_historial()
    if not data or "detalles" not in data[-1]:
        data.append({
            "inicio": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "detalles": [],
            "total_gestos": 0
        })

    evento_data = {
        "hora": datetime.now().strftime("%H:%M:%S"),
        "evento": evento,
        "gx": gx,
        "gz": gz,
        "accion": accion
    }
    data[-1]["detalles"].append(evento_data)
    data[-1]["total_gestos"] = _gestos
    _guardar_historial(data)

def cerrar_sesion():
    """Cierra la sesión actual y guarda resumen"""
    global _sesion_activa, _gestos
    if _sesion_activa is None:
        return

    data = _leer_historial()
    if data:
        duracion = round(time.time() - _sesion_activa, 2)
        data[-1]["duracion_segundos"] = duracion
        data[-1]["fin"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        _guardar_historial(data)

    print(f"[Historial] Sesión cerrada, {_gestos} gestos, {duracion}s.")
    _sesion_activa = None
    _gestos = 0