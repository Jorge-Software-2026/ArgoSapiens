# -*- coding: utf-8 -*-
"""
frames.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Fase 2 — Extracción de frames del video
═══════════════════════════════════════════════════════════════
Responsabilidades:
  - Extraer frames del video según el NIVEL de análisis elegido
  - Guardar todos los frames en la carpeta de temporales
  - Generar un índice de frames (frames_index.json)

PRIORIDAD DE CONFIGURACIÓN:
  1. datos["nivel"]                    ← lo que elige el usuario (web)
  2. instrumento.captura_video         ← legacy (modulo.json)
  3. valores por defecto                ← último recurso

Sin IA — solo OpenCV y PIL.
═══════════════════════════════════════════════════════════════
"""

import os
import json
import cv2
from PIL import Image
from tqdm import tqdm

# Sistema de niveles (Fase B)
from core import niveles as mod_niveles


# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN POR DEFECTO (fallback si no hay nivel ni modulo.json)
# ═══════════════════════════════════════════════════════════════

CHUNK_SEC        = 10  # Coincide con "estandar" del sistema de niveles
FRAMES_PER_CHUNK = 5
MAX_WIDTH        = 640


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def ejecutar(datos: dict, rutas: dict, instrumento: dict = None):
    """
    Punto de entrada llamado por runner.py o main.py.

    Configuración (orden de prioridad):
      1. datos["nivel"]                      → usa core/niveles.py
      2. instrumento.captura_video           → legacy
      3. defaults                             → fallback
    """
    _sep("FASE 2 — Extracción de frames del video")

    # Resolver configuración según prioridad
    config = _obtener_config_captura(datos, instrumento)
    chunk_sec        = config["chunk_sec"]
    frames_per_chunk = config["frames_per_chunk"]
    fuente_config    = config["fuente"]
    nivel_nombre     = config.get("nivel_nombre", "personalizado")

    video_path = datos["video_path"]
    frames_dir = rutas["frames_dir"]
    index_path = os.path.join(
        os.path.dirname(frames_dir), "frames_index.json"
    )

    # Si ya existen frames, preguntar (solo en modo terminal — en web
    # el patch de input() devuelve 'n' y se reusan)
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            idx = json.load(f)
        n = idx.get("total_bloques", 0)
        print(f"  Ya existen frames: {n} bloques.")
        resp = input("  ¿Regenerar? (s/n): ").strip().lower()
        if resp != "s":
            print("  Usando frames existentes.\n")
            _mostrar_resumen(idx)
            return
        _limpiar_frames(frames_dir)

    print(f"  Configuración de captura:")
    print(f"     Nivel: {nivel_nombre}  (fuente: {fuente_config})")
    print(f"     Bloques de {chunk_sec}s")
    print(f"     {frames_per_chunk} frames por bloque  "
          f"({frames_per_chunk / chunk_sec:.1f} fps efectivos)\n")

    indice = _extraer_frames(
        video_path, frames_dir,
        chunk_sec, frames_per_chunk
    )

    # Guardar también el nivel en el índice para trazabilidad
    indice["nivel"]         = config.get("nivel_id", "personalizado")
    indice["nivel_nombre"]  = nivel_nombre
    indice["fuente_config"] = fuente_config

    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(indice, f, ensure_ascii=False, indent=2)

    _mostrar_resumen(indice)


def _obtener_config_captura(datos: dict, instrumento: dict) -> dict:
    """
    Resuelve la configuración de captura siguiendo la prioridad:

      1. datos["nivel"] → consulta core/niveles.py
      2. instrumento["captura_video"] → legacy modulo.json
      3. instrumento["estructura"]["captura_video"] → legacy alternativo
      4. defaults globales

    Devuelve un dict con:
      - chunk_sec
      - frames_per_chunk
      - fuente:         de dónde se obtuvo ('nivel', 'modulo', 'default')
      - nivel_id:       el id del nivel si vino por ese camino
      - nivel_nombre:   nombre legible
    """
    # Prioridad 1: nivel desde datos (flujo web)
    nivel_id = datos.get("nivel") if datos else None
    if nivel_id:
        nivel_config = mod_niveles.resolver(nivel_id)
        return {
            "chunk_sec":        nivel_config["chunk_sec"],
            "frames_per_chunk": nivel_config["frames_per_chunk"],
            "fuente":           "nivel",
            "nivel_id":         nivel_config["id"],
            "nivel_nombre":     nivel_config["nombre"],
        }

    # Prioridad 2 y 3: configuración del módulo (legacy)
    if instrumento:
        captura = None
        if "captura_video" in instrumento:
            captura = instrumento["captura_video"]
        elif "estructura" in instrumento and isinstance(
                instrumento.get("estructura"), dict):
            captura = instrumento["estructura"].get("captura_video")

        if captura and "chunk_sec" in captura:
            return {
                "chunk_sec":        captura.get("chunk_sec", CHUNK_SEC),
                "frames_per_chunk": captura.get("frames_per_chunk", FRAMES_PER_CHUNK),
                "fuente":           "modulo",
                "nivel_id":         None,
                "nivel_nombre":     "personalizado (modulo.json)",
            }

    # Prioridad 4: defaults
    return {
        "chunk_sec":        CHUNK_SEC,
        "frames_per_chunk": FRAMES_PER_CHUNK,
        "fuente":           "default",
        "nivel_id":         None,
        "nivel_nombre":     "default",
    }


# ═══════════════════════════════════════════════════════════════
# EXTRACCIÓN
# ═══════════════════════════════════════════════════════════════

def _extraer_frames(video_path: str, frames_dir: str,
                     chunk_sec: int,
                     frames_per_chunk: int) -> dict:
    """
    Extrae N frames de cada bloque del video.

    Los frames se distribuyen uniformemente dentro del bloque.
    Por ejemplo: chunk_sec=10, frames_per_chunk=5
    → frames en los segundos 0, 2, 4, 6, 8 del bloque
    """
    os.makedirs(frames_dir, exist_ok=True)

    cap          = cv2.VideoCapture(video_path)
    fps          = cap.get(cv2.CAP_PROP_FPS) or 25
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duracion     = int(total_frames / fps)
    f_chunk      = int(fps * chunk_sec)

    # Distribuir frames uniformemente dentro del bloque
    # Si frames_per_chunk = 5 y chunk_sec = 10:
    #   step = 10 / 5 = 2 segundos
    # Si frames_per_chunk = 10 y chunk_sec = 10:
    #   step = 10 / 10 = 1 segundo (1 fps)
    if frames_per_chunk > 0:
        step_seg = chunk_sec / frames_per_chunk
    else:
        step_seg = chunk_sec
    f_step = max(1, int(fps * step_seg))

    n_bloques = len(range(0, total_frames, f_chunk))

    print(f"  Video: {os.path.basename(video_path)}")
    print(f"  Duración: {_seg_a_min(duracion)} min  |  "
          f"Bloques: {n_bloques} x {frames_per_chunk} frames\n")

    bloques = []
    n_ok = n_err = 0

    for idx, i in enumerate(tqdm(range(0, total_frames, f_chunk),
                                  desc="  Extrayendo", total=n_bloques)):
        t0 = i / fps
        t1 = min(t0 + chunk_sec, duracion)

        bloque_dir = os.path.join(frames_dir, f"bloque_{idx:04d}")
        os.makedirs(bloque_dir, exist_ok=True)

        paths = []
        for j in range(frames_per_chunk):
            fp = i + j * f_step
            if fp >= total_frames:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, fp)
            ret, frame = cap.read()
            if not ret:
                continue
            h, w = frame.shape[:2]
            sm = cv2.resize(frame, (MAX_WIDTH, int(h * MAX_WIDTH / w)))
            ruta = os.path.join(bloque_dir, f"frame_{j}.jpg")
            Image.fromarray(
                cv2.cvtColor(sm, cv2.COLOR_BGR2RGB)
            ).save(ruta, quality=85)
            paths.append(ruta)

        bloques.append({
            "bloque":      idx,
            "t_inicio":    round(t0, 2),
            "t_fin":       round(t1, 2),
            "t_inicio_mm": _seg_a_min(int(t0)),
            "t_fin_mm":    _seg_a_min(int(t1)),
            "directorio":  bloque_dir,
            "frames":      paths,
            "n_frames":    len(paths),
        })

        if paths:
            n_ok += 1
        else:
            n_err += 1

    cap.release()

    return {
        "video":         os.path.basename(video_path),
        "duracion_s":    duracion,
        "duracion_mm":   _seg_a_min(duracion),
        "chunk_sec":     chunk_sec,
        "frames_chunk":  frames_per_chunk,
        "step_seg":      round(step_seg, 2),
        "max_width":     MAX_WIDTH,
        "total_bloques": n_bloques,
        "bloques_ok":    n_ok,
        "bloques_error": n_err,
        "frames_dir":    frames_dir,
        "bloques":       bloques,
    }


# ═══════════════════════════════════════════════════════════════
# FUNCIONES DE LECTURA — usadas por raw.py
# ═══════════════════════════════════════════════════════════════

def leer_indice(rutas: dict):
    """Lee el índice de frames. Devuelve dict o None."""
    index_path = os.path.join(
        os.path.dirname(rutas["frames_dir"]), "frames_index.json"
    )
    if not os.path.exists(index_path):
        return None
    with open(index_path, "r", encoding="utf-8") as f:
        return json.load(f)


def obtener_frames_bloque(indice: dict, num_bloque: int) -> list:
    """Rutas de frames de un bloque específico."""
    bloques = indice.get("bloques", [])
    if num_bloque >= len(bloques):
        return []
    return bloques[num_bloque].get("frames", [])


def obtener_metadata_bloque(indice: dict, num_bloque: int) -> dict:
    """Metadata de tiempo de un bloque."""
    bloques = indice.get("bloques", [])
    if num_bloque >= len(bloques):
        return {}
    b = bloques[num_bloque]
    return {
        "t_inicio":    b.get("t_inicio", 0),
        "t_fin":       b.get("t_fin", 0),
        "t_inicio_mm": b.get("t_inicio_mm", "00:00"),
        "t_fin_mm":    b.get("t_fin_mm", "00:00"),
    }


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _limpiar_frames(frames_dir: str):
    import shutil
    if os.path.exists(frames_dir):
        shutil.rmtree(frames_dir)
    os.makedirs(frames_dir, exist_ok=True)
    print("  Frames anteriores eliminados.\n")


def _mostrar_resumen(indice: dict):
    total_f = sum(b.get("n_frames", 0) for b in indice.get("bloques", []))
    tam = _calcular_tamano(indice.get("frames_dir", ""))
    print("  Fase 2 completada:")
    print(f"    Bloques:  {indice.get('bloques_ok', 0)} OK  "
          f"({indice.get('bloques_error', 0)} errores)")
    print(f"    Frames:   {total_f} imágenes")
    if tam:
        print(f"    Tamaño:   {tam:.1f} MB en disco")
    print()


def _calcular_tamano(directorio: str) -> float:
    if not os.path.exists(directorio):
        return 0.0
    total = 0
    for raiz, _, archivos in os.walk(directorio):
        for a in archivos:
            try:
                total += os.path.getsize(os.path.join(raiz, a))
            except OSError:
                pass
    return total / (1024 * 1024)


def _seg_a_min(s: int) -> str:
    return f"{s//60:02d}:{s%60:02d}"


def _sep(titulo: str = ""):
    print(f"\n{'═'*56}")
    if titulo:
        print(f"  {titulo}")
        print(f"{'═'*56}")
