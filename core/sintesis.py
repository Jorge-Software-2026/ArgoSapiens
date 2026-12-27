# -*- coding: utf-8 -*-
"""
sintesis.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Fase 4 — Síntesis pedagógica por sección
═══════════════════════════════════════════════════════════════
Responsabilidades:
  - Pedir al usuario los cortes pedagógicos de la clase
    (inicio / desarrollo / cierre)
  - Dividir el Raw Log en 3 secciones según esos cortes
  - Generar una narrativa pedagógica de cada sección
    (no solo descripción visual — incluye estrategias,
     intenciones pedagógicas, contenido académico)
  - Guardar síntesis estructurada en 3 secciones
  - Detectar idioma del video y generar todo en ese idioma
═══════════════════════════════════════════════════════════════
"""

import os
import re
import json
from ollama import chat


# ═══════════════════════════════════════════════════════════════
# DETECCIÓN DE IDIOMA
# ═══════════════════════════════════════════════════════════════

def detectar_idioma(audio_index_path: str) -> str:
    """
    Detecta el idioma del video leyendo audio_index.txt.
    Primero busca 'Idioma:' en el header. Si no está, usa heurística.
    Devuelve 'es' o 'en'.
    """
    if not os.path.exists(audio_index_path):
        return "es"  # fallback

    # Intentar leer 'Idioma:' en el header
    with open(audio_index_path, "r", encoding="utf-8") as f:
        for linea in f:
            l = linea.strip()
            if l.startswith("Idioma:"):
                idioma = l.split(":", 1)[1].strip().lower()[:2]
                if idioma in ("es", "en"):
                    return idioma
            if l.startswith("["):
                break

    # Heurística: contar palabras comunes
    with open(audio_index_path, "r", encoding="utf-8") as f:
        contenido = f.read().lower()

    palabras_es = [" el ", " la ", " los ", " las ", " que ",
                   " para ", " con ", " una ", " está ", " son "]
    palabras_en = [" the ", " and ", " is ", " are ", " this ",
                   " that ", " with ", " for ", " was ", " were "]

    count_es = sum(contenido.count(p) for p in palabras_es)
    count_en = sum(contenido.count(p) for p in palabras_en)

    return "es" if count_es >= count_en else "en"


def textos_idioma(idioma: str) -> dict:
    """Devuelve los textos del prompt según el idioma detectado."""
    if idioma == "en":
        return {
            "narrativa_titulo":   "PEDAGOGICAL NARRATIVE",
            "intro_label":        "INTRODUCTION",
            "desarrollo_label":   "DEVELOPMENT",
            "cierre_label":       "CLOSING",
            "language_name":      "English",
        }
    return {
        "narrativa_titulo":   "NARRATIVA PEDAGÓGICA",
        "intro_label":        "INTRODUCCIÓN",
        "desarrollo_label":   "DESARROLLO",
        "cierre_label":       "CIERRE",
        "language_name":      "español",
    }


# ═══════════════════════════════════════════════════════════════
# SOLICITUD DE CORTES AL USUARIO
# ═══════════════════════════════════════════════════════════════

def pedir_cortes_usuario(duracion_total: int) -> dict:
    """
    Pide al usuario que defina los cortes pedagógicos de la clase.
    Explica brevemente qué es cada sección.
    """
    _sep("DEFINICIÓN DE LAS SECCIONES DE LA CLASE")

    print("  Una clase típicamente tiene tres momentos pedagógicos:\n")
    print("  • INTRODUCCIÓN: presentación del tema, activación de")
    print("                  conocimientos previos, propósito de la clase.")
    print("  • DESARROLLO:   exposición principal, actividades, práctica,")
    print("                  trabajo individual o grupal.")
    print("  • CIERRE:       conclusiones, recapitulación, evaluación")
    print("                  formativa, anticipación de la próxima clase.\n")

    print(f"  Duración total del video: {_seg_a_min(duracion_total)} min\n")
    print("  Indica en qué minuto y segundo termina cada sección de TU clase.")
    print("  Formato: minutos:segundos (ej: 5:30) o solo segundos (ej: 330)\n")

    inicio_fin     = _pedir_tiempo(
        "¿En qué momento termina la INTRODUCCIÓN?", duracion_total
    )
    desarrollo_fin = _pedir_tiempo(
        "¿En qué momento termina el DESARROLLO (inicia el cierre)?",
        duracion_total, minimo=inicio_fin + 1
    )

    cortes = {
        "inicio_fin":     inicio_fin,
        "desarrollo_fin": desarrollo_fin,
        "fuente":         "manual_docente",
    }

    print(f"\n  ✓ Cortes definidos:")
    print(f"     Introducción: 00:00 → {_seg_a_min(inicio_fin)}")
    print(f"     Desarrollo:   {_seg_a_min(inicio_fin)} → "
          f"{_seg_a_min(desarrollo_fin)}")
    print(f"     Cierre:       {_seg_a_min(desarrollo_fin)} → "
          f"{_seg_a_min(duracion_total)}\n")

    return cortes


def _pedir_tiempo(pregunta: str, max_seg: int,
                   minimo: int = 1) -> int:
    """Pide un tiempo en formato MM:SS o solo segundos."""
    while True:
        r = input(f"  {pregunta}\n    → ").strip()
        try:
            if ":" in r:
                partes = r.split(":")
                seg = int(partes[0]) * 60 + int(partes[1])
            else:
                seg = int(r)

            if minimo <= seg < max_seg:
                return seg
            print(f"    ⚠  Debe estar entre {_seg_a_min(minimo)} y "
                  f"{_seg_a_min(max_seg-1)}.")
        except (ValueError, IndexError):
            print("    ⚠  Formato no válido. Usa MM:SS o solo segundos.")


# ═══════════════════════════════════════════════════════════════
# DIVISIÓN DEL RAW POR SECCIONES
# ═══════════════════════════════════════════════════════════════

def dividir_raw(raw_texto: str, cortes: dict,
                duracion: int) -> dict:
    """
    Divide el Raw Log en 3 secciones según los cortes.
    Devuelve dict con texto de cada sección.
    """
    inicio_fin     = cortes["inicio_fin"]
    desarrollo_fin = cortes["desarrollo_fin"]

    secciones = {
        "introduccion": [],
        "desarrollo":   [],
        "cierre":       [],
        "encabezado":   [],
    }

    for linea in raw_texto.split("\n"):
        m = re.match(r'^\[(\d{2}):(\d{2})', linea.strip())
        if m:
            seg = int(m.group(1)) * 60 + int(m.group(2))
            if seg < inicio_fin:
                secciones["introduccion"].append(linea)
            elif seg < desarrollo_fin:
                secciones["desarrollo"].append(linea)
            else:
                secciones["cierre"].append(linea)
        elif linea.strip():
            secciones["encabezado"].append(linea)

    return {
        "encabezado":   "\n".join(secciones["encabezado"]),
        "introduccion": "\n".join(secciones["introduccion"]),
        "desarrollo":   "\n".join(secciones["desarrollo"]),
        "cierre":       "\n".join(secciones["cierre"]),
    }


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def ejecutar(datos: dict, rutas: dict, instrumento: dict, modelo: str):
    """Punto de entrada llamado por main.py."""
    _sep("FASE 4 — Síntesis pedagógica (Gemma)")

    raw_path      = rutas["raw"]
    audio_idx     = rutas["audio_index"]
    sintesis_path = rutas["sintesis"]
    cortes_path   = os.path.join(
        os.path.dirname(sintesis_path), "cortes.json"
    )

    # Verificar Raw
    if not os.path.exists(raw_path):
        raise FileNotFoundError(
            "No se encontró raw_description.txt.\n"
            "Ejecuta la Fase 3 antes de continuar."
        )

    # Si ya existe síntesis, preguntar
    if os.path.exists(sintesis_path) and os.path.exists(cortes_path):
        print(f"  Ya existe una síntesis y cortes guardados.")
        resp = input("  ¿Regenerar? (s/n): ").strip().lower()
        if resp != "s":
            print("  Usando archivos existentes.\n")
            return

    # Detectar idioma
    idioma = detectar_idioma(audio_idx)
    txt    = textos_idioma(idioma)
    print(f"  Idioma detectado: {txt['language_name']}")

    # Pedir cortes al usuario
    duracion = datos.get("duracion_total", 0)
    cortes   = pedir_cortes_usuario(duracion)

    # Guardar cortes
    with open(cortes_path, "w", encoding="utf-8") as f:
        json.dump(cortes, f, ensure_ascii=False, indent=2)

    # Leer Raw y dividir por secciones
    with open(raw_path, "r", encoding="utf-8") as f:
        raw_texto = f.read()

    secciones = dividir_raw(raw_texto, cortes, duracion)

    # Mostrar tamaños
    n_intro    = _contar_lineas(secciones["introduccion"])
    n_desarr   = _contar_lineas(secciones["desarrollo"])
    n_cierre   = _contar_lineas(secciones["cierre"])

    print(f"  Entradas del Raw por sección:")
    print(f"    Introducción: {n_intro}")
    print(f"    Desarrollo:   {n_desarr}")
    print(f"    Cierre:       {n_cierre}\n")

    # Generar síntesis de cada sección
    print(f"  Generando síntesis pedagógica en {txt['language_name']}...\n")

    sintesis_intro  = _sintetizar_seccion(
        secciones["introduccion"], "introduccion",
        cortes, datos, idioma, modelo
    )
    print(f"     ✓ Introducción sintetizada.")

    sintesis_desarr = _sintetizar_seccion(
        secciones["desarrollo"], "desarrollo",
        cortes, datos, idioma, modelo
    )
    print(f"     ✓ Desarrollo sintetizado.")

    sintesis_cierre = _sintetizar_seccion(
        secciones["cierre"], "cierre",
        cortes, datos, idioma, modelo
    )
    print(f"     ✓ Cierre sintetizado.")

    # Armar documento final
    docente   = datos.get("nombre_docente", "")
    materia   = datos.get("materia", "")
    tema      = datos.get("tema_clase", "")

    documento = (
        f"{txt['narrativa_titulo']} — ArgoSapiens\n"
        f"Docente: {docente}\n"
        f"Clase:   {materia}"
        + (f" — {tema}" if tema else "") + "\n"
        f"Duración: {_seg_a_min(duracion)}\n"
        f"Idioma:   {idioma}\n\n"
        f"{'═'*60}\n"
        f"── {txt['intro_label']} "
        f"(00:00 – {_seg_a_min(cortes['inicio_fin'])}) ──\n\n"
        f"{sintesis_intro}\n\n"
        f"── {txt['desarrollo_label']} "
        f"({_seg_a_min(cortes['inicio_fin'])} – "
        f"{_seg_a_min(cortes['desarrollo_fin'])}) ──\n\n"
        f"{sintesis_desarr}\n\n"
        f"── {txt['cierre_label']} "
        f"({_seg_a_min(cortes['desarrollo_fin'])} – "
        f"{_seg_a_min(duracion)}) ──\n\n"
        f"{sintesis_cierre}\n"
    )

    with open(sintesis_path, "w", encoding="utf-8") as f:
        f.write(documento)

    print(f"\n  ✓ Síntesis guardada: {os.path.basename(sintesis_path)}")
    print(f"  ✓ Cortes guardados:  {os.path.basename(cortes_path)}\n")


# ═══════════════════════════════════════════════════════════════
# SÍNTESIS POR SECCIÓN
# ═══════════════════════════════════════════════════════════════

def _sintetizar_seccion(texto_seccion: str, nombre: str,
                         cortes: dict, datos: dict,
                         idioma: str, modelo: str) -> str:
    """
    Genera una narrativa pedagógica de una sección del Raw.
    """
    if not texto_seccion.strip():
        if idioma == "en":
            return "No data recorded for this section."
        return "Sin información registrada en esta sección."

    prompt = _construir_prompt_sintesis(
        texto_seccion, nombre, cortes, datos, idioma
    )

    try:
        res = chat(
            model=modelo,
            messages=[{"role": "user", "content": prompt}],
            options={"num_ctx": 8192, "temperature": 0.0}
        )
        return _limpiar_preambulo(res.message.content.strip())
    except Exception as e:
        return f"[Error: {e}]"


def _construir_prompt_sintesis(texto: str, nombre: str,
                                cortes: dict, datos: dict,
                                idioma: str) -> str:
    """Construye el prompt para sintetizar una sección."""
    materia = datos.get("materia", "")
    tema    = datos.get("tema_clase", "")
    desc    = datos.get("descripcion_clase", "")
    nivel   = datos.get("nivel_educativo", "")
    grado   = datos.get("grado_grupo", "")

    if idioma == "en":
        nombres_es = {
            "introduccion": "INTRODUCTION",
            "desarrollo":   "DEVELOPMENT",
            "cierre":       "CLOSING"
        }
        seccion_nombre = nombres_es[nombre]

        contexto = f"This is a {materia} class"
        if nivel and grado:
            contexto += f" for {nivel}, {grado}"
        if tema:
            contexto += f". Topic: {tema}"
        if desc:
            contexto += f". Context: {desc}"

        return (
            f"You are an expert pedagogue writing the {seccion_nombre} "
            f"section of a structured pedagogical narrative.\n\n"
            f"CLASS CONTEXT: {contexto}\n\n"
            f"Read the following timestamped log of the class "
            f"({seccion_nombre}) and write a coherent pedagogical "
            f"narrative that captures:\n"
            f"- WHAT the teacher does (specific actions)\n"
            f"- WHY the teacher does it (pedagogical intention)\n"
            f"- HOW students respond and engage\n"
            f"- WHAT academic content is being taught\n"
            f"- Pedagogical strategies used (questioning, modeling, "
            f"group work, scaffolding, etc.)\n\n"
            f"STRICT RULES:\n"
            f"1. Write in ENGLISH only.\n"
            f"2. Preserve key timestamps in the narrative "
            f"(e.g., 'At 03:15, the teacher introduces...').\n"
            f"3. Aim for approximately 1/3 the length of the original log.\n"
            f"4. Write narrative paragraphs, NOT a list of timestamps.\n"
            f"5. Focus on pedagogical meaning, not just physical "
            f"description.\n"
            f"6. Start DIRECTLY with the narrative. No greetings, "
            f"no preambles.\n\n"
            f"LOG TO SYNTHESIZE:\n{texto}"
        )

    # Español
    nombres_es = {
        "introduccion": "INTRODUCCIÓN",
        "desarrollo":   "DESARROLLO",
        "cierre":       "CIERRE"
    }
    seccion_nombre = nombres_es[nombre]

    contexto = f"Es una clase de {materia}"
    if nivel and grado:
        contexto += f" de {nivel}, {grado}"
    if tema:
        contexto += f". Tema: {tema}"
    if desc:
        contexto += f". Contexto: {desc}"

    return (
        f"Eres un pedagogo experto escribiendo la sección de "
        f"{seccion_nombre} de una narrativa pedagógica estructurada.\n\n"
        f"CONTEXTO DE LA CLASE: {contexto}\n\n"
        f"Lee el siguiente registro cronológico de la clase "
        f"({seccion_nombre}) y escribe una narrativa pedagógica "
        f"coherente que capture:\n"
        f"- QUÉ hace el docente (acciones específicas)\n"
        f"- POR QUÉ lo hace (intención pedagógica)\n"
        f"- CÓMO responden y participan los estudiantes\n"
        f"- QUÉ contenido académico se está enseñando\n"
        f"- Estrategias pedagógicas usadas (preguntas, modelado, "
        f"trabajo grupal, andamiaje, etc.)\n\n"
        f"REGLAS ESTRICTAS:\n"
        f"1. Escribe ÚNICAMENTE en ESPAÑOL.\n"
        f"2. Conserva los timestamps clave en la narrativa "
        f"(ej: 'A las 03:15, la docente introduce...').\n"
        f"3. Apunta a aproximadamente 1/3 del tamaño del registro.\n"
        f"4. Escribe párrafos narrativos, NO una lista de timestamps.\n"
        f"5. Enfócate en el significado pedagógico, no solo en la "
        f"descripción física.\n"
        f"6. Comienza DIRECTAMENTE con la narrativa. Sin saludos "
        f"ni preámbulos.\n\n"
        f"REGISTRO A SINTETIZAR:\n{texto}"
    )


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def leer_sintesis_y_cortes(rutas: dict) -> tuple[dict, dict, str]:
    """
    Lee la síntesis y los cortes guardados.
    Devuelve (secciones_dict, cortes_dict, idioma).
    Usado por evaluacion.py (Fase 5).
    """
    sintesis_path = rutas["sintesis"]
    cortes_path   = os.path.join(
        os.path.dirname(sintesis_path), "cortes.json"
    )

    if not os.path.exists(sintesis_path):
        raise FileNotFoundError(
            "No se encontró sintesis.txt. Ejecuta la Fase 4 primero."
        )
    if not os.path.exists(cortes_path):
        raise FileNotFoundError(
            "No se encontró cortes.json. Ejecuta la Fase 4 primero."
        )

    with open(sintesis_path, "r", encoding="utf-8") as f:
        contenido = f.read()
    with open(cortes_path, "r", encoding="utf-8") as f:
        cortes = json.load(f)

    # Detectar idioma desde el header de la síntesis
    idioma = "es"
    for linea in contenido.split("\n")[:10]:
        if linea.startswith("Idioma:"):
            idioma = linea.split(":", 1)[1].strip().lower()[:2]
            break

    # Separar las 3 secciones por los marcadores ── XXX ──
    secciones = _parsear_secciones(contenido, idioma)

    return secciones, cortes, idioma


def _parsear_secciones(contenido: str, idioma: str) -> dict:
    """Extrae las 3 secciones de la síntesis."""
    if idioma == "en":
        labels = ["INTRODUCTION", "DEVELOPMENT", "CLOSING"]
    else:
        labels = ["INTRODUCCIÓN", "DESARROLLO", "CIERRE"]

    secciones = {"introduccion": "", "desarrollo": "", "cierre": ""}
    claves    = ["introduccion", "desarrollo", "cierre"]

    # Patrón: ── LABEL (...) ──
    patron = re.compile(
        r'──\s*(' + "|".join(labels) + r')\s*\([^)]*\)\s*──'
    )

    matches = list(patron.finditer(contenido))
    for i, m in enumerate(matches):
        inicio = m.end()
        fin    = matches[i+1].start() if i+1 < len(matches) else len(contenido)
        texto  = contenido[inicio:fin].strip()
        secciones[claves[i]] = texto

    return secciones


def _contar_lineas(texto: str) -> int:
    return sum(
        1 for l in texto.split("\n")
        if re.match(r'^\[\d{2}:\d{2}', l.strip())
    )


def _limpiar_preambulo(texto: str) -> str:
    """Elimina saludos comunes."""
    for frase in ["Okay, ", "Okay. ", "Sure, ", "Claro, ",
                  "Aquí ", "Here ", "En esta ", "In this "]:
        if texto.startswith(frase):
            idx = texto.find(". ")
            if 0 < idx < 100:
                texto = texto[idx + 2:]
            else:
                texto = texto[len(frase):]
            texto = texto[0].upper() + texto[1:] if texto else texto
            break
    return texto.strip()


def _seg_a_min(s: int) -> str:
    return f"{s//60:02d}:{s%60:02d}"


def _sep(titulo: str = ""):
    print(f"\n{'═'*56}")
    if titulo:
        print(f"  {titulo}")
        print(f"{'═'*56}")
