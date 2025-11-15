import subprocess
import os
import signal
import json
import sys
import time

BASE_DIR = os.path.dirname(__file__)
CALIB_FILE = os.path.join(BASE_DIR, 'calibration_data.json')
SCRIPT_PATH = os.path.join(BASE_DIR, 'controller_runtime.py')
PID_FILE = os.path.join(BASE_DIR, 'gestos.pid')
LOG_FILE = os.path.join(BASE_DIR, 'controller.log')


def get_calibration():
    """Carga los umbrales desde calibration_data.json"""
    try:
        with open(CALIB_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {
            "offsets": {"gx": 0, "gy": 0, "gz": 0},
            "umbrales": {"DERECHA": 28000, "IZQUIERDA": -28000, "ARRIBA": 28000, "RESET": 12000},
            "tiempos": {"BLOQUEO": 1.2, "DOBLE": 1.2},
        }


def is_running():
    """Verifica si el proceso aún está vivo"""
    if not os.path.exists(PID_FILE):
        return False
    try:
        with open(PID_FILE) as f:
            pid = int(f.read().strip())
        os.kill(pid, 0)  # no mata, solo revisa si existe
        return True
    except:
        if os.path.exists(PID_FILE):
            os.remove(PID_FILE)
        return False


def start_gestos():
    """Lanza el controlador de gestos en segundo plano"""
    if is_running():
        print("⚠️ Ya hay un proceso activo, no se inicia otro.")
        return False

    calib = get_calibration()
    env = os.environ.copy()
    env.update({
        "PORT": "COM5",
        "BAUD": "115200",
        "UMBRAL_DERECHA": str(calib["umbrales"].get("DERECHA", 28000)),
        "UMBRAL_IZQUIERDA": str(calib["umbrales"].get("IZQUIERDA", -28000)),
        "UMBRAL_ARRIBA": str(calib["umbrales"].get("ARRIBA", 28000)),
        "UMBRAL_RESET": str(calib["umbrales"].get("RESET", 12000)),
        "TIEMPO_BLOQUEO": str(calib["tiempos"].get("BLOQUEO", 1.2)),
        "TIEMPO_ENTRE_DOBLE": str(calib["tiempos"].get("DOBLE", 1.2)),
    })

    # Abre log
    log_file = open(LOG_FILE, "w", encoding="utf-8")

    process = subprocess.Popen(
        [sys.executable, SCRIPT_PATH],
        env=env,
        stdout=log_file,
        stderr=log_file,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )

    with open(PID_FILE, "w") as f:
        f.write(str(process.pid))

    print(f"✅ Proceso iniciado PID {process.pid}  (ver {LOG_FILE})")
    time.sleep(1)  # dale un tiempito para conectar COM
    return True


def stop_gestos():
    """Detiene proceso si existe"""
    if not os.path.exists(PID_FILE):
        print("⚠️ No hay proceso activo.")
        return False

    try:
        with open(PID_FILE) as f:
            pid = int(f.read().strip())
        os.kill(pid, signal.SIGTERM)
        time.sleep(0.5)
        print(f"🛑 Proceso detenido ({pid})")
    except ProcessLookupError:
        print("⚠️ El proceso ya no existía.")
    except Exception as e:
        print(f"❌ Error al detener proceso: {type(e).__name__}: {e}")
    finally:
        if os.path.exists(PID_FILE):
            os.remove(PID_FILE)
    return True