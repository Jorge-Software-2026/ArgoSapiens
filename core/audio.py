# -*- coding: utf-8 -*-
"""
audio.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Fase 1 — Extracción de audio y transcripción
═══════════════════════════════════════════════════════════════
Responsabilidades:
  - Extraer audio del video con ffmpeg (sin IA)
  - Transcribir con Whisper en GPU
  - Guardar transcripción indexada por tiempo en audio_index.txt
  - Eliminar Whisper de VRAM al terminar
  - Eliminar archivo WAV temporal

Sin Gemma — la GPU queda libre al terminar este módulo.
═══════════════════════════════════════════════════════════════
"""

import os
import re
import gc
import subprocess


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def ejecutar(datos: dict, rutas: dict):
    """
    Punto de entrada llamado por main.py.
    Orquesta la extracción y transcripción de audio.
    """
    _sep("FASE 1 — Extracción de audio y transcripción")

    video_path  = datos["video_path"]
    audio_wav   = rutas["audio_wav"]
    audio_index = rutas["audio_index"]

    # Si ya existe el audio_index, preguntar si regenerar
    if os.path.exists(audio_index):
        print(f"  ⚠  Ya existe: {os.path.basename(audio_index)}")
        resp = input("     ¿Regenerar? (s/n): ").strip().lower()
        if resp != "s":
            print("     Usando transcripción existente.\n")
            n = _contar_segmentos(audio_index)
            print(f"  ✓ {n} segmentos de audio disponibles.\n")
            return
        # Eliminar el existente para regenerar
        os.remove(audio_index)

    # Paso 1a — Extraer audio con ffmpeg
    exito = _extraer_audio(video_path, audio_wav)
    if not exito:
        print("  ⚠  Continuando sin audio — el análisis visual seguirá adelante.\n")
        return

    # Paso 1b — Transcribir con Whisper en GPU
    print("  ⚠  IMPORTANTE: Si el kernel colapsa aquí,")
    print("     usa transcribir.py (script independiente)")
    print("     antes de correr main.py.\n")
    _transcribir_audio(audio_wav, audio_index, datos)

    # Paso 1c — Verificar resultado
    if os.path.exists(audio_index):
        n = _contar_segmentos(audio_index)
        print(f"\n  ✓ Fase 1 completada: {n} segmentos transcritos.")
        print(f"  ✓ Guardado en: {os.path.basename(audio_index)}")
        print("  ✓ Whisper eliminado de VRAM — GPU lista para Gemma.\n")
    else:
        print("  ⚠  No se generó el archivo de transcripción.\n")


# ═══════════════════════════════════════════════════════════════
# PASO 1a — EXTRACCIÓN DE AUDIO
# ═══════════════════════════════════════════════════════════════

def _extraer_audio(video_path: str, audio_wav: str) -> bool:
    """
    Extrae el audio del video a un archivo WAV temporal usando ffmpeg.
    Devuelve True si el archivo fue creado correctamente.
    """
    print("  Paso 1a — Extrayendo audio con ffmpeg...")

    # Asegurar que la carpeta temporal existe
    os.makedirs(os.path.dirname(audio_wav), exist_ok=True)

    # Eliminar WAV anterior si existe
    if os.path.exists(audio_wav):
        os.remove(audio_wav)

    resultado = subprocess.run(
        f'ffmpeg -i "{video_path}" -vn -acodec pcm_s16le '
        f'-ar 16000 -ac 1 "{audio_wav}" -y',
        shell=True,
        capture_output=True
    )

    if not os.path.exists(audio_wav):
        print("  ✗ ffmpeg no pudo extraer el audio.")
        print("    Verifica que ffmpeg está instalado: ejecuta 'ffmpeg -version' en Anaconda Prompt.")
        return False

    size_mb = os.path.getsize(audio_wav) / (1024 * 1024)
    print(f"     ✓ Audio extraído: {size_mb:.1f} MB\n")
    return True


# ═══════════════════════════════════════════════════════════════
# PASO 1b — TRANSCRIPCIÓN CON WHISPER
# ═══════════════════════════════════════════════════════════════

def _transcribir_audio(audio_wav: str, audio_index: str, datos: dict):
    """
    Transcribe el audio con Whisper medium en GPU.
    Guarda el resultado en audio_index.txt con formato [Xs-Ys] texto.
    Elimina Whisper de VRAM y el WAV temporal al terminar.
    """
    print("  Paso 1b — Transcribiendo con Whisper (GPU)...")
    print("  Nota: Gemma no debe estar en VRAM. Si hay problemas,")
    print("  reinicia Spyder y ejecuta solo la Fase 1 primero.\n")

    try:
        from faster_whisper import WhisperModel

        # Cargar Whisper en GPU
        modelo_whisper = WhisperModel("medium", device="cuda", compute_type="float16")

        # Transcribir — task="translate" convierte cualquier idioma a inglés
        # Cambiar a task="transcribe" si se quiere el idioma original
        segmentos, info = modelo_whisper.transcribe(audio_wav, task="translate")

        # Encabezado del archivo de índice
        nombre_video = os.path.basename(datos.get("video_path", "video"))
        docente      = datos.get("nombre_docente", "")
        materia      = datos.get("materia", "")
        tema         = datos.get("tema_clase", "")
        descripcion  = datos.get("descripcion_clase", "")

        with open(audio_index, "w", encoding="utf-8") as f:
            f.write("ÍNDICE DE AUDIO — ArgoSapiens\n")
            f.write(f"Video:    {nombre_video}\n")
            f.write(f"Docente:  {docente}\n")
            f.write(f"Materia:  {materia}")
            if tema:
                f.write(f" — Tema: {tema}")
            f.write("\n")
            if descripcion:
                f.write(f"Contexto: {descripcion}\n")
            f.write("\n")

            count = 0
            for seg in segmentos:
                f.write(f"[{seg.start:.1f}s-{seg.end:.1f}s] {seg.text.strip()}\n")
                count += 1

        # Eliminar Whisper de GPU completamente
        del modelo_whisper
        gc.collect()

        try:
            import torch
            torch.cuda.empty_cache()
            print("     ✓ Caché CUDA liberada.")
        except ImportError:
            pass

    except Exception as e:
        print(f"  ✗ Error en Whisper: {e}")
        print("    El análisis puede continuar sin transcripción de audio.")

    finally:
        # Siempre eliminar el WAV temporal, haya error o no
        if os.path.exists(audio_wav):
            os.remove(audio_wav)
            print("     ✓ Archivo WAV temporal eliminado.")


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN DE LECTURA — usada por otros módulos
# ═══════════════════════════════════════════════════════════════

def leer_audio_index(audio_index: str) -> list:
    """
    Lee el archivo audio_index.txt y devuelve una lista de segmentos.
    Cada segmento es un dict con: start, end, text.

    Usado por raw.py para obtener el contexto de audio por bloque.
    """
    if not os.path.exists(audio_index):
        return []

    patron = re.compile(r'\[(\d+\.?\d*)s-(\d+\.?\d*)s\]\s*(.*)')
    segmentos = []

    with open(audio_index, "r", encoding="utf-8") as f:
        for linea in f:
            m = patron.match(linea.strip())
            if m:
                segmentos.append({
                    "start": float(m.group(1)),
                    "end":   float(m.group(2)),
                    "text":  m.group(3)
                })

    return segmentos


# ═══════════════════════════════════════════════════════════════
# UTILIDADES INTERNAS
# ═══════════════════════════════════════════════════════════════

def _contar_segmentos(audio_index: str) -> int:
    """Cuenta cuántos segmentos tiene el archivo de índice."""
    if not os.path.exists(audio_index):
        return 0
    patron = re.compile(r'\[\d+\.?\d*s-\d+\.?\d*s\]')
    count = 0
    with open(audio_index, "r", encoding="utf-8") as f:
        for linea in f:
            if patron.match(linea.strip()):
                count += 1
    return count


def _sep(titulo: str = ""):
    print(f"\n{'═' * 56}")
    if titulo:
        print(f"  {titulo}")
        print(f"{'═' * 56}")
