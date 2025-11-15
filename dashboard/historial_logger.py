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

    # Crear nueva sesión explícitamente
    data = _leer_historial()
    nueva_sesion = {
        "inicio": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "fin": None,
        "duracion_segundos": None,
        "total_gestos": 0,
        "detalles": []
    }
    data.append(nueva_sesion)
    _guardar_historial(data)

    print(f"[Historial] Nueva sesión iniciada (total sesiones: {len(data)})")

def registrar_evento(evento, gx, gz, accion):
    """Registra cada gesto en la sesión actual"""
    global _gestos
    _gestos += 1

    data = _leer_historial()
    
    # Si no hay sesiones (por si acaso), crear una
    if not data:
        data.append({
            "inicio": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "fin": None,
            "duracion_segundos": None,
            "total_gestos": 0,
            "detalles": []
        })

    # Registrar el gesto en la ÚLTIMA sesión (la activa)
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

    data = _leer_historial()
    if not data:
        print("[Historial] No hay sesiones para cerrar")
        return

    # Si nunca se llamó a iniciar_sesion correctamente
    if _sesion_activa is None:
        # Marcar igualmente fin si la última sesión no tiene fin
        if data[-1].get("fin") is None:
            data[-1]["fin"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if data[-1].get("duracion_segundos") is None:
                data[-1]["duracion_segundos"] = 0
            _guardar_historial(data)
            print("[Historial] Sesión cerrada (sin tiempo activo)")
        return

    duracion = round(time.time() - _sesion_activa, 2)
    data[-1]["duracion_segundos"] = duracion
    data[-1]["fin"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    _guardar_historial(data)

    print(f"[Historial] Sesión cerrada: {_gestos} gestos, {duracion}s")
    _sesion_activa = None
    _gestos = 0