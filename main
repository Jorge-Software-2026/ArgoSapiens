# -*- coding: utf-8 -*-
"""
main.py — ArgoSapiens
═══════════════════════════════════════════════════════════════
Código maestro — orquesta todos los módulos en secuencia.

Flujo:
  1. Selección/creación de perfil de usuario
  2. Confirmación o cambio de módulo
  3. Verificación del video
  4. Selección de rúbrica (filtrada por módulo)
  5. Contexto del análisis (preguntas específicas del módulo)
  6. Selección de fases a ejecutar

Fases:
  1 → Extracción de audio + transcripción (Whisper)
  2 → Extracción de frames
  3 → Raw description (IA visión)
  4 → Evaluación por elemento (IA texto, usa Raw directamente)
═══════════════════════════════════════════════════════════════
"""
import os
import sys
import time

# ── Agregar carpeta raíz al path para importar módulos core ──
BASE_DIR = r"C:\Users\Jorge\Desktop\ArgoSapiens"
sys.path.insert(0, BASE_DIR)

# ── Ruta del video a analizar ────────────────────────────────
VIDEO_PATH = r"C:\Users\Jorge\Desktop\analisis IA local\Clase Modelo.mp4"

# ── Modelos de Ollama ────────────────────────────────────────
MODELO_VISION = "gemma3:4b"      # Fase 3 — análisis de frames + audio
MODELO_TEXTO  = "qwen2.5:7b"     # Fase 4 — evaluación

# ═══════════════════════════════════════════════════════════════
# IMPORTAR MÓDULOS CORE
# ═══════════════════════════════════════════════════════════════

from core import perfiles as mod_perfiles
from core import modulos  as mod_modulos
from core import sesion   as mod_sesion
from core import energia  as mod_energia

# ═══════════════════════════════════════════════════════════════
# MENÚ PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def menu_principal(perfil: dict, modulo: dict, modulos_disp: list):
    """
    Menú principal del programa.
    Devuelve la acción elegida o (perfil, modulo) actualizados.
    """
    while True:
        print(f"\n{'═'*56}")
        print("  MENÚ PRINCIPAL — ArgoSapiens")
        print(f"{'═'*56}")
        print(f"  Perfil: {perfil['nombre']}")
        print(f"  Módulo: {modulo['nombre_display']}\n")
        print("  [1] Iniciar análisis de un video")
        print("  [2] Cambiar de perfil")
        print("  [3] Cambiar de módulo")
        print("  [4] Exportar reporte anterior a PDF")
        print("  [5] Salir")
        print()

        opcion = input("  Tu elección: ").strip()

        if opcion == "1":
            return "analizar", perfil, modulo
        elif opcion == "2":
            nuevo_perfil = mod_perfiles.menu_cambiar_perfil(
                perfil, modulos_disp
            )
            perfil = nuevo_perfil
            # Recargar módulo del nuevo perfil
            modulo_id = perfil.get("modulo_preferido")
            try:
                modulo = mod_modulos.cargar_modulo(modulo_id)
            except FileNotFoundError:
                modulo = modulos_disp[0]
        elif opcion == "3":
            modulo = mod_modulos.confirmar_o_cambiar_modulo(
                modulo, modulos_disp
            )
            perfil = mod_perfiles.actualizar_modulo_perfil(
                perfil, modulo["id"]
            )
        elif opcion == "4":
            _exportar_reporte_anterior_pdf(perfil)
        elif opcion == "5":
            return "salir", perfil, modulo
        else:
            print("  ⚠  Elige una opción del 1 al 5.")

def _exportar_reporte_anterior_pdf(perfil: dict):
    """
    Lista las sesiones previas con reporte.json y permite exportar a PDF.
    """
    print(f"\n{'═'*56}")
    print("  EXPORTAR REPORTE ANTERIOR A PDF")
    print(f"{'═'*56}\n")

    # Buscar sesiones con reporte.json
    carpeta_datos = os.path.join(BASE_DIR, "datos")
    if not os.path.exists(carpeta_datos):
        print("  ⚠  No hay sesiones guardadas.\n")
        return

    sesiones = []
    for raiz, _, archivos in os.walk(carpeta_datos):
        if "reporte.json" in archivos:
            json_path = os.path.join(raiz, "reporte.json")
            try:
                import json as _json
                with open(json_path, "r", encoding="utf-8") as f:
                    data = _json.load(f)
                sesiones.append({
                    "ruta_json":  json_path,
                    "ruta_pdf":   os.path.join(raiz, "reporte.pdf"),
                    "usuario":    data.get("usuario", "?"),
                    "modulo":     data.get("modulo", "?"),
                    "fecha":      data.get("fecha", ""),
                    "rubrica":    data.get("rubrica", ""),
                    "tiene_pdf":  os.path.exists(
                        os.path.join(raiz, "reporte.pdf")
                    ),
                })
            except Exception:
                pass

    if not sesiones:
        print("  ⚠  No hay reportes guardados (reporte.json).\n")
        return

    sesiones.sort(key=lambda s: s["fecha"], reverse=True)

    print(f"  Reportes disponibles ({len(sesiones)}):\n")
    for i, s in enumerate(sesiones, 1):
        marca = "📄✓" if s["tiene_pdf"] else "📄 "
        print(f"  [{i}] {marca} {s['usuario']} ({s['modulo']})")
        print(f"        Fecha: {s['fecha']}")
        print(f"        Rúbrica: {s['rubrica'][:55]}")
    print("\n  [0] Cancelar")
    print()

    while True:
        try:
            op = int(input("  Tu elección: ").strip())
            if op == 0:
                return
            if 1 <= op <= len(sesiones):
                s = sesiones[op - 1]
                if s["tiene_pdf"]:
                    print("\n  ⚠  Ya existe un PDF.")
                    resp = input("     ¿Regenerar? (s/n): ").strip().lower()
                    if resp != "s":
                        print("  Cancelado.\n")
                        return
                try:
                    from core import pdf as mod_pdf
                    print("\n  Generando PDF...")
                    mod_pdf.generar(s["ruta_json"], s["ruta_pdf"])
                    print("  ✓ PDF generado.")
                    print(f"    Ubicación: {os.path.normpath(s['ruta_pdf'])}\n")
                except ImportError:
                    print("\n  ⚠  Falta la librería reportlab.")
                    print("     Instálala con: pip install reportlab\n")
                except Exception as e:
                    print(f"\n  ✗ Error: {e}\n")
                return
            print(f"  ⚠  Elige entre 0 y {len(sesiones)}.")
        except ValueError:
            print("  ⚠  Ingresa un número.")

# ═══════════════════════════════════════════════════════════════
# EJECUTORES DE CADA FASE
# ═══════════════════════════════════════════════════════════════

def ejecutar_fase_1(datos: dict, rutas: dict):
    from core import audio as mod_audio
    mod_audio.ejecutar(datos, rutas)


def ejecutar_fase_2(datos: dict, rutas: dict, instrumento: dict = None):
    from core import frames as mod_frames
    mod_frames.ejecutar(datos, rutas, instrumento)


def ejecutar_fase_3(datos: dict, rutas: dict, instrumento: dict):
    from core import raw as mod_raw
    mod_raw.ejecutar(datos, rutas, instrumento, MODELO_VISION)


def ejecutar_fase_4(datos: dict, rutas: dict, instrumento: dict):
    from core import evaluacion as mod_eval
    mod_eval.ejecutar(datos, rutas, instrumento, MODELO_TEXTO)

# ═══════════════════════════════════════════════════════════════
# MENÚ DE FASES
# ═══════════════════════════════════════════════════════════════

def mostrar_menu_fases() -> list:
    print(f"\n{'═'*56}")
    print("  SELECCIÓN DE FASES")
    print(f"{'═'*56}\n")
    print("  ¿Qué fases deseas ejecutar?\n")

    fases = [
        ("1", "Extracción de audio y transcripción  [sin IA]"),
        ("2", "Extracción de todos los frames        [sin IA]"),
        ("3", "Raw description                       [IA Local]"),
        ("4", "Evaluación por elemento               [IA Local]"),
        ("T", "Todas las fases en secuencia"),
        ("S", "Solo inicializar sesión y salir"),
    ]

    for clave, desc in fases:
        print(f"  [{clave}] {desc}")

    print("\n  Puedes elegir varias fases separadas por coma.")
    print("  Ejemplo: '1,2' ejecuta solo las fases 1 y 2.")
    print("  Elige 'S' si quieres crear la sesión y luego")
    print("  correr transcribir_cmd.py antes de continuar.\n")

    while True:
        entrada = input("  Tu elección: ").strip().upper()
        if entrada == "T":
            return [1, 2, 3, 4]
        if entrada == "S":
            return []
        try:
            elegidas = [int(x.strip()) for x in entrada.split(",")]
            validas  = [f for f in elegidas if 1 <= f <= 4]
            if validas:
                return sorted(set(validas))
            print("  ⚠  Elige fases del 1 al 4, T para todas, o S para solo sesión.")
        except ValueError:
            print("  ⚠  Ingresa números, T para todas, o S para solo sesión.")

# ═══════════════════════════════════════════════════════════════
# CARGAR RÚBRICA (parser estructurado)
# ═══════════════════════════════════════════════════════════════

def cargar_rubrica(ruta_rubrica: str, modulo: dict) -> dict:
    """
    Lee la rúbrica desde una ruta específica y la devuelve estructurada.
    """
    if not os.path.exists(ruta_rubrica):
        raise FileNotFoundError(f"No se encontró la rúbrica: {ruta_rubrica}")

    rubrica_estructurada = _parsear_rubrica_estructurada(ruta_rubrica)

    # Lista plana de items (compatibilidad)
    items_planos = []
    for area in rubrica_estructurada["areas"]:
        for item in area["items"]:
            items_planos.append(
                f"Item {item['numero']}: {item['nombre']}. "
                f"{item['descripcion']}"
            )

    n_areas = len(rubrica_estructurada["areas"])
    n_items = len(items_planos)
    print("\n  ✓ Rúbrica cargada:")
    print(f"     Título: {rubrica_estructurada.get('titulo', '')}")
    print(f"     Áreas:  {n_areas}  |  Ítems totales: {n_items}")

    return {
        "nombre":         modulo["id"],
        "items":          items_planos,
        "estructura":     rubrica_estructurada,
        "prompts":        {},
        "ruta":           ruta_rubrica,
        "captura_video":  modulo.get("captura_video"),
        "modulo":         modulo,
    }

def _parsear_rubrica_estructurada(ruta: str) -> dict:
    """Parsea rubrica.txt con formato estructurado."""
    import re as _re

    with open(ruta, "r", encoding="utf-8") as f:
        contenido = f.read()

    rubrica = {"titulo": "", "areas": []}

    m = _re.search(r"RÚBRICA:\s*(.+)", contenido)
    if m:
        rubrica["titulo"] = m.group(1).strip()

    # Áreas
    areas_dict = {}
    patron_area = _re.compile(
        r"ÁREA\s+(\d+):\s*(.+?)\nDESCRIPCIÓN:\s*(.+?)(?=\n(?:ÁREA|ITEM|═|─|$))",
        _re.DOTALL
    )
    for m in patron_area.finditer(contenido):
        num = int(m.group(1))
        if num not in areas_dict:
            areas_dict[num] = {
                "numero":      num,
                "nombre":      m.group(2).strip(),
                "descripcion": m.group(3).strip(),
                "items":       []
            }

    # Ítems
    patron_item = _re.compile(
        r"ITEM\s+(\d+)\.(\d+):\s*(.+?)\nDESCRIPCIÓN:\s*(.+?)(?=\n(?:ITEM|ÁREA|═|─|$))",
        _re.DOTALL
    )
    items_por_num = {}
    for m in patron_item.finditer(contenido):
        area_num = int(m.group(1))
        item_num = int(m.group(2))
        clave    = f"{area_num}.{item_num}"
        item = {
            "numero":      clave,
            "area":        area_num,
            "nombre":      m.group(3).strip(),
            "descripcion": m.group(4).strip(),
            "niveles":     {}
        }
        items_por_num[clave] = item
        if area_num in areas_dict:
            areas_dict[area_num]["items"].append(item)

    # Niveles
    bloques_niveles = _re.split(r"───\s*ITEM\s+(\d+\.\d+):", contenido)
    for i in range(1, len(bloques_niveles), 2):
        clave = bloques_niveles[i].strip()
        bloque = bloques_niveles[i+1] if i+1 < len(bloques_niveles) else ""
        if clave not in items_por_num:
            continue
        for m in _re.finditer(
            r"NIVEL\s+(\d+)\s*\(([^)]+)\):\s*(.+?)(?=\nNIVEL|\n───|$)",
            bloque, _re.DOTALL
        ):
            nivel_num = int(m.group(1))
            items_por_num[clave]["niveles"][nivel_num] = {
                "etiqueta":    m.group(2).strip(),
                "descripcion": m.group(3).strip()
            }

    rubrica["areas"] = sorted(areas_dict.values(), key=lambda a: a["numero"])
    return rubrica


# ═══════════════════════════════════════════════════════════════
# ANÁLISIS COMPLETO DE UN VIDEO
# ═══════════════════════════════════════════════════════════════

def iniciar_analisis(perfil: dict, modulo: dict):
    """
    Ejecuta el flujo de análisis de un video.
    Retorna True si terminó OK, False si hubo problema crítico.
    """
    t_inicio = time.time()

    # ── Verificar video ────────────────────────────────────────
    if not os.path.exists(VIDEO_PATH):
        print(f"\n  ✗ No se encontró el video: {VIDEO_PATH}")
        print("  Verifica la ruta en VIDEO_PATH al inicio de main.py\n")
        return False

    import cv2 as _cv2
    _cap = _cv2.VideoCapture(VIDEO_PATH)
    _fps = _cap.get(_cv2.CAP_PROP_FPS) or 25
    _frames = int(_cap.get(_cv2.CAP_PROP_FRAME_COUNT))
    _cap.release()
    _dur = int(_frames / _fps)
    print(f"\n  Video detectado: {os.path.basename(VIDEO_PATH)}")
    print(f"  Duración:        {_dur//60:02d}:{_dur%60:02d} min")

    # ── Selección de rúbrica ───────────────────────────────────
    print(f"\n{'═'*56}")
    print("  SELECCIÓN DE RÚBRICA")
    print(f"{'═'*56}")

    try:
        ruta_rubrica = mod_modulos.seleccionar_rubrica(modulo, BASE_DIR)
    except FileNotFoundError as e:
        print(f"\n  ✗ {e}\n")
        return False

    # ── Cargar rúbrica ─────────────────────────────────────────
    try:
        instrumento = cargar_rubrica(ruta_rubrica, modulo)
    except FileNotFoundError as e:
        print(f"\n  ✗ {e}\n")
        return False

    # Guardar referencia en el perfil
    mod_perfiles.actualizar_rubrica_perfil(
        perfil, os.path.basename(ruta_rubrica)
    )

    # ── Sesión + contexto ──────────────────────────────────────
    print(f"\n{'═'*56}")
    print("  PASO 0 — Iniciando sesión")
    print(f"{'═'*56}")

    datos, rutas, num_sesion = mod_sesion.inicializar_sesion(
        VIDEO_PATH,
        perfil=perfil,
        modulo=modulo
    )

    # ── Menú de fases ──────────────────────────────────────────
    fases_a_ejecutar = mostrar_menu_fases()

    if not fases_a_ejecutar:
        print("\n  ✓ Sesión inicializada correctamente.")
        print("  Ahora corre transcribir_cmd.py para transcribir el audio.")
        print("  Luego vuelve a correr main.py y elige las fases.\n")
        return True

    print(f"\n  Fases seleccionadas: {fases_a_ejecutar}\n")

    # ── Ejecutar fases ─────────────────────────────────────────
    # Mientras dure el análisis, impedimos que el equipo se suspenda
    # (la suspensión congela el proceso y lo deja a medias). Al salir
    # del bloque 'with' —termine bien, falle o se interrumpa— la
    # configuración de energía se restaura sola.
    errores = []
    with mod_energia.mantener_despierto():
        for fase in fases_a_ejecutar:
            try:
                if fase == 1:
                    ejecutar_fase_1(datos, rutas)
                elif fase == 2:
                    ejecutar_fase_2(datos, rutas, instrumento)
                elif fase == 3:
                    ejecutar_fase_3(datos, rutas, instrumento)
                elif fase == 4:
                    ejecutar_fase_4(datos, rutas, instrumento)
            except Exception as e:
                print(f"\n  ✗ Error en Fase {fase}: {e}")
                errores.append((fase, str(e)))
                print("\n  ¿Deseas continuar con la siguiente fase?")
                resp = input("  (s/n): ").strip().lower()
                if resp != "s":
                    print("  Ejecución detenida.\n")
                    break

    # ── Limpieza de temporales ─────────────────────────────────
    if fases_a_ejecutar == [1, 2, 3, 4]:
        mod_sesion.limpiar_temporales(rutas, confirmar=True)

    # ── Resumen final ──────────────────────────────────────────
    elapsed = time.time() - t_inicio
    print(f"\n{'═'*56}")
    print(f"  ⏱  Tiempo total: {int(elapsed//60)} min {int(elapsed%60)} seg")
    if errores:
        print(f"  ⚠  Fases con error: {[f[0] for f in errores]}")
    else:
        print("  ✓  Todas las fases completadas sin errores.")
    print("\n  Resultados en:")
    print(f"  {os.path.normpath(rutas['sesion'])}")
    print(f"{'═'*56}\n")

    # ── Opción de generar PDF si se ejecutó Fase 4 ─────────────
    reporte_json = rutas["reporte"].replace(".txt", ".json")
    if 4 in fases_a_ejecutar and os.path.exists(reporte_json):
        _ofrecer_generar_pdf(reporte_json)

    return True

def _ofrecer_generar_pdf(ruta_json: str):
    """Pregunta al usuario si quiere generar el PDF y lo hace."""
    print("  ¿Generar reporte en PDF profesional? (s/n): ", end="")
    resp = input().strip().lower()
    if resp != "s":
        return

    ruta_pdf = ruta_json.replace(".json", ".pdf")
    try:
        from core import pdf as mod_pdf
        print("  Generando PDF...")
        mod_pdf.generar(ruta_json, ruta_pdf)
        print(f"  ✓ PDF generado: {os.path.basename(ruta_pdf)}")
        print(f"    Ubicación: {os.path.normpath(ruta_pdf)}\n")
    except ImportError:
        print("  ⚠  Falta la librería reportlab.")
        print("     Instálala con: pip install reportlab\n")
    except Exception as e:
        print(f"  ✗ Error al generar PDF: {e}\n")

# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    # ── Encabezado ──────────────────────────────────────────────
    print("\n╔══════════════════════════════════════════════════════╗")
    print("║              A R G O S A P I E N S                  ║")
    print("║           Análisis pedagógico local con IA           ║")
    print("╚══════════════════════════════════════════════════════╝")

    # ── Cargar módulos disponibles ─────────────────────────────
    modulos_disp = mod_modulos.listar_modulos()
    if not modulos_disp:
        print("\n  ✗ No se encontraron módulos en instrumentos/")
        print("  Verifica que existan carpetas con modulo.json\n")
        return

    # ── Selección de perfil ────────────────────────────────────
    perfil = mod_perfiles.seleccionar_perfil(modulos_disp)

    # ── Cargar módulo preferido del perfil ─────────────────────
    modulo_id = perfil.get("modulo_preferido")
    try:
        modulo = mod_modulos.cargar_modulo(modulo_id)
    except FileNotFoundError:
        print(f"\n  ⚠  El módulo '{modulo_id}' del perfil ya no existe.")
        print("  Usando el primer módulo disponible.")
        modulo = modulos_disp[0]
        perfil = mod_perfiles.actualizar_modulo_perfil(perfil, modulo["id"])

    # ── Menú principal ─────────────────────────────────────────
    while True:
        accion, perfil, modulo = menu_principal(perfil, modulo, modulos_disp)

        if accion == "salir":
            print("\n  Hasta luego.\n")
            break
        elif accion == "analizar":
            iniciar_analisis(perfil, modulo)
            # Después del análisis, vuelve al menú principal

if __name__ == "__main__":
    main()
