# -*- coding: utf-8 -*-
"""
evaluacion.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Fase 4 — Evaluación ÍTEM POR ÍTEM usando el Raw
═══════════════════════════════════════════════════════════════
Cambios respecto a versiones anteriores:
  - Una llamada por ítem (más confiable que por área completa)
  - Usa el Raw directamente (no la síntesis legacy)
  - Guarda respuesta cruda del modelo en evaluacion_debug.log
  - Valida formato antes de parsear; reintenta hasta MAX_REINTENTOS si falla
  - Reporte se actualiza en tiempo real (visible mientras corre)

Flujo:
  1. Lee Raw Log y lo divide en 3 secciones según los cortes
  2. Para cada ítem (20 ítems × ~10s = ~3-4 min total):
     - Construye prompt con el ítem y las 3 secciones del Raw
     - Llama al modelo
     - Valida el formato; reintenta si es inválido
     - Escribe resultado al reporte (TXT + JSON)
═══════════════════════════════════════════════════════════════
"""

import os
import re
import json
from datetime import datetime
from ollama import chat
from tqdm import tqdm


# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ═══════════════════════════════════════════════════════════════

MAX_REINTENTOS = 2   # intentos extra si el formato es inválido

# ── Contexto y generación para la evaluación con el modelo de texto ──
# num_ctx se mantiene en 16384 a propósito. En una GPU de 8 GB, subirlo
# a 32768 hace que el KV-cache de Qwen 7B (~1.8 GB) no quepa junto al
# modelo (~5.5 GB) y Ollama termine descargando capas a CPU (lentísimo)
# o fallando la asignación. Si algún día se corre en GPU más grande,
# este es el único número que hay que tocar.
NUM_CTX_EVAL     = 16384
# Tope de tokens de SALIDA. La respuesta esperada es corta (3-4 campos
# + nivel); limitarla evita que una generación desbocada del modelo se
# coma el contexto restante y dispare un error de longitud.
NUM_PREDICT_EVAL = 1024


# ═══════════════════════════════════════════════════════════════
# TERMINOLOGÍA POR MÓDULO
# ═══════════════════════════════════════════════════════════════

def _obtener_terminologia(instrumento: dict) -> dict:
    """Extrae la terminología del módulo. Fallback a 'clase'."""
    defaults = {
        "tipo_evento":     "clase",
        "actor":           "docente",
        "verbo_observar":  "una clase",
        "audiencia":       "estudiantes",
    }
    if not instrumento:
        return defaults
    termi = (
        instrumento.get("terminologia")
        or instrumento.get("modulo", {}).get("terminologia")
        or defaults
    )
    return {**defaults, **termi}


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def ejecutar(datos: dict, rutas: dict, instrumento: dict, modelo: str):
    """Punto de entrada llamado por main.py."""
    _sep("FASE 4 — Evaluación ÍTEM POR ÍTEM (IA Local)")

    raw_path     = rutas["raw"]
    audio_idx    = rutas["audio_index"]
    reporte_txt  = rutas["reporte"]
    reporte_json = reporte_txt.replace(".txt", ".json")
    debug_log    = os.path.join(
        os.path.dirname(reporte_txt), "evaluacion_debug.log"
    )

    estructura = instrumento.get("estructura")
    if not estructura or not estructura.get("areas"):
        raise ValueError(
            "La rúbrica no tiene la estructura esperada (áreas/ítems)."
        )

    if not os.path.exists(raw_path):
        raise FileNotFoundError(
            "No se encontró raw_description.txt.\n"
            "Ejecuta la Fase 3 antes de continuar."
        )

    idioma = _detectar_idioma(audio_idx)
    termi  = _obtener_terminologia(instrumento)

    # Si ya existe reporte, preguntar
    if os.path.exists(reporte_txt):
        print("  Ya existe un reporte guardado.")
        resp = input("  ¿Regenerar? (s/n): ").strip().lower()
        if resp != "s":
            print(f"  Reporte existente en: {os.path.basename(reporte_txt)}\n")
            return

    duracion = datos.get("duracion_total", 0)
    n_areas  = len(estructura["areas"])
    n_items  = sum(len(a["items"]) for a in estructura["areas"])

    # Cortes temporales (de sesión anterior o pedidos al usuario)
    cortes = _obtener_cortes(rutas, duracion, termi)

    # Leer Raw y dividirlo
    with open(raw_path, "r", encoding="utf-8") as f:
        raw_texto = f.read()

    secciones_raw = _dividir_raw(raw_texto, cortes)

    usar_secciones = cortes.get("usar_secciones", True)

    # ── Leer transcript (audio_index) para usarlo como fuente de citas ──
    transcript_texto = ""
    if os.path.exists(audio_idx):
        with open(audio_idx, "r", encoding="utf-8") as f:
            transcript_texto = f.read()

    # ── Decidir estrategia de fuentes: texto completo vs RAG ──
    # Videos cortos: ambas fuentes completas (citas perfectas).
    # Videos largos: filtrado por relevancia (RAG) para no desbordar
    # el contexto de Qwen.
    from core import rag as mod_rag
    usar_rag = mod_rag.debe_usar_rag(duracion)
    indices_rag = None
    if usar_rag:
        print(f"  Video largo ({_seg_a_min(duracion)} min): "
              f"activando recuperación por relevancia (RAG)...")
        print(f"    Generando embeddings con {mod_rag.MODELO_EMBED}...")
        indices_rag = mod_rag.construir_indices(raw_texto, transcript_texto)
        print(f"    Índice listo: {indices_rag['n_transcript']} segmentos "
              f"de transcripción, {indices_rag['n_raw']} de registro visual.")
    else:
        print(f"  Video de {_seg_a_min(duracion)} min: "
              f"usando transcripción y registro visual completos.")

    # Contexto de fuentes que se pasa a la construcción de cada prompt
    contexto_fuentes = {
        "usar_rag":         usar_rag,
        "indices_rag":      indices_rag,
        "transcript_texto": transcript_texto,
        "raw_completo":     raw_texto,
    }

    print(f"\n  Modelo de texto:    {modelo}")
    print(f"  Idioma del reporte: "
          f"{'español' if idioma == 'es' else 'English'}")
    print(f"  Estrategia:         1 ítem por llamada ({n_items} llamadas)")
    print(f"  Reintentos máx:     {MAX_REINTENTOS} por ítem si falla formato")
    if usar_secciones:
        print("  Cortes temporales:")
        print(f"    Introducción: 00:00 → {_seg_a_min(cortes['inicio_fin'])} "
              f"({_contar_entradas(secciones_raw['introduccion'])} entradas)")
        print(f"    Desarrollo:   {_seg_a_min(cortes['inicio_fin'])} → "
              f"{_seg_a_min(cortes['desarrollo_fin'])} "
              f"({_contar_entradas(secciones_raw['desarrollo'])} entradas)")
        print(f"    Cierre:       {_seg_a_min(cortes['desarrollo_fin'])} → "
              f"{_seg_a_min(duracion)} "
              f"({_contar_entradas(secciones_raw['cierre'])} entradas)")
    else:
        n_total = _contar_entradas(secciones_raw["completo"])
        print(f"  Modo:               Video completo (sin secciones)")
        print(f"  Total de entradas:  {n_total}")
    print(f"  Debug log:          {os.path.basename(debug_log)}\n")

    # Inicializar archivos
    _escribir_encabezado(
        reporte_txt, datos, duracion, cortes, estructura, termi
    )
    _inicializar_debug_log(debug_log, datos)

    # JSON para dashboard
    evaluacion_json = {
        "version":     "ArgoSapiens v1.0",
        "fecha":       datetime.now().strftime("%Y-%m-%d %H:%M"),
        "modulo":      termi["tipo_evento"],
        "usuario":     datos.get("nombre_docente", ""),
        "institucion": datos.get("institucion", ""),
        # Contexto adaptado al módulo
        "contexto":    {
            k: v for k, v in datos.items()
            if k not in (
                "nombre_docente", "institucion",
                "video_path", "duracion_total",
                "modulo_id", "modulo_nombre"
            )
        },
        "duracion_s":  duracion,
        "rubrica":     estructura.get("titulo", ""),
        "cortes":      cortes,
        "idioma":      idioma,
        "fuente":      ("rag_dos_fuentes" if usar_rag
                        else "completo_dos_fuentes"),
        "areas":       []
    }

    # Evaluar área por área (escribiendo a TXT) e ítem por ítem internamente
    errores_total = 0

    for area in estructura["areas"]:
        # Escribir encabezado del área en el TXT
        _escribir_encabezado_area_txt(reporte_txt, area)

        evaluaciones_area = []

        # Barra de progreso por área
        descripcion_barra = f"  Área {area['numero']}: {area['nombre'][:30]}"
        for item in tqdm(area["items"], desc=descripcion_barra,
                          leave=True):

            # Protección por ítem: si algo escapa de _evaluar_item
            # (ej. error 400 de contexto), se marca como error y se
            # continúa con el resto en lugar de abortar todo el análisis.
            try:
                ev = _evaluar_item(
                    item, area, secciones_raw, cortes, datos,
                    duracion, idioma, modelo, debug_log, termi,
                    contexto_fuentes
                )
            except Exception as e:
                _log_debug(debug_log, item, -1, str(e),
                           estado="EXCEPCION_FATAL")
                ev = _evaluacion_error(
                    item, f"Error inesperado: {e}"
                )

            if ev["nivel_numero"] == 0:
                errores_total += 1

            evaluaciones_area.append(ev)
            _escribir_item_txt(reporte_txt, ev, usar_secciones)

        evaluacion_json["areas"].append({
            "numero":      area["numero"],
            "nombre":      area["nombre"],
            "descripcion": area["descripcion"],
            "items":       evaluaciones_area
        })

    # Guardar JSON (siempre, aunque haya habido ítems con error)
    with open(reporte_json, "w", encoding="utf-8") as f:
        json.dump(evaluacion_json, f, ensure_ascii=False, indent=2)

    # Resumen final
    print("\n  Fase 4 completada:")
    print(f"    Ítems evaluados: {n_items - errores_total}/{n_items}")
    if errores_total:
        print(f"    Ítems con error: {errores_total}")
        print(f"    Revisa {os.path.basename(debug_log)} para detalles.")
    print(f"    Reporte TXT:  {os.path.basename(reporte_txt)}")
    print(f"    Reporte JSON: {os.path.basename(reporte_json)}\n")


# ═══════════════════════════════════════════════════════════════
# EVALUACIÓN DE UN ÍTEM (con reintentos)
# ═══════════════════════════════════════════════════════════════

def _evaluar_item(item: dict, area: dict, secciones_raw: dict,
                   cortes: dict, datos: dict, duracion: int,
                   idioma: str, modelo: str, debug_log: str,
                   termi: dict, contexto_fuentes: dict = None) -> dict:
    """
    Evalúa un solo ítem. Reintenta hasta MAX_REINTENTOS si el
    formato no es válido. Guarda todo en el debug log.
    """
    from core import rag as mod_rag

    # Presupuesto de caracteres por fuente. Si una llamada falla por
    # desbordar el contexto del modelo, se reduce a la mitad y se
    # reintenta con un prompt más pequeño, en lugar de perder el ítem.
    presupuesto = mod_rag.MAX_CHARS_FUENTE

    prompt = _construir_prompt_item(
        item, area, secciones_raw, cortes, datos, duracion, idioma, termi,
        contexto_fuentes=contexto_fuentes, presupuesto_chars=presupuesto
    )

    respuesta_final = ""
    ev = None

    for intento in range(MAX_REINTENTOS + 1):
        try:
            res = chat(
                model=modelo,
                messages=[{"role": "user", "content": prompt}],
                options={
                    "num_ctx":     NUM_CTX_EVAL,
                    "num_predict": NUM_PREDICT_EVAL,
                    "temperature": 0.0,
                },
            )
            respuesta = res.message.content.strip()
            respuesta_final = respuesta

            # Validar formato
            if _es_evaluacion_valida(respuesta):
                ev = _parsear_respuesta_item(respuesta, item)
                _log_debug(
                    debug_log, item, intento, respuesta,
                    estado="OK", prompt=prompt
                )
                break
            else:
                _log_debug(
                    debug_log, item, intento, respuesta,
                    estado="FORMATO_INVALIDO", prompt=prompt
                )
                # Reforzar el prompt en el reintento
                if intento < MAX_REINTENTOS:
                    prompt = _construir_prompt_item(
                        item, area, secciones_raw, cortes, datos,
                        duracion, idioma, termi, reforzar_formato=True,
                        contexto_fuentes=contexto_fuentes,
                        presupuesto_chars=presupuesto
                    )

        except Exception as e:
            msg = str(e)
            _log_debug(
                debug_log, item, intento, msg,
                estado="EXCEPCION", prompt=prompt
            )

            # Si el modelo se quejó de que el prompt excede el contexto,
            # encogemos el presupuesto y reintentamos (no gastamos este
            # intento como "perdido": rearmamos un prompt más chico).
            if _es_error_contexto(msg) and intento < MAX_REINTENTOS:
                presupuesto = max(1500, presupuesto // 2)
                prompt = _construir_prompt_item(
                    item, area, secciones_raw, cortes, datos,
                    duracion, idioma, termi,
                    contexto_fuentes=contexto_fuentes,
                    presupuesto_chars=presupuesto
                )
                continue

            if intento == MAX_REINTENTOS:
                ev = _evaluacion_error(
                    item,
                    f"Error tras {MAX_REINTENTOS+1} intentos: {e}"
                )

    if ev is None:
        ev = _evaluacion_error(
            item,
            "Formato inválido tras todos los reintentos."
        )

    return ev


# ═══════════════════════════════════════════════════════════════
# OBTENER CORTES
# ═══════════════════════════════════════════════════════════════

def _obtener_cortes(rutas: dict, duracion: int,
                     termi: dict = None) -> dict:
    """
    SIEMPRE pregunta al usuario si quiere usar secciones.
    Si responde 'sí', muestra los cortes previos (si existen) como sugerencia.
    Si responde 'no', devuelve un dict con usar_secciones=False.

    EXCEPCIÓN: si cortes.json existe con fuente="web", se respeta sin preguntar
    (el flujo web ya recibió la decisión del usuario en el wizard).
    """
    if termi is None:
        termi = {"tipo_evento": "clase", "actor": "docente"}

    cortes_path = os.path.join(
        os.path.dirname(rutas["sintesis"]), "cortes.json"
    )

    # Cargar cortes previos si existen (para sugerirlos)
    cortes_previos = None
    if os.path.exists(cortes_path):
        try:
            with open(cortes_path, "r", encoding="utf-8") as f:
                cortes_previos = json.load(f)
        except Exception:
            pass

    # Si vienen del flujo web, respetar la decisión sin preguntar
    if cortes_previos and cortes_previos.get("fuente") == "web":
        if cortes_previos.get("usar_secciones", True):
            print("  ✓ Usando cortes definidos en el wizard:")
            print(f"    Introducción: 00:00 → "
                  f"{_seg_a_min(cortes_previos['inicio_fin'])}")
            print(f"    Desarrollo:   "
                  f"{_seg_a_min(cortes_previos['inicio_fin'])} → "
                  f"{_seg_a_min(cortes_previos['desarrollo_fin'])}")
            print(f"    Cierre:       "
                  f"{_seg_a_min(cortes_previos['desarrollo_fin'])} → "
                  f"{_seg_a_min(duracion)}")
        else:
            print("  ✓ Evaluación de video completo (sin secciones).")
        return cortes_previos

    # ── Preguntar al usuario ───────────────────────────────────
    _sep("ESTRUCTURA DEL VIDEO")

    tipo_evento = termi["tipo_evento"]

    print(f"  ¿Tu video de {tipo_evento} tiene momentos diferenciados")
    print(f"  (introducción, desarrollo, cierre) que quieras analizar")
    print(f"  por separado?\n")
    print(f"  [1] Sí, definir los cortes temporales")
    print(f"      (recomendado para clases largas con estructura clara)")
    print(f"  [2] No, evaluar el video completo como un todo")
    print(f"      (recomendado para discursos cortos o entrevistas)")
    print()

    while True:
        op = input("  Tu elección: ").strip()
        if op == "1":
            return _pedir_cortes_usuario(
                duracion, rutas, termi, cortes_previos
            )
        elif op == "2":
            cortes = {
                "usar_secciones": False,
                "inicio_fin":     0,
                "desarrollo_fin": duracion,
                "fuente":         "video_completo",
            }
            # Guardar para referencia
            with open(cortes_path, "w", encoding="utf-8") as f:
                json.dump(cortes, f, ensure_ascii=False, indent=2)
            print("\n  ✓ Se evaluará el video completo como un todo.")
            return cortes
        else:
            print("  ⚠  Elige 1 o 2.")


def _pedir_cortes_usuario(duracion: int, rutas: dict,
                           termi: dict = None,
                           cortes_previos: dict = None) -> dict:
    """Pide al usuario los cortes temporales del video."""
    if termi is None:
        termi = {"tipo_evento": "clase", "actor": "docente"}

    tipo_evento = termi["tipo_evento"]

    _sep("DEFINICIÓN DE LAS SECCIONES DEL VIDEO")

    # Mensaje adaptable al tipo de evento
    if tipo_evento == "clase":
        print("  Una clase típicamente tiene tres momentos pedagógicos:\n")
        print("  • INTRODUCCIÓN: presentación del tema, activación de")
        print("                  conocimientos previos, propósito de la clase.")
        print("  • DESARROLLO:   exposición principal, actividades, práctica.")
        print("  • CIERRE:       conclusiones, recapitulación, evaluación")
        print("                  formativa, anticipación de la próxima clase.\n")
    elif tipo_evento == "discurso":
        print("  Un discurso típicamente tiene tres momentos:\n")
        print("  • INTRODUCCIÓN: apertura, presentación del tema,")
        print("                  captación de la atención inicial.")
        print("  • DESARROLLO:   exposición central de ideas y argumentos.")
        print("  • CIERRE:       conclusión, llamado a la acción o despedida.\n")
    elif tipo_evento == "entrevista clínica":
        print("  Una entrevista clínica típicamente tiene tres momentos:\n")
        print("  • APERTURA:     saludo, presentación, motivo de consulta.")
        print("  • DESARROLLO:   anamnesis, exploración, examen.")
        print("  • CIERRE:       diagnóstico/plan, recomendaciones, despedida.\n")
    else:
        print(f"  Define los tres momentos de este {tipo_evento}:\n")
        print("  • INTRODUCCIÓN")
        print("  • DESARROLLO")
        print("  • CIERRE\n")

    print(f"  Duración total del video: {_seg_a_min(duracion)} min")

    # Si hay cortes previos válidos con secciones, sugerirlos
    sug_inicio = None
    sug_desar  = None
    if (cortes_previos
            and cortes_previos.get("usar_secciones", True)
            and "inicio_fin" in cortes_previos
            and cortes_previos["inicio_fin"] > 0):
        sug_inicio = cortes_previos["inicio_fin"]
        sug_desar  = cortes_previos["desarrollo_fin"]
        print(f"\n  Cortes previos: {_seg_a_min(sug_inicio)} y "
              f"{_seg_a_min(sug_desar)} (Enter para reutilizar)")

    print("\n  Formato: minutos:segundos (ej: 5:30) o segundos (ej: 330)\n")

    inicio_fin     = _pedir_tiempo(
        "¿En qué momento termina la INTRODUCCIÓN?",
        duracion, sugerencia=sug_inicio
    )
    desarrollo_fin = _pedir_tiempo(
        "¿En qué momento termina el DESARROLLO?",
        duracion, minimo=inicio_fin + 1, sugerencia=sug_desar
    )

    cortes = {
        "usar_secciones": True,
        "inicio_fin":     inicio_fin,
        "desarrollo_fin": desarrollo_fin,
        "fuente":         "manual",
    }

    cortes_path = os.path.join(
        os.path.dirname(rutas["sintesis"]), "cortes.json"
    )
    with open(cortes_path, "w", encoding="utf-8") as f:
        json.dump(cortes, f, ensure_ascii=False, indent=2)

    print("\n  ✓ Cortes definidos:")
    print(f"     Introducción: 00:00 → {_seg_a_min(inicio_fin)}")
    print(f"     Desarrollo:   {_seg_a_min(inicio_fin)} → "
          f"{_seg_a_min(desarrollo_fin)}")
    print(f"     Cierre:       {_seg_a_min(desarrollo_fin)} → "
          f"{_seg_a_min(duracion)}")

    return cortes


def _pedir_tiempo(pregunta: str, max_seg: int, minimo: int = 1,
                   sugerencia: int = None) -> int:
    """Pide un tiempo. Si hay sugerencia, Enter la reutiliza."""
    sufijo = ""
    if sugerencia is not None and minimo <= sugerencia < max_seg:
        sufijo = f" [sugerencia: {_seg_a_min(sugerencia)}]"

    while True:
        r = input(f"  {pregunta}{sufijo}\n    → ").strip()

        # Enter sin escribir nada = usar sugerencia
        if not r and sugerencia is not None:
            return sugerencia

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
            print("    ⚠  Formato no válido.")


# ═══════════════════════════════════════════════════════════════
# DIVISIÓN DEL RAW
# ═══════════════════════════════════════════════════════════════

def _dividir_raw(raw_texto: str, cortes: dict) -> dict:
    """
    Divide el Raw en secciones según los cortes.
    Si usar_secciones=False, devuelve todo en 'completo'.
    """
    usar_secciones = cortes.get("usar_secciones", True)

    # Filtrar solo las líneas con timestamp
    lineas_validas = [
        linea for linea in raw_texto.split("\n")
        if re.match(r'^\[(\d{2}):(\d{2})', linea.strip())
    ]
    raw_completo = "\n".join(lineas_validas)

    if not usar_secciones:
        return {
            "introduccion": "",
            "desarrollo":   "",
            "cierre":       "",
            "completo":     raw_completo,
        }

    inicio_fin     = cortes["inicio_fin"]
    desarrollo_fin = cortes["desarrollo_fin"]
    secciones = {"introduccion": [], "desarrollo": [], "cierre": []}

    for linea in lineas_validas:
        m = re.match(r'^\[(\d{2}):(\d{2})', linea.strip())
        if m:
            seg = int(m.group(1)) * 60 + int(m.group(2))
            if seg < inicio_fin:
                secciones["introduccion"].append(linea)
            elif seg < desarrollo_fin:
                secciones["desarrollo"].append(linea)
            else:
                secciones["cierre"].append(linea)

    return {
        "introduccion": "\n".join(secciones["introduccion"]),
        "desarrollo":   "\n".join(secciones["desarrollo"]),
        "cierre":       "\n".join(secciones["cierre"]),
        "completo":     raw_completo,
    }


def _detectar_idioma(audio_index_path: str) -> str:
    if not os.path.exists(audio_index_path):
        return "es"
    with open(audio_index_path, "r", encoding="utf-8") as f:
        for linea in f:
            l = linea.strip()
            if l.startswith("Idioma:"):
                idioma = l.split(":", 1)[1].strip().lower()[:2]
                if idioma in ("es", "en"):
                    return idioma
            if l.startswith("["):
                break
    return "es"


# ═══════════════════════════════════════════════════════════════
# PROMPT POR ÍTEM
# ═══════════════════════════════════════════════════════════════

def _construir_prompt_item(item: dict, area: dict,
                            secciones_raw: dict, cortes: dict,
                            datos: dict, duracion: int,
                            idioma: str,
                            termi: dict,
                            reforzar_formato: bool = False,
                            contexto_fuentes: dict = None,
                            presupuesto_chars: int = None) -> str:
    """
    Prompt MINIMALISTA para un ítem.
    Filosofía: prompts cortos y directos funcionan mejor con modelos
    pequeños que prompts largos llenos de reglas.

    'presupuesto_chars' es el tope de caracteres por fuente/sección.
    Si es None se usa el valor por defecto del módulo rag. El llamador
    puede reducirlo para reintentar con un prompt más pequeño cuando una
    llamada falla por desbordar el contexto del modelo.
    """
    # Construir contexto según el módulo
    if datos.get("materia"):
        contexto = f"clase de {datos['materia']}"
        if datos.get("grado_grupo"):
            contexto += f" ({datos['grado_grupo']})"
        if datos.get("tema_clase"):
            contexto += f" sobre {datos['tema_clase']}"
    elif datos.get("especialidad") or datos.get("tipo_entrevista"):
        tipo  = datos.get("tipo_entrevista", "")
        esp   = datos.get("especialidad", "")
        partes = ["entrevista clínica"]
        if tipo:
            partes.append(f"de tipo {tipo}")
        if esp:
            partes.append(f"en {esp}")
        contexto = " ".join(partes)
    elif datos.get("tipo_discurso") or datos.get("tema_discurso"):
        tipo  = datos.get("tipo_discurso", "")
        tema  = datos.get("tema_discurso", "")
        partes = ["discurso"]
        if tipo:
            partes.append(tipo.lower())
        if tema:
            partes.append(f"sobre {tema}")
        contexto = " ".join(partes)
    else:
        contexto = termi["verbo_observar"]

    # Niveles del ítem
    niveles_texto = ""
    for n in [1, 2, 3, 4]:
        nivel_data = item["niveles"].get(n, {})
        etiqueta   = nivel_data.get("etiqueta", "")
        descrip    = nivel_data.get("descripcion", "")
        niveles_texto += f"  Nivel {n} ({etiqueta}): {descrip}\n"

    # Rol del evaluador adaptado
    if termi["tipo_evento"] == "clase":
        rol_evaluador = "Como pedagogo, evalúa este aspecto de la clase"
    elif termi["tipo_evento"] == "entrevista clínica":
        rol_evaluador = (
            "Como evaluador clínico experto, evalúa este aspecto "
            "de la entrevista"
        )
    elif termi["tipo_evento"] == "discurso":
        rol_evaluador = (
            "Como evaluador experto en oratoria, evalúa este aspecto "
            "del discurso"
        )
    else:
        rol_evaluador = f"Evalúa este aspecto de {termi['verbo_observar']}"

    usar_secciones = cortes.get("usar_secciones", True)

    if usar_secciones:
        # ─── MODO CON SECCIONES (intro/desarrollo/cierre) ─────────
        from core import rag as mod_rag
        tope = presupuesto_chars or mod_rag.MAX_CHARS_FUENTE
        cf = contexto_fuentes or {}

        if cf.get("usar_rag") and cf.get("indices_rag"):
            # Video largo: recuperar por relevancia DENTRO de cada tramo
            # (en vez de volcar el raw completo, que desborda el contexto).
            sec = mod_rag.recuperar_raw_por_secciones(
                cf["indices_rag"], item["nombre"], item["descripcion"],
                cortes, duracion, max_chars=tope
            )
            intro_raw  = sec["introduccion"]
            desar_raw  = sec["desarrollo"]
            cierre_raw = sec["cierre"]
            nota_rag = ("(Se muestran solo los fragmentos más relevantes "
                        "de cada momento, por la duración del video.)\n\n")
        else:
            # Video corto o sin índices: usar el raw de cada tramo, pero
            # con un tope total repartido proporcionalmente para no
            # desbordar el contexto en ningún caso.
            intro_raw  = secciones_raw.get('introduccion', '')
            desar_raw  = secciones_raw.get('desarrollo', '')
            cierre_raw = secciones_raw.get('cierre', '')
            total = len(intro_raw) + len(desar_raw) + len(cierre_raw)
            tope_total = tope * 2  # presupuesto combinado para las 3 secciones
            if total > tope_total:
                factor = tope_total / total
                intro_raw  = _cap_seccion(intro_raw,  int(len(intro_raw)  * factor))
                desar_raw  = _cap_seccion(desar_raw,  int(len(desar_raw)  * factor))
                cierre_raw = _cap_seccion(cierre_raw, int(len(cierre_raw) * factor))
            nota_rag = ""

        return (
            f"Lee este registro de una {contexto} observada.\n\n"

            f"{nota_rag}"

            f"INTRODUCCIÓN (00:00 – {_seg_a_min(cortes['inicio_fin'])}):\n"
            f"{intro_raw}\n\n"

            f"DESARROLLO ({_seg_a_min(cortes['inicio_fin'])} – "
            f"{_seg_a_min(cortes['desarrollo_fin'])}):\n"
            f"{desar_raw}\n\n"

            f"CIERRE ({_seg_a_min(cortes['desarrollo_fin'])} – "
            f"{_seg_a_min(duracion)}):\n"
            f"{cierre_raw}\n\n"

            f"────────────────────────────────────────\n\n"

            f"{rol_evaluador}:\n\n"
            f"\"{item['nombre']}\" — {item['descripcion']}\n\n"

            f"Responde estas 4 preguntas usando lo que dice el registro:\n\n"
            f"1) ¿Qué pasó en la INTRODUCCIÓN relacionado con esto? "
            f"(describe lo que se observa, con timestamps si los identificas)\n\n"
            f"2) ¿Qué pasó en el DESARROLLO?\n\n"
            f"3) ¿Qué pasó en el CIERRE?\n\n"
            f"4) Considerando todo lo anterior, ¿qué nivel del 1 al 4 "
            f"asignarías? Aquí están las descripciones:\n"
            f"{niveles_texto}\n"

            f"FORMATO de tu respuesta (cuatro líneas más nivel):\n\n"
            f"Introducción: ...\n"
            f"Desarrollo: ...\n"
            f"Cierre: ...\n"
            f"Respuesta general: ...\n"
            f"Nivel de competencia: <1-4> - <etiqueta>\n"
        )
    else:
        # ─── MODO VIDEO COMPLETO (sin secciones) ──────────────────
        # Determinar las dos fuentes (transcript + raw), filtradas por
        # relevancia (RAG) en videos largos, o completas en cortos.
        cf = contexto_fuentes or {}

        if cf.get("usar_rag") and cf.get("indices_rag"):
            # RAG: recuperar solo segmentos relevantes para este ítem
            from core import rag as mod_rag
            tope = presupuesto_chars or mod_rag.MAX_CHARS_FUENTE
            recup = mod_rag.recuperar_para_item(
                cf["indices_rag"], item["nombre"], item["descripcion"],
                max_chars=tope
            )
            transcript_bloque = recup["transcript_texto"]
            raw_bloque        = recup["raw_texto"]
            nota_fuente = (
                "(Se muestran solo los fragmentos más relevantes para "
                "este aspecto, por la duración del video.)"
            )
        else:
            # Texto completo: ambas fuentes enteras (con tope de caracteres
            # por seguridad, reutilizando el presupuesto del módulo rag)
            from core import rag as mod_rag
            tope = presupuesto_chars or mod_rag.MAX_CHARS_FUENTE
            transcript_bloque = _formatear_transcript_completo(
                cf.get("transcript_texto", "")
            )
            if len(transcript_bloque) > tope:
                transcript_bloque = (
                    transcript_bloque[:tope]
                    + "\n(...transcripción truncada por espacio...)"
                )
            raw_bloque = secciones_raw.get("completo", "")
            if len(raw_bloque) > tope:
                raw_bloque = (
                    raw_bloque[:tope]
                    + "\n(...registro visual truncado por espacio...)"
                )
            nota_fuente = ""

        # Si no hay transcript disponible, avisar al modelo
        if not transcript_bloque or transcript_bloque.strip() == "":
            transcript_bloque = "(No hay transcripción de audio disponible.)"

        return (
            f"Eres un evaluador experto. Analizas una {contexto} "
            f"(duración: {_seg_a_min(duracion)} minutos) usando DOS fuentes. "
            f"{nota_fuente}\n\n"

            f"═══ FUENTE 1 — TRANSCRIPCIÓN (lo que se DICE, palabras "
            f"textuales con su tiempo) ═══\n"
            f"{transcript_bloque}\n\n"

            f"═══ FUENTE 2 — REGISTRO VISUAL (lo que se OBSERVA: acciones, "
            f"gestos, objetos, con su tiempo) ═══\n"
            f"{raw_bloque}\n\n"

            f"════════════════════════════════════════\n\n"

            f"{rol_evaluador}:\n\n"
            f"\"{item['nombre']}\" — {item['descripcion']}\n\n"

            f"REGLAS PARA USAR LAS FUENTES:\n"
            f"- Para citar lo que alguien DIJO: usa SOLO la TRANSCRIPCIÓN. "
            f"Copia las palabras textuales entre comillas con su tiempo.\n"
            f"- Para describir una ACCIÓN, GESTO u OBJETO: usa SOLO el "
            f"REGISTRO VISUAL con su tiempo.\n"
            f"- Cada punto de evidencia debe venir de UNA sola fuente. "
            f"No combines una cita hablada y una descripción visual en el "
            f"mismo punto.\n"
            f"- Nunca inventes citas ni tiempos. Si algo no aparece en "
            f"ninguna fuente, no lo afirmes.\n\n"

            f"Responde estas 3 preguntas:\n\n"
            f"1) ANÁLISIS: ¿Cómo se manifestó este aspecto a lo largo "
            f"del video? Describe en 2-3 oraciones.\n\n"
            f"2) EVIDENCIA: Lista de 1 a 3 momentos concretos (cada uno con "
            f"su tiempo MM:SS) que respalden tu análisis, siguiendo las "
            f"reglas de fuentes. NO repitas el nivel ni la etiqueta aquí; "
            f"solo evidencia real del video. Si no hay evidencia clara, "
            f"escribe únicamente 'Sin evidencia observada.'\n\n"
            f"3) NIVEL: ¿Qué nivel del 1 al 4 asignarías? Descripciones:\n"
            f"{niveles_texto}\n"

            f"FORMATO de tu respuesta (tres líneas):\n\n"
            f"Análisis: ...\n"
            f"Evidencia: ...\n"
            f"Nivel de competencia: <1-4> - <etiqueta>\n"
        )


# ═══════════════════════════════════════════════════════════════
# VALIDACIÓN Y PARSEO
# ═══════════════════════════════════════════════════════════════

def _es_evaluacion_valida(texto: str) -> bool:
    """
    Valida que la respuesta sea aprovechable.
    Acepta ambos modos:
      - Con secciones: requiere Nivel + algún campo (Introducción/Desarrollo/Cierre/Respuesta general)
      - Sin secciones: requiere Nivel + Análisis o Evidencia
    """
    # Limpiar negritas, asteriscos, numeración para facilitar el match
    texto_limpio = re.sub(r'[*#`]', '', texto)

    # Requisito CRÍTICO: el nivel de competencia debe estar presente
    if not re.search(r'(?im)Nivel\s+de\s+competencia\s*:', texto_limpio):
        return False

    # Al menos UNO de los campos esperados (ambos modos)
    campos = [
        r'(?im)Introducci[oó]n\s*:',
        r'(?im)Desarrollo\s*:',
        r'(?im)Cierre\s*:',
        r'(?im)Respuesta\s+general\s*:',
        r'(?im)An[aá]lisis\s*:',
        r'(?im)Evidencia\s*:',
    ]
    encontrados = sum(1 for p in campos if re.search(p, texto_limpio))
    return encontrados >= 1


def _parsear_respuesta_item(texto: str, item: dict) -> dict:
    """
    Extrae los campos de la respuesta del modelo (tolerante).
    Funciona tanto en modo con secciones como sin secciones.
    """
    # Limpiar formato markdown que el modelo a veces agrega
    texto_limpio = re.sub(r'\*\*([^*]+)\*\*', r'\1', texto)
    texto_limpio = re.sub(r'\*([^*]+)\*',     r'\1', texto_limpio)
    texto_limpio = re.sub(r'^#+\s*', '', texto_limpio, flags=re.M)

    # Intentar extraer campos de AMBOS modos
    intro      = _extraer_campo(texto_limpio, "Introducción")
    desarrollo = _extraer_campo(texto_limpio, "Desarrollo")
    cierre     = _extraer_campo(texto_limpio, "Cierre")
    general    = _extraer_campo(texto_limpio, "Respuesta general")
    analisis   = _extraer_campo(texto_limpio, "Análisis")
    evidencia  = _extraer_campo(texto_limpio, "Evidencia")
    nivel_raw  = _extraer_campo(texto_limpio, "Nivel de competencia")

    # Si algún campo de evidencia está vacío pero hay Respuesta general,
    # marcarlo como sin evidencia (modo con secciones)
    sin_ev = "Sin evidencia observada."
    if not intro      and general: intro      = sin_ev
    if not desarrollo and general: desarrollo = sin_ev
    if not cierre     and general: cierre     = sin_ev

    nivel_num, nivel_etiq = _parsear_nivel(nivel_raw)

    # Preferir la etiqueta canónica de la rúbrica para el nivel asignado.
    # Así el reporte nunca muestra la justificación larga que el modelo
    # a veces escribe en lugar de la etiqueta corta; solo se usa el texto
    # del modelo (ya recortado) si la rúbrica no define etiqueta.
    etiq_rubrica = _etiqueta_rubrica(item, nivel_num)
    if etiq_rubrica:
        nivel_etiq = etiq_rubrica

    return {
        "numero":            item["numero"],
        "nombre":            item["nombre"],
        "introduccion":      _convertir_timestamps(intro),
        "desarrollo":        _convertir_timestamps(desarrollo),
        "cierre":            _convertir_timestamps(cierre),
        "respuesta_general": _convertir_timestamps(general),
        "analisis":          _convertir_timestamps(analisis),
        "evidencia":         _convertir_timestamps(evidencia),
        "nivel_numero":      nivel_num,
        "nivel_etiqueta":    nivel_etiq,
    }


def _extraer_campo(texto: str, campo: str) -> str:
    """Extrae un campo (hasta el siguiente o fin)."""
    siguientes = ["Introducción", "Desarrollo", "Cierre",
                  "Respuesta general", "Análisis", "Evidencia",
                  "Nivel de competencia"]
    siguientes = [s for s in siguientes if s != campo]
    patron = (re.escape(campo) + r'\s*:\s*(.*?)(?=\n\s*(?:'
              + '|'.join(re.escape(s) for s in siguientes)
              + r')\s*:|$)')
    m = re.search(patron, texto, re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return ""


def _parsear_nivel(texto: str) -> tuple:
    """Extrae número (1-4) y una etiqueta CORTA del nivel.

    El modelo a veces escribe una justificación larga donde debería ir
    una etiqueta corta (p. ej. 'Nivel de competencia: 3 - Evidencia
    moderada pero con cierta consistencia...'). El regex anterior
    capturaba palabras Y espacios, así que se tragaba el párrafo entero.
    Aquí recortamos a una forma breve. (Además, _parsear_respuesta_item
    prefiere la etiqueta canónica de la rúbrica cuando existe.)
    """
    m = re.search(r'([1-4])\s*[-–—:]\s*(.+)', texto)
    if m:
        return int(m.group(1)), _etiqueta_corta(m.group(2))
    m = re.search(r'\b([1-4])\b', texto)
    if m:
        return int(m.group(1)), ""
    return 0, "No determinado"


def _etiqueta_corta(texto: str, max_palabras: int = 4,
                    max_chars: int = 32) -> str:
    """Reduce una etiqueta de nivel a una forma breve: corta en la
    primera puntuación fuerte y limita palabras y longitud."""
    if not texto:
        return ""
    # Cortar en el primer signo que delate el inicio de una explicación
    corte = re.split(r'[.,;:\n(]', texto, maxsplit=1)[0].strip()
    corte = corte.strip('"\'“”').strip()
    palabras = corte.split()
    if len(palabras) > max_palabras:
        corte = " ".join(palabras[:max_palabras])
    if len(corte) > max_chars:
        corte = corte[:max_chars].rstrip()
    return corte


def _etiqueta_rubrica(item: dict, nivel_num: int) -> str:
    """Devuelve la etiqueta canónica que la rúbrica define para ese
    nivel (p. ej. 'Sólido', 'Competente'). Cadena vacía si no hay."""
    niveles = item.get("niveles", {}) or {}
    data = niveles.get(nivel_num) or niveles.get(str(nivel_num)) or {}
    return (data.get("etiqueta") or "").strip()


def _evaluacion_error(item: dict, mensaje: str) -> dict:
    return {
        "numero":            item["numero"],
        "nombre":            item["nombre"],
        "introduccion":      f"[Error: {mensaje}]",
        "desarrollo":        "",
        "cierre":            "",
        "respuesta_general": f"[Error: {mensaje}]",
        "analisis":          f"[Error: {mensaje}]",
        "evidencia":         "",
        "nivel_numero":      0,
        "nivel_etiqueta":    "Error",
    }


# ═══════════════════════════════════════════════════════════════
# DEBUG LOG
# ═══════════════════════════════════════════════════════════════

def _inicializar_debug_log(debug_log: str, datos: dict):
    """Crea el archivo de debug con encabezado."""
    with open(debug_log, "w", encoding="utf-8") as f:
        f.write("═" * 70 + "\n")
        f.write("EVALUACIÓN DEBUG LOG — ArgoSapiens\n")
        f.write(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write(f"Usuario: {datos.get('nombre_docente', '')}\n")
        f.write("═" * 70 + "\n\n")
        f.write("Este archivo guarda las respuestas crudas del modelo "
                "para depurar.\n")
        f.write("Estados posibles:\n")
        f.write("  OK                = formato válido a la primera\n")
        f.write("  FORMATO_INVALIDO  = el modelo no siguió el formato\n")
        f.write("  EXCEPCION         = error técnico (red, modelo, etc.)\n\n")


def _log_debug(debug_log: str, item: dict, intento: int,
                respuesta: str, estado: str, prompt: str = None):
    """Agrega una entrada al debug log."""
    with open(debug_log, "a", encoding="utf-8") as f:
        f.write("─" * 70 + "\n")
        f.write(f"ÍTEM {item['numero']}: {item['nombre']}\n")
        f.write(f"Intento: {intento + 1}  |  Estado: {estado}\n")
        if prompt is not None:
            chars = len(prompt)
            # Estimación grosera: ~4 chars/token. Sirve para ver si un
            # ítem que falló por contexto traía un prompt anormalmente
            # grande, o si el problema es otro (contexto efectivo menor).
            f.write(f"Prompt enviado: {chars} chars "
                    f"(~{chars // 4} tokens aprox.)\n")
        f.write("─" * 70 + "\n")
        f.write(respuesta + "\n\n")


# ═══════════════════════════════════════════════════════════════
# ESCRITURA DEL REPORTE TXT (en tiempo real)
# ═══════════════════════════════════════════════════════════════

def _escribir_encabezado(ruta: str, datos: dict, duracion: int,
                          cortes: dict, estructura: dict,
                          termi: dict):
    nombre   = datos.get("nombre_docente", "")
    inst     = datos.get("institucion", "")
    fecha    = datetime.now().strftime("%d/%m/%Y %H:%M")

    # Etiqueta del actor según módulo (Docente / Orador / Profesional)
    actor_label = termi["actor"].capitalize()
    tipo_label  = termi["tipo_evento"].capitalize()

    with open(ruta, "w", encoding="utf-8") as f:
        f.write("═" * 60 + "\n")
        f.write(f"REPORTE DE EVALUACIÓN ({tipo_label}) — ArgoSapiens\n")
        f.write("═" * 60 + "\n\n")
        f.write(f"{actor_label:13s} {nombre}\n")
        f.write(f"Institución:  {inst}\n")

        # Línea contextual adaptada al módulo
        if datos.get("materia"):
            nivel   = datos.get("nivel_educativo", "")
            grado   = datos.get("grado_grupo", "")
            materia = datos.get("materia", "")
            tema    = datos.get("tema_clase", "")
            f.write(f"Clase:        {materia}")
            if grado:
                f.write(f" — {grado}")
            if nivel:
                f.write(f" ({nivel})")
            f.write("\n")
            if tema:
                f.write(f"Tema:         {tema}\n")
        elif datos.get("especialidad") or datos.get("tipo_entrevista"):
            esp   = datos.get("especialidad", "")
            tipo  = datos.get("tipo_entrevista", "")
            nivel = datos.get("nivel_formacion", "")
            motivo = datos.get("motivo_consulta", "")
            f.write(f"Especialidad: {esp}")
            if tipo:
                f.write(f" — {tipo}")
            f.write("\n")
            if nivel:
                f.write(f"Nivel:        {nivel}\n")
            if motivo:
                f.write(f"Motivo:       {motivo}\n")
        elif datos.get("tipo_discurso") or datos.get("tema_discurso"):
            tipo    = datos.get("tipo_discurso", "")
            tema    = datos.get("tema_discurso", "")
            publico = datos.get("publico_objetivo", "")
            f.write(f"Tipo:         {tipo}\n")
            if tema:
                f.write(f"Tema:         {tema}\n")
            if publico:
                f.write(f"Audiencia:    {publico}\n")

        f.write(f"Duración:     {_seg_a_min(duracion)} min\n")
        f.write(f"Fecha:        {fecha}\n")
        f.write(f"Rúbrica:      {estructura.get('titulo', '')}\n\n")

        if cortes.get("usar_secciones", True):
            f.write(f"Estructura definida por el {termi['actor']}:\n")
            f.write(f"  • Introducción: 00:00 → "
                    f"{_seg_a_min(cortes['inicio_fin'])}\n")
            f.write(f"  • Desarrollo:   "
                    f"{_seg_a_min(cortes['inicio_fin'])} → "
                    f"{_seg_a_min(cortes['desarrollo_fin'])}\n")
            f.write(f"  • Cierre:       "
                    f"{_seg_a_min(cortes['desarrollo_fin'])} → "
                    f"{_seg_a_min(duracion)}\n\n")
        else:
            f.write("Análisis: video completo (sin secciones)\n\n")


def _escribir_encabezado_area_txt(ruta: str, area: dict):
    with open(ruta, "a", encoding="utf-8") as f:
        f.write("═" * 60 + "\n")
        f.write(f"ÁREA {area['numero']}: {area['nombre']}\n")
        f.write("═" * 60 + "\n")
        f.write(f"{area['descripcion']}\n\n")


def _escribir_item_txt(ruta: str, ev: dict, usar_secciones: bool = True):
    """Escribe un ítem evaluado al reporte (en tiempo real)."""
    with open(ruta, "a", encoding="utf-8") as f:
        f.write("─" * 60 + "\n")
        f.write(f"Ítem {ev['numero']}: {ev['nombre']}\n")
        f.write("─" * 60 + "\n\n")

        if usar_secciones:
            f.write(f"Introducción: {ev['introduccion']}\n\n")
            f.write(f"Desarrollo: {ev['desarrollo']}\n\n")
            f.write(f"Cierre: {ev['cierre']}\n\n")
            f.write(f"Respuesta general: {ev['respuesta_general']}\n\n")
        else:
            f.write(f"Análisis: {ev.get('analisis', '')}\n\n")
            f.write(f"Evidencia: {ev.get('evidencia', '')}\n\n")

        f.write(
            f"Nivel de competencia: "
            f"{ev['nivel_numero']} - {ev['nivel_etiqueta']}\n\n"
        )


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _formatear_transcript_completo(transcript_texto: str) -> str:
    """
    Convierte el audio_index.txt crudo (con encabezados y formato
    [Xs-Ys] texto) en líneas limpias [MM:SS] texto para el prompt.
    Omite las líneas de encabezado (Video:, Docente:, etc.).
    """
    if not transcript_texto:
        return ""
    patron = re.compile(r'\[(\d+\.?\d*)s-(\d+\.?\d*)s\]\s*(.*)')
    lineas = []
    for linea in transcript_texto.splitlines():
        m = patron.match(linea.strip())
        if m:
            ini = int(float(m.group(1)))
            txt = m.group(3).strip()
            if txt:
                lineas.append(f"[{ini//60:02d}:{ini%60:02d}] {txt}")
    return "\n".join(lineas)


def _convertir_timestamps(texto: str) -> str:
    def rango(m):
        t1, t2 = int(m.group(1)), int(m.group(2))
        return f"[{t1//60:02d}:{t1%60:02d}-{t2//60:02d}:{t2%60:02d}]"

    def suelto(m):
        t = int(m.group(1))
        return f"{t//60:02d}:{t%60:02d}"

    texto = re.sub(r'\[(\d+)s\s*-\s*(\d+)s\]', rango, texto)
    texto = re.sub(r'\b(\d+)s\b', suelto, texto)
    return texto


def _contar_entradas(texto: str) -> int:
    return sum(
        1 for l in texto.split("\n")
        if re.match(r'^\[\d{2}:\d{2}', l.strip())
    )


def _cap_seccion(texto: str, tope: int) -> str:
    """
    Recorta una sección de raw a 'tope' caracteres, cortando en el
    último salto de línea para no partir una entrada por la mitad.
    Se usa en modo CON SECCIONES cuando NO hay RAG (videos cortos),
    como red de seguridad anti-desborde.
    """
    if not texto or len(texto) <= tope:
        return texto
    recorte = texto[:tope]
    ultimo_salto = recorte.rfind("\n")
    if ultimo_salto > 0:
        recorte = recorte[:ultimo_salto]
    return recorte + "\n(...se omiten entradas por espacio...)"


def _es_error_contexto(mensaje: str) -> bool:
    """
    True si el mensaje de error de Ollama indica que el prompt superó
    el contexto del modelo (status 400 'input length exceeds context
    length' y variantes). Se usa para reintentar con un prompt más chico.
    """
    m = (mensaje or "").lower()
    return (
        "context length" in m
        or "exceeds the context" in m
        or "input length" in m
        or "context window" in m
        or "too large" in m
    )


def _seg_a_min(s: int) -> str:
    return f"{s//60:02d}:{s%60:02d}"


def _sep(titulo: str = ""):
    print(f"\n{'═'*56}")
    if titulo:
        print(f"  {titulo}")
        print(f"{'═'*56}")
