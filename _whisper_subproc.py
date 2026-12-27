# -*- coding: utf-8 -*-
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
        f'ffmpeg -i "{video_path}" -vn -acodec pcm_s16le '
        f'-ar 16000 -ac 1 "{audio_wav}" -y',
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
        f.write("ÍNDICE DE AUDIO — ArgoSapiens\n")
        f.write(f"Idioma:   {idioma}\n")
        f.write(f"Usuario:  {contexto.get('nombre_docente', '')}\n\n")
        for seg in segs:
            f.write(f"[{seg.start:.1f}s-{seg.end:.1f}s] {seg.text.strip()}\n")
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
