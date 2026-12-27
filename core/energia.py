# -*- coding: utf-8 -*-
"""
energia.py — ArgoSapiens / core

Evita que el equipo entre en suspensión (sleep) mientras corre un
análisis largo. Es el mismo mecanismo que usan los reproductores de
video: mientras la app trabaja, le pide al sistema operativo que no
se duerma. Sin esto, en videos de más de ~20-30 min el temporizador
de energía de Windows puede dormir la laptop y CONGELAR el proceso
(la transcripción o la evaluación quedan a medias y no se retoman).

IMPORTANTE: apagar la pantalla NO detiene el proceso; lo que lo
detiene es que el SISTEMA se suspenda. Por eso, por defecto solo
evitamos la suspensión del sistema y dejamos que la pantalla se
apague normalmente (ahorra energía). Si prefieres que la pantalla
también quede encendida, usa mantener_pantalla=True.

Uso recomendado (envolviendo toda la ejecución de fases):

    from core import energia

    with energia.mantener_despierto():
        ...  # correr las fases del análisis

También puede usarse de forma manual:

    energia.prevenir_suspension()
    try:
        ...
    finally:
        energia.permitir_suspension()

Soporta Windows, macOS y Linux. En sistemas no reconocidos no hace
nada (degrada con gracia: nunca rompe el análisis).
"""

import sys
import contextlib

# ── Constantes de Windows (SetThreadExecutionState) ─────────────
# Le indican a Windows que el proceso está "ocupado":
#   ES_CONTINUOUS       el estado persiste hasta revertirlo
#   ES_SYSTEM_REQUIRED  no suspender el sistema (lo importante aquí)
#   ES_DISPLAY_REQUIRED además, no apagar la pantalla
_ES_CONTINUOUS       = 0x80000000
_ES_SYSTEM_REQUIRED  = 0x00000001
_ES_DISPLAY_REQUIRED = 0x00000002

# Estado interno para macOS (proceso 'caffeinate' lanzado en 2.º plano)
_caffeinate_proc = None


# ═══════════════════════════════════════════════════════════════
# API pública
# ═══════════════════════════════════════════════════════════════

def prevenir_suspension(mantener_pantalla: bool = False) -> bool:
    """
    Impide que el equipo se suspenda mientras dure el proceso.
    Si mantener_pantalla es True, además evita que la pantalla se
    apague (como al reproducir un video). Devuelve True si se activó.
    """
    if sys.platform.startswith("win"):
        return _win_prevenir(mantener_pantalla)
    if sys.platform == "darwin":
        return _mac_prevenir(mantener_pantalla)
    if sys.platform.startswith("linux"):
        return _linux_prevenir(mantener_pantalla)
    return False


def permitir_suspension() -> None:
    """Revierte el bloqueo: el equipo vuelve a poder suspenderse."""
    if sys.platform.startswith("win"):
        _win_permitir()
    elif sys.platform == "darwin":
        _mac_permitir()
    elif sys.platform.startswith("linux"):
        _linux_permitir()


@contextlib.contextmanager
def mantener_despierto(mantener_pantalla: bool = False):
    """
    Context manager. Mantiene el equipo despierto dentro del bloque
    'with' y restaura el comportamiento normal al salir, incluso si
    ocurre una excepción o el usuario interrumpe con Ctrl+C.

    Ejemplo:
        with energia.mantener_despierto():
            correr_analisis()
    """
    activo = False
    try:
        activo = prevenir_suspension(mantener_pantalla)
        if activo:
            extra = " y de la pantalla" if mantener_pantalla else ""
            print(f"  \U0001F50B Suspensión del equipo{extra} desactivada "
                  f"durante el análisis.")
        else:
            print("  \u26A0  No se pudo desactivar la suspensión automática; "
                  "si el equipo se duerme, el análisis podría detenerse.")
        yield activo
    finally:
        if activo:
            permitir_suspension()
            print("  \U0001F50B Configuración de energía restaurada a la "
                  "normalidad.")


# ═══════════════════════════════════════════════════════════════
# Implementación Windows
# ═══════════════════════════════════════════════════════════════

def _win_prevenir(mantener_pantalla: bool) -> bool:
    try:
        import ctypes
        flags = _ES_CONTINUOUS | _ES_SYSTEM_REQUIRED
        if mantener_pantalla:
            flags |= _ES_DISPLAY_REQUIRED
        # SetThreadExecutionState devuelve 0 (NULL) si falló
        res = ctypes.windll.kernel32.SetThreadExecutionState(flags)
        return res != 0
    except Exception:
        return False


def _win_permitir() -> None:
    try:
        import ctypes
        # ES_CONTINUOUS por sí solo limpia los requerimientos previos
        # y devuelve el equipo a su comportamiento normal de energía.
        ctypes.windll.kernel32.SetThreadExecutionState(_ES_CONTINUOUS)
    except Exception:
        pass


# ═══════════════════════════════════════════════════════════════
# Implementación macOS
# ═══════════════════════════════════════════════════════════════

def _mac_prevenir(mantener_pantalla: bool) -> bool:
    global _caffeinate_proc
    try:
        import subprocess
        # -i evita idle sleep; -m evita dormir el disco;
        # -d además mantiene la pantalla encendida.
        args = ["caffeinate", "-i", "-m"]
        if mantener_pantalla:
            args.append("-d")
        _caffeinate_proc = subprocess.Popen(args)
        return True
    except Exception:
        _caffeinate_proc = None
        return False


def _mac_permitir() -> None:
    global _caffeinate_proc
    if _caffeinate_proc is not None:
        try:
            _caffeinate_proc.terminate()
        except Exception:
            pass
        _caffeinate_proc = None


# ═══════════════════════════════════════════════════════════════
# Implementación Linux (best-effort)
# ═══════════════════════════════════════════════════════════════

def _linux_prevenir(mantener_pantalla: bool) -> bool:
    # systemd-inhibit funciona envolviendo un comando hijo, lo que no
    # encaja con este patrón de activar/desactivar. Para no romper
    # nada, devolvemos False (el análisis sigue igual). Si se necesita
    # en Linux, lo más limpio es lanzar el análisis dentro de:
    #   systemd-inhibit --what=idle:sleep python main.py
    return False


def _linux_permitir() -> None:
    pass
