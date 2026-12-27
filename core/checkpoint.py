# -*- coding: utf-8 -*-
"""
checkpoint.py — ArgoSapiens / core

Lleva el ESTADO de avance de un análisis para poder REANUDARLO si se
interrumpe (corte de luz, suspensión, cierre accidental).

Guarda un archivo 'estado.json' dentro de la carpeta de la sesión con:
  - qué fases (1-4) terminaron POR COMPLETO
  - en qué bloque va la Fase 3 (la más larga), para reanudarla a mitad

Por qué hace falta: hasta ahora, al re-ejecutar, el análisis reusaba
archivos como raw_description.txt aunque estuvieran a medias. Con este
estado, una fase solo se da por buena si AQUÍ quedó marcada como
completa; si no, se rehace (o, en el caso de la Fase 3, se retoma desde
el último bloque guardado).

Robustez: estado.json se escribe de forma ATÓMICA (a un archivo .tmp y
luego se renombra). Así, si la corriente se va justo durante la
escritura, el estado.json anterior queda intacto en vez de corromperse.
"""

import os
import json
from datetime import datetime

NOMBRE_ARCHIVO = "estado.json"
FASES = (1, 2, 3, 4)


# ═══════════════════════════════════════════════════════════════
# Lectura / escritura del estado
# ═══════════════════════════════════════════════════════════════

def _ruta(rutas: dict) -> str:
    return os.path.join(rutas["sesion"], NOMBRE_ARCHIVO)


def _estado_por_defecto() -> dict:
    return {"fases": {}, "fase3_bloque": 0, "completo": False}


def cargar(rutas: dict) -> dict:
    """Lee el estado de la sesión. Si no existe o está corrupto,
    devuelve un estado vacío (todo por hacer)."""
    try:
        with open(_ruta(rutas), "r", encoding="utf-8") as f:
            est = json.load(f)
        # Normalizar por si viene incompleto
        est.setdefault("fases", {})
        est.setdefault("fase3_bloque", 0)
        est.setdefault("completo", False)
        return est
    except Exception:
        return _estado_por_defecto()


def guardar(rutas: dict, estado: dict) -> None:
    """Escribe el estado de forma atómica (.tmp + replace)."""
    estado["actualizado"] = datetime.now().isoformat(timespec="seconds")
    ruta = _ruta(rutas)
    tmp = ruta + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(estado, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ruta)  # operación atómica en el mismo volumen
    except Exception:
        # Nunca debe tumbar el análisis por un fallo al guardar estado
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except Exception:
            pass


# ═══════════════════════════════════════════════════════════════
# Consultas / marcado por fase
# ═══════════════════════════════════════════════════════════════

def fase_completa(rutas: dict, fase: int) -> bool:
    return bool(cargar(rutas).get("fases", {}).get(str(fase), False))


def marcar_fase(rutas: dict, fase: int, completa: bool = True) -> None:
    e = cargar(rutas)
    e.setdefault("fases", {})[str(fase)] = completa
    e["completo"] = all(e["fases"].get(str(i), False) for i in FASES)
    guardar(rutas, e)


def reiniciar_fase(rutas: dict, fase: int) -> None:
    """Marca una fase como NO completa. Para la Fase 3, además resetea
    el contador de bloques (se rehará desde el principio)."""
    e = cargar(rutas)
    e.setdefault("fases", {})[str(fase)] = False
    if int(fase) == 3:
        e["fase3_bloque"] = 0
    e["completo"] = False
    guardar(rutas, e)


# ═══════════════════════════════════════════════════════════════
# Progreso fino de la Fase 3 (por bloque)
# ═══════════════════════════════════════════════════════════════

def progreso_fase3(rutas: dict) -> int:
    """Índice del próximo bloque a procesar en la Fase 3 (0 = empezar)."""
    return int(cargar(rutas).get("fase3_bloque", 0))


def marcar_progreso_fase3(rutas: dict, proximo_bloque: int) -> None:
    """Guarda el índice del próximo bloque pendiente de la Fase 3."""
    e = cargar(rutas)
    e["fase3_bloque"] = int(proximo_bloque)
    guardar(rutas, e)


# ═══════════════════════════════════════════════════════════════
# Ayuda para decidir si una sesión está incompleta (para reanudar)
# ═══════════════════════════════════════════════════════════════

def sesion_incompleta(sesion_dir: str) -> bool:
    """
    True si la carpeta de sesión tiene un estado.json que indica que
    NO todas las fases terminaron. Si no hay estado.json, devuelve
    False (no hay nada confiable que reanudar: tratarla como nueva).
    """
    estado_path = os.path.join(sesion_dir, NOMBRE_ARCHIVO)
    if not os.path.exists(estado_path):
        return False
    try:
        with open(estado_path, "r", encoding="utf-8") as f:
            est = json.load(f)
    except Exception:
        return False
    fases = est.get("fases", {})
    return not all(fases.get(str(i), False) for i in FASES)
