# -*- coding: utf-8 -*-
"""
server.py — ArgoSapiens / Web Interface
═══════════════════════════════════════════════════════════════
Servidor FastAPI que expone una interfaz web local para ArgoSapiens.

EJECUCIÓN:
  conda activate qwen_video
  cd C:/Users/Jorge/Desktop/ArgoSapiens
  python server.py

Luego abre el navegador en:
  http://localhost:8000

Toda la lógica de análisis permanece en core/ y se reutiliza tal cual.
═══════════════════════════════════════════════════════════════
"""

import os
import sys
import json
import asyncio
import subprocess
import webbrowser
from pathlib import Path
from datetime import datetime

# Configuración base
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from fastapi import FastAPI, HTTPException, UploadFile, File, WebSocket
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional


# ═══════════════════════════════════════════════════════════════
# IMPORTAR MÓDULOS CORE
# ═══════════════════════════════════════════════════════════════

from core import perfiles as mod_perfiles
from core import modulos  as mod_modulos


# ═══════════════════════════════════════════════════════════════
# APP CONFIG
# ═══════════════════════════════════════════════════════════════

app = FastAPI(title="ArgoSapiens", version="1.0")

# Servir archivos estáticos (frontend)
WEB_DIR = BASE_DIR / "web"
WEB_DIR.mkdir(exist_ok=True)

# Montar vendor (Tailwind, Alpine) y fonts como rutas estáticas
(WEB_DIR / "vendor").mkdir(exist_ok=True)
(WEB_DIR / "fonts").mkdir(exist_ok=True)
app.mount("/vendor", StaticFiles(directory=str(WEB_DIR / "vendor")), name="vendor")
app.mount("/fonts",  StaticFiles(directory=str(WEB_DIR / "fonts")),  name="fonts")


# ═══════════════════════════════════════════════════════════════
# MODELOS DE DATOS
# ═══════════════════════════════════════════════════════════════

class PerfilCrear(BaseModel):
    nombre:           str
    institucion:      Optional[str] = ""
    modulo_preferido: str


class PerfilActualizar(BaseModel):
    modulo_preferido: Optional[str] = None
    ultima_rubrica:   Optional[str] = None


# ═══════════════════════════════════════════════════════════════
# RUTAS DE PÁGINAS (HTML)
# ═══════════════════════════════════════════════════════════════

@app.get("/", response_class=HTMLResponse)
async def index():
    """Sirve la página principal."""
    index_path = WEB_DIR / "index.html"
    if not index_path.exists():
        return HTMLResponse("<h1>web/index.html no encontrado</h1>")
    return FileResponse(index_path)


# ═══════════════════════════════════════════════════════════════
# API — PERFILES
# ═══════════════════════════════════════════════════════════════

@app.get("/api/perfiles")
async def listar_perfiles():
    """Devuelve todos los perfiles guardados."""
    perfiles = mod_perfiles.listar_perfiles()
    # Limpiar campos internos
    return [
        {k: v for k, v in p.items() if not k.startswith("_")}
        for p in perfiles
    ]


@app.post("/api/perfiles")
async def crear_perfil(data: PerfilCrear):
    """Crea un nuevo perfil."""
    perfil = {
        "nombre":           data.nombre,
        "institucion":      data.institucion or "",
        "modulo_preferido": data.modulo_preferido,
        "ultima_rubrica":   "",
    }
    archivo = mod_perfiles.guardar_perfil(perfil)
    return {"ok": True, "archivo": archivo, "perfil": perfil}


@app.put("/api/perfiles/{nombre}")
async def actualizar_perfil(nombre: str, data: PerfilActualizar):
    """Actualiza un campo del perfil."""
    perfiles = mod_perfiles.listar_perfiles()
    perfil = next(
        (p for p in perfiles if p.get("nombre") == nombre),
        None
    )
    if not perfil:
        raise HTTPException(404, "Perfil no encontrado")

    if data.modulo_preferido:
        perfil["modulo_preferido"] = data.modulo_preferido
    if data.ultima_rubrica:
        perfil["ultima_rubrica"] = data.ultima_rubrica

    mod_perfiles.guardar_perfil(perfil)
    return {"ok": True, "perfil": perfil}


# ═══════════════════════════════════════════════════════════════
# API — MÓDULOS
# ═══════════════════════════════════════════════════════════════

@app.get("/api/modulos")
async def listar_modulos():
    """Devuelve los módulos disponibles con su configuración."""
    modulos = mod_modulos.listar_modulos()
    # Limpiar carpeta interna
    return [
        {k: v for k, v in m.items() if not k.startswith("_")}
        for m in modulos
    ]


@app.get("/api/modulos/{modulo_id}/rubricas")
async def listar_rubricas_modulo(modulo_id: str):
    """Devuelve las rúbricas disponibles de un módulo."""
    try:
        modulo = mod_modulos.cargar_modulo(modulo_id)
    except FileNotFoundError:
        raise HTTPException(404, f"Módulo no encontrado: {modulo_id}")

    rubricas = mod_modulos.listar_rubricas_modulo(modulo)
    return rubricas


@app.get("/api/rubricas/generales")
async def listar_rubricas_generales():
    """
    Devuelve las 6 rúbricas generales que están disponibles SOLO
    para el módulo libre. Estas son rúbricas placeholder genéricas
    que cubren casos comunes (comunicación, presentaciones, etc.).

    Cada rúbrica tiene:
      - nombre: título leído del archivo
      - ruta: path absoluto
      - tipo: 'general'
      - archivo: nombre del archivo (para identificarla)
      - categoria: identificador interno (ej: 'comunicacion_interpersonal')
    """
    rubricas = []
    carpeta_generales = BASE_DIR / "instrumentos" / "_rubricas_generales"

    if not carpeta_generales.exists():
        return rubricas

    for archivo in sorted(carpeta_generales.iterdir()):
        if archivo.suffix != ".txt":
            continue

        # Leer título de la primera línea "RÚBRICA: ..."
        titulo = archivo.stem.replace("_", " ").title()
        try:
            with open(archivo, "r", encoding="utf-8") as f:
                for linea in f:
                    if linea.startswith("RÚBRICA:"):
                        titulo = linea.replace("RÚBRICA:", "").strip()
                        break
        except Exception:
            pass

        rubricas.append({
            "nombre":    titulo,
            "ruta":      str(archivo),
            "tipo":      "general",
            "archivo":   archivo.name,
            "categoria": archivo.stem,
        })

    return rubricas


@app.get("/api/rubricas/plantilla/descargar")
async def descargar_plantilla_rubrica():
    """
    Descarga la plantilla Word base para crear rúbricas personalizadas.
    Esta es la misma plantilla que usa el CLI vía rubrica_personalizada.py.
    """
    plantilla_path = BASE_DIR / "plantilla_rubrica.docx"

    if not plantilla_path.exists():
        raise HTTPException(
            404,
            "Plantilla no encontrada. Verifica que 'plantilla_rubrica.docx' "
            "esté en la raíz del proyecto."
        )

    return FileResponse(
        plantilla_path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename="plantilla_rubrica_ArgoSapiens.docx"
    )


@app.post("/api/rubricas/cargar")
async def cargar_rubrica_personalizada(
    archivo: UploadFile = File(...),
    nombre: str = "",
    modulo_id: str = ""
):
    """
    Recibe un .docx con la rúbrica llenada, lo valida, lo convierte a
    formato .txt y lo guarda como rúbrica personalizada en el módulo
    indicado por el usuario.

    Parámetros:
      - archivo: el .docx con la rúbrica
      - nombre: nombre que el usuario eligió para esta rúbrica
      - modulo_id: módulo donde guardarla (libre, oratoria, etc.)

    Devuelve:
      - ok: True/False
      - errores: lista de errores (si hay)
      - advertencias: lista de advertencias (si hay)
      - rubrica_info: info de la rúbrica guardada si fue exitosa
    """
    import re
    import tempfile

    # Validar archivo
    if not archivo.filename.lower().endswith(".docx"):
        raise HTTPException(400, "El archivo debe ser .docx (Word)")

    if not nombre or not nombre.strip():
        raise HTTPException(400, "Debes proporcionar un nombre para la rúbrica")

    if not modulo_id or not modulo_id.strip():
        raise HTTPException(400, "Debes indicar a qué módulo guardar la rúbrica")

    # Verificar que el módulo existe
    try:
        modulo = mod_modulos.cargar_modulo(modulo_id)
    except FileNotFoundError:
        raise HTTPException(404, f"Módulo no encontrado: {modulo_id}")

    # Guardar el .docx subido temporalmente
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
        contenido = await archivo.read()
        tmp.write(contenido)
        tmp_path = tmp.name

    try:
        # Importar funciones de cargar_rubrica.py
        import cargar_rubrica

        # Leer el Word
        try:
            texto = cargar_rubrica.leer_docx(tmp_path)
        except Exception as e:
            return {
                "ok": False,
                "errores": [f"Error al leer el archivo Word: {str(e)}"],
                "advertencias": [],
            }

        # Normalizar
        texto = cargar_rubrica.normalizar_texto(texto)

        # Validar estructura
        valida, mensajes = cargar_rubrica.validar_rubrica(texto)

        errores = [m for m in mensajes if not m.startswith("[ADVERTENCIA]")]
        advertencias = [m[14:] for m in mensajes if m.startswith("[ADVERTENCIA]")]

        if not valida:
            return {
                "ok": False,
                "errores": errores,
                "advertencias": advertencias,
                "mensaje": "La rúbrica tiene errores que debes corregir en el Word"
            }

        # Limpiar nombre de archivo
        nombre_limpio = re.sub(r'[\\/:*?"<>|\s]+', '_', nombre.strip()).strip("_")
        if not nombre_limpio:
            return {
                "ok": False,
                "errores": ["El nombre proporcionado no es válido"],
                "advertencias": [],
            }

        # Guardar en la carpeta personalizadas/ del módulo elegido
        carpeta_modulo = modulo.get("_carpeta")
        if not carpeta_modulo:
            return {
                "ok": False,
                "errores": [f"No se pudo localizar la carpeta del módulo {modulo_id}"],
                "advertencias": [],
            }

        carpeta_pers = os.path.join(carpeta_modulo, "personalizadas")
        os.makedirs(carpeta_pers, exist_ok=True)

        archivo_destino = os.path.join(carpeta_pers, f"{nombre_limpio}.txt")

        # Si ya existe, agregar timestamp para no sobrescribir
        if os.path.exists(archivo_destino):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            archivo_destino = os.path.join(
                carpeta_pers, f"{nombre_limpio}_{timestamp}.txt"
            )

        # Guardar el .txt convertido
        # IMPORTANT: forzamos que la primera línea sea "RÚBRICA: {nombre}"
        # para que sea SIEMPRE el nombre que eligió el usuario en la UI,
        # independientemente de lo que haya escrito (o no) en el Word.
        import re as _re_titulo
        nombre_usuario = nombre.strip()
        if _re_titulo.search(r"^RÚBRICA:\s*.+", texto, _re_titulo.MULTILINE):
            # Ya tiene línea RÚBRICA → sobrescribirla con el nombre del usuario
            texto = _re_titulo.sub(
                r"^RÚBRICA:.*$",
                f"RÚBRICA: {nombre_usuario}",
                texto, count=1, flags=_re_titulo.MULTILINE
            )
        else:
            # No tiene línea RÚBRICA → añadirla al inicio
            texto = f"RÚBRICA: {nombre_usuario}\n\n" + texto

        with open(archivo_destino, "w", encoding="utf-8") as f:
            f.write(texto)

        # Guardar también el .docx original para referencia
        try:
            import shutil
            backup_docx = os.path.join(
                carpeta_pers, f"original_{os.path.basename(archivo_destino).replace('.txt', '.docx')}"
            )
            shutil.copy2(tmp_path, backup_docx)
        except Exception:
            pass

        # Resumen para devolver al frontend
        areas_match = re.findall(r"ÁREA\s+(\d+):", texto)
        items_match = re.findall(r"ITEM\s+\d+\.\d+:", texto)

        return {
            "ok": True,
            "errores": [],
            "advertencias": advertencias,
            "rubrica_info": {
                "nombre":   nombre.strip(),
                "ruta":     archivo_destino,
                "modulo":   modulo_id,
                "areas":    len(areas_match),
                "items":    len(items_match),
            },
        }

    finally:
        # Limpiar archivo temporal
        try:
            os.remove(tmp_path)
        except Exception:
            pass


# ═══════════════════════════════════════════════════════════════
# API — GENERACIÓN DE RÚBRICAS CON IA (Fase C.5)
# ═══════════════════════════════════════════════════════════════

@app.post("/api/rubricas/generar/areas")
async def generar_areas_ia(data: dict):
    """
    Genera N áreas de evaluación usando Qwen 2.5.

    Body esperado:
      {
        "contexto": { tipo_evento, rol_evaluado, participantes,
                      foco_analisis, objetivo_evaluacion, contexto_adicional },
        "num_areas": 4
      }
    """
    contexto = data.get("contexto", {})
    num_areas = int(data.get("num_areas", 4))

    if not contexto.get("tipo_evento") or not contexto.get("rol_evaluado"):
        raise HTTPException(
            400,
            "Faltan campos obligatorios del contexto: tipo_evento y rol_evaluado"
        )

    try:
        areas = mod_gen_rubrica.generar_areas(contexto, num_areas=num_areas)
        return {"ok": True, "areas": areas}
    except Exception as e:
        raise HTTPException(500, f"Error generando áreas: {str(e)}")


@app.post("/api/rubricas/generar/items")
async def generar_items_ia(data: dict):
    """
    Genera N ítems para un área específica.

    Body esperado:
      {
        "contexto": {...},
        "area": {"nombre": "...", "descripcion": "..."},
        "num_items": 4,
        "otras_areas": [{"nombre": "..."}, ...]  // opcional
      }
    """
    contexto    = data.get("contexto", {})
    area        = data.get("area", {})
    num_items   = int(data.get("num_items", 4))
    otras_areas = data.get("otras_areas", [])

    if not area.get("nombre"):
        raise HTTPException(400, "Falta el nombre del área")

    try:
        items = mod_gen_rubrica.generar_items(
            contexto, area, num_items=num_items, otras_areas=otras_areas
        )
        return {"ok": True, "items": items}
    except Exception as e:
        raise HTTPException(500, f"Error generando ítems: {str(e)}")


@app.post("/api/rubricas/generar/niveles")
async def generar_niveles_ia(data: dict):
    """
    Genera los 4 niveles de dominio para un ítem específico.

    Body esperado:
      {
        "contexto": {...},
        "area": {"nombre": "..."},
        "item": {"nombre": "...", "descripcion": "..."},
        "etiquetas": ["Inicial", "Básico", "Competente", "Destacado"]  // opcional
      }
    """
    contexto  = data.get("contexto", {})
    area      = data.get("area", {})
    item      = data.get("item", {})
    etiquetas = data.get("etiquetas", None)

    if not item.get("nombre"):
        raise HTTPException(400, "Falta el nombre del ítem")

    try:
        niveles = mod_gen_rubrica.generar_niveles(
            contexto, area, item, etiquetas=etiquetas
        )
        return {"ok": True, "niveles": niveles}
    except Exception as e:
        raise HTTPException(500, f"Error generando niveles: {str(e)}")


@app.post("/api/rubricas/generar/item-individual")
async def regenerar_item_ia(data: dict):
    """
    Regenera un ítem completo (nombre + descripción + 4 niveles) basándose
    en una instrucción específica del usuario.

    Body esperado:
      {
        "contexto": {...},
        "area": {"nombre": "...", "descripcion": "..."},
        "instruccion": "evaluar la compostura, que no haga caras ni risas...",
        "etiquetas": ["Inicial", "Básico", "Competente", "Destacado"],
        "otros_items": [{"nombre": "..."}, ...]  // opcional
      }
    """
    contexto    = data.get("contexto", {})
    area        = data.get("area", {})
    instruccion = data.get("instruccion", "").strip()
    etiquetas   = data.get("etiquetas", None)
    otros_items = data.get("otros_items", [])

    if not area.get("nombre"):
        raise HTTPException(400, "Falta el nombre del área")
    if not instruccion:
        raise HTTPException(400, "Falta la instrucción para regenerar el ítem")

    try:
        item = mod_gen_rubrica.regenerar_item(
            contexto, area, instruccion,
            etiquetas=etiquetas, otros_items=otros_items
        )
        return {"ok": True, "item": item}
    except Exception as e:
        raise HTTPException(500, f"Error regenerando ítem: {str(e)}")


@app.post("/api/rubricas/generar/guardar")
async def guardar_rubrica_generada(data: dict):
    """
    Guarda una rúbrica generada por IA (y posiblemente editada por el usuario)
    en la carpeta personalizadas/ del módulo elegido.

    Body esperado:
      {
        "nombre": "Mi rúbrica generada por IA",
        "modulo_id": "libre",
        "areas": [ {nombre, descripcion, items: [{nombre, descripcion, niveles: [...]}]} ]
      }
    """
    nombre    = data.get("nombre", "").strip()
    modulo_id = data.get("modulo_id", "").strip()
    areas     = data.get("areas", [])

    if not nombre:
        raise HTTPException(400, "Falta el nombre de la rúbrica")
    if not modulo_id:
        raise HTTPException(400, "Falta el módulo destino")
    if not areas:
        raise HTTPException(400, "La rúbrica no tiene áreas")

    # Verificar módulo
    try:
        modulo = mod_modulos.cargar_modulo(modulo_id)
    except FileNotFoundError:
        raise HTTPException(404, f"Módulo no encontrado: {modulo_id}")

    # Generar el contenido .txt
    try:
        contenido = mod_gen_rubrica.rubrica_a_txt(nombre, areas)
    except Exception as e:
        raise HTTPException(500, f"Error convirtiendo rúbrica a texto: {str(e)}")

    # Guardar en personalizadas/
    import re as _re
    nombre_limpio = _re.sub(r'[\\/:*?"<>|\s]+', '_', nombre).strip("_")
    if not nombre_limpio:
        raise HTTPException(400, "El nombre proporcionado no es válido")

    carpeta_modulo = modulo.get("_carpeta")
    if not carpeta_modulo:
        raise HTTPException(500, f"No se pudo localizar la carpeta del módulo {modulo_id}")

    carpeta_pers = os.path.join(carpeta_modulo, "personalizadas")
    os.makedirs(carpeta_pers, exist_ok=True)

    archivo_destino = os.path.join(carpeta_pers, f"{nombre_limpio}.txt")
    if os.path.exists(archivo_destino):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        archivo_destino = os.path.join(
            carpeta_pers, f"{nombre_limpio}_{timestamp}.txt"
        )

    with open(archivo_destino, "w", encoding="utf-8") as f:
        f.write(contenido)

    # Resumen
    num_items = sum(len(a.get("items", [])) for a in areas)

    return {
        "ok": True,
        "rubrica_info": {
            "nombre":  nombre,
            "ruta":    archivo_destino,
            "modulo":  modulo_id,
            "areas":   len(areas),
            "items":   num_items,
        },
    }


# ═══════════════════════════════════════════════════════════════
# API — SESIONES Y REPORTES PREVIOS
# ═══════════════════════════════════════════════════════════════

# Cache de path → id corto, para resolver IDs cuando llegan a la API
_REPORTES_CACHE = {}


def _hash_id(ruta: Path) -> str:
    """Genera un ID corto y URL-safe para una ruta de reporte."""
    import hashlib
    h = hashlib.md5(str(ruta).encode("utf-8")).hexdigest()
    return h[:16]


def _resolver_id(reporte_id: str) -> Path:
    """Devuelve el Path del reporte.json a partir del ID corto."""
    # Refrescar cache si el ID no existe (puede ser que se hayan creado nuevos)
    if reporte_id not in _REPORTES_CACHE:
        _refrescar_cache_reportes()
    if reporte_id not in _REPORTES_CACHE:
        raise HTTPException(404, "Reporte no encontrado")
    return _REPORTES_CACHE[reporte_id]


def _refrescar_cache_reportes():
    """Reconstruye el cache id → path recorriendo datos/."""
    _REPORTES_CACHE.clear()
    carpeta_datos = BASE_DIR / "datos"
    if not carpeta_datos.exists():
        return
    for raiz, _, archivos in os.walk(carpeta_datos):
        if "reporte.json" in archivos:
            ruta = Path(raiz) / "reporte.json"
            _REPORTES_CACHE[_hash_id(ruta)] = ruta


@app.get("/api/reportes")
async def listar_reportes():
    """Lista todas las sesiones que tengan reporte.json."""
    carpeta_datos = BASE_DIR / "datos"
    if not carpeta_datos.exists():
        return []

    _refrescar_cache_reportes()
    reportes = []
    for raiz, _, archivos in os.walk(carpeta_datos):
        if "reporte.json" in archivos:
            json_path = Path(raiz) / "reporte.json"
            try:
                with open(json_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                pdf_path = Path(raiz) / "reporte.pdf"
                reportes.append({
                    "id":         _hash_id(json_path),
                    "usuario":    data.get("usuario", "?"),
                    "modulo":     data.get("modulo", "?"),
                    "fecha":      data.get("fecha", ""),
                    "rubrica":    data.get("rubrica", ""),
                    "contexto":   data.get("contexto", {}),
                    "duracion_s": data.get("duracion_s", 0),
                    "tiene_pdf":  pdf_path.exists(),
                })
            except Exception:
                pass

    reportes.sort(key=lambda r: r["fecha"], reverse=True)
    return reportes


@app.get("/api/reportes/{reporte_id}")
async def obtener_reporte(reporte_id: str):
    """Devuelve el contenido completo de un reporte (JSON)."""
    json_path = _resolver_id(reporte_id)
    if not json_path.exists():
        raise HTTPException(404, "Reporte no encontrado")
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/reportes/{reporte_id}/pdf")
async def generar_pdf_reporte(reporte_id: str):
    """Genera el PDF de un reporte específico."""
    json_path = _resolver_id(reporte_id)
    if not json_path.exists():
        raise HTTPException(404, "Reporte no encontrado")

    pdf_path = json_path.parent / "reporte.pdf"
    try:
        from core import pdf as mod_pdf
        mod_pdf.generar(str(json_path), str(pdf_path))
        return {"ok": True}
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/api/reportes/{reporte_id}/pdf/download")
async def descargar_pdf(reporte_id: str):
    """Descarga el archivo PDF."""
    json_path = _resolver_id(reporte_id)
    pdf_path = json_path.parent / "reporte.pdf"
    if not pdf_path.exists():
        raise HTTPException(404, "PDF no encontrado")

    # Construir un nombre de archivo descriptivo
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        usuario = data.get("usuario", "reporte").replace(" ", "_")
        modulo  = data.get("modulo", "").replace(" ", "_")
        nombre_descarga = f"ArgoSapiens_{usuario}_{modulo}.pdf"
    except Exception:
        nombre_descarga = "reporte.pdf"

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=nombre_descarga
    )


# ═══════════════════════════════════════════════════════════════
# API — MANTENIMIENTO / LIMPIEZA DE ARCHIVOS
# ═══════════════════════════════════════════════════════════════
#
# Estructura de datos/:
#   datos/_uploads/                  → videos subidos / arrastrados
#   datos/<docente>/temporales/      → frames/ y audio.wav (pesado, regenerable)
#   datos/<docente>/.../Sesion_N/    → una sesión de análisis:
#         reporte.json   → lo que ve el dashboard   (conservar en op.1)
#         reporte.pdf    → PDF                        (conservar en op.1 y op.2)
#         metadata.json  → datos del reporte          (conservar en op.1)
#         reporte.txt, audio_index.txt, raw_description.txt,
#         sintesis.txt, estado.json, cortes.json, ... → intermedios
#
# Tres acciones independientes:
#   1) /temporales : borra _uploads, todas las temporales/, las sesiones
#        INCOMPLETAS enteras y los intermedios de las COMPLETAS. Conserva
#        reporte.json + reporte.pdf + metadata.json (queda el dashboard + PDFs).
#   2) /reportes   : borra los reportes (deja el dashboard vacío) pero
#        CONSERVA los reporte.pdf.
#   3) /pdfs       : borra solo los reporte.pdf.

_DATOS_DIR     = BASE_DIR / "datos"
_UPLOADS_DIR   = _DATOS_DIR / "_uploads"
# Archivos que la opción 1 (temporales) NUNCA borra de una sesión completa:
_CONSERVAR_OP1 = {"reporte.json", "reporte.pdf", "metadata.json"}


def _dentro_de_datos(p: Path) -> bool:
    """Seguridad: solo se permite borrar DENTRO de datos/ (nunca la raíz
    ni nada fuera de ella). Evita borrados accidentales catastróficos."""
    try:
        pr = p.resolve()
        dr = _DATOS_DIR.resolve()
        return pr != dr and dr in pr.parents
    except Exception:
        return False


def _tamano_bytes(path: Path) -> int:
    """Tamaño total en bytes de un archivo o carpeta."""
    if path.is_file():
        try:
            return path.stat().st_size
        except Exception:
            return 0
    total = 0
    for raiz, _, archivos in os.walk(path):
        for a in archivos:
            try:
                total += (Path(raiz) / a).stat().st_size
            except Exception:
                pass
    return total


def _humano(nbytes: float) -> str:
    """Formatea bytes a algo legible (KB/MB/GB)."""
    for unidad in ("B", "KB", "MB", "GB"):
        if nbytes < 1024 or unidad == "GB":
            if unidad == "B":
                return f"{int(nbytes)} B"
            return f"{nbytes:.1f} {unidad}"
        nbytes /= 1024
    return f"{nbytes:.1f} GB"


def _borrar(p: Path) -> None:
    """Borra archivo o carpeta de forma segura (solo dentro de datos/)."""
    import shutil
    if not _dentro_de_datos(p) or not p.exists():
        return
    if p.is_dir():
        shutil.rmtree(p, ignore_errors=True)
    else:
        try:
            p.unlink()
        except Exception:
            pass


def _iter_sesiones():
    """Genera las carpetas de sesión (Sesion_*) que haya bajo datos/."""
    if not _DATOS_DIR.exists():
        return
    for raiz, dirs, _ in os.walk(_DATOS_DIR):
        for d in dirs:
            if d.startswith("Sesion_"):
                yield Path(raiz) / d


def _iter_reportes_json():
    """Genera las rutas de cada reporte.json bajo datos/."""
    if not _DATOS_DIR.exists():
        return
    for raiz, _, archivos in os.walk(_DATOS_DIR):
        if "reporte.json" in archivos:
            yield Path(raiz) / "reporte.json"


def _podar_vacios() -> None:
    """Elimina carpetas que quedaron vacías bajo datos/ (sin tocar la raíz)."""
    if not _DATOS_DIR.exists():
        return
    for raiz, _, _ in os.walk(_DATOS_DIR, topdown=False):
        rp = Path(raiz)
        if rp == _DATOS_DIR:
            continue
        try:
            if not any(rp.iterdir()):
                rp.rmdir()
        except Exception:
            pass


@app.get("/api/mantenimiento/info")
async def mantenimiento_info():
    """Devuelve cuánto liberaría/borraría cada opción, para mostrarlo en
    los avisos de confirmación del frontend."""
    bytes_temp = 0
    n_uploads = 0
    n_incompletas = 0

    if _UPLOADS_DIR.exists():
        bytes_temp += _tamano_bytes(_UPLOADS_DIR)
        n_uploads = sum(1 for x in _UPLOADS_DIR.iterdir() if x.is_file())

    if _DATOS_DIR.exists():
        for hijo in _DATOS_DIR.iterdir():
            temp = hijo / "temporales"
            if temp.is_dir():
                bytes_temp += _tamano_bytes(temp)

    for sdir in _iter_sesiones():
        if (sdir / "reporte.json").exists():
            for f in sdir.iterdir():
                if f.name not in _CONSERVAR_OP1:
                    bytes_temp += _tamano_bytes(f)
        else:
            n_incompletas += 1
            bytes_temp += _tamano_bytes(sdir)

    n_reportes = sum(1 for _ in _iter_reportes_json())

    n_pdfs = 0
    bytes_pdf = 0
    if _DATOS_DIR.exists():
        for raiz, _, archivos in os.walk(_DATOS_DIR):
            if "reporte.pdf" in archivos:
                n_pdfs += 1
                bytes_pdf += _tamano_bytes(Path(raiz) / "reporte.pdf")

    return {
        "temporales": {
            "bytes": bytes_temp,
            "humano": _humano(bytes_temp),
            "videos_subidos": n_uploads,
            "analisis_incompletos": n_incompletas,
        },
        "reportes": {"cantidad": n_reportes},
        "pdfs": {"cantidad": n_pdfs, "bytes": bytes_pdf,
                 "humano": _humano(bytes_pdf)},
    }


@app.post("/api/mantenimiento/temporales")
async def limpiar_temporales():
    """Opción 1: libera espacio. Conserva dashboard (reporte.json +
    metadata.json) y PDFs. Borra uploads, temporales/, sesiones
    incompletas e intermedios de las completas."""
    liberado = 0
    completas = 0
    incompletas = 0

    if _UPLOADS_DIR.exists():
        liberado += _tamano_bytes(_UPLOADS_DIR)
        _borrar(_UPLOADS_DIR)

    if _DATOS_DIR.exists():
        for hijo in list(_DATOS_DIR.iterdir()):
            temp = hijo / "temporales"
            if temp.is_dir():
                liberado += _tamano_bytes(temp)
                _borrar(temp)

    for sdir in list(_iter_sesiones()):
        if (sdir / "reporte.json").exists():
            completas += 1
            for f in list(sdir.iterdir()):
                if f.name in _CONSERVAR_OP1:
                    continue
                liberado += _tamano_bytes(f)
                _borrar(f)
        else:
            incompletas += 1
            liberado += _tamano_bytes(sdir)
            _borrar(sdir)

    _podar_vacios()
    _refrescar_cache_reportes()
    return {
        "ok": True,
        "liberado": liberado,
        "liberado_humano": _humano(liberado),
        "sesiones_completas_limpiadas": completas,
        "analisis_incompletos_borrados": incompletas,
    }


@app.post("/api/mantenimiento/reportes")
async def limpiar_reportes():
    """Opción 2: vacía el dashboard de reportes pasados. CONSERVA los
    reporte.pdf (esos se borran solo con la opción de PDFs)."""
    n = 0
    for jpath in list(_iter_reportes_json()):
        carpeta = jpath.parent
        n += 1
        for f in list(carpeta.iterdir()):
            if f.name == "reporte.pdf":
                continue
            _borrar(f)
    _podar_vacios()
    _refrescar_cache_reportes()
    return {"ok": True, "reportes_borrados": n}


@app.post("/api/mantenimiento/pdfs")
async def limpiar_pdfs():
    """Opción 3: borra todos los PDF generados. Los reportes siguen en el
    dashboard y se pueden regenerar."""
    n = 0
    liberado = 0
    if _DATOS_DIR.exists():
        for raiz, _, archivos in os.walk(_DATOS_DIR):
            if "reporte.pdf" in archivos:
                p = Path(raiz) / "reporte.pdf"
                liberado += _tamano_bytes(p)
                _borrar(p)
                n += 1
    _refrescar_cache_reportes()
    return {"ok": True, "pdfs_borrados": n,
            "liberado": liberado, "liberado_humano": _humano(liberado)}


# ═══════════════════════════════════════════════════════════════
# API — DIAGNÓSTICO DE HARDWARE
# ═══════════════════════════════════════════════════════════════

from core import hardware as mod_hardware
from core import niveles  as mod_niveles
from core import generador_rubrica as mod_gen_rubrica


@app.get("/api/hardware")
async def obtener_hardware():
    """
    Devuelve el hardware FIJO del equipo (cacheado).
    No cambia durante la sesión del servidor.
    """
    return mod_hardware.detectar_hardware_fijo()


@app.get("/api/hardware/vram")
async def obtener_vram_actual():
    """
    Devuelve la VRAM disponible AHORA mismo.
    Se llama justo antes de iniciar un análisis para evaluar
    qué niveles son seguros con el estado actual del equipo.
    """
    vram = mod_hardware.detectar_vram_disponible()
    return {
        "vram_disponible_gb": vram,
        "niveles": mod_hardware.evaluar_niveles(vram),
    }


@app.get("/api/hardware/energia")
async def obtener_estado_energia():
    """
    Devuelve el estado actual de energía (batería/conectado).
    Se consulta antes de iniciar análisis para advertir si está en batería.
    """
    return mod_hardware.detectar_energia()


@app.get("/api/ollama/modelos-cargados")
async def obtener_modelos_ollama():
    """
    Devuelve qué modelos tiene Ollama actualmente cargados en VRAM.
    Útil para que el usuario sepa qué está consumiendo VRAM.
    """
    return mod_hardware.detectar_modelos_ollama_cargados()


@app.post("/api/ollama/liberar")
async def liberar_modelos_ollama():
    """
    Libera todos los modelos que Ollama tiene cargados en VRAM.
    Ejecuta `ollama stop <modelo>` para cada uno.
    """
    return mod_hardware.liberar_modelos_ollama()


@app.get("/api/ollama")
async def obtener_estado_ollama():
    """
    Estado de Ollama: instalado, corriendo, modelos disponibles.
    """
    return mod_hardware.detectar_ollama()


@app.get("/api/diagnostico")
async def diagnostico_completo():
    """
    Resumen completo: hardware + VRAM + Ollama + niveles.
    Es lo que carga el sidebar al arrancar la app.
    """
    return mod_hardware.resumen()


# Sesiones de descarga de modelos (modelo → proceso)
_DESCARGAS_MODELOS = {}


@app.post("/api/ollama/descargar")
async def descargar_modelo_ollama(data: dict):
    """
    Lanza descarga de un modelo de Ollama en background.
    Devuelve un session_id para consultar progreso vía /api/ollama/descargar/{modelo}.
    """
    modelo = data.get("modelo", "").strip()
    if not modelo:
        raise HTTPException(400, "Falta el nombre del modelo")

    # Por seguridad, solo permitir modelos esperados
    modelos_permitidos = ["gemma3:4b", "qwen2.5:7b", "qwen2.5:7b-instruct"]
    if modelo not in modelos_permitidos:
        raise HTTPException(
            403,
            f"Modelo no permitido. Opciones: {modelos_permitidos}"
        )

    # Si ya está instalado, decirlo directamente
    ollama_info = mod_hardware.detectar_ollama()
    prefijo = modelo.split(":")[0]
    if ":" in modelo:
        prefijo = prefijo + ":" + modelo.split(":")[1].split("-")[0]
    ya_instalado = any(
        m.startswith(prefijo) for m in ollama_info.get("modelos", [])
    )
    if ya_instalado:
        return {
            "ok": True,
            "modelo": modelo,
            "estado": "completado",
            "mensaje": "Modelo ya está instalado"
        }

    # Verificar que Ollama esté corriendo antes de intentar
    if not ollama_info.get("corriendo"):
        raise HTTPException(
            503,
            "Ollama no está corriendo. Inicia el servicio antes de descargar modelos."
        )

    # Si ya hay una descarga en curso, devolverla
    if modelo in _DESCARGAS_MODELOS:
        proc = _DESCARGAS_MODELOS[modelo]["proceso"]
        if proc.poll() is None:
            return {
                "ok": True,
                "modelo": modelo,
                "estado": "descargando",
                "mensaje": "Descarga ya en curso"
            }
        # Si terminó antes, limpiar para volver a intentar
        del _DESCARGAS_MODELOS[modelo]

    try:
        # Lanzar 'ollama pull' en background
        proc = subprocess.Popen(
            ["ollama", "pull", modelo],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=(
                subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            )
        )
        _DESCARGAS_MODELOS[modelo] = {
            "proceso":  proc,
            "inicio":   datetime.now().isoformat(),
            "modelo":   modelo,
        }
        return {
            "ok": True,
            "modelo": modelo,
            "estado": "descargando",
            "mensaje": f"Descarga de {modelo} iniciada."
        }
    except FileNotFoundError:
        raise HTTPException(
            500,
            "Ollama no está instalado o no está en el PATH del sistema"
        )
    except Exception as e:
        raise HTTPException(500, f"Error lanzando descarga: {str(e)}")


@app.get("/api/ollama/descargar/{modelo:path}")
async def estado_descarga_modelo(modelo: str):
    """
    Consulta el estado de descarga de un modelo.

    Estados posibles:
      - 'no_iniciado': no se ha pedido descarga
      - 'descargando': proceso corriendo
      - 'completado':  descarga exitosa
      - 'error':       descarga falló
    """
    # Verificar si el modelo ya está instalado (independiente de descargas previas)
    ollama_info = mod_hardware.detectar_ollama()
    prefijo = modelo.split(":")[0]
    if ":" in modelo:
        prefijo = prefijo + ":" + modelo.split(":")[1].split("-")[0]
    ya_instalado = any(
        m.startswith(prefijo) for m in ollama_info.get("modelos", [])
    )

    # Si ya está instalado, devolver completado (sin importar si hubo proceso o no)
    if ya_instalado:
        # Limpiar la entrada del cache si existía
        if modelo in _DESCARGAS_MODELOS:
            del _DESCARGAS_MODELOS[modelo]
        return {
            "modelo": modelo,
            "estado": "completado",
            "mensaje": "Modelo instalado"
        }

    # No está instalado: revisar si hay descarga en curso
    if modelo not in _DESCARGAS_MODELOS:
        return {
            "modelo": modelo,
            "estado": "no_iniciado",
            "mensaje": "No hay descarga en curso"
        }

    sesion = _DESCARGAS_MODELOS[modelo]
    proc = sesion["proceso"]
    poll = proc.poll()

    if poll is None:
        # Proceso aún corriendo
        return {
            "modelo": modelo,
            "estado": "descargando",
            "inicio": sesion["inicio"],
        }

    # Proceso terminó. Capturar salida UNA SOLA VEZ y guardarla
    if "salida" not in sesion:
        try:
            sesion["salida"] = proc.stdout.read() if proc.stdout else ""
        except Exception:
            sesion["salida"] = ""

    if poll == 0:
        # Código OK pero modelo no aparece todavía en la lista de Ollama
        # (a veces Ollama tarda un poco en registrarlo)
        return {
            "modelo": modelo,
            "estado": "completado",
            "mensaje": "Descarga completada. Refrescando lista de modelos..."
        }

    # Error real
    return {
        "modelo": modelo,
        "estado": "error",
        "mensaje": f"Error en descarga (código {poll})",
        "detalle": sesion["salida"][-500:] if sesion.get("salida") else ""
    }


# ═══════════════════════════════════════════════════════════════
# API — INICIAR ANÁLISIS (WIZARD)
# ═══════════════════════════════════════════════════════════════

import uuid
from fastapi import WebSocketDisconnect

# Sesiones de análisis activas: session_id → metadatos
_SESIONES_ANALISIS = {}


class IniciarAnalisis(BaseModel):
    perfil:          dict
    modulo_id:       str
    video_path:      str
    rubrica:         str
    contexto:        dict
    usar_secciones:  bool
    cortes:          Optional[dict] = None
    generar_pdf:     bool = True
    modelo_vision:   str = "gemma3:4b"
    modelo_texto:    str = "qwen2.5:7b"
    nivel:           Optional[str] = None  # Fase B: nivel de complejidad


@app.post("/api/video/validar")
async def validar_video(data: dict):
    """
    Recibe una ruta de video y valida que existe + devuelve duración.
    Útil para la opción de "pegar ruta" en el wizard.
    """
    ruta = data.get("ruta", "").strip().strip('"').strip("'")
    if not ruta:
        raise HTTPException(400, "Ruta vacía")

    p = Path(ruta)
    if not p.exists():
        raise HTTPException(404, f"No se encontró el video: {ruta}")

    if not p.suffix.lower() in [".mp4", ".mov", ".avi", ".mkv", ".webm"]:
        raise HTTPException(400, f"Formato no soportado: {p.suffix}")

    try:
        import cv2
        cap = cv2.VideoCapture(str(p))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.release()
        duracion = int(total / fps)
        return {
            "ok": True,
            "ruta": str(p),
            "nombre": p.name,
            "tamaño_mb": round(p.stat().st_size / (1024 * 1024), 1),
            "duracion_s": duracion,
            "duracion_mm": f"{duracion//60:02d}:{duracion%60:02d}",
        }
    except Exception as e:
        raise HTTPException(500, f"Error leyendo video: {e}")


@app.post("/api/video/upload")
async def upload_video(video: UploadFile = File(...)):
    """
    Recibe un video por upload del navegador y lo guarda en una
    carpeta temporal local. Devuelve la ruta absoluta.
    """
    uploads_dir = BASE_DIR / "datos" / "_uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)

    # Nombre único
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_archivo = f"{timestamp}_{video.filename}"
    destino = uploads_dir / nombre_archivo

    # Guardar por chunks
    with open(destino, "wb") as f:
        while chunk := await video.read(1024 * 1024):
            f.write(chunk)

    # Validar y devolver info
    try:
        import cv2
        cap = cv2.VideoCapture(str(destino))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.release()
        duracion = int(total / fps)
        return {
            "ok": True,
            "ruta": str(destino),
            "nombre": video.filename,
            "tamaño_mb": round(destino.stat().st_size / (1024 * 1024), 1),
            "duracion_s": duracion,
            "duracion_mm": f"{duracion//60:02d}:{duracion%60:02d}",
        }
    except Exception as e:
        destino.unlink(missing_ok=True)
        raise HTTPException(500, f"Error procesando video: {e}")


@app.post("/api/analizar")
async def iniciar_analisis(config: IniciarAnalisis):
    """
    Lanza un análisis en subproceso y devuelve session_id para WebSocket.
    """
    session_id = uuid.uuid4().hex[:12]

    # Directorio temporal para esta sesión
    sesion_dir = BASE_DIR / "datos" / "_sesiones_web" / session_id
    sesion_dir.mkdir(parents=True, exist_ok=True)

    config_path = sesion_dir / "config.json"
    log_path    = sesion_dir / "log.txt"

    # Guardar config
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config.model_dump(), f, ensure_ascii=False, indent=2)

    # Lanzar subproceso
    # En Windows, forzar UTF-8 para evitar problemas con caracteres
    # como ✓, ─, etc. que aparecen en logs
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    proceso = subprocess.Popen(
        [sys.executable, str(BASE_DIR / "runner.py"),
         str(config_path), str(log_path)],
        cwd=str(BASE_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=env,
        creationflags=(
            subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        )
    )

    _SESIONES_ANALISIS[session_id] = {
        "proceso":      proceso,
        "log_path":     log_path,
        "config":       config.model_dump(),
        "estado":       "ejecutando",
        "inicio":       datetime.now().isoformat(),
        "eventos":      [],
        "reporte_id":   None,
    }

    return {"session_id": session_id, "estado": "ejecutando"}


@app.get("/api/analisis/{session_id}/estado")
async def estado_analisis(session_id: str):
    """Consulta el estado actual de un análisis."""
    if session_id not in _SESIONES_ANALISIS:
        raise HTTPException(404, "Sesión no encontrada")

    sesion = _SESIONES_ANALISIS[session_id]
    proceso = sesion["proceso"]

    return {
        "session_id":    session_id,
        "estado":        sesion["estado"],
        "vivo":          proceso.poll() is None,
        "returncode":    proceso.returncode,
        "eventos":       sesion["eventos"][-50:],
        "reporte_id":    sesion.get("reporte_id"),
    }


@app.post("/api/analisis/{session_id}/cancelar")
async def cancelar_analisis(session_id: str):
    """Mata el proceso de análisis."""
    if session_id not in _SESIONES_ANALISIS:
        raise HTTPException(404, "Sesión no encontrada")

    proceso = _SESIONES_ANALISIS[session_id]["proceso"]
    if proceso.poll() is None:
        try:
            proceso.terminate()
            await asyncio.sleep(2)
            if proceso.poll() is None:
                proceso.kill()
        except Exception:
            pass

    _SESIONES_ANALISIS[session_id]["estado"] = "cancelado"
    return {"ok": True}


@app.websocket("/ws/progreso/{session_id}")
async def websocket_progreso(websocket: WebSocket, session_id: str):
    """
    Stream del progreso del análisis vía WebSocket.
    Lee el stdout del subproceso y emite los eventos al frontend.
    """
    await websocket.accept()

    if session_id not in _SESIONES_ANALISIS:
        await websocket.send_json({
            "tipo": "error",
            "mensaje": "Sesión no encontrada"
        })
        await websocket.close()
        return

    sesion = _SESIONES_ANALISIS[session_id]
    proceso = sesion["proceso"]

    try:
        # Loop principal: leer líneas del stdout y enviarlas
        loop = asyncio.get_event_loop()

        while True:
            # Leer una línea de forma no-bloqueante
            linea = await loop.run_in_executor(None, proceso.stdout.readline)

            if not linea:
                # Subproceso terminó
                proceso.wait()
                if proceso.returncode == 0:
                    sesion["estado"] = "completado"
                elif proceso.returncode == 130:
                    sesion["estado"] = "cancelado"
                else:
                    sesion["estado"] = "error"

                # Calcular reporte_id si terminó OK
                if sesion["estado"] == "completado":
                    _refrescar_cache_reportes()
                    # Buscar el reporte más reciente del usuario
                    usuario = sesion["config"]["contexto"].get(
                        "nombre_docente",
                        sesion["config"]["perfil"].get("nombre", "")
                    ).strip()

                    # Recolectar candidatos con su mtime
                    candidatos = []
                    for rid, ruta in _REPORTES_CACHE.items():
                        ruta_str = str(ruta)
                        # Match flexible: nombre con espacios, underscores o sin acentos
                        if (usuario in ruta_str
                                or usuario.replace(" ", "_") in ruta_str
                                or usuario.lower() in ruta_str.lower()):
                            try:
                                mtime = ruta.stat().st_mtime
                                candidatos.append((mtime, rid))
                            except Exception:
                                pass

                    # Tomar el más reciente
                    if candidatos:
                        candidatos.sort(reverse=True)
                        sesion["reporte_id"] = candidatos[0][1]
                    else:
                        # Si no se encontró por nombre, tomar el global más reciente
                        # (asume que el más reciente en general es el recién creado)
                        try:
                            global_recent = sorted(
                                _REPORTES_CACHE.items(),
                                key=lambda kv: kv[1].stat().st_mtime,
                                reverse=True
                            )
                            if global_recent:
                                sesion["reporte_id"] = global_recent[0][0]
                        except Exception:
                            pass

                await websocket.send_json({
                    "tipo": "fin",
                    "estado": sesion["estado"],
                    "reporte_id": sesion.get("reporte_id"),
                })
                break

            linea = linea.strip()
            if not linea:
                continue

            # Detectar eventos estructurados
            if linea.startswith("##EVENT##"):
                try:
                    evento_json = linea[len("##EVENT##"):].strip()
                    evento = json.loads(evento_json)
                    sesion["eventos"].append(evento)
                    await websocket.send_json(evento)
                except json.JSONDecodeError:
                    # Caer al caso default
                    await websocket.send_json({
                        "tipo": "log", "mensaje": linea
                    })
            else:
                # Línea normal de log
                await websocket.send_json({
                    "tipo": "log", "mensaje": linea
                })

    except WebSocketDisconnect:
        # El cliente se desconectó pero el análisis sigue
        pass
    except Exception as e:
        try:
            await websocket.send_json({
                "tipo": "error",
                "mensaje": f"Error en streaming: {e}"
            })
        except Exception:
            pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


# ═══════════════════════════════════════════════════════════════
# API — SISTEMA DE NIVELES (Fase B + D)
# ═══════════════════════════════════════════════════════════════

@app.get("/api/niveles")
async def listar_niveles():
    """
    Devuelve la lista de niveles disponibles con sus configuraciones.
    Usado por el frontend para mostrar opciones en el wizard.
    """
    return {
        "niveles":          mod_niveles.listar(),
        "recomendaciones":  mod_niveles.NIVELES_RECOMENDADOS,
        "defecto":          mod_niveles.NIVEL_DEFECTO,
    }


@app.post("/api/niveles/estimar")
async def estimar_por_nivel(data: dict):
    """
    Recibe duración del video y cantidad de ítems de rúbrica,
    devuelve estimación de tiempo para cada nivel.

    Body: { duracion_segundos: int, num_items_rubrica: int }
    """
    duracion = int(data.get("duracion_segundos", 0))
    items    = int(data.get("num_items_rubrica", 15))

    if duracion <= 0:
        raise HTTPException(400, "duracion_segundos debe ser mayor a 0")

    # Estimar para cada nivel
    estimaciones = {}
    for nivel in mod_niveles.listar():
        nivel_id = nivel["id"]
        estimaciones[nivel_id] = mod_niveles.estimar_tiempo_analisis(
            nivel_id, duracion, items
        )

    return {
        "duracion_video_s":  duracion,
        "num_items_rubrica": items,
        "estimaciones":      estimaciones,
    }


# ═══════════════════════════════════════════════════════════════
# ARRANQUE
# ═══════════════════════════════════════════════════════════════

def abrir_navegador():
    """Abre el navegador automáticamente después de 2s."""
    import time
    time.sleep(2)
    webbrowser.open("http://localhost:8000")


if __name__ == "__main__":
    import uvicorn
    import threading

    print("\n╔══════════════════════════════════════════════════════╗")
    print("║              A R G O S A P I E N S                  ║")
    print("║         Servidor web local — Puerto 8000             ║")
    print("╚══════════════════════════════════════════════════════╝")
    print("\n  Abriendo navegador en: http://localhost:8000\n")
    print("  Para detener: presiona Ctrl+C\n")

    # Abrir navegador en hilo separado
    threading.Thread(target=abrir_navegador, daemon=True).start()

    # Iniciar servidor (sin reload en producción/demo)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
