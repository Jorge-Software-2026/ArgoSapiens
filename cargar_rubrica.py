# -*- coding: utf-8 -*-
"""
cargar_rubrica.py — ArgoSapiens
═══════════════════════════════════════════════════════════════
Convierte una rúbrica en Word (.docx) al formato estructurado
que ArgoSapiens entiende (rubrica.txt).

USO desde Anaconda Prompt:
  conda activate qwen_video
  cd C:\\Users\\Jorge\\Desktop\\ArgoSapiens
  python cargar_rubrica.py "ruta\\al\\tu_rubrica.docx"

O sin argumento (te pedirá la ruta):
  python cargar_rubrica.py

El script:
  1. Lee el Word del usuario
  2. Extrae el texto manteniendo la estructura
  3. Valida que tenga: título, áreas, ítems, niveles
  4. Si todo está bien, lo guarda como instrumento personalizado
     en: instrumentos/<nombre_personalizado>/rubrica.txt
═══════════════════════════════════════════════════════════════
"""

import os
import re
import sys
import shutil
from datetime import datetime


# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ═══════════════════════════════════════════════════════════════

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# ═══════════════════════════════════════════════════════════════
# LECTURA DEL WORD
# ═══════════════════════════════════════════════════════════════

def leer_docx(ruta: str) -> str:
    """
    Lee un .docx y devuelve su contenido como texto plano.
    Mantiene saltos de línea entre párrafos.
    """
    try:
        from docx import Document
    except ImportError:
        print("\n  ✗ Falta la librería python-docx.")
        print("  Instálala con: pip install python-docx\n")
        sys.exit(1)

    if not os.path.exists(ruta):
        raise FileNotFoundError(f"No se encontró el archivo: {ruta}")

    doc = Document(ruta)
    lineas = []
    for p in doc.paragraphs:
        texto = p.text.strip()
        if texto:
            lineas.append(texto)
        else:
            # Mantener una línea en blanco para separar bloques
            if lineas and lineas[-1] != "":
                lineas.append("")
    return "\n".join(lineas)


# ═══════════════════════════════════════════════════════════════
# VALIDACIÓN
# ═══════════════════════════════════════════════════════════════

def validar_rubrica(texto: str) -> tuple[bool, list]:
    """
    Valida que el texto extraído tenga la estructura mínima.
    Devuelve (es_valida, lista_de_advertencias).
    """
    advertencias = []
    errores      = []

    # 1. Título
    if not re.search(r"RÚBRICA:\s*(.+)", texto):
        errores.append(
            "No se encontró el título. Debe empezar con 'RÚBRICA: ...'"
        )

    # 2. Áreas
    areas = re.findall(r"ÁREA\s+(\d+):\s*(.+)", texto)
    if not areas:
        errores.append("No se encontró ninguna ÁREA.")
    elif len(areas) < 2:
        advertencias.append(
            "Solo se encontró 1 área. Se recomienda al menos 2 áreas."
        )
    elif len(areas) > 7:
        advertencias.append(
            f"Se encontraron {len(areas)} áreas. Más de 7 puede dificultar "
            f"la visualización."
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

    # 4. Ítems
    items = re.findall(r"ITEM\s+(\d+)\.(\d+):\s*(.+)", texto)
    if not items:
        errores.append("No se encontró ningún ITEM.")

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
        elif len(items_list) > 6:
            advertencias.append(
                f"Área {area_num} tiene {len(items_list)} ítems. "
                f"Más de 6 puede complicar la evaluación."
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
                f"Falta DESCRIPCIÓN para el ITEM {area_num}.{item_num}."
            )

    # 6. Niveles por ítem
    for area_num, item_num, _ in items:
        clave_item = f"{area_num}.{item_num}"
        # Buscar la sección de niveles para este ítem
        patron_bloque = (
            r"───\s*ITEM\s+" + re.escape(clave_item) +
            r":\s*.+?(?=───\s*ITEM|\Z)"
        )
        m = re.search(patron_bloque, texto, re.DOTALL)
        if not m:
            errores.append(
                f"No se encontró el bloque de niveles para "
                f"ITEM {clave_item}. Debe empezar con "
                f"'── ITEM {clave_item}: ...'."
            )
            continue

        bloque = m.group(0)
        niveles = re.findall(
            r"NIVEL\s+(\d+)\s*\(([^)]+)\):\s*(.+)",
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
                f"ITEM {clave_item}: los niveles deben numerarse "
                f"exactamente 1, 2, 3, 4. Encontrados: {nums}."
            )

    return (len(errores) == 0), errores + ["[ADVERTENCIA] " + a for a in advertencias]


# ═══════════════════════════════════════════════════════════════
# NORMALIZACIÓN DEL TEXTO
# ═══════════════════════════════════════════════════════════════

def normalizar_texto(texto: str) -> str:
    """
    Limpia el texto extraído del Word para asegurar el formato.
    - Elimina espacios extra
    - Asegura saltos de línea consistentes
    - Mantiene la estructura
    """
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
# GUARDADO
# ═══════════════════════════════════════════════════════════════

def guardar_rubrica(texto: str, nombre_instrumento: str,
                     ruta_origen: str) -> str:
    """
    Guarda la rúbrica como un instrumento personalizado.
    Devuelve la ruta donde se guardó.
    """
    carpeta_instr = os.path.join(BASE_DIR, "instrumentos", nombre_instrumento)
    os.makedirs(carpeta_instr, exist_ok=True)

    ruta_destino = os.path.join(carpeta_instr, "rubrica.txt")

    # Si ya existe, hacer respaldo
    if os.path.exists(ruta_destino):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = os.path.join(carpeta_instr, f"rubrica_backup_{timestamp}.txt")
        shutil.copy2(ruta_destino, backup)
        print(f"  ⚠  Rúbrica anterior respaldada en: {os.path.basename(backup)}")

    # Guardar nueva rúbrica
    with open(ruta_destino, "w", encoding="utf-8") as f:
        f.write(texto)

    # Guardar también el .docx original para referencia
    nombre_archivo = os.path.basename(ruta_origen)
    backup_docx = os.path.join(carpeta_instr, f"original_{nombre_archivo}")
    try:
        shutil.copy2(ruta_origen, backup_docx)
    except Exception:
        pass

    return ruta_destino


# ═══════════════════════════════════════════════════════════════
# RESUMEN
# ═══════════════════════════════════════════════════════════════

def mostrar_resumen(texto: str):
    """Muestra un resumen de lo que se cargó."""
    m_titulo = re.search(r"RÚBRICA:\s*(.+)", texto)
    titulo = m_titulo.group(1).strip() if m_titulo else "(sin título)"

    areas = re.findall(r"ÁREA\s+(\d+):\s*(.+)", texto)
    items = re.findall(r"ITEM\s+(\d+)\.(\d+):", texto)

    print("\n  ── Resumen de la rúbrica cargada ──")
    print(f"  Título: {titulo}")
    print(f"  Áreas:  {len(areas)}")
    print(f"  Ítems:  {len(items)}")
    print()

    items_por_area = {}
    for a, i in items:
        items_por_area.setdefault(a, []).append(i)

    for num_area, nombre_area in areas:
        n = len(items_por_area.get(num_area, []))
        print(f"     Área {num_area}: {nombre_area.strip()} ({n} ítems)")
    print()


# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    print("\n╔══════════════════════════════════════════════════════╗")
    print("║       ARGOSAPIENS — Cargar rúbrica personalizada     ║")
    print("╚══════════════════════════════════════════════════════╝\n")

    # Obtener ruta del Word
    if len(sys.argv) > 1:
        ruta_docx = sys.argv[1]
    else:
        ruta_docx = input(
            "  Arrastra aquí tu archivo .docx (o escribe la ruta completa):\n  → "
        ).strip().strip('"').strip("'")

    if not ruta_docx:
        print("\n  ✗ No se proporcionó ninguna ruta.\n")
        return

    if not os.path.exists(ruta_docx):
        print(f"\n  ✗ No se encontró el archivo: {ruta_docx}\n")
        return

    if not ruta_docx.lower().endswith(".docx"):
        print("\n  ✗ El archivo debe ser .docx (Word).\n")
        return

    print(f"  Leyendo: {os.path.basename(ruta_docx)}")

    # Leer Word
    try:
        texto = leer_docx(ruta_docx)
    except Exception as e:
        print(f"\n  ✗ Error al leer el Word: {e}\n")
        return

    # Normalizar
    texto = normalizar_texto(texto)

    # Validar
    print("  Validando estructura...\n")
    valida, mensajes = validar_rubrica(texto)

    if mensajes:
        for m in mensajes:
            if m.startswith("[ADVERTENCIA]"):
                print(f"  ⚠  {m[14:]}")
            else:
                print(f"  ✗  {m}")
        print()

    if not valida:
        print("  La rúbrica tiene errores que deben corregirse.")
        print("  Edita tu Word y vuelve a ejecutar este script.\n")
        return

    print("  ✓ Estructura válida.")

    # Mostrar resumen
    mostrar_resumen(texto)

    # Pedir nombre del instrumento
    print("  ¿Con qué nombre quieres guardar esta rúbrica?")
    print("  (Se guardará en: instrumentos/<nombre>/rubrica.txt)\n")
    nombre = input(
        "  Nombre del instrumento "
        "(sin espacios, ej: 'mi_rubrica_oratoria'): "
    ).strip()

    if not nombre:
        print("\n  ✗ Se requiere un nombre.\n")
        return

    # Limpiar caracteres no válidos para nombre de carpeta
    nombre = re.sub(r'[\\/:*?"<>|\s]+', '_', nombre).strip("_")

    # Confirmar
    carpeta_dest = os.path.join(BASE_DIR, "instrumentos", nombre)
    if os.path.exists(carpeta_dest):
        print(f"\n  ⚠  Ya existe un instrumento llamado '{nombre}'.")
        resp = input("  ¿Sobrescribir? (s/n): ").strip().lower()
        if resp != "s":
            print("\n  Operación cancelada.\n")
            return

    # Guardar
    ruta_destino = guardar_rubrica(texto, nombre, ruta_docx)

    print("\n  ╔══════════════════════════════════════════════════════╗")
    print("  ║              RÚBRICA CARGADA CON ÉXITO               ║")
    print("  ╚══════════════════════════════════════════════════════╝")
    print(f"\n  Instrumento: {nombre}")
    print(f"  Ubicación:   {ruta_destino}")
    print("\n  Para usarla en main.py, cambia:")
    print(f"     INSTRUMENTO = \"{nombre}\"")
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Operación cancelada por el usuario.\n")
    except Exception as e:
        print(f"\n  ✗ Error inesperado: {e}\n")
