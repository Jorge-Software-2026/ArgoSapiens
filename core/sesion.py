# -*- coding: utf-8 -*-
"""
sesion.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Módulo de gestión de sesiones
═══════════════════════════════════════════════════════════════
Flujo inteligente de registro:
  - Detecta docentes, instituciones, niveles, grados y materias
    ya registrados en datos/
  - Ofrece opciones existentes + "Nuevo registro" en cada campo
  - Si el usuario elige "Nuevo registro" en cualquier campo,
    los campos siguientes se piden manualmente
  - Tema y descripción siempre se piden (cambian cada clase)
  - Sin IA — solo Python puro
═══════════════════════════════════════════════════════════════
"""

import os
import json
from datetime import datetime


# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ═══════════════════════════════════════════════════════════════

CARPETA_DATOS = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "datos")
)


# ═══════════════════════════════════════════════════════════════
# UTILIDADES DE CONSOLA
# ═══════════════════════════════════════════════════════════════

def _sep(titulo: str = ""):
    print(f"\n{'═'*56}")
    if titulo:
        print(f"  {titulo}")
        print(f"{'═'*56}")


def _pedir_texto(pregunta: str, obligatorio: bool = True) -> str:
    """Pide un texto libre al usuario."""
    while True:
        r = input(f"  {pregunta}: ").strip()
        if r or not obligatorio:
            return r
        print("  ⚠  Campo obligatorio.")


def _elegir_o_nuevo(campo: str, opciones: list) -> tuple[str, bool]:
    """
    Muestra las opciones existentes más 'Nuevo registro'.
    Devuelve (valor_elegido, es_nuevo).
    Si es_nuevo=True, el usuario eligió ingresar un valor nuevo.
    """
    print(f"\n  {campo}:")
    for i, op in enumerate(opciones, 1):
        print(f"    [{i}] {op}")
    print(f"    [{len(opciones)+1}] Nuevo registro")

    while True:
        try:
            op = int(input("    Tu elección: ").strip())
            if 1 <= op <= len(opciones):
                return opciones[op - 1], False   # existente
            elif op == len(opciones) + 1:
                valor = _pedir_texto(f"  Ingresa {campo.lower()}")
                return valor, True               # nuevo
            print(f"    ⚠  Elige entre 1 y {len(opciones)+1}.")
        except ValueError:
            print("    ⚠  Ingresa el número de la opción.")


# ═══════════════════════════════════════════════════════════════
# LECTURA DE REGISTROS EXISTENTES
# ═══════════════════════════════════════════════════════════════

def _leer_todos_los_metadata() -> list:
    """Lee todos los metadata.json en datos/ y los devuelve."""
    if not os.path.exists(CARPETA_DATOS):
        return []
    registros = []
    for raiz, _, archivos in os.walk(CARPETA_DATOS):
        if "metadata.json" in archivos:
            try:
                with open(os.path.join(raiz, "metadata.json"),
                          "r", encoding="utf-8") as f:
                    meta = json.load(f)
                meta["_ruta_sesion"] = raiz
                registros.append(meta)
            except Exception:
                pass
    return registros


def _docentes_registrados(registros: list) -> list:
    """Lista única de nombres de docentes, ordenada alfabéticamente."""
    nombres = sorted(set(
        r.get("docente", {}).get("nombre", "")
        for r in registros
        if r.get("docente", {}).get("nombre", "")
    ))
    return nombres


def _registros_del_docente(registros: list, nombre: str) -> list:
    """Filtra los registros de un docente específico."""
    return [
        r for r in registros
        if r.get("docente", {}).get("nombre", "") == nombre
    ]


def _valores_unicos(registros: list, *claves) -> list:
    """
    Extrae valores únicos de una clave anidada en los registros.
    Acepta rutas de claves como ("clase", "nivel").
    """
    valores = set()
    for r in registros:
        obj = r
        for k in claves:
            obj = obj.get(k, {}) if isinstance(obj, dict) else {}
        if isinstance(obj, str) and obj:
            valores.add(obj)
    return sorted(valores)


# ═══════════════════════════════════════════════════════════════
# FLUJO DE REGISTRO INTELIGENTE
# ═══════════════════════════════════════════════════════════════

def recopilar_datos_docente() -> dict:
    """
    Flujo principal de registro. Detecta datos existentes y ofrece
    opciones campo por campo. Si el usuario elige 'Nuevo registro'
    en cualquier campo, los siguientes se piden manualmente.
    """
    _sep("DATOS DEL DOCENTE Y LA CLASE")

    todos_registros = _leer_todos_los_metadata()
    modo_manual     = False   # se activa al elegir "Nuevo registro"
    datos           = {}

    # ── 1. Nombre del docente ────────────────────────────────────
    docentes = _docentes_registrados(todos_registros)

    if docentes and not modo_manual:
        nombre, es_nuevo = _elegir_o_nuevo("Nombre del docente", docentes)
        if es_nuevo:
            modo_manual = True
    else:
        nombre = _pedir_texto("Nombre completo del docente *")
        modo_manual = True

    datos["nombre_docente"] = nombre

    # Registros de ESTE docente (para filtrar los campos siguientes)
    registros_docente = _registros_del_docente(todos_registros, nombre)

    # ── 2. Institución ───────────────────────────────────────────
    if not modo_manual:
        instituciones = _valores_unicos(
            registros_docente, "docente", "institucion"
        )
        if instituciones:
            inst, es_nuevo = _elegir_o_nuevo(
                "Institución educativa", instituciones
            )
            if es_nuevo:
                modo_manual = True
        else:
            inst = _pedir_texto("Institución educativa *")
            modo_manual = True
    else:
        inst = _pedir_texto("Institución educativa *")

    datos["institucion"] = inst

    # ── 3. Nivel educativo ───────────────────────────────────────
    if not modo_manual:
        niveles = _valores_unicos(registros_docente, "clase", "nivel")
        if niveles:
            nivel, es_nuevo = _elegir_o_nuevo("Nivel educativo", niveles)
            if es_nuevo:
                modo_manual = True
        else:
            nivel = _pedir_texto(
                "Nivel educativo (ej: Primaria, Secundaria) *"
            )
            modo_manual = True
    else:
        nivel = _pedir_texto(
            "Nivel educativo (ej: Primaria, Secundaria) *"
        )

    datos["nivel_educativo"] = nivel

    # ── 4. Grado y grupo ─────────────────────────────────────────
    if not modo_manual:
        grados = _valores_unicos(
            registros_docente, "clase", "grado_grupo"
        )
        if grados:
            grado, es_nuevo = _elegir_o_nuevo("Grado y grupo", grados)
            if es_nuevo:
                modo_manual = True
        else:
            grado = _pedir_texto(
                "Grado y grupo (ej: 3° B, Semestre 2) *"
            )
            modo_manual = True
    else:
        grado = _pedir_texto("Grado y grupo (ej: 3° B, Semestre 2) *")

    datos["grado_grupo"] = grado

    # ── 5. Materia ───────────────────────────────────────────────
    if not modo_manual:
        materias = _valores_unicos(
            registros_docente, "clase", "materia"
        )
        if materias:
            materia, es_nuevo = _elegir_o_nuevo(
                "Materia o asignatura", materias
            )
            if es_nuevo:
                modo_manual = True
        else:
            materia = _pedir_texto("Materia o asignatura *")
            modo_manual = True
    else:
        materia = _pedir_texto("Materia o asignatura *")

    datos["materia"] = materia

    # ── 6. Tema y descripción (siempre se piden) ─────────────────
    print("\n  Las siguientes preguntas mejoran la calidad del análisis.")
    print("  No son obligatorias — presiona Enter para omitir.\n")

    datos["tema_clase"] = _pedir_texto(
        "Tema específico de la clase (ej: Sumas)",
        obligatorio=False
    )
    datos["descripcion_clase"] = _pedir_texto(
        "Descripción breve de la clase",
        obligatorio=False
    )

    return datos


# ═══════════════════════════════════════════════════════════════
# GESTIÓN DE SESIONES
# ═══════════════════════════════════════════════════════════════

def determinar_sesion(datos: dict, carpeta_docente: str) -> int:
    """
    Detecta sesiones previas para este usuario y determina
    el número de sesión. Compatible con cualquier módulo.
    """
    # Reconstruir la ruta donde buscar las sesiones según los campos
    subcarpetas = []
    if datos.get("nivel_educativo"):
        subcarpetas.append(_limpiar(datos["nivel_educativo"]))
        if datos.get("grado_grupo"):
            subcarpetas.append(_limpiar(datos["grado_grupo"]))
        if datos.get("materia"):
            subcarpetas.append(_limpiar(datos["materia"]))
    elif datos.get("especialidad"):
        subcarpetas.append(_limpiar(datos["especialidad"]))
        if datos.get("tipo_entrevista"):
            subcarpetas.append(_limpiar(datos["tipo_entrevista"]))
    elif datos.get("tipo_discurso"):
        subcarpetas.append(_limpiar(datos["tipo_discurso"]))
        if datos.get("tema_discurso"):
            subcarpetas.append(_limpiar_y_truncar(datos["tema_discurso"], 50))

    carpeta_busqueda = os.path.join(carpeta_docente, *subcarpetas)

    sesiones_existentes = []
    if os.path.exists(carpeta_busqueda):
        for item in sorted(os.listdir(carpeta_busqueda)):
            if (item.startswith("Sesion_") and
                    os.path.isdir(os.path.join(carpeta_busqueda, item))):
                sesiones_existentes.append(item)

    if not sesiones_existentes:
        print("\n  ✓ Primera sesión para este docente/grupo/materia.")
        return 1

    print("\n  Sesiones previas encontradas:")
    for s in sesiones_existentes:
        print(f"    • {s.replace('_', ' ')}")

    print()

    # Construir opciones: continuar cada sesión existente + nueva + independiente
    opciones = []
    nums_existentes = []
    for s in sesiones_existentes:
        try:
            n = int(s.split("_")[1])
            nums_existentes.append(n)
            opciones.append((
                "continuar", n,
                f"Continuar/regenerar Sesión {n} (usar archivos existentes)"
            ))
        except (IndexError, ValueError):
            pass

    # Nueva sesión secuencial (siguiente número)
    siguiente = max(nums_existentes) + 1 if nums_existentes else 1
    opciones.append((
        "nueva", siguiente,
        f"Nueva Sesión {siguiente} (seguimiento del docente)"
    ))

    # Evaluación independiente (primer hueco disponible)
    nums_set = set(nums_existentes)
    n_indep = 1
    while n_indep in nums_set:
        n_indep += 1
    opciones.append((
        "independiente", n_indep,
        f"Evaluación independiente (Sesión {n_indep})"
    ))

    for i, (_, _, etiqueta) in enumerate(opciones, 1):
        print(f"  [{i}] {etiqueta}")

    while True:
        try:
            op = int(input("\n  Tu elección: ").strip())
            if 1 <= op <= len(opciones):
                _, num, _ = opciones[op - 1]
                return num
            print(f"  ⚠  Elige entre 1 y {len(opciones)}.")
        except ValueError:
            print(f"  ⚠  Ingresa un número entre 1 y {len(opciones)}.")


# ═══════════════════════════════════════════════════════════════
# ESTRUCTURA DE CARPETAS
# ═══════════════════════════════════════════════════════════════

def crear_estructura_carpetas(datos: dict, num_sesion: int) -> dict:
    """
    Crea la estructura de carpetas y devuelve todas las rutas.
    Se adapta al módulo: si los campos clásicos (nivel/grado/materia)
    no están, usa los campos relevantes del módulo correspondiente.
    """
    nombre = _limpiar(datos.get("nombre_docente", "Usuario"))
    sesion = f"Sesion_{num_sesion}"

    # Determinar la jerarquía de subcarpetas según los campos disponibles
    subcarpetas = []
    if datos.get("nivel_educativo"):
        # Módulo de observación de clase
        subcarpetas.append(_limpiar(datos["nivel_educativo"]))
        if datos.get("grado_grupo"):
            subcarpetas.append(_limpiar(datos["grado_grupo"]))
        if datos.get("materia"):
            subcarpetas.append(_limpiar(datos["materia"]))
    elif datos.get("especialidad"):
        # Módulo de entrevista clínica
        subcarpetas.append(_limpiar(datos["especialidad"]))
        if datos.get("tipo_entrevista"):
            subcarpetas.append(_limpiar(datos["tipo_entrevista"]))
    elif datos.get("tipo_discurso"):
        # Módulo de oratoria
        subcarpetas.append(_limpiar(datos["tipo_discurso"]))
        if datos.get("tema_discurso"):
            subcarpetas.append(_limpiar_y_truncar(datos["tema_discurso"], 50))
    else:
        # Módulo sin estructura conocida — sin subcarpetas
        pass

    # Construir la ruta completa
    carpeta_docente = os.path.join(CARPETA_DATOS, nombre)
    partes = [carpeta_docente] + subcarpetas + [sesion]
    carpeta_sesion = os.path.join(*partes)

    carpeta_temp = os.path.join(carpeta_docente, "temporales")

    os.makedirs(carpeta_sesion, exist_ok=True)
    os.makedirs(carpeta_temp,   exist_ok=True)

    rutas = {
        "raiz":          CARPETA_DATOS,
        "docente":       carpeta_docente,
        "sesion":        carpeta_sesion,
        "temporales":    carpeta_temp,
        "nombre_sesion": sesion,
        "audio_wav":     os.path.join(carpeta_temp, "audio.wav"),
        "audio_index":   os.path.join(carpeta_sesion, "audio_index.txt"),
        "raw":           os.path.join(carpeta_sesion, "raw_description.txt"),
        "sintesis":      os.path.join(carpeta_sesion, "sintesis.txt"),
        "reporte":       os.path.join(carpeta_sesion, "reporte.txt"),
        "metadata":      os.path.join(carpeta_sesion, "metadata.json"),
        "frames_dir":    os.path.join(carpeta_temp, "frames"),
    }

    os.makedirs(rutas["frames_dir"], exist_ok=True)
    return rutas


# ═══════════════════════════════════════════════════════════════
# METADATA
# ═══════════════════════════════════════════════════════════════

def guardar_metadata(datos: dict, rutas: dict,
                     num_sesion: int, duracion_total: int):
    """
    Guarda los metadatos de la sesión en JSON.
    Adapta los campos según los datos disponibles del módulo.
    """
    metadata = {
        "version":          "ArgoSapiens v1.0",
        "fecha":            datetime.now().strftime("%Y-%m-%d %H:%M"),
        "num_sesion":       num_sesion,
        "duracion_total_s": duracion_total,
        "video_path":       datos.get("video_path", ""),
        "modulo_id":        datos.get("modulo_id", ""),
        "modulo_nombre":    datos.get("modulo_nombre", ""),
        "usuario": {
            "nombre":      datos.get("nombre_docente", ""),
            "institucion": datos.get("institucion", ""),
        },
        # Campos contextuales — guardamos todos los disponibles
        "contexto": {
            k: v for k, v in datos.items()
            if k not in (
                "nombre_docente", "institucion",
                "video_path", "duracion_total",
                "modulo_id", "modulo_nombre"
            )
        }
    }
    with open(rutas["metadata"], "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def inicializar_sesion(video_path: str,
                        perfil: dict = None,
                        modulo: dict = None) -> tuple:
    """
    Orquesta el flujo completo de inicio de sesión.

    Args:
        video_path: ruta al video a analizar
        perfil: dict con datos del perfil del usuario (opcional)
        modulo: dict del módulo activo con preguntas_contexto (opcional)

    Devuelve (datos, rutas, num_sesion).
    """
    import cv2
    from core import modulos as mod_modulos

    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    duracion_total = int(total_frames / fps)

    # Recopilar datos según el módulo (si lo hay) o fallback al modo clásico
    if modulo and modulo.get("preguntas_contexto"):
        datos = mod_modulos.recopilar_contexto(modulo, perfil=perfil)

        # Asegurar campos clave de compatibilidad
        # El sistema interno espera 'nombre_docente' como identificador principal
        if "nombre_docente" not in datos:
            for campo_alt in ["nombre_profesional", "nombre_orador", "nombre"]:
                if campo_alt in datos:
                    datos["nombre_docente"] = datos[campo_alt]
                    break
            else:
                # Fallback: usar el nombre del perfil
                datos["nombre_docente"] = perfil.get("nombre", "Usuario")

        # Asegurar institución
        if "institucion" not in datos and perfil:
            datos["institucion"] = perfil.get("institucion", "")
    else:
        datos = recopilar_datos_docente()

    # Identificador para carpetas (usa siempre 'nombre_docente' por compatibilidad)
    nombre_id = datos.get("nombre_docente", "Usuario")

    carpeta_docente = os.path.join(
        CARPETA_DATOS, _limpiar(nombre_id)
    )

    num_sesion = determinar_sesion(datos, carpeta_docente)
    rutas      = crear_estructura_carpetas(datos, num_sesion)

    datos["video_path"]     = video_path
    datos["duracion_total"] = duracion_total

    # Guardar referencia al módulo en los metadatos
    if modulo:
        datos["modulo_id"]      = modulo.get("id", "")
        datos["modulo_nombre"]  = modulo.get("nombre_display", "")

    guardar_metadata(datos, rutas, num_sesion, duracion_total)

    # Resumen final adaptado al tipo de módulo
    _sep("SESIÓN INICIADA")
    print(f"  Usuario:   {nombre_id}")
    if modulo:
        print(f"  Módulo:    {modulo.get('nombre_display', '')}")

    # Campos contextuales clave según lo que esté disponible
    if datos.get("materia"):
        print(f"  Clase:     {datos['materia']}", end="")
        if datos.get("grado_grupo"):
            print(f" — {datos['grado_grupo']}", end="")
        if datos.get("nivel_educativo"):
            print(f" ({datos['nivel_educativo']})", end="")
        print()
    elif datos.get("especialidad"):
        print(f"  Área:      {datos['especialidad']}", end="")
        if datos.get("tipo_entrevista"):
            print(f" — {datos['tipo_entrevista']}", end="")
        print()
    elif datos.get("tipo_discurso"):
        print(f"  Discurso:  {datos['tipo_discurso']}", end="")
        if datos.get("tema_discurso"):
            print(f" — {datos['tema_discurso']}", end="")
        print()

    print(f"  Sesión:    {rutas['nombre_sesion']}")
    print(f"  Carpeta:   {os.path.normpath(rutas['sesion'])}")
    print(f"  Duración:  {duracion_total//60:02d}:"
          f"{duracion_total%60:02d} min\n")

    return datos, rutas, num_sesion


# ═══════════════════════════════════════════════════════════════
# LIMPIEZA
# ═══════════════════════════════════════════════════════════════

def limpiar_temporales(rutas: dict, confirmar: bool = True):
    """Elimina la carpeta de archivos temporales."""
    import shutil
    carpeta = rutas.get("temporales")
    if not carpeta or not os.path.exists(carpeta):
        return
    if confirmar:
        resp = input("\n  ¿Eliminar temporales? (s/n): ").strip().lower()
        if resp != "s":
            print("  Temporales conservados.\n")
            return
    shutil.rmtree(carpeta)
    print("  ✓ Temporales eliminados.\n")


def _limpiar(texto: str) -> str:
    """
    Limpia un texto para que sea un nombre válido de carpeta/archivo en Windows.

    Reglas:
      1. Reemplaza caracteres prohibidos por '_'.
      2. Quita espacios y puntos al inicio y al final
         (Windows no permite que terminen así).
      3. Si queda vacío, devuelve '_' como fallback.
    """
    if not texto:
        return "_"
    # Reemplazar caracteres prohibidos por Windows
    for c in r'\/:*?"<>|':
        texto = texto.replace(c, "_")
    # Quitar espacios, puntos y guiones bajos al inicio/final
    # (Windows no permite que termine con espacio o punto)
    texto = texto.strip(" .\t\n_")
    # Colapsar espacios múltiples
    while "  " in texto:
        texto = texto.replace("  ", " ")
    return texto or "_"


def _limpiar_y_truncar(texto: str, max_len: int = 50) -> str:
    """
    Como _limpiar pero trunca, garantizando que el resultado NO termine
    en espacio o punto (lo cual Windows rechaza).
    """
    limpio = _limpiar(texto)
    if len(limpio) > max_len:
        limpio = limpio[:max_len]
        # Re-aplicar strip por si la truncación dejó un espacio o punto al final
        limpio = limpio.rstrip(" .\t\n_")
    return limpio or "_"
