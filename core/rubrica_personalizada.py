# -*- coding: utf-8 -*-
"""
rubrica_personalizada.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Sistema de rúbricas personalizadas.

Dos operaciones:
  1. DESCARGAR PLANTILLA → copia plantilla.docx del módulo a Descargas
  2. CARGAR RÚBRICA      → lee Word del usuario, valida, convierte a TXT,
                            guarda en instrumentos/<modulo>/personalizadas/

Las rúbricas personalizadas viven en:
  instrumentos/<modulo_id>/personalizadas/<nombre>.txt
═══════════════════════════════════════════════════════════════
"""

import os
import re
import shutil
from datetime import datetime


# ═══════════════════════════════════════════════════════════════
# DETECCIÓN DE CARPETA DESCARGAS (Windows / Linux / Mac)
# ═══════════════════════════════════════════════════════════════

def detectar_carpeta_descargas() -> str:
    """
    Detecta la carpeta de Descargas del usuario.
    En Windows prueba 'Downloads' y 'Descargas'.
    """
    home = os.path.expanduser("~")
    candidatos = [
        os.path.join(home, "Downloads"),
        os.path.join(home, "Descargas"),
    ]
    for ruta in candidatos:
        if os.path.exists(ruta):
            return ruta

    # Fallback: crear una carpeta Descargas en home
    fallback = os.path.join(home, "Descargas")
    os.makedirs(fallback, exist_ok=True)
    return fallback


# ═══════════════════════════════════════════════════════════════
# OPERACIÓN 1: DESCARGAR PLANTILLA
# ═══════════════════════════════════════════════════════════════

def descargar_plantilla(modulo: dict) -> str:
    """
    Copia la plantilla.docx del módulo a la carpeta Descargas.

    Args:
        modulo: dict del módulo activo (con '_carpeta')

    Returns:
        Ruta donde se copió la plantilla, o "" si falló.
    """
    carpeta_modulo = modulo.get("_carpeta")
    if not carpeta_modulo:
        print("  ✗ No se identificó la carpeta del módulo.")
        return ""

    plantilla_origen = os.path.join(carpeta_modulo, "plantilla.docx")
    if not os.path.exists(plantilla_origen):
        print("  ✗ No se encontró plantilla.docx en el módulo.")
        print(f"     Ruta esperada: {plantilla_origen}")
        return ""

    # Detectar Descargas
    descargas = detectar_carpeta_descargas()

    # Nombre del archivo destino — incluye módulo y fecha para no sobrescribir
    fecha = datetime.now().strftime("%Y%m%d")
    nombre_archivo = f"plantilla_{modulo['id']}_{fecha}.docx"
    destino = os.path.join(descargas, nombre_archivo)

    # Si ya existe, añadir índice
    contador = 1
    while os.path.exists(destino):
        nombre_archivo = (
            f"plantilla_{modulo['id']}_{fecha}_{contador}.docx"
        )
        destino = os.path.join(descargas, nombre_archivo)
        contador += 1

    try:
        shutil.copy2(plantilla_origen, destino)
        print("\n  ✓ Plantilla descargada en:")
        print(f"     {os.path.normpath(destino)}\n")
        print("  PRÓXIMOS PASOS:")
        print("  1. Abre el archivo en Word")
        print("  2. Reemplaza los ejemplos con tus propios criterios")
        print("  3. Guarda el archivo modificado")
        print("  4. Vuelve aquí y elige 'Cargar plantilla'\n")
        return destino
    except Exception as e:
        print(f"  ✗ Error al copiar: {e}")
        return ""

# ═══════════════════════════════════════════════════════════════
# OPERACIÓN 2: CARGAR RÚBRICA PERSONALIZADA
# ═══════════════════════════════════════════════════════════════

def cargar_plantilla(modulo: dict, base_dir: str) -> str:
    """
    Flujo interactivo para cargar la rúbrica del usuario.

    Args:
        modulo:   dict del módulo activo
        base_dir: ruta raíz de ArgoSapiens

    Returns:
        Ruta del archivo rubrica.txt generado, o "" si falló/canceló.
    """
    print("\n  Indica la ruta completa del archivo Word con tu rúbrica:")
    print("  (puedes arrastrarlo aquí o pegar la ruta)")
    print("  Escribe 'cancelar' para volver atrás.\n")

    while True:
        ruta = input("  → ").strip().strip('"').strip("'")
        if not ruta:
            continue
        if ruta.lower() == "cancelar":
            print("\n  Operación cancelada.\n")
            return ""
        if not os.path.exists(ruta):
            print(f"  ✗ No se encontró: {ruta}")
            print("    Intenta de nuevo o escribe 'cancelar'.")
            continue
        if not ruta.lower().endswith(".docx"):
            print("  ✗ El archivo debe ser .docx (Word).")
            continue
        break

    print(f"\n  Leyendo: {os.path.basename(ruta)}")

    # Leer el Word
    try:
        texto = _leer_docx(ruta)
    except ImportError:
        print("  ✗ Falta la librería python-docx.")
        print("    Instálala con: pip install python-docx\n")
        return ""
    except Exception as e:
        print(f"  ✗ Error al leer el Word: {e}\n")
        return ""

    # Normalizar
    texto = _normalizar_texto(texto)

    # Validar estructura — modo ESTRICTO (rechaza si hay errores críticos)
    print("  Validando estructura...\n")
    errores, advertencias = _validar_rubrica(texto)

    # Mostrar advertencias informativamente
    if advertencias:
        for a in advertencias:
            print(f"  ⚠  {a}")
        print()

    # Errores críticos → rechazar
    if errores:
        print("  ✗ La rúbrica tiene errores que deben corregirse:\n")
        for e in errores:
            print(f"     • {e}")
        print("\n  Edita tu Word, corrige los errores y vuelve a intentarlo.\n")
        return ""

    print("  ✓ Estructura válida.\n")

    # Mostrar resumen
    _mostrar_resumen(texto)

    # Pedir nombre del instrumento (con sugerencia del título)
    titulo = _extraer_titulo(texto)
    nombre_sugerido = _sugerir_nombre(titulo)

    print("\n  Nombre para guardar esta rúbrica:")
    print(f"  (Enter para usar: '{nombre_sugerido}')")

    while True:
        nombre = input("  → ").strip()
        if not nombre:
            nombre = nombre_sugerido
            break
        # Limpiar el nombre
        nombre_limpio = re.sub(r'[\\/:*?"<>|\s]+', '_', nombre).strip("_")
        if nombre_limpio:
            nombre = nombre_limpio
            break
        print("  ⚠  Nombre inválido. Inténtalo de nuevo.")

    # Guardar
    carpeta_pers = os.path.join(
        modulo["_carpeta"], "personalizadas"
    )
    os.makedirs(carpeta_pers, exist_ok=True)

    ruta_destino = os.path.join(carpeta_pers, f"{nombre}.txt")

    if os.path.exists(ruta_destino):
        print("\n  ⚠  Ya existe una rúbrica con ese nombre.")
        resp = input("     ¿Sobrescribir? (s/n): ").strip().lower()
        if resp != "s":
            print("\n  Operación cancelada.\n")
            return ""
        # Respaldar la anterior
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        respaldo = ruta_destino.replace(
            ".txt", f"_backup_{timestamp}.txt"
        )
        shutil.copy2(ruta_destino, respaldo)
        print(f"  Versión anterior respaldada como: "
              f"{os.path.basename(respaldo)}\n")

    with open(ruta_destino, "w", encoding="utf-8") as f:
        f.write(texto)

    # Guardar copia del Word original como referencia
    try:
        copia_docx = os.path.join(
            carpeta_pers, f"original_{nombre}.docx"
        )
        shutil.copy2(ruta, copia_docx)
    except Exception:
        pass

    print("\n  ✓ Rúbrica guardada exitosamente:")
    print(f"     {os.path.normpath(ruta_destino)}\n")

    return ruta_destino

# ═══════════════════════════════════════════════════════════════
# LECTURA DEL WORD
# ═══════════════════════════════════════════════════════════════

def _leer_docx(ruta: str) -> str:
    """Lee un .docx y devuelve su texto manteniendo saltos."""
    from docx import Document

    doc = Document(ruta)
    lineas = []
    for p in doc.paragraphs:
        texto = p.text.strip()
        if texto:
            lineas.append(texto)
        else:
            if lineas and lineas[-1] != "":
                lineas.append("")
    return "\n".join(lineas)


def _normalizar_texto(texto: str) -> str:
    """Limpia el texto: espacios, saltos de línea."""
    lineas = []
    for linea in texto.split("\n"):
        l = linea.strip()
        if l:
            lineas.append(l)
        else:
            if lineas and lineas[-1] != "":
                lineas.append("")
    return "\n".join(lineas).strip() + "\n"

# ═══════════════════════════════════════════════════════════════
# VALIDACIÓN
# ═══════════════════════════════════════════════════════════════

def _validar_rubrica(texto: str) -> tuple:
    """
    Devuelve (errores_criticos, advertencias).
    Los errores impiden cargar la rúbrica.
    Las advertencias son sugerencias informativas.
    """
    errores      = []
    advertencias = []

    # 1. Título
    if not re.search(r"RÚBRICA:\s*(.+)", texto):
        errores.append(
            "Falta el título. Debe empezar con 'RÚBRICA: <título>'."
        )

    # 2. Áreas (deduplicar — aparecen en sección de definición y como separadores)
    areas_raw = re.findall(r"ÁREA\s+(\d+):\s*(.+)", texto)
    areas_vistas = set()
    areas = []
    for num, nombre in areas_raw:
        if num not in areas_vistas:
            areas_vistas.add(num)
            areas.append((num, nombre))

    if not areas:
        errores.append(
            "No se encontró ninguna ÁREA. "
            "Se requiere al menos una con formato 'ÁREA N: <nombre>'."
        )
    elif len(areas) < 2:
        advertencias.append(
            "Solo se encontró 1 área. Se recomienda al menos 2."
        )
    elif len(areas) > 7:
        advertencias.append(
            f"Se encontraron {len(areas)} áreas. "
            f"Más de 7 puede dificultar la visualización."
        )

    # 3. Descripciones de áreas
    for num_area, _ in areas:
        patron_desc = (
            r"ÁREA\s+" + num_area +
            r":\s*.+?\n+DESCRIPCIÓN:\s*.+"
        )
        if not re.search(patron_desc, texto, re.DOTALL):
            errores.append(
                f"Falta DESCRIPCIÓN para el ÁREA {num_area}."
            )

    # 4. Ítems (deduplicar — pueden aparecer en la tabla de definición y en los bloques de niveles)
    items_raw = re.findall(r"ITEM\s+(\d+)\.(\d+):\s*(.+)", texto)
    # Deduplicar manteniendo solo el primer match de cada clave
    items_vistos = set()
    items = []
    for area_num, item_num, nombre in items_raw:
        clave = f"{area_num}.{item_num}"
        if clave not in items_vistos:
            items_vistos.add(clave)
            items.append((area_num, item_num, nombre))

    if not items:
        errores.append(
            "No se encontró ningún ITEM. "
            "Se requiere formato 'ITEM N.M: <nombre>'."
        )

    # Agrupar ítems por área
    items_por_area = {}
    for area_num, item_num, _ in items:
        items_por_area.setdefault(area_num, []).append(item_num)

    for area_num, items_list in items_por_area.items():
        if len(items_list) < 2:
            advertencias.append(
                f"Área {area_num} tiene solo {len(items_list)} ítem. "
                f"Se recomienda al menos 2."
            )

    # Verificar que cada área tenga al menos un ítem
    for num_area, _ in areas:
        if num_area not in items_por_area:
            errores.append(f"El ÁREA {num_area} no tiene ítems.")

    # 5. Descripciones de ítems
    for area_num, item_num, _ in items:
        patron_desc = (
            r"ITEM\s+" + area_num + r"\." + item_num +
            r":\s*.+?\n+DESCRIPCIÓN:\s*.+"
        )
        if not re.search(patron_desc, texto, re.DOTALL):
            errores.append(
                f"Falta DESCRIPCIÓN para ITEM {area_num}.{item_num}."
            )

    # 6. Niveles por ítem — buscar el bloque "─── ITEM N.M: ... ───" y los NIVEL adentro
    for area_num, item_num, _ in items:
        clave_item = f"{area_num}.{item_num}"

        # El bloque de niveles SIEMPRE empieza con: "─── ITEM N.M: <nombre> ───"
        # (con guiones a ambos lados de la línea, no es solo un separador)
        # Hay que buscar específicamente esa estructura: ───[espacio]ITEM N.M:...───
        patron_inicio = (
            r"─{2,}\s*ITEM\s+" + re.escape(clave_item) +
            r"\s*:\s*[^─\n]+─{2,}"
        )
        m_inicio = re.search(patron_inicio, texto)
        if not m_inicio:
            errores.append(
                f"No se encontró el bloque de niveles para "
                f"ITEM {clave_item}. Debe empezar con "
                f"'─── ITEM {clave_item}: <nombre> ───'."
            )
            continue

        # Extraer desde el final del separador hasta el siguiente "─── ITEM" o final
        desde = m_inicio.end()
        m_siguiente = re.search(r"─{2,}\s*ITEM\s+\d+\.\d+", texto[desde:])
        bloque = texto[desde:desde + m_siguiente.start()] if m_siguiente else texto[desde:]

        # Buscar NIVEL 1, 2, 3, 4 en el bloque
        niveles = re.findall(
            r"NIVEL\s+(\d+)\s*\(([^)]+)\)\s*:",
            bloque
        )
        nums = sorted(set(int(n[0]) for n in niveles))

        if len(nums) < 4:
            errores.append(
                f"ITEM {clave_item}: faltan niveles. "
                f"Encontrados: {nums}. Se requieren 1, 2, 3 y 4."
            )
        elif nums != [1, 2, 3, 4]:
            errores.append(
                f"ITEM {clave_item}: niveles deben ser 1, 2, 3, 4. "
                f"Encontrados: {nums}."
            )

    return errores, advertencias

# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _extraer_titulo(texto: str) -> str:
    m = re.search(r"RÚBRICA:\s*(.+)", texto)
    return m.group(1).strip() if m else "rubrica_personalizada"

def _sugerir_nombre(titulo: str) -> str:
    """Convierte el título en un nombre de archivo válido."""
    nombre = titulo.lower()
    nombre = re.sub(r'[áàä]', 'a', nombre)
    nombre = re.sub(r'[éèë]', 'e', nombre)
    nombre = re.sub(r'[íìï]', 'i', nombre)
    nombre = re.sub(r'[óòö]', 'o', nombre)
    nombre = re.sub(r'[úùü]', 'u', nombre)
    nombre = re.sub(r'ñ', 'n', nombre)
    nombre = re.sub(r'[^a-z0-9]+', '_', nombre)
    nombre = nombre.strip("_")[:50]
    return nombre or "rubrica_personalizada"

def _mostrar_resumen(texto: str):
    """Imprime un resumen del contenido de la rúbrica."""
    titulo = _extraer_titulo(texto)
    areas = re.findall(r"ÁREA\s+(\d+):\s*(.+)", texto)
    items = re.findall(r"ITEM\s+(\d+)\.(\d+):", texto)

    print("  ── Resumen de tu rúbrica ──")
    print(f"     Título: {titulo}")
    print(f"     Áreas:  {len(areas)}")
    print(f"     Ítems:  {len(items)}")
    print()

    items_por_area = {}
    for a, i in items:
        items_por_area.setdefault(a, []).append(i)

    for num_area, nombre_area in areas:
        n = len(items_por_area.get(num_area, []))
        print(f"     Área {num_area}: {nombre_area.strip()} ({n} ítems)")
