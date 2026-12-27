# -*- coding: utf-8 -*-
"""
raw.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Fase 3 — Raw description
═══════════════════════════════════════════════════════════════
Responsabilidades:
  - Leer frames ya extraídos por Fase 2 (no extrae nada nuevo)
  - Combinar frames con contexto de audio por bloque
  - Llamar a Gemma una vez por bloque
  - Escribir el Raw Log línea por línea conforme avanza
  - Gemma permanece en VRAM durante todo el ciclo

Gemma entra aquí por primera vez.
La VRAM debe estar limpia al iniciar esta fase.
═══════════════════════════════════════════════════════════════
"""

import os
import re
from ollama import chat
from tqdm import tqdm

from core import audio as mod_audio
from core import frames as mod_frames
from core import checkpoint as mod_checkpoint


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def ejecutar(datos: dict, rutas: dict, instrumento: dict, modelo: str):
    """Punto de entrada llamado por main.py."""
    _sep("FASE 3 — Raw description (Gemma)")

    raw_path = rutas["raw"]

    # ── Punto de reanudación ─────────────────────────────────────
    # progreso_fase3 = índice del próximo bloque pendiente. Si es 0,
    # empezamos de cero; si es > 0, retomamos donde se cortó (corte de
    # luz, suspensión, etc.) SIN repetir lo ya hecho ni reescribir el
    # encabezado. Si no hay estado.json (p. ej. corrida de consola),
    # devuelve 0 y se comporta como antes (regenerar desde el inicio).
    inicio = mod_checkpoint.progreso_fase3(rutas)
    raw_existe = os.path.exists(raw_path)
    reanudar = inicio > 0 and raw_existe

    # Cargar audio indexado
    audio_segs = mod_audio.leer_audio_index(rutas["audio_index"])
    if not audio_segs:
        print("  ⚠  No se encontró audio_index.txt.")
        print("  El análisis continuará solo con información visual.\n")

    # Cargar índice de frames
    indice_frames = mod_frames.leer_indice(rutas)
    if indice_frames is None:
        raise FileNotFoundError(
            "No se encontró el índice de frames.\n"
            "Ejecuta la Fase 2 antes de continuar."
        )

    n_bloques = indice_frames.get("total_bloques", 0)
    duracion  = indice_frames.get("duracion_mm", "?")

    # Si ya estaban todos los bloques hechos, no hay nada que rehacer.
    if reanudar and inicio >= n_bloques:
        print(f"  Raw Log ya completo ({n_bloques} bloques). Reusando.\n")
        return

    # Obtener terminología del módulo
    termi = _obtener_terminologia(instrumento)

    # Contexto enriquecido para el prompt
    contexto = _construir_contexto(datos, instrumento, termi)

    print(f"  Bloques a analizar: {n_bloques}")
    print(f"  Duración del video: {duracion} min")
    print(f"  Modelo: {modelo}")
    print(f"  Contexto cargado: {'Sí' if contexto else 'No'}")
    if reanudar:
        print(f"  ↻ Reanudando desde el bloque {inicio}/{n_bloques} "
              f"(ya había {inicio} hechos).\n")
    else:
        print()

    # Inicializar Raw Log con terminología adaptada.
    # Solo se (re)escribe el encabezado cuando empezamos de cero; al
    # reanudar, conservamos lo ya escrito y abrimos en modo "append".
    if not reanudar:
        inicio = 0
        actor_label = termi["actor"].capitalize()
        tipo_label  = termi["tipo_evento"].capitalize()

        with open(raw_path, "w", encoding="utf-8") as f:
            f.write(f"RAW LOG — ArgoSapiens ({tipo_label})\n")
            f.write(f"{actor_label}:  {datos.get('nombre_docente', '')}\n")
            # Datos contextuales relevantes según módulo
            if datos.get('materia'):
                f.write(f"Materia:  {datos.get('materia', '')}")
                tema = datos.get('tema_clase', '')
                if tema:
                    f.write(f" — Tema: {tema}")
                f.write("\n")
            elif datos.get('especialidad'):
                f.write(f"Especialidad:  {datos.get('especialidad', '')}")
                motivo = datos.get('motivo_consulta', '')
                if motivo:
                    f.write(f" — Motivo: {motivo}")
                f.write("\n")
            elif datos.get('tipo_discurso'):
                f.write(f"Tipo:  {datos.get('tipo_discurso', '')}")
                tema = datos.get('tema_discurso', '')
                if tema:
                    f.write(f" — Tema: {tema}")
                f.write("\n")
            f.write("\n")
        # Estado: arrancamos la fase 3 en el bloque 0
        mod_checkpoint.marcar_progreso_fase3(rutas, 0)

    # Ciclo principal — Gemma permanece en VRAM
    ok = err = 0

    for idx in tqdm(range(inicio, n_bloques), desc="  Analizando bloques",
                    initial=inicio, total=n_bloques):

        # Obtener frames y metadata del bloque
        frames   = mod_frames.obtener_frames_bloque(indice_frames, idx)
        metadata = mod_frames.obtener_metadata_bloque(indice_frames, idx)

        if not frames:
            # Aun sin frames, este bloque queda "procesado": avanzar el
            # checkpoint para no repetirlo al reanudar.
            mod_checkpoint.marcar_progreso_fase3(rutas, idx + 1)
            continue

        t0     = metadata.get("t_inicio", 0)
        t1     = metadata.get("t_fin", 0)
        t0_mm  = metadata.get("t_inicio_mm", "00:00")
        t1_mm  = metadata.get("t_fin_mm", "00:00")

        # Obtener texto de audio para este bloque
        audio_txt = _obtener_audio_bloque(audio_segs, t0, t1)

        # Construir prompt
        prompt = _construir_prompt_raw(
            frames, t0_mm, t1_mm, audio_txt, contexto, datos, termi
        )

        # Llamar a Gemma
        # keep_alive="10m" mantiene el modelo cargado en VRAM durante todo
        # el análisis, evitando que Ollama lo descargue y recargue entre
        # bloques (la recarga en frío cuesta ~90s).
        try:
            res = chat(
                model=modelo,
                messages=[{
                    "role":    "user",
                    "content": prompt,
                    "images":  frames,
                }],
                keep_alive="10m"
            )
            descripcion = res.message.content.strip()
            # Limpiar respuestas que empiecen con saludos o preambulosn
            descripcion = _limpiar_respuesta(descripcion)
            linea = f"[{t0_mm}-{t1_mm}]: {descripcion}\n"
            ok += 1

        except Exception as e:
            linea = f"[{t0_mm}-{t1_mm}]: Error al procesar: {e}\n"
            err += 1

        # Escribir al Raw Log inmediatamente y AVANZAR el checkpoint.
        # El orden importa: primero la línea, luego el checkpoint, para
        # que si se corta entre ambos, a lo sumo se repita 1 bloque (no
        # se pierde ninguno).
        with open(raw_path, "a", encoding="utf-8") as f:
            f.write(linea)
        mod_checkpoint.marcar_progreso_fase3(rutas, idx + 1)

    # Resumen
    print("\n  Fase 3 completada:")
    print(f"    Bloques analizados en esta corrida: {ok}/{n_bloques - inicio}")
    if err:
        print(f"    Errores: {err}")
    print(f"    Raw Log guardado en: {os.path.basename(raw_path)}\n")


# ═══════════════════════════════════════════════════════════════
# CONSTRUCCIÓN DE PROMPTS
# ═══════════════════════════════════════════════════════════════

def _obtener_terminologia(instrumento: dict) -> dict:
    """
    Extrae la terminología del módulo activo.
    Si no la tiene definida, usa fallback de 'clase'.
    """
    defaults = {
        "tipo_evento":     "clase",
        "actor":           "docente",
        "verbo_observar":  "una clase",
        "audiencia":       "estudiantes",
    }
    if not instrumento:
        return defaults

    # La terminología puede venir en instrumento o en su módulo asociado
    termi = (
        instrumento.get("terminologia")
        or instrumento.get("modulo", {}).get("terminologia")
        or defaults
    )
    # Asegurar que tenga todas las claves
    return {**defaults, **termi}


def _construir_contexto(datos: dict, instrumento: dict,
                         termi: dict) -> str:
    """
    Construye el contexto a partir de los datos del usuario,
    adaptado al tipo de módulo (clase / entrevista / discurso / otro).
    """
    partes = []

    # ── Módulo de clase ─────────────────────────────────────────
    if datos.get("nivel_educativo") or datos.get("materia"):
        nivel   = datos.get("nivel_educativo", "")
        grado   = datos.get("grado_grupo", "")
        materia = datos.get("materia", "")
        tema    = datos.get("tema_clase", "")
        desc    = datos.get("descripcion_clase", "")

        if nivel and materia:
            partes.append(
                f"Esta es una clase de {materia} de {nivel}, {grado}."
            )
        elif materia:
            partes.append(f"Esta es una clase de {materia}.")
        if tema:
            partes.append(f"El tema de la clase es: {tema}.")
        if desc:
            partes.append(f"Descripción: {desc}")

    # ── Módulo de entrevista clínica ────────────────────────────
    elif datos.get("especialidad") or datos.get("tipo_entrevista"):
        especialidad = datos.get("especialidad", "")
        nivel_form   = datos.get("nivel_formacion", "")
        tipo_entr    = datos.get("tipo_entrevista", "")
        motivo       = datos.get("motivo_consulta", "")
        desc         = datos.get("descripcion_entrevista", "")

        if tipo_entr and especialidad:
            partes.append(
                f"Esta es una entrevista clínica de tipo {tipo_entr} "
                f"en {especialidad}."
            )
        elif especialidad:
            partes.append(f"Entrevista clínica de {especialidad}.")
        if nivel_form:
            partes.append(f"El profesional es: {nivel_form}.")
        if motivo:
            partes.append(f"Motivo de consulta: {motivo}.")
        if desc:
            partes.append(f"Contexto: {desc}")

    # ── Módulo de oratoria ──────────────────────────────────────
    elif datos.get("tipo_discurso") or datos.get("tema_discurso"):
        tipo_disc = datos.get("tipo_discurso", "")
        publico   = datos.get("publico_objetivo", "")
        tema      = datos.get("tema_discurso", "")
        desc      = datos.get("descripcion_discurso", "")

        if tipo_disc and tema:
            partes.append(
                f"Este es un discurso {tipo_disc} sobre: {tema}."
            )
        elif tema:
            partes.append(f"Discurso sobre: {tema}.")
        if publico:
            partes.append(f"Dirigido a: {publico}.")
        if desc:
            partes.append(f"Contexto: {desc}")

    # ── Fallback genérico ───────────────────────────────────────
    else:
        partes.append(
            f"Observación de {termi['verbo_observar']} a cargo del "
            f"{termi['actor']}."
        )

    return " ".join(partes)


def _construir_prompt_raw(frames: list, t0: str, t1: str,
                           audio: str, contexto: str,
                           datos: dict, termi: dict) -> str:
    """
    Construye el prompt para el análisis visual de un bloque.
    Usa terminología específica del módulo (clase / discurso / entrevista).
    """
    n_frames        = len(frames)
    tipo_evento     = termi["tipo_evento"]
    actor           = termi["actor"]
    verbo_observar  = termi["verbo_observar"]
    audiencia       = termi["audiencia"]

    prompt = (
        f"Estás observando una grabación de {verbo_observar}. "
        f"Estos {n_frames} fotogramas cubren del minuto {t0} al {t1}.\n"
    )

    if contexto:
        prompt += f"Contexto: {contexto}\n"

    if audio:
        prompt += f"Audio transcrito: {audio}\n"
    else:
        prompt += "Audio: no disponible para este segmento.\n"

    prompt += (
        f"\nDescribe en 2-3 oraciones concisas LO QUE OBSERVAS:\n"
        f"- Acciones específicas del {actor} (qué hace exactamente, "
        f"gestos, postura, expresiones)\n"
        f"- Reacción o comportamiento de {audiencia}\n"
        f"- Materiales, recursos, apoyos visuales o herramientas visibles\n"
        f"- Contenido identificable (qué se está comunicando o discutiendo)\n\n"
        f"REGLAS:\n"
        f"- Sé objetivo y específico. No evalúes ni juzgues.\n"
        f"- Si el audio menciona términos específicos relevantes, inclúyelos.\n"
        f"- Escribe en español.\n"
        f"- No uses saludos ni introducciones. Comienza directamente con la descripción."
    )

    return prompt


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _obtener_audio_bloque(audio_segs: list,
                           t0: float, t1: float) -> str:
    """
    Extrae el texto de audio que corresponde al rango t0-t1.
    """
    if not audio_segs:
        return ""
    textos = [
        s["text"] for s in audio_segs
        if s["start"] <= t1 and s["end"] >= t0
    ]
    return " ".join(textos).strip()


def _limpiar_respuesta(texto: str) -> str:
    """
    Elimina saludos o preambulosn comunes de Gemma.
    """
    frases_inicio = [
        "Okay, ", "Okay. ", "Sure, ", "Sure. ",
        "Here is", "Here's", "Aquí", "Claro,",
        "En este ", "En estos ",
    ]
    for frase in frases_inicio:
        if texto.startswith(frase):
            # Buscar el primer punto y empezar desde ahí si es muy corto
            if len(frase) > 20:
                idx = texto.find(". ")
                if idx > 0 and idx < 80:
                    texto = texto[idx + 2:]
            else:
                texto = texto[len(frase):]
            texto = texto[0].upper() + texto[1:] if texto else texto
            break
    return texto.strip()


def _contar_lineas_raw(raw_path: str) -> int:
    """Cuenta las entradas del Raw Log."""
    patron = re.compile(r'^\[\d{2}:\d{2}')
    count = 0
    try:
        with open(raw_path, "r", encoding="utf-8") as f:
            for linea in f:
                if patron.match(linea):
                    count += 1
    except Exception:
        pass
    return count


def _sep(titulo: str = ""):
    print(f"\n{'═'*56}")
    if titulo:
        print(f"  {titulo}")
        print(f"{'═'*56}")
