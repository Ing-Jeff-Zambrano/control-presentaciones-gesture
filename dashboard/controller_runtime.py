# dashboard/controller_runtime.py
import os
import sys
import time
import signal
import serial
import pyautogui

BASE_DIR = os.path.dirname(__file__)
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

try:
    import historial_logger as hist
except Exception:
    hist = None

# Archivo de control para cierre limpio
STOP_FILE = os.path.join(BASE_DIR, "controller_stop.flag")

PORT = os.getenv("PORT", "COM5")
BAUD = int(os.getenv("BAUD", "115200"))

def safe_int(var_name, default):
    try:
        return int(float(os.getenv(var_name, str(default))))
    except Exception:
        return default

UMBRAL_DERECHA = safe_int("UMBRAL_DERECHA", 28000)
UMBRAL_IZQUIERDA = safe_int("UMBRAL_IZQUIERDA", -28000)
UMBRAL_ARRIBA = safe_int("UMBRAL_ARRIBA", 28000)
UMBRAL_RESET = safe_int("UMBRAL_RESET", 12000)
TIEMPO_BLOQUEO = float(os.getenv("TIEMPO_BLOQUEO", "1.2"))
TIEMPO_ENTRE_DOBLE = float(os.getenv("TIEMPO_ENTRE_DOBLE", "1.2"))

def safe_log_event(evento, gx, gz, accion):
    if hist is None:
        return
    try:
        hist.registrar_evento(evento, gx, gz, accion)
    except Exception:
        pass

# Variable global para cierre limpio
cerrando = False

def handle_exit(sig, frame):
    """Maneja señales de cierre (SIGTERM, SIGINT) para cerrar limpiamente"""
    global cerrando
    cerrando = True
    print("[EXIT] Senal de cierre recibida, guardando historial...")
    sys.stdout.flush()

# Registrar manejadores de señales
signal.signal(signal.SIGTERM, handle_exit)
signal.signal(signal.SIGINT, handle_exit)

def main():
    try:
        arduino = serial.Serial(PORT, BAUD, timeout=1, write_timeout=1)
        time.sleep(2)
        print(f"[OK] Conectado a {PORT}")
        sys.stdout.flush()
    except Exception as e:
        print(f"[ERR] Error de conexión con {PORT}: {e}")
        sys.stdout.flush()
        return

    if hist is not None:
        try:
            hist.iniciar_sesion()
        except Exception:
            pass

    # Limpiar archivo de stop al iniciar (por si quedó de ejecución anterior)
    if os.path.exists(STOP_FILE):
        try:
            os.remove(STOP_FILE)
            print("[INFO] Archivo de stop previo eliminado al iniciar")
            sys.stdout.flush()
        except:
            pass

    ultimo_gesto = 0.0
    gesto_activo = False
    ultimo_der = ultimo_izq = ultimo_up = 0.0
    cont_der = cont_izq = cont_up = 0

    print("Control listo -> NEXT=Left  PREV=Right  START=Up")
    sys.stdout.flush()

    try:
        while True:
            # Verificar archivo de stop (cierre limpio desde Django)
            if os.path.exists(STOP_FILE):
                print("[EXIT] Archivo de stop detectado, cerrando limpiamente...")
                sys.stdout.flush()
                break

            # Verificar si se recibió señal de cierre
            if cerrando:
                print("[EXIT] Saliendo del bucle principal...")
                sys.stdout.flush()
                break

            line = arduino.readline().decode(errors='ignore').strip()

            if line:
                print(f"DEBUG line: {line}")
                sys.stdout.flush()

            if not line.startswith("DATA"):
                continue

            partes = line.split()
            if len(partes) != 4:
                continue

            gx = int(partes[1])
            gy = int(partes[2])
            gz = -int(partes[3])
            t = time.time()

            # DERECHA (ahora hace PREV)
            if gz > UMBRAL_DERECHA and (t - ultimo_gesto > 0.4):
                gesto_activo = True
                ultimo_gesto = t
                if t - ultimo_der < TIEMPO_ENTRE_DOBLE:
                    cont_der += 1
                else:
                    cont_der = 1
                ultimo_der = t

                if cont_der == 1:
                    arduino.write(b"PREV\n")
                    pyautogui.press('left')
                    print("PREV -> Diapositiva anterior")
                    safe_log_event("PREV", gx, gz, "Diapositiva anterior")
                elif cont_der == 2:
                    arduino.write(b"CLOSE\n")
                    pyautogui.press('b')
                    print("TOGGLE screen (doble derecha)")
                    safe_log_event("TOGGLE_BW", gx, gz, "Pantalla negra/blanca")
                    cont_der = 0
                sys.stdout.flush()

            # IZQUIERDA (ahora hace NEXT)
            elif gz < UMBRAL_IZQUIERDA and (t - ultimo_gesto > 0.4):
                gesto_activo = True
                ultimo_gesto = t
                if t - ultimo_izq < TIEMPO_ENTRE_DOBLE:
                    cont_izq += 1
                else:
                    cont_izq = 1
                ultimo_izq = t

                if cont_izq == 1:
                    arduino.write(b"NEXT\n")
                    pyautogui.press('right')
                    print("NEXT -> Siguiente diapositiva")
                    safe_log_event("NEXT", gx, gz, "Siguiente diapositiva")
                elif cont_izq == 2:
                    arduino.write(b"BLACK\n")
                    pyautogui.press('esc')
                    print("CLOSE presentación (doble izquierda)")
                    safe_log_event("CLOSE", gx, gz, "Cerrar presentación")
                    cont_izq = 0
                sys.stdout.flush()

            # ARRIBA
            elif not gesto_activo and gx > UMBRAL_ARRIBA and (t - ultimo_gesto > 0.4):
                gesto_activo = True
                ultimo_gesto = t
                arduino.write(b"MOVE\n")
                pyautogui.press('f5')
                print("START presentación (arriba)")
                safe_log_event("START", gx, gz, "Iniciar presentación")
                sys.stdout.flush()

            # RESET
            if abs(gz) < UMBRAL_RESET and abs(gx) < UMBRAL_RESET:
                gesto_activo = False
                arduino.write(b"OFF\n")

    except KeyboardInterrupt:
        print("[EXIT] Finalizando manualmente...")
        sys.stdout.flush()
    except Exception as e:
        print(f"[ERR] {e}")
        sys.stdout.flush()
    finally:
        try:
            arduino.write(b"OFF\n")
            arduino.close()
            print("[INFO] Arduino cerrado correctamente")
            sys.stdout.flush()
        except Exception as e:
            print(f"[WARN] Error al cerrar Arduino: {e}")
            sys.stdout.flush()
        
        if hist is not None:
            try:
                hist.cerrar_sesion()
                print("[OK] Historial guardado correctamente")
                sys.stdout.flush()
            except Exception as e:
                print(f"[ERR] Error al cerrar historial: {e}")
                sys.stdout.flush()
        
        # Limpiar archivo de stop si existe
        if os.path.exists(STOP_FILE):
            try:
                os.remove(STOP_FILE)
                print("[INFO] Archivo de stop eliminado")
                sys.stdout.flush()
            except:
                pass
        
        print("[END] Script finalizado")
        sys.stdout.flush()

if __name__ == "__main__":
    main()
    sys.stdout.flush()