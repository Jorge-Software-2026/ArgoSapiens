# -*- coding: utf-8 -*-
"""
niveles.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Sistema de niveles de complejidad de análisis.

Cada nivel determina cuántos frames se extraen del video y se
envían a Gemma para análisis visual. Los modelos NO cambian
entre niveles — eso se decidió como una sección "Avanzado" futura.

NIVELES DEFINIDOS:
  - bajo     : 0.2 fps (chunks de 10s, 2 frames)
  - estandar : 0.5 fps (chunks de 10s, 5 frames)
  - alto     : 1.0 fps (chunks de 10s, 10 frames)
  - maximo   : 2.0 fps (chunks de 5s, 10 frames)

USO:
  from core import niveles
  config = niveles.resolver("estandar")
  # config = {"chunk_sec": 10, "frames_per_chunk": 5, ...}

═══════════════════════════════════════════════════════════════
"""

# ═══════════════════════════════════════════════════════════════
# DEFINICIONES DE NIVELES
# ═══════════════════════════════════════════════════════════════
# Cada nivel es la combinación de:
#   - chunk_sec:        duración de cada bloque de video (en segundos)
#   - frames_per_chunk: cuántos frames se envían a Gemma por bloque
#
# La frecuencia efectiva (fps) se deriva: frames_per_chunk / chunk_sec
#
# Mantener la regla: ningún chunk supera 10 frames simultáneos
# (limitación práctica de Gemma 4B con múltiples imágenes).

NIVELES = {
    "bajo": {
        "id":              "bajo",
        "nombre":          "Bajo",
        "descripcion":     "Análisis ligero, ideal para pruebas o equipos modestos.",
        "chunk_sec":       10,
        "frames_per_chunk": 2,
        "fps":             0.2,
        "frames_por_min":  12,
        "color":           "#6B7280",  # gris
    },
    "estandar": {
        "id":              "estandar",
        "nombre":          "Estándar",
        "descripcion":     "Análisis equilibrado para uso general. Recomendado por defecto.",
        "chunk_sec":       10,
        "frames_per_chunk": 5,
        "fps":             0.5,
        "frames_por_min":  30,
        "color":           "#2563EB",  # azul
    },
    "alto": {
        "id":              "alto",
        "nombre":          "Alto",
        "descripcion":     "Análisis detallado, captura matices de gestualidad.",
        "chunk_sec":       10,
        "frames_per_chunk": 10,
        "fps":             1.0,
        "frames_por_min":  60,
        "color":           "#D97706",  # ámbar
    },
    "maximo": {
        "id":              "maximo",
        "nombre":          "Máximo",
        "descripcion":     "Análisis exhaustivo para investigación. Tiempo de procesamiento alto.",
        "chunk_sec":       5,    # chunks más cortos para no saturar Gemma con 20 frames
        "frames_per_chunk": 10,
        "fps":             2.0,
        "frames_por_min":  120,
        "color":           "#B91C1C",  # rojo
    },
}


# Recomendaciones por módulo
# Estas indican qué nivel viene preseleccionado en el wizard
NIVELES_RECOMENDADOS = {
    "observacion_clase":  "estandar",
    "entrevista_clinica": "alto",
    "oratoria":           "estandar",
    "libre":              "estandar",  # módulo libre futuro
}


# Nivel por defecto si todo lo demás falla
NIVEL_DEFECTO = "estandar"


# ═══════════════════════════════════════════════════════════════
# FUNCIONES PÚBLICAS
# ═══════════════════════════════════════════════════════════════

def resolver(nivel_id: str) -> dict:
    """
    Devuelve la configuración completa de un nivel.

    Args:
        nivel_id: 'bajo' | 'estandar' | 'alto' | 'maximo'

    Returns:
        dict con la configuración del nivel.
        Si nivel_id no es válido, devuelve el nivel por defecto (estándar).

    Ejemplo:
        config = resolver("alto")
        # → {"chunk_sec": 10, "frames_per_chunk": 10, "fps": 1.0, ...}
    """
    if not nivel_id:
        return NIVELES[NIVEL_DEFECTO]

    nivel_id = nivel_id.strip().lower()
    if nivel_id not in NIVELES:
        return NIVELES[NIVEL_DEFECTO]

    return NIVELES[nivel_id]


def recomendado_para_modulo(modulo_id: str) -> str:
    """
    Devuelve el nivel recomendado para un módulo específico.

    Args:
        modulo_id: 'observacion_clase' | 'entrevista_clinica' | 'oratoria' | 'libre'

    Returns:
        nombre del nivel recomendado (string).
        Si el módulo no existe, devuelve 'estandar'.
    """
    if not modulo_id:
        return NIVEL_DEFECTO
    return NIVELES_RECOMENDADOS.get(modulo_id.strip().lower(), NIVEL_DEFECTO)


def listar() -> list:
    """
    Devuelve la lista completa de niveles, ordenados de menor a mayor.
    Útil para el frontend (mostrar opciones en el wizard).
    """
    return [NIVELES[k] for k in ["bajo", "estandar", "alto", "maximo"]]


def estimar_frames_totales(nivel_id: str, duracion_segundos: int) -> int:
    """
    Estima cuántos frames se extraerán de un video de duración dada
    para un nivel específico.

    Útil para mostrar al usuario "se procesarán N frames" en la confirmación.

    Args:
        nivel_id: nombre del nivel
        duracion_segundos: duración total del video en segundos

    Returns:
        número estimado de frames
    """
    config = resolver(nivel_id)
    chunks = max(1, duracion_segundos // config["chunk_sec"])
    return chunks * config["frames_per_chunk"]


def estimar_tiempo_analisis(nivel_id: str, duracion_segundos: int,
                              num_items_rubrica: int = 15) -> dict:
    """
    Estima el tiempo total que tomará el análisis en este nivel.

    Estimaciones calibradas con mediciones REALES en RTX 4060:
      - Whisper transcripción: ~8% del tiempo del video
      - Frames extraction: ~1 seg / 10 frames
      - Gemma raw analysis: ~1.1 seg / FRAME (escala con frames_per_chunk)
      - Qwen evaluation: ~10 seg / ítem de rúbrica

    Calibración basada en análisis real:
      - Video 11:47 min, nivel Alto (71 bloques × 10 frames):
        Gemma tardó 13:09 (~11.1 s/bloque = 1.11 s/frame)
        Qwen tardó 2:36 (~10.4 s/ítem)
        Whisper tardó 57s (~8% del video)
      - Video 21:51 min, nivel Estándar (132 bloques × 5 frames):
        Gemma tardó 15:32 (~7.07 s/bloque = 1.41 s/frame)
        Qwen tardó 3:45 (~15 s/ítem)
        Whisper tardó 96s (~7% del video)

    Args:
        nivel_id:              nombre del nivel
        duracion_segundos:     duración del video
        num_items_rubrica:     cantidad de ítems en la rúbrica

    Returns:
        dict con desglose y total
    """
    config = resolver(nivel_id)
    chunks = max(1, duracion_segundos // config["chunk_sec"])
    frames_totales = chunks * config["frames_per_chunk"]

    # Fases calibradas con datos reales
    seg_whisper  = duracion_segundos * 0.08            # 8% de duración
    seg_frames   = frames_totales / 10                 # 1s por cada 10 frames
    seg_gemma    = frames_totales * 1.2                # ~1.2s por frame
    seg_qwen     = num_items_rubrica * 12              # ~12s por ítem
    seg_overhead = 30                                  # carga modelos, PDF, etc.

    total = seg_whisper + seg_frames + seg_gemma + seg_qwen + seg_overhead

    return {
        "nivel":               nivel_id,
        "chunks":              chunks,
        "frames_totales":      frames_totales,
        "seg_whisper":         round(seg_whisper),
        "seg_frames":          round(seg_frames),
        "seg_gemma":           round(seg_gemma),
        "seg_qwen":            round(seg_qwen),
        "seg_overhead":        round(seg_overhead),
        "seg_total":           round(total),
        "min_total":           round(total / 60, 1),
    }


# ═══════════════════════════════════════════════════════════════
# CLI para pruebas
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("\n" + "═" * 60)
    print("  ARGOSAPIENS — SISTEMA DE NIVELES")
    print("═" * 60 + "\n")

    print("  Niveles disponibles:")
    print("  " + "─" * 56)
    for nivel in listar():
        print(f"  {nivel['nombre']:10s} {nivel['fps']:4.1f} fps  "
              f"({nivel['chunk_sec']}s/{nivel['frames_per_chunk']} frames)  "
              f"= {nivel['frames_por_min']:3d} frames/min")
    print()

    print("  Recomendaciones por módulo:")
    print("  " + "─" * 56)
    for mod, nivel in NIVELES_RECOMENDADOS.items():
        print(f"    {mod:25s} → {nivel}")
    print()

    print("  Ejemplo: Video de 15 minutos (900s) con 15 ítems:")
    print("  " + "─" * 56)
    for nivel_id in ["bajo", "estandar", "alto", "maximo"]:
        est = estimar_tiempo_analisis(nivel_id, 900, 15)
        print(f"    {nivel_id:10s}: {est['frames_totales']:4d} frames, "
              f"~{est['min_total']:5.1f} min")
    print()
