"""
rag.py — Recuperación por relevancia (RAG local) para videos largos.

Filosofía:
  - Videos cortos (<= UMBRAL_MIN minutos): NO se usa RAG. El llamador pasa
    el transcript y el raw completos. Citas perfectas, simple.
  - Videos largos (> UMBRAL_MIN): se usa este módulo para seleccionar solo
    los segmentos del transcript y del raw MÁS RELEVANTES para cada ítem
    de la rúbrica. Así el contexto que recibe Qwen se mantiene pequeño sin
    importar la duración del video.

Diseño técnico:
  - Embeddings con nomic-embed-text vía Ollama (274 MB, mínima VRAM).
  - Los vectores se guardan en memoria con numpy (sin base de datos):
    cada video genera solo unos cientos de segmentos.
  - Búsqueda por similitud coseno.
  - El indexado (embeddings) se hace UNA sola vez por video; luego cada
    ítem reutiliza los vectores ya calculados.

Las citas y timestamps se preservan exactos porque NO se resume nada:
se copian los segmentos originales tal cual, solo se seleccionan los
relevantes.
"""

import re
import numpy as np
from ollama import embed

# ── Configuración ────────────────────────────────────────────
MODELO_EMBED = "nomic-embed-text"
UMBRAL_MIN   = 15          # minutos; > esto activa RAG
NUM_CTX_EMBED = 8192       # nomic soporta 8192 aunque Ollama liste 2048
TOP_K_TRANSCRIPT = 9       # segmentos de transcript por ítem
TOP_K_RAW        = 9       # entradas de raw por ítem
KEEP_ALIVE       = "10m"   # mantener el modelo de embeddings caliente

# Límite de caracteres por fuente en el prompt (protección anti-desborde).
# ~4 chars/token; con 6000 chars/fuente ≈ 1500 tokens/fuente, holgado
# para num_ctx=16384 incluso sumando ambas fuentes + instrucciones.
MAX_CHARS_FUENTE = 6000


# ═══════════════════════════════════════════════════════════════
# DECISIÓN: ¿usar RAG para este video?
# ═══════════════════════════════════════════════════════════════

def debe_usar_rag(duracion_seg: int) -> bool:
    """True si el video supera el umbral y conviene filtrar por relevancia."""
    return duracion_seg > (UMBRAL_MIN * 60)


# ═══════════════════════════════════════════════════════════════
# PARSEO DE FUENTES
# ═══════════════════════════════════════════════════════════════

# Transcript: líneas tipo "[12.5s-18.0s] texto..."
_PATRON_TRANSCRIPT = re.compile(r'\[(\d+\.?\d*)s-(\d+\.?\d*)s\]\s*(.*)')

# Raw: líneas tipo "[00:10-00:20]: descripción..."
_PATRON_RAW = re.compile(r'\[(\d{1,2}:\d{2})-(\d{1,2}:\d{2})\]:?\s*(.*)')


def _mmss_a_seg(mmss: str) -> float:
    """Convierte 'MM:SS' a segundos."""
    try:
        m, s = mmss.split(":")
        return int(m) * 60 + int(s)
    except Exception:
        return 0.0


def parsear_transcript(texto: str) -> list:
    """
    Devuelve lista de dicts {inicio, fin, texto, ts} del transcript.
    ts es un string legible 'MM:SS' para mostrar en las citas.
    """
    segmentos = []
    for linea in texto.splitlines():
        m = _PATRON_TRANSCRIPT.match(linea.strip())
        if m:
            ini = float(m.group(1))
            fin = float(m.group(2))
            txt = m.group(3).strip()
            if txt:
                segmentos.append({
                    "inicio": ini,
                    "fin":    fin,
                    "texto":  txt,
                    "ts":     _seg_a_mmss(ini),
                })
    return segmentos


def parsear_raw(texto: str) -> list:
    """
    Devuelve lista de dicts {inicio, fin, texto, ts} del raw visual.
    """
    segmentos = []
    for linea in texto.splitlines():
        m = _PATRON_RAW.match(linea.strip())
        if m:
            ini = _mmss_a_seg(m.group(1))
            fin = _mmss_a_seg(m.group(2))
            txt = m.group(3).strip()
            if txt:
                segmentos.append({
                    "inicio": ini,
                    "fin":    fin,
                    "texto":  txt,
                    "ts":     m.group(1),
                })
    return segmentos


def _seg_a_mmss(s: float) -> str:
    s = int(s)
    return f"{s // 60:02d}:{s % 60:02d}"


# ═══════════════════════════════════════════════════════════════
# EMBEDDINGS Y BÚSQUEDA
# ═══════════════════════════════════════════════════════════════

def _embed_textos(textos: list) -> np.ndarray:
    """
    Genera embeddings para una lista de textos usando nomic-embed-text.
    Devuelve matriz numpy (n_textos, dim) normalizada (para coseno).
    Procesa en lotes para no saturar.
    """
    if not textos:
        return np.zeros((0, 768), dtype=np.float32)

    vectores = []
    LOTE = 32
    for i in range(0, len(textos), LOTE):
        chunk = textos[i:i + LOTE]
        res = embed(
            model=MODELO_EMBED,
            input=chunk,
            options={"num_ctx": NUM_CTX_EMBED},
            keep_alive=KEEP_ALIVE,
        )
        vectores.extend(res["embeddings"])

    arr = np.array(vectores, dtype=np.float32)
    # Normalizar para que el producto punto = similitud coseno
    normas = np.linalg.norm(arr, axis=1, keepdims=True)
    normas[normas == 0] = 1.0
    return arr / normas


class IndiceRAG:
    """
    Mantiene en memoria los segmentos de una fuente (transcript o raw)
    junto con sus embeddings, y permite buscar los más relevantes para
    una consulta (el ítem de la rúbrica).
    """

    def __init__(self, segmentos: list):
        self.segmentos = segmentos
        if segmentos:
            self.matriz = _embed_textos([s["texto"] for s in segmentos])
        else:
            self.matriz = np.zeros((0, 768), dtype=np.float32)

    def buscar(self, consulta: str, top_k: int) -> list:
        """
        Devuelve los top_k segmentos más relevantes para la consulta,
        ordenados por tiempo (no por score) para que la lectura sea
        cronológica. Cada segmento conserva inicio/fin/texto/ts.
        """
        if not self.segmentos or self.matriz.shape[0] == 0:
            return []

        q = _embed_textos([consulta])  # (1, dim) ya normalizado
        if q.shape[0] == 0:
            return []

        # Similitud coseno = producto punto (ambos normalizados)
        scores = self.matriz @ q[0]            # (n_segmentos,)
        k = min(top_k, len(self.segmentos))
        # Índices de los k mayores scores
        idx_top = np.argpartition(scores, -k)[-k:]
        # Ordenar esos k por tiempo de inicio (lectura cronológica)
        idx_top = sorted(idx_top, key=lambda i: self.segmentos[i]["inicio"])
        return [self.segmentos[i] for i in idx_top]

    def buscar_en_ventana(self, consulta: str, top_k: int,
                          t_ini: float, t_fin: float) -> list:
        """
        Como buscar(), pero restringido a los segmentos cuyo inicio cae
        en la ventana temporal [t_ini, t_fin). Sirve para el modo CON
        SECCIONES: recupera los fragmentos más relevantes DE CADA tramo
        (introducción / desarrollo / cierre) por separado, garantizando
        cobertura de los tres y un tamaño acotado.
        """
        if not self.segmentos or self.matriz.shape[0] == 0:
            return []

        idx_ventana = [
            i for i, s in enumerate(self.segmentos)
            if t_ini <= s["inicio"] < t_fin
        ]
        if not idx_ventana:
            return []

        q = _embed_textos([consulta])  # (1, dim) ya normalizado
        if q.shape[0] == 0:
            return []

        # Similitud coseno solo sobre los segmentos de la ventana
        scores = self.matriz[idx_ventana] @ q[0]
        k = min(top_k, len(idx_ventana))
        # Top-k locales (índices relativos a idx_ventana)
        locales = np.argpartition(scores, -k)[-k:]
        elegidos = [idx_ventana[j] for j in locales]
        # Orden cronológico para lectura natural
        elegidos.sort(key=lambda i: self.segmentos[i]["inicio"])
        return [self.segmentos[i] for i in elegidos]


# ═══════════════════════════════════════════════════════════════
# CONSTRUCCIÓN DE BLOQUES DE TEXTO PARA EL PROMPT
# ═══════════════════════════════════════════════════════════════

def formatear_segmentos(segmentos: list, tipo: str,
                        tope: int = None) -> str:
    """
    Convierte una lista de segmentos en texto para el prompt.
    Respeta un tope de caracteres (por defecto MAX_CHARS_FUENTE):
    si se excede, corta y avisa. El 'tope' puede reducirse desde
    fuera (p. ej. para reintentar con un prompt más pequeño cuando
    una llamada falla por desbordar el contexto del modelo).
    """
    if tope is None:
        tope = MAX_CHARS_FUENTE
    if not segmentos:
        return "(sin segmentos relevantes)"
    lineas = []
    total = 0
    for s in segmentos:
        linea = f"[{s['ts']}] {s['texto']}"
        if total + len(linea) > tope:
            lineas.append("(...se omiten fragmentos adicionales por espacio...)")
            break
        lineas.append(linea)
        total += len(linea)
    return "\n".join(lineas)


def construir_indices(raw_texto: str, transcript_texto: str) -> dict:
    """
    Crea los índices RAG de ambas fuentes UNA sola vez.
    Devuelve dict con los dos índices listos para consultar por ítem.
    Llamar solo cuando debe_usar_rag() es True.
    """
    seg_trans = parsear_transcript(transcript_texto)
    seg_raw   = parsear_raw(raw_texto)

    return {
        "transcript": IndiceRAG(seg_trans),
        "raw":        IndiceRAG(seg_raw),
        "n_transcript": len(seg_trans),
        "n_raw":        len(seg_raw),
    }


def recuperar_para_item(indices: dict, item_nombre: str,
                        item_descripcion: str,
                        max_chars: int = None) -> dict:
    """
    Dado un ítem, recupera los segmentos relevantes de cada fuente.
    Devuelve dict con texto ya formateado para insertar en el prompt.
    'max_chars' limita los caracteres por fuente (por defecto
    MAX_CHARS_FUENTE); se puede reducir para reintentar más pequeño.
    """
    consulta = f"{item_nombre}. {item_descripcion}"

    seg_trans = indices["transcript"].buscar(consulta, TOP_K_TRANSCRIPT)
    seg_raw   = indices["raw"].buscar(consulta, TOP_K_RAW)

    return {
        "transcript_texto": formatear_segmentos(seg_trans, "transcript",
                                                tope=max_chars),
        "raw_texto":        formatear_segmentos(seg_raw, "raw",
                                                tope=max_chars),
        "n_trans":          len(seg_trans),
        "n_raw":            len(seg_raw),
    }


def recuperar_raw_por_secciones(indices: dict, item_nombre: str,
                                item_descripcion: str, cortes: dict,
                                duracion: int,
                                max_chars: int = None) -> dict:
    """
    Versión del RAG para el modo CON SECCIONES.

    El modo con secciones describe el registro VISUAL (raw) dividido en
    introducción / desarrollo / cierre. En videos largos volcar el raw
    completo de cada tramo desborda el contexto del modelo. Aquí, en su
    lugar, recuperamos solo los fragmentos del raw MÁS RELEVANTES para
    el ítem DENTRO de cada tramo temporal, manteniendo el tamaño acotado
    y las citas/timestamps intactos.

    Devuelve un dict con las claves introduccion / desarrollo / cierre,
    cada una ya formateada para insertar en el prompt.
    """
    consulta = f"{item_nombre}. {item_descripcion}"
    idx_raw  = indices["raw"]

    ini_fin = cortes.get("inicio_fin", 0)
    des_fin = cortes.get("desarrollo_fin", duracion)
    fin     = max(duracion, des_fin) + 1  # margen por si hay redondeos

    intro  = idx_raw.buscar_en_ventana(consulta, TOP_K_RAW, 0, ini_fin)
    desar  = idx_raw.buscar_en_ventana(consulta, TOP_K_RAW, ini_fin, des_fin)
    cierre = idx_raw.buscar_en_ventana(consulta, TOP_K_RAW, des_fin, fin)

    return {
        "introduccion": formatear_segmentos(intro, "raw", tope=max_chars),
        "desarrollo":   formatear_segmentos(desar, "raw", tope=max_chars),
        "cierre":       formatear_segmentos(cierre, "raw", tope=max_chars),
        "n_intro":      len(intro),
        "n_desar":      len(desar),
        "n_cierre":     len(cierre),
    }
