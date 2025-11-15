from django.shortcuts import render, redirect, get_object_or_404
from .models import Presentacion, Componente, Conexion
from .forms import PresentacionForm, ComponenteForm
from django.contrib.auth.decorators import login_required
import json, os, sys, subprocess
from django.http import JsonResponse

# ========== VARIABLES GLOBALES ==========
process = None
process_pid = None
CALIB_PATH = os.path.join(os.path.dirname(__file__), "calibration_data.json")
STATE_FILE = os.path.join(os.path.dirname(__file__), 'estado.json')
# =========================================


@login_required
def home(request):
    conexiones_labels = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun']
    conexiones_data = [5, 8, 6, 10, 7, 9]

    context = {
        'conexiones_labels': json.dumps(conexiones_labels),
        'conexiones_data': json.dumps(conexiones_data),
        'num_componentes': 7,
        'num_presentaciones': 3,
    }
    return render(request, 'dashboard/home.html', context)


@login_required
def calibracion(request):
    """Muestra los valores actuales de calibración"""
    if os.path.exists(CALIB_PATH):
        with open(CALIB_PATH, encoding='utf-8') as f:
            data = json.load(f)
    else:
        data = {
            "offsets": {"gx": 0, "gy": 0, "gz": 0},
            "umbrales": {"DERECHA": 28000, "IZQUIERDA": -28000, "ARRIBA": 28000, "RESET": 12000},
            "tiempos": {"BLOQUEO": 1.2, "DOBLE": 1.2}
        }

    return render(request, 'dashboard/calibracion.html', {
        'calibracion_json': json.dumps(data, indent=2, ensure_ascii=False),
        'calib': data
    })


@login_required
def editar_calibracion(request):
    """Recibe nuevos valores y los guarda en calibration_data.json"""
    if request.method == "POST":
        nuevos_valores = {
            "offsets": {
                "gx": float(request.POST.get("gx", 0)),
                "gy": float(request.POST.get("gy", 0)),
                "gz": float(request.POST.get("gz", 0)),
            },
            "umbrales": {
                "DERECHA": float(request.POST.get("derecha", 0)),
                "IZQUIERDA": float(request.POST.get("izquierda", 0)),
                "ARRIBA": float(request.POST.get("arriba", 0)),
                "RESET": float(request.POST.get("reset", 0)),
            },
            "tiempos": {
                "BLOQUEO": float(request.POST.get("bloqueo", 1.2)),
                "DOBLE": float(request.POST.get("doble", 1.2)),
            },
        }
        with open(CALIB_PATH, 'w', encoding='utf-8') as f:
            json.dump(nuevos_valores, f, indent=2, ensure_ascii=False)
        return JsonResponse({'status': 'ok'})
    return JsonResponse({'status': 'error', 'msg': 'Solo se acepta método POST'})


@login_required
def historial(request):
    """Muestra todas las sesiones del historial (incluidas en curso)."""
    hist_path = os.path.join(os.path.dirname(__file__), "historial_data.json")

    sesiones = []
    if os.path.exists(hist_path):
        try:
            with open(hist_path, "r", encoding="utf-8") as f:
                sesiones = json.load(f)
        except json.JSONDecodeError:
            sesiones = []

    total_sesiones = len(sesiones)
    total_gestos = sum(s.get("total_gestos", 0) for s in sesiones)

    # Agregar numero real (1,2,3...) según orden de creación
    for idx, ses in enumerate(sesiones):
        ses["numero"] = idx + 1

    return render(request, "dashboard/historial.html", {
        "sesiones": sesiones,
        "total_sesiones": total_sesiones,
        "total_gestos": total_gestos
    })


@login_required
def componentes(request):
    componentes = Componente.objects.all().order_by('nombre')

    if request.method == 'POST':
        form = ComponenteForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('componentes')
    else:
        form = ComponenteForm()

    return render(request, 'dashboard/componentes.html', {
        'componentes': componentes,
        'form': form,
    })


@login_required
def eliminar_componente(request, pk):
    componente = get_object_or_404(Componente, pk=pk)
    if componente.imagen:
        componente.imagen.delete()
    componente.delete()
    return redirect('componentes')


@login_required
def circuito(request):
    conexiones = Conexion.objects.all().order_by('componente')
    return render(request, 'dashboard/circuito.html', {'conexiones': conexiones})


@login_required
def presentacion(request):
    if request.method == 'POST':
        form = PresentacionForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('presentacion')
    else:
        form = PresentacionForm()

    archivos = Presentacion.objects.all().order_by('-fecha_subida')

    return render(request, 'dashboard/presentacion.html', {
        'form': form,
        'archivos': archivos,
    })


@login_required
def eliminar_presentacion(request, pk):
    archivo = get_object_or_404(Presentacion, pk=pk)
    archivo.archivo.delete()
    archivo.delete()
    return redirect('presentacion')


def conteo_componentes_presentaciones(request):
    num_componentes = Componente.objects.count()
    num_presentaciones = Presentacion.objects.count()
    return JsonResponse({
        'num_componentes': num_componentes,
        'num_presentaciones': num_presentaciones,
    })


def estado_circuito_api(request):
    data = {
        'conexion': 'USB',
        'fuente_energia': 'AAlimentacion Por Cable',
    }
    return JsonResponse(data)


def toggle(request):
    """Inicia o detiene el controlador de gestos"""
    global process, process_pid

    if process is None:
        print("=== INICIANDO CONTROLADOR ===")
        sys.stdout.flush()
        try:
            script_path = os.path.join(os.path.dirname(__file__), "controller_runtime.py")
            log_path = os.path.join(os.path.dirname(__file__), "controller.log")
            stop_file = os.path.join(os.path.dirname(__file__), "controller_stop.flag")

            # Limpiar archivo de stop previo si existe
            if os.path.exists(stop_file):
                os.remove(stop_file)
                print("[INFO] Archivo de stop previo eliminado")

            if not os.path.exists(script_path):
                print(f"[ERR] No existe {script_path}")
                return JsonResponse({"status": "error", "message": "Script no encontrado"})

            # Leer calibración
            calib_path = os.path.join(os.path.dirname(__file__), "calibration_data.json")
            if os.path.exists(calib_path):
                with open(calib_path, "r", encoding="utf-8") as f:
                    calib = json.load(f)
            else:
                calib = {
                    "umbrales": {"DERECHA": 28000, "IZQUIERDA": -28000, "ARRIBA": 28000, "RESET": 12000},
                    "tiempos": {"BLOQUEO": 1.2, "DOBLE": 1.2}
                }

            env = os.environ.copy()
            env.update({
                "PORT": "COM5",
                "BAUD": "115200",
                "UMBRAL_DERECHA": str(calib["umbrales"]["DERECHA"]),
                "UMBRAL_IZQUIERDA": str(calib["umbrales"]["IZQUIERDA"]),
                "UMBRAL_ARRIBA": str(calib["umbrales"]["ARRIBA"]),
                "UMBRAL_RESET": str(calib["umbrales"]["RESET"]),
                "TIEMPO_BLOQUEO": str(calib["tiempos"]["BLOQUEO"]),
                "TIEMPO_ENTRE_DOBLE": str(calib["tiempos"]["DOBLE"]),
            })

            log_file = open(log_path, "w", encoding="utf-8")

            # Lanzar el proceso como demonio (no bloquea Ctrl+C)
            process = subprocess.Popen(
                [sys.executable, script_path],
                env=env,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                text=True,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP  # 👈 esto es clave en Windows
            )
            process.daemon = True
            process_pid = process.pid
            print(f"[OK] Controlador iniciado con PID {process_pid}")
            sys.stdout.flush()
            return JsonResponse({"status": "running", "pid": process_pid})

        except Exception as e:
            import traceback
            print("[ERR] al iniciar controlador:")
            traceback.print_exc()
            sys.stdout.flush()
            return JsonResponse({"status": "error", "message": str(e)})

    else:
        print("=== DETENIENDO CONTROLADOR ===")
        sys.stdout.flush()
        try:
            stop_file = os.path.join(os.path.dirname(__file__), "controller_stop.flag")
            
            if process.poll() is None:
                # Crear archivo de señal para cierre limpio
                try:
                    with open(stop_file, "w", encoding="utf-8") as f:
                        f.write("stop")
                    print("[INFO] Archivo de stop creado, esperando cierre limpio...")
                    sys.stdout.flush()
                except Exception as e:
                    print(f"[WARN] Error al crear archivo de stop: {e}")
                    sys.stdout.flush()
                
                # Esperar a que el proceso termine limpiamente (máximo 5 segundos)
                try:
                    process.wait(timeout=5)
                    print("[OK] Proceso terminado limpiamente")
                    sys.stdout.flush()
                except subprocess.TimeoutExpired:
                    print("[WARN] Timeout esperando cierre limpio, forzando terminación...")
                    sys.stdout.flush()
                    process.terminate()
                    try:
                        process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        print("[WARN] Proceso no respondió a terminate(), forzando kill...")
                        sys.stdout.flush()
                        process.kill()
            
            # Limpiar archivo de stop
            if os.path.exists(stop_file):
                try:
                    os.remove(stop_file)
                    print("[INFO] Archivo de stop eliminado")
                    sys.stdout.flush()
                except Exception as e:
                    print(f"[WARN] Error al eliminar archivo de stop: {e}")
                    sys.stdout.flush()

            process = None
            process_pid = None
            print("[OK] Controlador detenido correctamente.")
            sys.stdout.flush()
            return JsonResponse({"status": "stopped"})
            
        except Exception as e:
            import traceback
            print("[ERR] al detener controlador:")
            traceback.print_exc()
            sys.stdout.flush()
            
            # Intentar limpiar archivo de stop incluso si hay error
            stop_file = os.path.join(os.path.dirname(__file__), "controller_stop.flag")
            if os.path.exists(stop_file):
                try:
                    os.remove(stop_file)
                except:
                    pass
            
            return JsonResponse({"status": "error", "message": str(e)})