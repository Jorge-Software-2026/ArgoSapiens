# -*- coding: utf-8 -*-
"""
transcribir_cmd.py — ArgoSapiens
═══════════════════════════════════════════════════════════════
Script de transcripción para ejecutar desde Anaconda Prompt.
NO desde Spyder — desde la terminal directamente.

INSTRUCCIONES:
  1. Corre main.py en Spyder → elige S → cierra Spyder
  2. Abre Anaconda Prompt
  3. Escribe:
     conda activate qwen_video
     cd C:/Users/Jorge/Desktop/ArgoSapiens
     python transcribir_cmd.py
  4. El script detecta automáticamente la sesión a transcribir
     (lee la ruta del video desde metadata.json)
  5. Espera 2-4 minutos
  6. Abre Spyder → corre main.py → fases 2, 3, 4

Compatible con TODOS los módulos:
  - Observación de clase
  - Entrevista clínica
  - Oratoria

¿Por qué desde Anaconda Prompt?
  Whisper al procesar audio consume toda la VRAM disponible.
  Desde Anaconda Prompt corre en su propio proceso limpio,
  sin interferir con el kernel de Spyder.
═══════════════════════════════════════════════════════════════
"""

import os
import gc
import re
import json
import subprocess


# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ═══════════════════════════════════════════════════════════════

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# ═══════════════════════════════════════════════════════════════
# BUSCAR SESIONES
# ═══════════════════════════════════════════════════════════════

def buscar_sesiones(base_dir: str) -> list:
    """
    Recorre la carpeta datos/ y devuelve todas las sesiones
    con su metadata, ordenadas por fecha de creación.
    """
    carpeta_datos = os.path.join(base_dir, "datos")
    if not os.path.exists(carpeta_datos):
        return []

    sesiones = []
    for raiz, _, archivos in os.walk(carpeta_datos):
        if "metadata.json" in archivos:
            try:
                with open(os.path.join(raiz, "metadata.json"),
                          "r", encoding="utf-8") as f:
                    meta = json.load(f)
                meta["_ruta_sesion"] = raiz

                # Verificar si la transcripción ya existe
                audio_idx = os.path.join(raiz, "audio_index.txt")
                meta["_transcrita"] = os.path.exists(audio_idx)

                sesiones.append(meta)
            except Exception:
                pass

    sesiones.sort(key=lambda m: m.get("fecha", ""), reverse=True)
    return sesiones


def descripcion_sesion(sesion: dict) -> str:
    """
    Construye una descripción legible de la sesión adaptada
    al tipo de módulo.
    """
    usuario  = sesion.get("usuario", {}).get("nombre",
              sesion.get("docente", {}).get("nombre", "?"))
    modulo   = sesion.get("modulo_nombre", "")
    contexto = sesion.get("contexto", {})

    # Compatibilidad con formato antiguo (sesiones anteriores al cambio)
    if not contexto and "clase" in sesion:
        contexto = sesion["clase"]

    # Construir descripción según el módulo
    detalle = ""
    if contexto.get("materia"):
        detalle = f"{contexto['materia']}"
        if contexto.get("grado_grupo"):
            detalle += f" — {contexto['grado_grupo']}"
    elif contexto.get("especialidad"):
        detalle = f"{contexto['especialidad']}"
        if contexto.get("tipo_entrevista"):
            detalle += f" — {contexto['tipo_entrevista']}"
    elif contexto.get("tipo_discurso") or contexto.get("tema_discurso"):
        detalle = contexto.get("tipo_discurso", "")
        if contexto.get("tema_discurso"):
            detalle += f" — {contexto['tema_discurso']}"

    n_sesion = sesion.get("num_sesion", "?")
    marca    = "✓" if sesion.get("_transcrita") else "○"

    partes = [f"  {marca} [{usuario}]"]
    if modulo:
        partes.append(f"({modulo})")
    if detalle:
        partes.append(f"— {detalle}")
    partes.append(f"| Sesión {n_sesion}")

    return " ".join(partes)


def seleccionar_sesion(sesiones: list) -> dict:
    """
    Permite al usuario elegir una sesión.
    Si solo hay una sin transcribir, va directo a esa.
    """
    pendientes  = [s for s in sesiones if not s.get("_transcrita")]
    transcritas = [s for s in sesiones if s.get("_transcrita")]

    if len(pendientes) == 1 and not transcritas:
        s = pendientes[0]
        print("\n  Solo hay una sesión pendiente:")
        print(descripcion_sesion(s))
        return s

    print("\n  Sesiones disponibles:")
    print("  (○ = sin transcribir, ✓ = ya transcrita)\n")

    todas = pendientes + transcritas
    for i, s in enumerate(todas, 1):
        print(f"  [{i}]" + descripcion_sesion(s)[2:])

    print()
    while True:
        try:
            op = int(input("  ¿Cuál sesión transcribir? → ").strip())
            if 1 <= op <= len(todas):
                return todas[op - 1]
        except ValueError:
            pass
        print(f"  ⚠  Elige entre 1 y {len(todas)}.")


# ═══════════════════════════════════════════════════════════════
# OBTENER RUTA DEL VIDEO
# ═══════════════════════════════════════════════════════════════

def obtener_video_path(sesion: dict, base_dir: str) -> str:
    """
    Obtiene la ruta del video de la sesión.
    Si está guardada en metadata, la usa. Si no, la pide al usuario.
    """
    # Buscar en distintas ubicaciones posibles del metadata
    video_path = (
        sesion.get("video_path")
        or sesion.get("contexto", {}).get("video_path")
        or sesion.get("clase", {}).get("video_path")
        or ""
    )

    # Si no está, ver si hay un video_path.txt en la carpeta de sesión
    if not video_path:
        archivo_video = os.path.join(
            sesion["_ruta_sesion"], "video_path.txt"
        )
        if os.path.exists(archivo_video):
            with open(archivo_video, "r", encoding="utf-8") as f:
                video_path = f.read().strip()

    # Si tampoco, preguntar al usuario
    if not video_path or not os.path.exists(video_path):
        print("\n  ⚠  No se encontró la ruta del video en la sesión.")
        if video_path:
            print(f"  Ruta guardada (no existe): {video_path}")
        print("\n  Indica la ruta completa del video:")
        print("  (puedes arrastrarlo aquí o pegar la ruta)")

        while True:
            video_path = input("  → ").strip().strip('"').strip("'")
            if os.path.exists(video_path):
                # Guardar para futuras corridas
                archivo_video = os.path.join(
                    sesion["_ruta_sesion"], "video_path.txt"
                )
                with open(archivo_video, "w", encoding="utf-8") as f:
                    f.write(video_path)
                print("  ✓ Ruta guardada para futuras corridas.")
                break
            print(f"  ✗ No se encontró: {video_path}")
            print("  Intenta de nuevo:")

    return video_path


# ═══════════════════════════════════════════════════════════════
# TRANSCRIPCIÓN
# ═══════════════════════════════════════════════════════════════

def ejecutar(sesion: dict, video_path: str):
    """Ejecuta la extracción de audio y transcripción con Whisper."""
    ruta_sesion = sesion["_ruta_sesion"]
    usuario     = sesion.get("usuario", {}).get("nombre",
                  sesion.get("docente", {}).get("nombre", ""))

    # Información de contexto para el encabezado del audio_index
    contexto = sesion.get("contexto", sesion.get("clase", {}))

    carpeta_temp = os.path.join(
        BASE_DIR, "datos", _limpiar(usuario), "temporales"
    )
    os.makedirs(carpeta_temp, exist_ok=True)

    audio_wav   = os.path.join(carpeta_temp, "audio.wav")
    audio_index = os.path.join(ruta_sesion, "audio_index.txt")

    # Si ya existe transcripción
    if os.path.exists(audio_index):
        n = _contar_segmentos(audio_index)
        print(f"\n  ⚠  Ya existe una transcripción ({n} segmentos).")
        resp = input("     ¿Regenerar? (s/n): ").strip().lower()
        if resp != "s":
            print("  ✓ Usando transcripción existente.")
            _siguiente_paso()
            return
        os.remove(audio_index)

    # ── Paso 1: Extraer audio ─────────────────────────────────
    print(f"\n  Video: {os.path.basename(video_path)}")
    print("  Paso 1 — Extrayendo audio con ffmpeg...")
    if os.path.exists(audio_wav):
        os.remove(audio_wav)

    subprocess.run(
        f'ffmpeg -i "{video_path}" -vn -acodec pcm_s16le '
        f'-ar 16000 -ac 1 "{audio_wav}" -y',
        shell=True, capture_output=True
    )

    if not os.path.exists(audio_wav):
        print("  ✗ ffmpeg no pudo extraer el audio.")
        print("    Verifica con: ffmpeg -version")
        return

    size_mb = os.path.getsize(audio_wav) / (1024 * 1024)
    print(f"     ✓ Audio extraído: {size_mb:.1f} MB\n")

    # ── Paso 2: Transcribir ───────────────────────────────────
    print("  Paso 2 — Transcribiendo con Whisper medium (GPU)...")
    print("  Procesando... (2-4 minutos)\n")

    try:
        from faster_whisper import WhisperModel

        modelo = WhisperModel("medium", device="cuda", compute_type="float16")
        segs, info = modelo.transcribe(audio_wav, task="transcribe")
        idioma_detectado = info.language if info else "es"

        count = 0
        with open(audio_index, "w", encoding="utf-8") as f:
            f.write("ÍNDICE DE AUDIO — ArgoSapiens\n")
            f.write(f"Idioma:   {idioma_detectado}\n")
            f.write(f"Usuario:  {usuario}\n")

            # Encabezado adaptado al módulo
            if contexto.get("materia"):
                f.write(f"Materia:  {contexto['materia']}")
                if contexto.get("tema_clase"):
                    f.write(f" — Tema: {contexto['tema_clase']}")
                f.write("\n")
            elif contexto.get("especialidad"):
                f.write(f"Especialidad: {contexto['especialidad']}")
                if contexto.get("motivo_consulta"):
                    f.write(f" — Motivo: {contexto['motivo_consulta']}")
                f.write("\n")
            elif contexto.get("tipo_discurso"):
                f.write(f"Discurso: {contexto['tipo_discurso']}")
                if contexto.get("tema_discurso"):
                    f.write(f" — Tema: {contexto['tema_discurso']}")
                f.write("\n")

            descripcion = (
                contexto.get("descripcion_clase")
                or contexto.get("descripcion_entrevista")
                or contexto.get("descripcion_discurso")
                or ""
            )
            if descripcion:
                f.write(f"Contexto: {descripcion}\n")
            f.write("\n")

            for seg in segs:
                line = f"[{seg.start:.1f}s-{seg.end:.1f}s] {seg.text.strip()}\n"
                f.write(line)
                count += 1
                if count % 50 == 0:
                    mins = int(seg.end // 60)
                    segs_t = int(seg.end % 60)
                    print(f"     Procesado hasta: {mins:02d}:{segs_t:02d} "
                          f"({count} segmentos)...")

        # Limpiar GPU
        del modelo
        gc.collect()
        try:
            import torch
            torch.cuda.empty_cache()
        except ImportError:
            pass

        # Eliminar WAV temporal
        if os.path.exists(audio_wav):
            os.remove(audio_wav)

        print(f"\n  ✓ Transcripción completa: {count} segmentos")
        print("  ✓ Guardada en:")
        print(f"    {audio_index}")
        _siguiente_paso()

    except Exception as e:
        print(f"\n  ✗ Error: {e}")
        if os.path.exists(audio_wav):
            os.remove(audio_wav)


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _siguiente_paso():
    print("\n" + "═"*56)
    print("  SIGUIENTE PASO:")
    print("  1. Abre Spyder")
    print("  2. Corre main.py")
    print("  3. Selecciona el mismo perfil")
    print("  4. Elige analizar y continúa el flujo")
    print("  5. En Fase 1 responde 'n' (no regenerar audio)")
    print("  6. Continúa con fases 2, 3, 4")
    print("═"*56)
    input("\n  Presiona Enter para cerrar...")


def _contar_segmentos(ruta: str) -> int:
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


def _limpiar(texto: str) -> str:
    for c in r'\/:*?"<>|':
        texto = texto.replace(c, "_")
    return texto.strip()


# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    print("\n╔══════════════════════════════════════════════════════╗")
    print("║         ARGOSAPIENS — Transcripción de audio         ║")
    print("║            (ejecutar desde Anaconda Prompt)          ║")
    print("╚══════════════════════════════════════════════════════╝\n")

    print("  Buscando sesiones...")
    sesiones = buscar_sesiones(BASE_DIR)

    if not sesiones:
        print("  ✗ No se encontraron sesiones.")
        print("  Corre main.py primero y elige la opción [S].")
        input("\n  Presiona Enter para cerrar...")
        return

    sesion = seleccionar_sesion(sesiones)

    # Mostrar info de la sesión seleccionada
    usuario  = sesion.get("usuario", {}).get("nombre",
              sesion.get("docente", {}).get("nombre", "?"))
    modulo   = sesion.get("modulo_nombre", "")
    print(f"\n  Sesión: {usuario}")
    if modulo:
        print(f"  Módulo: {modulo}")
    print(f"  Carpeta: {os.path.normpath(sesion['_ruta_sesion'])}")

    resp = input("\n  ¿Proceder con la transcripción? (s/n): ").strip().lower()
    if resp != "s":
        print("\n  Cancelado.\n")
        return

    # Obtener ruta del video (puede preguntar al usuario si no la encuentra)
    video_path = obtener_video_path(sesion, BASE_DIR)

    if not video_path:
        print("\n  ✗ No se pudo obtener la ruta del video.")
        input("  Presiona Enter para cerrar...")
        return

    ejecutar(sesion, video_path)


if __name__ == "__main__":
    main()
