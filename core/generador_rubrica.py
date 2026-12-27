# -*- coding: utf-8 -*-
"""
generador_rubrica.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Generación de rúbricas con IA (Qwen 2.5:7b).

Estrategia: NO generar toda la rúbrica de un golpe (alucinaría y daría
respuestas inconsistentes). Generar por partes:
  1. Áreas con descripciones
  2. Ítems para cada área
  3. Descripciones de los 4 niveles por ítem

Cada función llama a Qwen una vez y devuelve estructura JSON
para que el frontend muestre progreso y permita edición.
═══════════════════════════════════════════════════════════════
"""
import json
import re
from ollama import chat

MODELO_DEFECTO = "qwen2.5:7b"
TEMPERATURA    = 0.3     # algo de creatividad pero no demasiado
NUM_CTX        = 8192


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _bloque_contexto(contexto: dict) -> str:
    """
    Construye el bloque de contexto estructurado a partir de los 6 campos
    del módulo libre. Se usa al inicio de cada prompt.
    """
    bloque = "CONTEXTO DEL ANÁLISIS:\n"
    bloque += f"- Tipo de evento: {contexto.get('tipo_evento', '—')}\n"
    bloque += f"- Rol del evaluado: {contexto.get('rol_evaluado', '—')}\n"
    if contexto.get("participantes"):
        bloque += f"- Otros participantes: {contexto['participantes']}\n"
    if contexto.get("foco_analisis"):
        bloque += f"- Foco del análisis: {contexto['foco_analisis']}\n"
    if contexto.get("objetivo_evaluacion"):
        bloque += f"- Objetivo de la evaluación: {contexto['objetivo_evaluacion']}\n"
    if contexto.get("contexto_adicional"):
        bloque += f"- Contexto adicional: {contexto['contexto_adicional']}\n"
    return bloque


# Instrucción de idioma que se añade SIEMPRE al final de cada prompt.
# Esto es importante porque Qwen 2.5 está fuertemente entrenado en chino
# y a veces responde en ese idioma sin aviso.
_FORZAR_ESPANOL = (
    "\n\nIDIOMA: Tu respuesta DEBE estar 100% en español. "
    "Nombres, descripciones, etiquetas: TODO en español. "
    "NO uses chino, inglés ni ningún otro idioma."
)


def _llamar_qwen(prompt: str, modelo: str = MODELO_DEFECTO,
                  temperatura: float = TEMPERATURA) -> str:
    """Llamada simple a Qwen, devuelve el texto de la respuesta."""
    res = chat(
        model=modelo,
        messages=[{"role": "user", "content": prompt}],
        options={
            "num_ctx":     NUM_CTX,
            "temperature": temperatura,
            # num_predict alto: evita que la respuesta JSON se corte a
            # la mitad. Generar 4 niveles con descripciones puede superar
            # los 1000 tokens; sin este límite Ollama trunca por defecto.
            "num_predict": 2048,
        }
    )
    return res.message.content.strip()


def _extraer_json(texto: str) -> dict:
    """
    Extrae un objeto JSON de la respuesta del modelo.
    El modelo puede envolverlo en markdown (```json ... ```) o agregar
    texto antes/después. Esta función limpia todo eso.
    """
    # Quitar bloques markdown
    texto = re.sub(r"```(?:json)?\s*", "", texto)
    texto = re.sub(r"```\s*", "", texto)

    # Buscar el primer { y el último }
    inicio = texto.find("{")
    fin    = texto.rfind("}")

    if inicio == -1 or fin == -1:
        raise ValueError(f"No se encontró JSON en la respuesta:\n{texto[:300]}")

    json_texto = texto[inicio:fin+1]

    try:
        return json.loads(json_texto)
    except json.JSONDecodeError:
        # Intento de reparación: la respuesta pudo cortarse a la mitad.
        # Se intenta cerrar strings, arrays y objetos abiertos.
        reparado = _reparar_json_truncado(texto[inicio:])
        if reparado is not None:
            try:
                return json.loads(reparado)
            except json.JSONDecodeError:
                pass
        # Si no se pudo reparar, error claro
        try:
            json.loads(json_texto)
        except json.JSONDecodeError as e:
            raise ValueError(
                f"JSON inválido: {e}\n"
                f"Texto recibido:\n{json_texto[:500]}"
            )


def _reparar_json_truncado(texto: str):
    """
    Intenta reparar un JSON que se cortó a la mitad (respuesta truncada).
    Cierra el string abierto si lo hay, y balancea corchetes/llaves.
    Devuelve el texto reparado o None si no es viable.
    """
    s = texto.strip()
    if not s.startswith("{"):
        return None

    # Recorrer para saber si quedamos dentro de un string y contar
    # llaves/corchetes abiertos (ignorando los que están dentro de strings)
    en_string = False
    escapado = False
    pila = []
    for ch in s:
        if escapado:
            escapado = False
            continue
        if ch == "\\":
            escapado = True
            continue
        if ch == '"':
            en_string = not en_string
            continue
        if en_string:
            continue
        if ch in "{[":
            pila.append(ch)
        elif ch == "}":
            if pila and pila[-1] == "{":
                pila.pop()
        elif ch == "]":
            if pila and pila[-1] == "[":
                pila.pop()

    reparado = s
    # Si quedó un string abierto, cerrarlo
    if en_string:
        reparado += '"'
    # Quitar una posible coma colgante al final
    reparado = re.sub(r",\s*$", "", reparado)
    # Cerrar estructuras abiertas en orden inverso
    for ch in reversed(pila):
        reparado += "}" if ch == "{" else "]"

    return reparado


# ═══════════════════════════════════════════════════════════════
# PASO 1: GENERAR ÁREAS
# ═══════════════════════════════════════════════════════════════

def generar_areas(contexto: dict, num_areas: int = 4) -> list:
    """
    Genera N áreas de evaluación basadas en el contexto del usuario.

    Args:
        contexto: dict con los 6 campos del módulo libre
        num_areas: cantidad de áreas a generar (2-8)

    Returns:
        list de dicts: [{"nombre": "...", "descripcion": "..."}, ...]
    """
    num_areas = max(2, min(8, num_areas))

    prompt = (
        f"{_bloque_contexto(contexto)}\n"
        f"TAREA:\n"
        f"Diseña {num_areas} áreas de evaluación para una rúbrica de evaluación de "
        f"{contexto.get('tipo_evento', 'el evento')}.\n\n"
        f"Las áreas deben:\n"
        f"- Ser dimensiones complementarias (no solapadas) que en conjunto cubran "
        f"el foco del análisis\n"
        f"- Ser observables en video (no requerir información externa)\n"
        f"- Estar formuladas como sustantivos o frases sustantivas (ej: 'Comunicación verbal', "
        f"'Manejo del espacio'), NO como preguntas\n\n"
        f"FORMATO de respuesta — JSON estricto, SIN texto antes ni después:\n"
        f"{{\n"
        f'  "areas": [\n'
        f'    {{"nombre": "Nombre del área", "descripcion": "Descripción breve (1-2 oraciones)"}},\n'
        f'    ...\n'
        f"  ]\n"
        f"}}"
        f"{_FORZAR_ESPANOL}"
    )

    respuesta = _llamar_qwen(prompt)
    data = _extraer_json(respuesta)

    areas = data.get("areas", [])
    if not areas:
        raise ValueError("Qwen no devolvió áreas")

    # Limpieza y validación
    areas_limpias = []
    for a in areas[:num_areas]:
        if isinstance(a, dict) and a.get("nombre"):
            areas_limpias.append({
                "nombre":      str(a.get("nombre", "")).strip(),
                "descripcion": str(a.get("descripcion", "")).strip(),
            })

    if not areas_limpias:
        raise ValueError("Las áreas devueltas no tienen estructura válida")

    return areas_limpias


# ═══════════════════════════════════════════════════════════════
# PASO 2: GENERAR ÍTEMS DE UN ÁREA
# ═══════════════════════════════════════════════════════════════

def generar_items(contexto: dict, area: dict,
                   num_items: int = 4,
                   otras_areas: list = None) -> list:
    """
    Genera N ítems para un área específica.

    Args:
        contexto: dict con los 6 campos
        area: dict con {"nombre", "descripcion"} del área actual
        num_items: cantidad de ítems a generar (2-6)
        otras_areas: lista de las demás áreas (para evitar solapamiento)

    Returns:
        list de dicts: [{"nombre": "...", "descripcion": "..."}, ...]
    """
    num_items = max(2, min(6, num_items))
    otras_areas = otras_areas or []

    otras_areas_txt = ""
    if otras_areas:
        nombres = [a.get("nombre", "") for a in otras_areas if a.get("nombre")]
        if nombres:
            otras_areas_txt = (
                f"\nIMPORTANTE: estas otras áreas YA existen en la rúbrica:\n"
                f"{', '.join(nombres)}\n"
                f"Tus ítems deben enfocarse en '{area['nombre']}' "
                f"sin solaparse con esas otras áreas.\n"
            )

    prompt = (
        f"{_bloque_contexto(contexto)}\n"
        f"ÁREA ACTUAL:\n"
        f"- Nombre: {area['nombre']}\n"
        f"- Descripción: {area.get('descripcion', '—')}\n"
        f"{otras_areas_txt}\n"
        f"TAREA:\n"
        f"Diseña {num_items} ítems específicos y observables dentro del área "
        f"'{area['nombre']}'.\n\n"
        f"Cada ítem debe:\n"
        f"- Evaluar UN solo aspecto concreto del desempeño (no varios mezclados)\n"
        f"- Ser observable en video (verificable mirando o escuchando)\n"
        f"- Estar formulado como sustantivo o frase sustantiva (ej: 'Claridad del mensaje')\n\n"
        f"FORMATO de respuesta — JSON estricto, SIN texto antes ni después:\n"
        f"{{\n"
        f'  "items": [\n'
        f'    {{"nombre": "Nombre del ítem", "descripcion": "Qué evalúa exactamente (1-2 oraciones)"}},\n'
        f'    ...\n'
        f"  ]\n"
        f"}}"
        f"{_FORZAR_ESPANOL}"
    )

    respuesta = _llamar_qwen(prompt)
    data = _extraer_json(respuesta)

    items = data.get("items", [])
    if not items:
        raise ValueError(f"Qwen no devolvió ítems para el área '{area['nombre']}'")

    items_limpios = []
    for it in items[:num_items]:
        if isinstance(it, dict) and it.get("nombre"):
            items_limpios.append({
                "nombre":      str(it.get("nombre", "")).strip(),
                "descripcion": str(it.get("descripcion", "")).strip(),
            })

    if not items_limpios:
        raise ValueError("Los ítems devueltos no tienen estructura válida")

    return items_limpios


# ═══════════════════════════════════════════════════════════════
# PASO 3: GENERAR NIVELES DE UN ÍTEM
# ═══════════════════════════════════════════════════════════════

def generar_niveles(contexto: dict, area: dict, item: dict,
                     etiquetas: list = None) -> list:
    """
    Genera los 4 niveles de dominio para un ítem específico.

    Args:
        contexto: dict con los 6 campos
        area: dict del área padre
        item: dict con {"nombre", "descripcion"} del ítem
        etiquetas: lista opcional de 4 etiquetas a usar.
                   Si None, usa ["Inicial", "Básico", "Competente", "Destacado"]

    Returns:
        list de 4 dicts: [{"numero": 1, "etiqueta": "...", "descripcion": "..."}, ...]
    """
    if not etiquetas or len(etiquetas) != 4:
        etiquetas = ["Inicial", "Básico", "Competente", "Destacado"]

    prompt = (
        f"{_bloque_contexto(contexto)}\n"
        f"ÁREA: {area['nombre']}\n"
        f"ÍTEM A EVALUAR:\n"
        f"- Nombre: {item['nombre']}\n"
        f"- Descripción: {item.get('descripcion', '—')}\n\n"
        f"TAREA:\n"
        f"Diseña los 4 niveles de dominio para este ítem, en orden ascendente "
        f"de calidad.\n\n"
        f"Cada nivel debe:\n"
        f"- Describir un comportamiento OBSERVABLE específico (no abstracto)\n"
        f"- Ser claramente distinguible de los otros niveles\n"
        f"- Tener descripciones de 1-2 oraciones\n"
        f"- Usar las etiquetas: 1={etiquetas[0]}, 2={etiquetas[1]}, "
        f"3={etiquetas[2]}, 4={etiquetas[3]}\n\n"
        f"FORMATO de respuesta — JSON estricto, SIN texto antes ni después:\n"
        f"{{\n"
        f'  "niveles": [\n'
        f'    {{"numero": 1, "etiqueta": "{etiquetas[0]}", "descripcion": "..."}},\n'
        f'    {{"numero": 2, "etiqueta": "{etiquetas[1]}", "descripcion": "..."}},\n'
        f'    {{"numero": 3, "etiqueta": "{etiquetas[2]}", "descripcion": "..."}},\n'
        f'    {{"numero": 4, "etiqueta": "{etiquetas[3]}", "descripcion": "..."}}\n'
        f"  ]\n"
        f"}}"
        f"{_FORZAR_ESPANOL}"
    )

    respuesta = _llamar_qwen(prompt)
    data = _extraer_json(respuesta)

    niveles = data.get("niveles", [])
    if not niveles:
        raise ValueError(f"Qwen no devolvió niveles para '{item['nombre']}'")

    # Asegurar que tenemos exactamente 4 niveles en orden correcto
    niveles_dict = {}
    for n in niveles:
        if isinstance(n, dict):
            num = n.get("numero")
            if num in (1, 2, 3, 4):
                niveles_dict[num] = {
                    "numero":      num,
                    "etiqueta":    str(n.get("etiqueta", etiquetas[num-1])).strip(),
                    "descripcion": str(n.get("descripcion", "")).strip(),
                }

    # Rellenar niveles faltantes con placeholders
    niveles_final = []
    for i in range(1, 5):
        if i in niveles_dict:
            niveles_final.append(niveles_dict[i])
        else:
            niveles_final.append({
                "numero":      i,
                "etiqueta":    etiquetas[i-1],
                "descripcion": "(IA no proporcionó descripción para este nivel — edita manualmente)",
            })

    return niveles_final


# ═══════════════════════════════════════════════════════════════
# REGENERAR UN ÍTEM (Fase C.5 — mejora)
# ═══════════════════════════════════════════════════════════════

def regenerar_item(contexto: dict, area: dict,
                    instruccion_usuario: str,
                    etiquetas: list = None,
                    otros_items: list = None) -> dict:
    """
    Regenera un ítem completo (nombre + descripción + 4 niveles)
    basándose en una instrucción específica del usuario.

    Útil cuando el usuario quiere reemplazar un ítem por algo más
    específico (ej: "evaluar la compostura, que no haga caras ni risas").

    Args:
        contexto: dict con los 6 campos del módulo libre
        area: dict del área padre {"nombre": "...", "descripcion": "..."}
        instruccion_usuario: texto libre describiendo qué quiere evaluar
        etiquetas: lista opcional de 4 etiquetas de niveles
        otros_items: lista opcional de otros ítems del área (para evitar duplicados)

    Returns:
        dict: {
            "nombre": "...",
            "descripcion": "...",
            "niveles": [{"numero": 1, "etiqueta": "...", "descripcion": "..."}, ...]
        }
    """
    if not etiquetas or len(etiquetas) != 4:
        etiquetas = ["Inicial", "Básico", "Competente", "Destacado"]

    otros_items = otros_items or []
    otros_items_txt = ""
    if otros_items:
        nombres = [it.get("nombre", "") for it in otros_items if it.get("nombre")]
        if nombres:
            otros_items_txt = (
                f"\nOtros ítems que ya existen en esta área:\n"
                f"  - {chr(10).join('  - ' + n for n in nombres)}\n"
                f"Tu nuevo ítem NO debe duplicar estos.\n"
            )

    prompt = (
        f"{_bloque_contexto(contexto)}\n"
        f"ÁREA ACTUAL:\n"
        f"- Nombre: {area['nombre']}\n"
        f"- Descripción: {area.get('descripcion', '—')}\n"
        f"{otros_items_txt}\n"
        f"INSTRUCCIÓN DEL USUARIO:\n"
        f'"{instruccion_usuario}"\n\n'
        f"TAREA:\n"
        f"Diseña UN solo ítem específico que se alinee con la instrucción "
        f"del usuario. El ítem debe incluir:\n"
        f"1. Un nombre conciso (sustantivo o frase sustantiva)\n"
        f"2. Una descripción breve de qué evalúa (1-2 oraciones)\n"
        f"3. Los 4 niveles de dominio observables, etiquetados así:\n"
        f"   1={etiquetas[0]}, 2={etiquetas[1]}, 3={etiquetas[2]}, 4={etiquetas[3]}\n\n"
        f"Cada nivel debe describir un comportamiento OBSERVABLE específico.\n\n"
        f"FORMATO de respuesta — JSON estricto, SIN texto antes ni después:\n"
        f"{{\n"
        f'  "nombre": "Nombre del ítem",\n'
        f'  "descripcion": "Qué evalúa este ítem",\n'
        f'  "niveles": [\n'
        f'    {{"numero": 1, "etiqueta": "{etiquetas[0]}", "descripcion": "..."}},\n'
        f'    {{"numero": 2, "etiqueta": "{etiquetas[1]}", "descripcion": "..."}},\n'
        f'    {{"numero": 3, "etiqueta": "{etiquetas[2]}", "descripcion": "..."}},\n'
        f'    {{"numero": 4, "etiqueta": "{etiquetas[3]}", "descripcion": "..."}}\n'
        f"  ]\n"
        f"}}"
        f"{_FORZAR_ESPANOL}"
    )

    respuesta = _llamar_qwen(prompt)
    data = _extraer_json(respuesta)

    nombre = str(data.get("nombre", "")).strip()
    descripcion = str(data.get("descripcion", "")).strip()
    niveles_raw = data.get("niveles", [])

    if not nombre:
        raise ValueError("Qwen no devolvió un nombre válido para el ítem")

    # Procesar niveles igual que en generar_niveles
    niveles_dict = {}
    for n in niveles_raw:
        if isinstance(n, dict):
            num = n.get("numero")
            if num in (1, 2, 3, 4):
                niveles_dict[num] = {
                    "numero":      num,
                    "etiqueta":    str(n.get("etiqueta", etiquetas[num-1])).strip(),
                    "descripcion": str(n.get("descripcion", "")).strip(),
                }

    niveles_final = []
    for i in range(1, 5):
        if i in niveles_dict:
            niveles_final.append(niveles_dict[i])
        else:
            niveles_final.append({
                "numero":      i,
                "etiqueta":    etiquetas[i-1],
                "descripcion": "(IA no proporcionó descripción — edita manualmente)",
            })

    return {
        "nombre":      nombre,
        "descripcion": descripcion,
        "niveles":     niveles_final,
    }


# ═══════════════════════════════════════════════════════════════
# CONVERSIÓN A FORMATO .TXT
# ═══════════════════════════════════════════════════════════════

def rubrica_a_txt(titulo: str, areas: list) -> str:
    """
    Convierte la estructura de rúbrica generada a formato .txt
    compatible con ArgoSapiens.

    Args:
        titulo: nombre de la rúbrica
        areas: lista de áreas, cada una con sus ítems y niveles
               estructura: [
                 {
                   "nombre": "...",
                   "descripcion": "...",
                   "items": [
                     {
                       "nombre": "...",
                       "descripcion": "...",
                       "niveles": [
                         {"numero": 1, "etiqueta": "...", "descripcion": "..."},
                         ...
                       ]
                     },
                     ...
                   ]
                 },
                 ...
               ]

    Returns:
        str con el contenido .txt formateado
    """
    lines = [
        f"RÚBRICA: {titulo}",
        "",
        "=" * 63,
        "ÁREAS GENERALES",
        "=" * 63,
        "",
    ]

    for i, area in enumerate(areas, 1):
        lines.append(f"ÁREA {i}: {area['nombre']}")
        lines.append(f"DESCRIPCIÓN: {area.get('descripcion', '')}")
        lines.append("")

    lines.extend([
        "",
        "=" * 63,
        "ITEMS POR ÁREA",
        "=" * 63,
        "",
    ])

    for i, area in enumerate(areas, 1):
        lines.append("-" * 45)
        lines.append(f"ÁREA {i}: {area['nombre']}")
        lines.append("-" * 45)
        lines.append("")
        for j, item in enumerate(area.get("items", []), 1):
            lines.append(f"ITEM {i}.{j}: {item['nombre']}")
            lines.append(f"DESCRIPCIÓN: {item.get('descripcion', '')}")
            lines.append("")
        lines.append("")

    lines.extend([
        "=" * 63,
        "NIVELES DE DOMINIO POR ITEM",
        "=" * 63,
        "",
    ])

    # Construir cabecera con las etiquetas del primer ítem (todos deberían usar las mismas)
    primer_item = None
    for area in areas:
        for item in area.get("items", []):
            if item.get("niveles"):
                primer_item = item
                break
        if primer_item:
            break

    if primer_item and len(primer_item.get("niveles", [])) == 4:
        etiquetas = [n.get("etiqueta", "") for n in primer_item["niveles"]]
        lines.append(
            f"NIVELES: 1={etiquetas[0]} | 2={etiquetas[1]} | "
            f"3={etiquetas[2]} | 4={etiquetas[3]}"
        )
    else:
        lines.append("NIVELES: 1=Inicial | 2=Básico | 3=Competente | 4=Destacado")

    lines.append("")
    lines.append("")

    for i, area in enumerate(areas, 1):
        for j, item in enumerate(area.get("items", []), 1):
            lines.append(f"--- ITEM {i}.{j}: {item['nombre']} ---")
            for nivel in item.get("niveles", []):
                num = nivel.get("numero", "?")
                etq = nivel.get("etiqueta", "")
                desc = nivel.get("descripcion", "")
                lines.append(f"NIVEL {num} ({etq}): {desc}")
            lines.append("")
            lines.append("")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════
# CLI de prueba
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    contexto_prueba = {
        "tipo_evento": "sesión de mentoría profesional",
        "rol_evaluado": "mentor",
        "participantes": "mentee universitario",
        "foco_analisis": "técnicas de coaching, escucha activa, retroalimentación",
        "objetivo_evaluacion": "evaluar calidad del acompañamiento del mentor",
        "contexto_adicional": "primera sesión de mentoría del semestre",
    }

    print("Generando áreas...")
    areas = generar_areas(contexto_prueba, num_areas=3)
    for a in areas:
        print(f"  - {a['nombre']}: {a['descripcion'][:80]}...")

    print("\nGenerando ítems para primera área...")
    items = generar_items(contexto_prueba, areas[0], num_items=3, otras_areas=areas[1:])
    for it in items:
        print(f"  - {it['nombre']}: {it['descripcion'][:80]}...")

    print("\nGenerando niveles para primer ítem...")
    niveles = generar_niveles(contexto_prueba, areas[0], items[0])
    for n in niveles:
        print(f"  - Nivel {n['numero']} ({n['etiqueta']}): {n['descripcion'][:80]}...")
