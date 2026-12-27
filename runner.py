# -*- coding: utf-8 -*-
"""
runner.py — ArgoSapiens / Web
═══════════════════════════════════════════════════════════════
Ejecutor sin interactividad para análisis vía web.

Lee toda la configuración de un archivo JSON y corre las 4 fases
sin pedir nada al usuario. Toda la salida va a un archivo de log
para que el servidor pueda hacer streaming al navegador.

USO (interno, llamado por server.py):
  python runner.py <ruta-config.json> <ruta-log.txt>

CONFIG JSON esperado:
{
  "session_id":   "abc123",
  "video_path":   "C:/path/to/video.mp4",
  "perfil":       {...},
  "modulo_id":    "oratoria",
  "rubrica":      "ruta/a/rubrica.txt",
  "contexto":     {nombre_docente: "...", ...},
  "usar_secciones": true|false,
  "cortes":       {inicio_fin: 180, desarrollo_fin: 720},  # opcional
  "generar_pdf":  true|false,
  "modelo_vision": "gemma3:4b",
  "modelo_texto":  "qwen2.5:7b"
}
═══════════════════════════════════════════════════════════════
"""

import os
import sys
import json
import time
import traceback
import subprocess
from pathlib import Path
from datetime import datetime

# ─── FORZAR UTF-8 EN STDOUT/STDERR (Windows) ──────────────────
# Sin esto, Windows usa cp1252 y los caracteres como ✓, ─, → fallan.
# Esto debe pasar ANTES de cualquier print().
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Evita que el equipo se suspenda durante el análisis (ver core/energia.py).
# El import va después de fijar sys.path para que 'core' sea importable.
try:
    from core import energia as mod_energia
except Exception:
    mod_energia = None

# Estado de avance por sesión, para reanudar análisis interrumpidos.
try:
    from core import checkpoint as mod_checkpoint
except Exception:
    mod_checkpoint = None


# ═══════════════════════════════════════════════════════════════
# LOGGER QUE ESCRIBE A ARCHIVO Y A STDOUT
# ═══════════════════════════════════════════════════════════════

class StreamLogger:
    """
    Captura los prints y escribe a archivo + stdout original.
    Cada línea se prefija con timestamp para parseo desde el server.
    """
    def __init__(self, log_path: str, original_stdout):
        self.log_path = log_path
        self.original = original_stdout
        self.buffer = ""

    def write(self, mensaje):
        # Pasarlo al stdout original (que ya está en UTF-8)
        try:
            self.original.write(mensaje)
            self.original.flush()
        except (UnicodeEncodeError, UnicodeError):
            # Fallback: escribir sin los caracteres problemáticos
            try:
                self.original.write(
                    mensaje.encode("ascii", "replace").decode("ascii")
                )
                self.original.flush()
            except Exception:
                pass

        # Y escribirlo al archivo de log
        try:
            with open(self.log_path, "a", encoding="utf-8",
                      errors="replace") as f:
                f.write(mensaje)
        except Exception:
            pass

    def flush(self):
        try:
            self.original.flush()
        except Exception:
            pass


def emit_evento(tipo: str, **kwargs):
    """
    Emite un evento estructurado en el log (JSON en una línea).
    El servidor parsea estos eventos para enviar al WebSocket.

    Formato: ##EVENT## {"tipo": "fase", "fase": 1, "mensaje": "..."}
    """
    evento = {
        "tipo": tipo,
        "timestamp": datetime.now().isoformat(),
        **kwargs
    }
    print(f"##EVENT## {json.dumps(evento, ensure_ascii=False)}", flush=True)


# ═══════════════════════════════════════════════════════════════
# WHISPER EN SUBPROCESO
# ═══════════════════════════════════════════════════════════════

def transcribir_con_whisper(video_path: str, rutas: dict, contexto: dict):
    """
    Lanza Whisper en un proceso separado para evitar problemas de VRAM.
    Usa un script auxiliar que solo hace transcripción.
    """
    audio_index = rutas["audio_index"]

    if os.path.exists(audio_index):
        n = _contar_segmentos(audio_index)
        emit_evento("info", mensaje=f"Transcripción existente encontrada: {n} segmentos. Reutilizando.")
        return True

    emit_evento("info", mensaje="Iniciando transcripción en subproceso (Whisper)...")

    # Crear el script auxiliar en /tmp con la config necesaria
    # Lo regeneramos SIEMPRE para evitar problemas con versiones antiguas cacheadas
    script_path = BASE_DIR / "_whisper_subproc.py"
    _crear_script_whisper(script_path)

    # Pasar parámetros vía JSON
    config = {
        "video_path":  video_path,
        "audio_wav":   rutas["audio_wav"],
        "audio_index": audio_index,
        "contexto":    contexto,
    }
    config_path = Path(rutas["temporales"]) / "whisper_config.json"
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False)

    # Lanzar subproceso
    try:
        # Forzar UTF-8 en el entorno del subproceso (igual que en server.py)
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"

        resultado = subprocess.run(
            [sys.executable, str(script_path), str(config_path)],
            capture_output=True, text=True, timeout=600,
            encoding="utf-8", errors="replace",
            env=env
        )

        # ─── VERIFICAR ÉXITO ────────────────────────────────────
        # NO confiamos solo en returncode. Por bugs conocidos de CUDA/PyTorch
        # en Windows (código 3221226505 / 0xC0000409 al liberar VRAM),
        # un subproceso puede terminar con código de error AUNQUE la
        # transcripción haya sido exitosa.
        #
        # Verificación real: el archivo audio_index.txt existe y tiene
        # contenido válido.
        transcripcion_ok = False
        if os.path.exists(audio_index):
            try:
                num_segs = _contar_segmentos(audio_index)
                if num_segs > 0:
                    transcripcion_ok = True
                    emit_evento("info",
                        mensaje=f"Transcripción exitosa: {num_segs} segmentos")
                    # Si returncode != 0 pero la transcripción está OK,
                    # solo loggear como advertencia (no error)
                    if resultado.returncode != 0:
                        emit_evento("log",
                            mensaje=(f"  (Nota: subproceso terminó con código "
                                    f"{resultado.returncode}, pero la "
                                    f"transcripción se completó. Esto es un "
                                    f"comportamiento conocido de CUDA en Windows "
                                    f"y no afecta el resultado.)"))
            except Exception:
                pass

        if transcripcion_ok:
            # Mostrar últimas líneas del log para feedback
            for linea in resultado.stdout.splitlines()[-5:]:
                if linea.strip():
                    emit_evento("log", mensaje=f"  [Whisper] {linea.strip()}")
            return True

        # ─── REPORTAR FALLO REAL ────────────────────────────────
        # Si llegamos aquí: el subproceso falló Y no hay transcripción válida
        salida_completa = ""
        if resultado.stdout:
            salida_completa += "STDOUT:\n" + resultado.stdout
        if resultado.stderr:
            salida_completa += "\nSTDERR:\n" + resultado.stderr
        if not salida_completa.strip():
            salida_completa = f"(Sin output. Return code: {resultado.returncode})"

        emit_evento("error",
            mensaje=f"Whisper falló (código {resultado.returncode}).")
        # Loggear cada línea del error para diagnóstico
        for linea in salida_completa.splitlines()[-30:]:
            if linea.strip():
                emit_evento("log", mensaje=f"  [Whisper] {linea.strip()}")
        return False

    except subprocess.TimeoutExpired:
        emit_evento("error", mensaje="Whisper excedió el tiempo límite (10 min)")
        return False
    except Exception as e:
        emit_evento("error", mensaje=f"Error lanzando Whisper: {e}")
        import traceback
        for linea in traceback.format_exc().splitlines()[-10:]:
            emit_evento("log", mensaje=f"  [TB] {linea}")
        return False


def _crear_script_whisper(ruta: Path):
    """Crea/regenera el script auxiliar de Whisper."""
    contenido = '''# -*- coding: utf-8 -*-
"""Subproceso de Whisper — generado por runner.py"""
import os
import sys
import json
import gc
import subprocess
import traceback

# Forzar UTF-8 en Windows
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

try:
    config_path = sys.argv[1]
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    video_path  = config["video_path"]
    audio_wav   = config["audio_wav"]
    audio_index = config["audio_index"]
    contexto    = config.get("contexto", {})

    print(f"[1/3] Configuración cargada", flush=True)
    print(f"      Video: {video_path}", flush=True)
    print(f"      Audio destino: {audio_wav}", flush=True)

    # Verificar que existe el video
    if not os.path.exists(video_path):
        print(f"ERROR: No existe el video: {video_path}", flush=True)
        sys.exit(2)

    # Paso 1: ffmpeg
    print(f"[2/3] Extrayendo audio con ffmpeg...", flush=True)
    os.makedirs(os.path.dirname(audio_wav), exist_ok=True)
    if os.path.exists(audio_wav):
        os.remove(audio_wav)

    resultado_ffmpeg = subprocess.run(
        f\'ffmpeg -i "{video_path}" -vn -acodec pcm_s16le \'
        f\'-ar 16000 -ac 1 "{audio_wav}" -y\',
        shell=True, capture_output=True, text=True,
        encoding="utf-8", errors="replace"
    )

    if not os.path.exists(audio_wav):
        print(f"ERROR: ffmpeg no extrajo audio", flush=True)
        print(f"FFMPEG stderr: {resultado_ffmpeg.stderr[-1000:]}", flush=True)
        sys.exit(3)

    tamaño_mb = os.path.getsize(audio_wav) / (1024 * 1024)
    print(f"      Audio extraído: {tamaño_mb:.1f} MB", flush=True)

    # Paso 2: Whisper
    print(f"[3/3] Cargando Whisper (medium, CUDA, float16)...", flush=True)
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        print(f"ERROR: faster-whisper no está instalado: {e}", flush=True)
        sys.exit(4)

    try:
        modelo = WhisperModel("medium", device="cuda", compute_type="float16")
        print(f"      Modelo cargado. Iniciando transcripción...", flush=True)
    except Exception as e:
        print(f"ERROR al cargar Whisper: {e}", flush=True)
        # Fallback a CPU si CUDA falla
        print(f"      Reintentando con CPU...", flush=True)
        try:
            modelo = WhisperModel("medium", device="cpu", compute_type="int8")
            print(f"      Modelo cargado en CPU.", flush=True)
        except Exception as e2:
            print(f"ERROR fatal al cargar Whisper: {e2}", flush=True)
            sys.exit(5)

    try:
        segs, info = modelo.transcribe(audio_wav, task="transcribe")
        idioma = info.language if info else "es"
        print(f"      Idioma detectado: {idioma}", flush=True)
    except Exception as e:
        print(f"ERROR al iniciar transcripción: {e}", flush=True)
        sys.exit(6)

    count = 0
    with open(audio_index, "w", encoding="utf-8") as f:
        f.write("ÍNDICE DE AUDIO — ArgoSapiens\\n")
        f.write(f"Idioma:   {idioma}\\n")
        f.write(f"Usuario:  {contexto.get(\'nombre_docente\', \'\')}\\n\\n")
        for seg in segs:
            f.write(f"[{seg.start:.1f}s-{seg.end:.1f}s] {seg.text.strip()}\\n")
            count += 1
            if count % 50 == 0:
                m = int(seg.end // 60)
                s = int(seg.end % 60)
                print(f"      Progreso: {m:02d}:{s:02d} ({count} segs)", flush=True)

    print(f"Transcripción completa: {count} segmentos", flush=True)

    # Liberar VRAM
    del modelo
    gc.collect()
    try:
        import torch
        torch.cuda.empty_cache()
    except ImportError:
        pass

    # Limpiar WAV temporal
    if os.path.exists(audio_wav):
        os.remove(audio_wav)

    sys.exit(0)

except Exception as e:
    print(f"ERROR INESPERADO: {e}", flush=True)
    print(traceback.format_exc(), flush=True)
    sys.exit(99)
'''
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(contenido)


def _contar_segmentos(ruta: str) -> int:
    import re
    patron = re.compile(r'\[\d+\.?\d*s-\d+\.?\d*s\]')
    count = 0
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            for linea in f:
                if patron.match(linea.strip()):
                    count += 1
    except Exception:
        pass
    return count


# ═══════════════════════════════════════════════════════════════
# CONSTRUIR LA SESIÓN SIN INTERACCIÓN
# ═══════════════════════════════════════════════════════════════

def _resolver_sesion_web(datos: dict, carpeta_docente: str):
    """
    Decide el número de sesión SIN preguntar nada (el flujo web no puede
    usar el menú interactivo de determinar_sesion, que se cuelga con el
    input() parcheado).

    Lógica:
      - Si existe una sesión previa para este mismo contexto cuyo
        estado.json indica que quedó INCOMPLETA → se reanuda esa.
      - Si no, se crea la siguiente sesión nueva.

    Devuelve (num_sesion, reanudando: bool).
    """
    from core import sesion as mod_sesion

    # Reconstruir las subcarpetas igual que mod_sesion.determinar_sesion()
    # (clase / entrevista / oratoria). Debe coincidir con esa lógica.
    subcarpetas = []
    if datos.get("nivel_educativo"):
        subcarpetas.append(mod_sesion._limpiar(datos["nivel_educativo"]))
        if datos.get("grado_grupo"):
            subcarpetas.append(mod_sesion._limpiar(datos["grado_grupo"]))
        if datos.get("materia"):
            subcarpetas.append(mod_sesion._limpiar(datos["materia"]))
    elif datos.get("especialidad"):
        subcarpetas.append(mod_sesion._limpiar(datos["especialidad"]))
        if datos.get("tipo_entrevista"):
            subcarpetas.append(mod_sesion._limpiar(datos["tipo_entrevista"]))
    elif datos.get("tipo_discurso"):
        subcarpetas.append(mod_sesion._limpiar(datos["tipo_discurso"]))
        if datos.get("tema_discurso"):
            subcarpetas.append(
                mod_sesion._limpiar_y_truncar(datos["tema_discurso"], 50))

    carpeta_busqueda = os.path.join(carpeta_docente, *subcarpetas)

    nums = []
    if os.path.exists(carpeta_busqueda):
        for item in sorted(os.listdir(carpeta_busqueda)):
            ruta_item = os.path.join(carpeta_busqueda, item)
            if item.startswith("Sesion_") and os.path.isdir(ruta_item):
                try:
                    nums.append(int(item.split("_")[1]))
                except (IndexError, ValueError):
                    pass

    # ¿Hay alguna sesión incompleta que reanudar? (la más reciente primero)
    if mod_checkpoint is not None:
        for n in sorted(nums, reverse=True):
            sesion_dir = os.path.join(carpeta_busqueda, f"Sesion_{n}")
            if mod_checkpoint.sesion_incompleta(sesion_dir):
                return n, True

    # Ninguna incompleta → nueva sesión secuencial
    siguiente = (max(nums) + 1) if nums else 1
    return siguiente, False


def crear_sesion(config: dict) -> tuple:
    """
    Crea la estructura de sesión sin preguntar nada al usuario.
    Devuelve (datos, rutas, num_sesion).
    """
    from core import sesion as mod_sesion
    from core import modulos as mod_modulos
    import cv2

    video_path = config["video_path"]
    contexto   = config["contexto"]
    modulo_id  = config["modulo_id"]
    perfil     = config["perfil"]

    # Datos del video
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    duracion_total = int(total_frames / fps)

    # Advertencia para videos muy largos. El análisis sigue funcionando
    # (el RAG filtra por relevancia), pero más allá de ~60 min la
    # cobertura y precisión de las citas puede degradarse en hardware
    # de 8 GB de VRAM. Se avisa sin bloquear.
    LIMITE_ADVERTENCIA_MIN = 60
    dur_min = duracion_total / 60
    if dur_min > LIMITE_ADVERTENCIA_MIN:
        emit_evento(
            "log",
            mensaje=(
                f"  AVISO: el video dura {int(dur_min)} min. "
                f"ArgoSapiens está optimizado para videos de hasta "
                f"{LIMITE_ADVERTENCIA_MIN} min. El análisis continuará, "
                f"pero en videos más largos la precisión de las citas "
                f"y la cobertura pueden reducirse. Para mejores "
                f"resultados, considera dividir el video en partes."
            )
        )

    # Cargar el módulo
    modulo = mod_modulos.cargar_modulo(modulo_id)

    # Construir los datos a partir del contexto
    datos = dict(contexto)

    # Asegurar campos clave de compatibilidad
    if "nombre_docente" not in datos:
        for campo_alt in ["nombre_profesional", "nombre_orador", "nombre"]:
            if campo_alt in datos:
                datos["nombre_docente"] = datos[campo_alt]
                break
        else:
            # Fase C: en módulo libre, usar nombre del perfil + tipo_evento
            es_libre = modulo.get("es_modulo_libre", False)
            if es_libre and datos.get("tipo_evento"):
                nombre_perfil = perfil.get("nombre", "Usuario")
                tipo_ev = datos["tipo_evento"]
                datos["nombre_docente"] = f"{nombre_perfil} - {tipo_ev}"
            else:
                datos["nombre_docente"] = perfil.get("nombre", "Usuario")

    if "institucion" not in datos:
        datos["institucion"] = perfil.get("institucion", "")

    nombre_id = datos.get("nombre_docente", "Usuario")
    carpeta_docente = os.path.join(
        mod_sesion.CARPETA_DATOS,
        mod_sesion._limpiar(nombre_id)
    )

    num_sesion, reanudando = _resolver_sesion_web(datos, carpeta_docente)
    rutas      = mod_sesion.crear_estructura_carpetas(datos, num_sesion)
    datos["_reanudando"] = reanudando

    datos["video_path"]     = video_path
    datos["duracion_total"] = duracion_total
    datos["modulo_id"]      = modulo.get("id", "")
    datos["modulo_nombre"]  = modulo.get("nombre_display", "")

    # Fase B: nivel de complejidad enviado desde el wizard.
    # Si no viene, frames.py caerá a su default.
    if config.get("nivel"):
        datos["nivel"] = config.get("nivel")

    # Fase C: para módulo libre, construir terminología dinámica
    # a partir de los 6 campos que el usuario llenó.
    # Esto permite que raw.py / evaluacion.py / pdf.py funcionen
    # sin modificación.
    if modulo.get("es_modulo_libre"):
        tipo_evento_usr = datos.get("tipo_evento", "evento")
        rol_evaluado    = datos.get("rol_evaluado", "persona evaluada")
        participantes   = datos.get("participantes", "audiencia")
        foco            = datos.get("foco_analisis", "")
        objetivo        = datos.get("objetivo_evaluacion", "")
        contexto_adic   = datos.get("contexto_adicional", "")

        # Inyectar terminología en el módulo (no modifica modulo.json en disco)
        modulo["terminologia"] = {
            "tipo_evento":    tipo_evento_usr,
            "actor":          rol_evaluado,
            "verbo_observar": f"un{'a' if tipo_evento_usr[:1].lower() in 'aeiou' else ''} {tipo_evento_usr}",
            "audiencia":      participantes,
        }

        # Construir descripción enriquecida para que raw.py/evaluacion.py
        # tengan contexto. Esta descripción se inyecta como `descripcion_clase`
        # que es el campo que el fallback de raw.py NO usa, así que aquí
        # construimos un texto que se sumará al fallback genérico.
        partes_desc = []
        if foco:
            partes_desc.append(f"Foco del análisis: {foco}.")
        if objetivo:
            partes_desc.append(f"Objetivo de la evaluación: {objetivo}.")
        if contexto_adic:
            partes_desc.append(f"Contexto adicional: {contexto_adic}.")
        if participantes:
            partes_desc.append(f"Otros participantes: {participantes}.")

        # Guardar la descripción enriquecida como campo libre
        if partes_desc:
            datos["_descripcion_libre"] = " ".join(partes_desc)

    mod_sesion.guardar_metadata(datos, rutas, num_sesion, duracion_total)

    return datos, rutas, num_sesion, modulo


# ═══════════════════════════════════════════════════════════════
# CARGAR RÚBRICA (igual que main.py)
# ═══════════════════════════════════════════════════════════════

def cargar_rubrica(ruta_rubrica: str, modulo: dict) -> dict:
    import re as _re

    with open(ruta_rubrica, "r", encoding="utf-8") as f:
        contenido = f.read()

    rubrica = {"titulo": "", "areas": []}

    m = _re.search(r"RÚBRICA:\s*(.+)", contenido)
    if m:
        rubrica["titulo"] = m.group(1).strip()

    # Áreas (deduplicar)
    areas_dict = {}
    patron_area = _re.compile(
        r"ÁREA\s+(\d+):\s*(.+?)\nDESCRIPCIÓN:\s*(.+?)(?=\n(?:ÁREA|ITEM|═|─|$))",
        _re.DOTALL
    )
    for m in patron_area.finditer(contenido):
        num = int(m.group(1))
        if num not in areas_dict:
            areas_dict[num] = {
                "numero":      num,
                "nombre":      m.group(2).strip(),
                "descripcion": m.group(3).strip(),
                "items":       []
            }

    # Ítems
    patron_item = _re.compile(
        r"ITEM\s+(\d+)\.(\d+):\s*(.+?)\nDESCRIPCIÓN:\s*(.+?)(?=\n(?:ITEM|ÁREA|═|─|$))",
        _re.DOTALL
    )
    items_por_num = {}
    for m in patron_item.finditer(contenido):
        area_num = int(m.group(1))
        item_num = int(m.group(2))
        clave    = f"{area_num}.{item_num}"
        if clave in items_por_num:
            continue
        item = {
            "numero":      clave,
            "area":        area_num,
            "nombre":      m.group(3).strip(),
            "descripcion": m.group(4).strip(),
            "niveles":     {}
        }
        items_por_num[clave] = item
        if area_num in areas_dict:
            areas_dict[area_num]["items"].append(item)

    # Niveles
    bloques_niveles = _re.split(r"───\s*ITEM\s+(\d+\.\d+):", contenido)
    for i in range(1, len(bloques_niveles), 2):
        clave = bloques_niveles[i].strip()
        bloque = bloques_niveles[i+1] if i+1 < len(bloques_niveles) else ""
        if clave not in items_por_num:
            continue
        for m in _re.finditer(
            r"NIVEL\s+(\d+)\s*\(([^)]+)\):\s*(.+?)(?=\nNIVEL|\n───|$)",
            bloque, _re.DOTALL
        ):
            nivel_num = int(m.group(1))
            items_por_num[clave]["niveles"][nivel_num] = {
                "etiqueta":    m.group(2).strip(),
                "descripcion": m.group(3).strip()
            }

    rubrica["areas"] = sorted(areas_dict.values(), key=lambda a: a["numero"])

    items_planos = []
    for area in rubrica["areas"]:
        for item in area["items"]:
            items_planos.append(
                f"Item {item['numero']}: {item['nombre']}. {item['descripcion']}"
            )

    return {
        "nombre":         modulo["id"],
        "items":          items_planos,
        "estructura":     rubrica,
        "prompts":        {},
        "ruta":           ruta_rubrica,
        "captura_video":  modulo.get("captura_video"),
        "modulo":         modulo,
        "terminologia":   modulo.get("terminologia"),
    }


# ═══════════════════════════════════════════════════════════════
# GUARDAR CORTES SIN PEDIRLOS
# ═══════════════════════════════════════════════════════════════

def guardar_cortes_pre(rutas: dict, config: dict, duracion: int):
    """
    Guarda cortes.json antes de que evaluacion.py lo busque,
    de modo que no intente preguntar al usuario.
    """
    usar_secciones = config.get("usar_secciones", True)
    cortes = {
        "usar_secciones": usar_secciones,
        "inicio_fin":     0,
        "desarrollo_fin": duracion,
        "fuente":         "web",
    }
    if usar_secciones and "cortes" in config:
        cortes["inicio_fin"]     = config["cortes"]["inicio_fin"]
        cortes["desarrollo_fin"] = config["cortes"]["desarrollo_fin"]

    cortes_path = os.path.join(
        os.path.dirname(rutas["sintesis"]), "cortes.json"
    )
    with open(cortes_path, "w", encoding="utf-8") as f:
        json.dump(cortes, f, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════════════
# PATCH PARA evaluar SIN preguntar al usuario
# ═══════════════════════════════════════════════════════════════

def _patch_input():
    """
    Reemplaza input() globalmente para que devuelva respuestas seguras
    cuando alguna fase pregunte si regenerar archivos existentes.
    Esto es seguro porque ya validamos en el wizard si queremos
    rehacer cosas.

    Protección: si se llama más de 50 veces sin avanzar (loop infinito),
    aborta con error claro.
    """
    import builtins
    _input_original = builtins.input

    # Contador para detectar loops infinitos
    estado = {"call_count": 0, "ultimas_prompts": []}

    def input_silencioso(prompt=""):
        estado["call_count"] += 1
        prompt_str = prompt.strip() if isinstance(prompt, str) else ""

        # Detectar loops: si los últimos 5 prompts son iguales, abortar
        estado["ultimas_prompts"].append(prompt_str)
        estado["ultimas_prompts"] = estado["ultimas_prompts"][-5:]

        if estado["call_count"] > 50:
            emit_evento("error",
                mensaje=f"Loop infinito detectado en input(). "
                        f"Último prompt: {prompt_str}")
            raise RuntimeError(
                "Loop infinito en input(). El flujo intentó "
                "preguntar algo no anticipado por el wizard web."
            )

        # Heurística: responder según el prompt
        prompt_lower = prompt_str.lower()

        # Pregunta del tipo "elige 1 o 2" (estructura del video)
        if "1 o 2" in prompt_lower or "[1]" in prompt_lower:
            # Buscar en cortes.json si existe, o decidir por contexto
            respuesta = "2"  # default: video completo
        # Pregunta sí/no
        elif "s/n" in prompt_lower or "(s/n)" in prompt_lower:
            respuesta = "n"
        else:
            # Fallback genérico
            respuesta = "n"

        emit_evento("log",
            mensaje=f"[Auto-resp] {prompt_str} → {respuesta}")
        return respuesta

    builtins.input = input_silencioso
    return _input_original


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def ejecutar_analisis(config: dict):
    """
    Ejecuta las 4 fases del análisis basadas en la config.
    Emite eventos de progreso al stdout en formato ##EVENT##.
    """
    t_inicio = time.time()

    # Interceptar input() para que no bloquee
    _patch_input()

    # ── Mantener el equipo despierto durante TODO el análisis ────
    # Sin esto, el temporizador de energía de Windows suspende la
    # laptop tras unos minutos de inactividad (la Fase 3 es autónoma
    # y nadie toca el equipo), lo que CONGELA este subproceso y deja
    # el análisis a medias. Lo activamos aquí y lo liberamos en el
    # 'finally' pase lo que pase.
    _energia_activa = False
    if mod_energia is not None:
        try:
            _energia_activa = mod_energia.prevenir_suspension()
        except Exception:
            _energia_activa = False
    if _energia_activa:
        emit_evento("info",
            mensaje="Suspensión del equipo desactivada durante el análisis.")
    else:
        emit_evento("info",
            mensaje=("AVISO: no se pudo bloquear la suspensión automática. "
                     "Si la laptop se duerme, el análisis se detendrá. "
                     "Conéctala a la corriente y pon la suspensión en "
                     "'Nunca' en Configuración de Windows."))

    try:
        # ── PREPARACIÓN ──────────────────────────────────────
        emit_evento("estado", estado="iniciando", mensaje="Preparando sesión...")

        datos, rutas, num_sesion, modulo = crear_sesion(config)
        emit_evento("info",
            mensaje=f"Sesión {num_sesion} creada",
            sesion=str(rutas['sesion']))

        instrumento = cargar_rubrica(config["rubrica"], modulo)
        emit_evento("info",
            mensaje=f"Rúbrica cargada: {len(instrumento['items'])} ítems")

        # Guardar cortes ANTES de que evaluación los pida
        guardar_cortes_pre(rutas, config, datos["duracion_total"])

        # ── Reanudación: helpers de estado ───────────────────
        if datos.get("_reanudando"):
            emit_evento("info",
                mensaje=("Se encontró un análisis incompleto para este "
                         "contexto. Reanudando desde donde se quedó..."))

        def _fase_ok(n: int) -> bool:
            return (mod_checkpoint is not None
                    and mod_checkpoint.fase_completa(rutas, n))

        def _marca_fase(n: int) -> None:
            if mod_checkpoint is not None:
                mod_checkpoint.marcar_fase(rutas, n)

        # ── HELPER: reportar modelos activos en Ollama ───────
        def _log_ollama_estado(momento: str):
            """Imprime qué modelos tiene Ollama cargados en VRAM."""
            try:
                import subprocess as _sp
                r = _sp.run(["ollama", "ps"], capture_output=True,
                            text=True, timeout=5,
                            encoding="utf-8", errors="ignore")
                lineas = [l.strip() for l in r.stdout.strip().split("\n")
                          if l.strip()]
                if len(lineas) <= 1:
                    print(f"  [{momento}] Ollama: sin modelos cargados en VRAM")
                else:
                    print(f"  [{momento}] Ollama: modelos activos en VRAM:")
                    for l in lineas[1:]:
                        partes = l.split()
                        nombre = partes[0] if partes else "?"
                        # Buscar tamaño (número seguido de GB/MB)
                        tamano = ""
                        for i, t in enumerate(partes):
                            if t in ("GB", "MB") and i > 0:
                                tamano = f"{partes[i-1]} {t}"
                                break
                        print(f"    → {nombre}  {tamano}")
            except Exception:
                pass  # No crítico

        # ── FASE 1: Whisper en subproceso ────────────────────
        emit_evento("fase", fase=1, total=4, nombre="Transcripción de audio")

        if _fase_ok(1) and os.path.exists(rutas["audio_index"]):
            emit_evento("info",
                mensaje="Fase 1 ya estaba completa. Reusando transcripción.")
        else:
            # No está completa: si quedó un audio_index parcial de un intento
            # anterior, lo borramos para que Whisper lo regenere entero.
            if os.path.exists(rutas["audio_index"]):
                try:
                    os.remove(rutas["audio_index"])
                except Exception:
                    pass
            ok = transcribir_con_whisper(
                config["video_path"], rutas, datos
            )
            if not ok:
                emit_evento("error",
                    mensaje="Falló la transcripción. Abortando.")
                return
            _marca_fase(1)

        emit_evento("fase_completa", fase=1)

        # ── FASE 2: Frames ───────────────────────────────────
        emit_evento("fase", fase=2, total=4, nombre="Extracción de frames")
        if _fase_ok(2):
            emit_evento("info",
                mensaje="Fase 2 ya estaba completa. Reusando frames.")
        else:
            from core import frames as mod_frames
            mod_frames.ejecutar(datos, rutas, instrumento)
            _marca_fase(2)
        emit_evento("fase_completa", fase=2)

        # ── FASE 3: Raw con Gemma ────────────────────────────
        emit_evento("fase", fase=3, total=4,
            nombre="Análisis visual (Gemma)")
        if _fase_ok(3):
            emit_evento("info",
                mensaje="Fase 3 ya estaba completa. Reusando descripción visual.")
        else:
            _log_ollama_estado("INICIO Fase 3")
            from core import raw as mod_raw
            # raw.ejecutar reanuda solo, desde el bloque guardado en estado.json
            mod_raw.ejecutar(
                datos, rutas, instrumento,
                config.get("modelo_vision", "gemma3:4b")
            )
            _log_ollama_estado("FIN Fase 3")
            _marca_fase(3)
        emit_evento("fase_completa", fase=3)

        # ── FASE 4: Evaluación con Qwen ──────────────────────
        emit_evento("fase", fase=4, total=4,
            nombre="Evaluación por ítem (Qwen)")
        if _fase_ok(4):
            emit_evento("info",
                mensaje="Fase 4 ya estaba completa. Reusando evaluación.")
        else:
            _log_ollama_estado("INICIO Fase 4")
            from core import evaluacion as mod_eval
            mod_eval.ejecutar(
                datos, rutas, instrumento,
                config.get("modelo_texto", "qwen2.5:7b")
            )
            _log_ollama_estado("FIN Fase 4")
            _marca_fase(4)
        emit_evento("fase_completa", fase=4)

        # ── GENERAR PDF ──────────────────────────────────────
        reporte_json = rutas["reporte"].replace(".txt", ".json")
        reporte_pdf  = rutas["reporte"].replace(".txt", ".pdf")

        if config.get("generar_pdf", True) and os.path.exists(reporte_json):
            emit_evento("info", mensaje="Generando reporte en PDF...")
            try:
                from core import pdf as mod_pdf
                mod_pdf.generar(reporte_json, reporte_pdf)
                emit_evento("info", mensaje="PDF generado.")
            except Exception as e:
                emit_evento("error",
                    mensaje=f"Error generando PDF: {e}")

        # ── COMPLETADO ───────────────────────────────────────
        elapsed = time.time() - t_inicio
        emit_evento("completado",
            mensaje=f"Análisis completo en {int(elapsed//60)} min {int(elapsed%60)} seg",
            reporte_json=reporte_json,
            reporte_pdf=reporte_pdf if os.path.exists(reporte_pdf) else None,
            duracion_s=int(elapsed)
        )

    except Exception as e:
        tb = traceback.format_exc()
        emit_evento("error",
            mensaje=str(e),
            traceback=tb[-1500:])

    finally:
        # Restaurar el comportamiento normal de energía, termine el
        # análisis bien, con error, o por cancelación del usuario.
        if _energia_activa and mod_energia is not None:
            try:
                mod_energia.permitir_suspension()
            except Exception:
                pass
            emit_evento("info",
                mensaje="Configuración de energía restaurada a la normalidad.")


# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python runner.py <config.json> <log.txt>")
        sys.exit(1)

    config_path = sys.argv[1]
    log_path    = sys.argv[2]

    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    # Redirigir stdout al logger
    sys.stdout = StreamLogger(log_path, sys.__stdout__)
    sys.stderr = StreamLogger(log_path, sys.__stderr__)

    emit_evento("inicio",
        mensaje="ArgoSapiens — Análisis iniciado",
        config=config)

    try:
        ejecutar_analisis(config)
    except KeyboardInterrupt:
        emit_evento("cancelado", mensaje="Análisis cancelado por el usuario")
        sys.exit(130)
    except Exception as e:
        emit_evento("error",
            mensaje=f"Error fatal: {e}",
            traceback=traceback.format_exc()[-1500:])
        sys.exit(1)
