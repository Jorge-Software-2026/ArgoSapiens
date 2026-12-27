# -*- coding: utf-8 -*-
"""
hardware.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Módulo de detección de hardware.

Funcionalidad:
  - Detección de hardware FIJO (al arrancar el servidor):
      CPU, RAM, GPU, VRAM total, sistema operativo
  - Detección de VRAM DISPONIBLE (en cada análisis)
  - Estado de Ollama (instalado, corriendo, modelos descargados)
  - Evaluación de niveles soportados según el hardware

USO:
  from core import hardware
  print(hardware.resumen())

DEPENDENCIAS:
  pip install nvidia-ml-py psutil requests
  (nvidia-ml-py es el paquete oficial de NVIDIA; importa como 'pynvml')
═══════════════════════════════════════════════════════════════
"""

import os
import sys
import shutil
import platform
import subprocess
import json
from typing import Optional


# ═══════════════════════════════════════════════════════════════
# CACHE DEL HARDWARE FIJO
# ═══════════════════════════════════════════════════════════════
# Se calcula UNA vez al arrancar y se reutiliza durante la sesión.

_HARDWARE_FIJO_CACHE = None


# ═══════════════════════════════════════════════════════════════
# REQUISITOS DE LOS MODELOS (en GB de VRAM)
# ═══════════════════════════════════════════════════════════════
# Valores reales aproximados según observación.

REQUISITOS_MODELOS = {
    "gemma3:4b":    {"vram_gb": 3.5, "ram_gb": 4},
    "qwen2.5:7b":   {"vram_gb": 5.5, "ram_gb": 8},
    "whisper-medium": {"vram_gb": 2.5, "ram_gb": 4},
}

# Requisitos por nivel de análisis (en GB de VRAM disponible AHORA)
# Calibrados con base en lo que la RTX 4060 (7.18 GB libres) ejecuta sin problemas.
REQUISITOS_NIVELES = {
    "bajo":     {"vram_gb_min": 3,    "vram_gb_recomendado": 4},
    "estandar": {"vram_gb_min": 5,    "vram_gb_recomendado": 6.5},
    "alto":     {"vram_gb_min": 6.5,  "vram_gb_recomendado": 7.5},
    "maximo":   {"vram_gb_min": 8,    "vram_gb_recomendado": 10},
}


# ═══════════════════════════════════════════════════════════════
# DETECCIÓN DE SISTEMA OPERATIVO Y CPU
# ═══════════════════════════════════════════════════════════════

def _detectar_sistema() -> dict:
    """Información básica del sistema operativo."""
    return {
        "os":        platform.system(),       # 'Windows', 'Linux', 'Darwin'
        "os_version": platform.release(),
        "arch":      platform.machine(),      # 'AMD64', 'arm64', etc.
        "python":    platform.python_version(),
    }


def _detectar_cpu() -> dict:
    """Información del CPU usando psutil."""
    info = {
        "modelo":  "Desconocido",
        "cores":   None,
        "threads": None,
        "ram_total_gb": None,
        "ram_disponible_gb": None,
    }

    try:
        import psutil
        info["cores"]   = psutil.cpu_count(logical=False)
        info["threads"] = psutil.cpu_count(logical=True)
        mem = psutil.virtual_memory()
        info["ram_total_gb"]      = round(mem.total / (1024**3), 1)
        info["ram_disponible_gb"] = round(mem.available / (1024**3), 1)
    except ImportError:
        pass
    except Exception:
        pass

    # Modelo del CPU
    try:
        info["modelo"] = platform.processor() or "Desconocido"
    except Exception:
        pass

    return info


# ═══════════════════════════════════════════════════════════════
# DETECCIÓN DE GPU
# ═══════════════════════════════════════════════════════════════

def _detectar_gpu_nvidia() -> Optional[dict]:
    """
    Detecta GPU NVIDIA usando pynvml (librería oficial).
    Devuelve None si no hay GPU NVIDIA o pynvml no está disponible.
    """
    # Bandera global para saber si pynvml está disponible
    global _PYNVML_DISPONIBLE
    _PYNVML_DISPONIBLE = False

    try:
        import pynvml
        _PYNVML_DISPONIBLE = True
        pynvml.nvmlInit()
    except ImportError:
        # Marcamos que falta la librería para que el diagnóstico lo informe
        return None
    except Exception:
        # pynvml está pero falló al iniciar (sin GPU NVIDIA o driver)
        return None

    try:
        count = pynvml.nvmlDeviceGetCount()
        if count == 0:
            return None

        # Tomamos la primera GPU (la principal)
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)

        # Nombre
        try:
            nombre = pynvml.nvmlDeviceGetName(handle)
            if isinstance(nombre, bytes):
                nombre = nombre.decode("utf-8")
        except Exception:
            nombre = "NVIDIA GPU"

        # VRAM
        mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
        vram_total = round(mem.total / (1024**3), 2)
        vram_libre = round(mem.free  / (1024**3), 2)
        vram_uso   = round(mem.used  / (1024**3), 2)

        # Driver y CUDA
        try:
            driver = pynvml.nvmlSystemGetDriverVersion()
            if isinstance(driver, bytes):
                driver = driver.decode("utf-8")
        except Exception:
            driver = "?"

        try:
            cuda_int = pynvml.nvmlSystemGetCudaDriverVersion()
            cuda = f"{cuda_int // 1000}.{(cuda_int % 1000) // 10}"
        except Exception:
            cuda = "?"

        return {
            "tipo":             "nvidia",
            "nombre":           nombre,
            "vram_total_gb":    vram_total,
            "vram_libre_gb":    vram_libre,
            "vram_uso_gb":      vram_uso,
            "driver":           driver,
            "cuda":             cuda,
            "soporta_cuda":     True,
        }
    except Exception:
        return None
    finally:
        try:
            pynvml.nvmlShutdown()
        except Exception:
            pass


# Variable global que indica si pynvml está disponible
_PYNVML_DISPONIBLE = False


def _detectar_gpu_apple() -> Optional[dict]:
    """
    Detecta Apple Silicon (M1/M2/M3/M4).
    En Apple Silicon, la memoria es unificada (no hay VRAM dedicada).
    """
    if platform.system() != "Darwin":
        return None

    if "arm" not in platform.machine().lower():
        return None  # Es Mac Intel, no Apple Silicon

    try:
        # Obtener nombre del chip
        result = subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"],
            capture_output=True, text=True, timeout=5
        )
        nombre = result.stdout.strip() or "Apple Silicon"
    except Exception:
        nombre = "Apple Silicon"

    # En memoria unificada, reportamos la RAM total como capacidad
    try:
        import psutil
        ram_gb = round(psutil.virtual_memory().total / (1024**3), 1)
        ram_libre_gb = round(psutil.virtual_memory().available / (1024**3), 1)
    except Exception:
        ram_gb = None
        ram_libre_gb = None

    return {
        "tipo":             "apple_silicon",
        "nombre":           nombre,
        "vram_total_gb":    ram_gb,        # Memoria unificada
        "vram_libre_gb":    ram_libre_gb,
        "vram_uso_gb":      None,
        "driver":           "Metal",
        "cuda":             None,
        "soporta_cuda":     False,
        "memoria_unificada": True,
    }


def _detectar_gpu_amd_windows() -> Optional[dict]:
    """
    Detecta GPU AMD en Windows (limitado, sin VRAM real).
    Solo para informar al usuario que su GPU no es óptima para este software.
    """
    if platform.system() != "Windows":
        return None

    try:
        result = subprocess.run(
            ["wmic", "path", "win32_videocontroller", "get",
             "name,adapterram", "/format:csv"],
            capture_output=True, text=True, timeout=10
        )
        salida = result.stdout
        if not salida or "AMD" not in salida.upper():
            return None

        # Parsear primera GPU AMD encontrada
        for linea in salida.splitlines():
            if "AMD" in linea.upper() or "RADEON" in linea.upper():
                partes = linea.split(",")
                if len(partes) >= 3:
                    nombre = partes[2].strip()
                    try:
                        vram_bytes = int(partes[1])
                        vram_gb = round(vram_bytes / (1024**3), 2)
                    except Exception:
                        vram_gb = None
                    return {
                        "tipo":             "amd",
                        "nombre":           nombre,
                        "vram_total_gb":    vram_gb,
                        "vram_libre_gb":    None,  # No detectable sin ROCm
                        "vram_uso_gb":      None,
                        "driver":           "?",
                        "cuda":             None,
                        "soporta_cuda":     False,
                        "advertencia":      ("GPU AMD detectada. Soporte "
                                            "limitado en Windows."),
                    }
    except Exception:
        return None
    return None


def _detectar_gpu_generica_windows() -> Optional[dict]:
    """
    Detecta cualquier GPU usando wmic (Windows).
    Fallback cuando no es NVIDIA ni AMD identificadas.
    """
    if platform.system() != "Windows":
        return None

    try:
        result = subprocess.run(
            ["wmic", "path", "win32_videocontroller", "get",
             "name,adapterram", "/format:csv"],
            capture_output=True, text=True, timeout=10
        )
        for linea in result.stdout.splitlines():
            if "," in linea and "Name" not in linea:
                partes = linea.split(",")
                if len(partes) >= 3 and partes[2].strip():
                    nombre = partes[2].strip()
                    if any(x in nombre.lower()
                           for x in ["intel", "uhd", "iris"]):
                        return {
                            "tipo":          "integrada",
                            "nombre":        nombre,
                            "vram_total_gb": None,
                            "vram_libre_gb": None,
                            "soporta_cuda":  False,
                            "advertencia":   ("GPU integrada (Intel). "
                                             "Análisis muy lento."),
                        }
    except Exception:
        pass
    return None


def _detectar_gpu() -> dict:
    """
    Intenta detectar la GPU del sistema usando varios métodos en orden.
    Si nada funciona, devuelve indicación de "solo CPU".
    """
    # 1. Intentar NVIDIA (lo más común y soportado)
    gpu = _detectar_gpu_nvidia()
    if gpu:
        return gpu

    # 2. Intentar Apple Silicon
    gpu = _detectar_gpu_apple()
    if gpu:
        return gpu

    # 3. Intentar AMD en Windows
    gpu = _detectar_gpu_amd_windows()
    if gpu:
        return gpu

    # 4. GPU integrada
    gpu = _detectar_gpu_generica_windows()
    if gpu:
        return gpu

    # 5. Sin GPU detectada
    # Construir mensaje explicativo según lo que detectamos
    if not _PYNVML_DISPONIBLE:
        # La librería no está instalada
        advertencia = (
            "Librería 'nvidia-ml-py' no está instalada en este entorno. "
            "Si tu equipo tiene GPU NVIDIA, instálala con: "
            "'pip install nvidia-ml-py'"
        )
    else:
        # La librería está pero no detectó GPU NVIDIA
        advertencia = (
            "No se detectó GPU compatible (NVIDIA, Apple Silicon o AMD). "
            "El análisis correrá solo con CPU y será muy lento."
        )

    return {
        "tipo":             "ninguna",
        "nombre":           "No detectada",
        "vram_total_gb":    0,
        "vram_libre_gb":    0,
        "soporta_cuda":     False,
        "advertencia":      advertencia,
        "pynvml_disponible": _PYNVML_DISPONIBLE,
    }


def detectar_modelos_ollama_cargados() -> dict:
    """
    Detecta qué modelos tiene Ollama cargados actualmente en VRAM.
    Llama a `ollama ps` y parsea su salida.

    Devuelve:
        {
            "modelos": [
                {
                    "nombre":   "qwen2.5:7b",
                    "tamano":   "5.5 GB",
                    "tamano_gb": 5.5,
                    "procesador": "100% GPU",
                    "expira": "4 minutes from now",
                },
                ...
            ],
            "vram_total_usada_gb": 5.5,  # suma de tamaños
            "hay_modelos_cargados": True,
        }

    Si Ollama no está disponible o no hay modelos cargados, devuelve
    estructura vacía válida.
    """
    info = {
        "modelos":             [],
        "vram_total_usada_gb": 0.0,
        "hay_modelos_cargados": False,
    }

    try:
        import subprocess
        result = subprocess.run(
            ["ollama", "ps"],
            capture_output=True,
            text=True,
            timeout=5,
            encoding="utf-8",
            errors="ignore",
        )
        if result.returncode != 0:
            return info

        lineas = result.stdout.strip().split("\n")
        if len(lineas) < 2:
            return info  # solo cabecera, sin modelos

        # Saltar la primera línea (cabecera: NAME ID SIZE PROCESSOR ...)
        # El formato es texto tabular con columnas separadas por espacios.
        for linea in lineas[1:]:
            linea = linea.strip()
            if not linea:
                continue

            # Split inteligente: extraer SIZE (que tiene un espacio: "5.5 GB")
            partes = linea.split()
            if len(partes) < 4:
                continue

            nombre = partes[0]
            # SIZE: dos tokens "5.5 GB"
            # Buscar el patrón <número> <GB|MB>
            tamano_str = ""
            tamano_gb  = 0.0
            for i, tok in enumerate(partes):
                if tok in ("GB", "MB") and i > 0:
                    try:
                        valor = float(partes[i-1])
                        if tok == "GB":
                            tamano_gb = valor
                            tamano_str = f"{valor} GB"
                        elif tok == "MB":
                            tamano_gb = valor / 1024.0
                            tamano_str = f"{valor} MB"
                        break
                    except ValueError:
                        pass

            # Procesador (100% GPU, 100% CPU, etc.) y "until"
            # van después de SIZE. Lo recogemos como texto extra.
            procesador = ""
            expira     = ""
            if "GPU" in linea:
                # Extraer "X% GPU"
                import re as _re
                m = _re.search(r"(\d+%\s+GPU)", linea)
                if m:
                    procesador = m.group(1)
            elif "CPU" in linea:
                import re as _re
                m = _re.search(r"(\d+%\s+CPU)", linea)
                if m:
                    procesador = m.group(1)

            # Expira: lo último de la línea suele ser "X minutes from now"
            if "from now" in linea:
                idx = linea.rfind("from now")
                # buscar el comienzo de la fecha hacia atrás
                pre = linea[:idx].rsplit("  ", 1)
                if len(pre) > 1:
                    expira = (pre[1] + "from now").strip()

            info["modelos"].append({
                "nombre":     nombre,
                "tamano":     tamano_str,
                "tamano_gb":  round(tamano_gb, 2),
                "procesador": procesador,
                "expira":     expira,
            })
            info["vram_total_usada_gb"] += tamano_gb

        info["vram_total_usada_gb"]   = round(info["vram_total_usada_gb"], 2)
        info["hay_modelos_cargados"]  = len(info["modelos"]) > 0

    except FileNotFoundError:
        # ollama no instalado
        pass
    except subprocess.TimeoutExpired:
        pass
    except Exception:
        pass

    return info


def liberar_modelos_ollama() -> dict:
    """
    Ejecuta `ollama stop <modelo>` para cada modelo cargado.
    Devuelve resumen de qué se liberó.
    """
    resultado = {
        "ok":          True,
        "liberados":   [],
        "errores":     [],
    }

    estado = detectar_modelos_ollama_cargados()
    if not estado["hay_modelos_cargados"]:
        return resultado

    import subprocess
    for modelo in estado["modelos"]:
        nombre = modelo["nombre"]
        try:
            r = subprocess.run(
                ["ollama", "stop", nombre],
                capture_output=True,
                text=True,
                timeout=10,
                encoding="utf-8",
                errors="ignore",
            )
            if r.returncode == 0:
                resultado["liberados"].append(nombre)
            else:
                resultado["errores"].append(
                    f"{nombre}: {r.stderr.strip() or 'error desconocido'}"
                )
        except Exception as e:
            resultado["errores"].append(f"{nombre}: {str(e)}")

    if resultado["errores"]:
        resultado["ok"] = False

    return resultado


# ═══════════════════════════════════════════════════════════════
# DETECCIÓN DE ENERGÍA (batería vs conectado)
# ═══════════════════════════════════════════════════════════════

def detectar_energia() -> dict:
    """
    Detecta si el equipo está conectado a la corriente o usando batería.

    Esto es importante porque en modo batería Windows reduce la frecuencia
    del CPU y la GPU (hasta 4x más lento en análisis), y además puede
    inducir throttling térmico persistente que continúa incluso al conectar.

    Devuelve:
        {
            "es_laptop":        bool,   # Si tiene batería detectable
            "en_bateria":       bool,   # True si NO está conectado a corriente
            "porcentaje":       int,    # 0-100, None si no aplica
            "tiempo_restante":  int,    # segundos estimados, None si conectado
            "advertencia":      str,    # Texto sugerido para mostrar al usuario
        }
    """
    info = {
        "es_laptop":       False,
        "en_bateria":      False,
        "porcentaje":      None,
        "tiempo_restante": None,
        "advertencia":     None,
    }

    try:
        import psutil
        bateria = psutil.sensors_battery()
        if bateria is None:
            # No hay batería → es PC de escritorio
            info["es_laptop"] = False
            return info

        info["es_laptop"]  = True
        info["porcentaje"] = int(bateria.percent)
        info["en_bateria"] = not bateria.power_plugged

        # Tiempo restante (psutil devuelve segundos o constante especial)
        if bateria.secsleft not in (psutil.POWER_TIME_UNKNOWN,
                                    psutil.POWER_TIME_UNLIMITED):
            info["tiempo_restante"] = bateria.secsleft

        # Mensaje sugerido
        if info["en_bateria"]:
            info["advertencia"] = (
                "Tu laptop está usando batería. Los análisis pueden tardar "
                "hasta 4 veces más en este modo debido al ahorro de energía "
                "de Windows. Conecta el cargador antes de iniciar."
            )
        else:
            info["advertencia"] = None

    except ImportError:
        pass
    except Exception:
        # En PC de escritorio o sin sensores, psutil puede dar error
        pass

    return info


# ═══════════════════════════════════════════════════════════════
# VRAM DISPONIBLE EN TIEMPO REAL
# ═══════════════════════════════════════════════════════════════

def detectar_vram_disponible() -> Optional[float]:
    """
    Devuelve VRAM disponible AHORA mismo, en GB.
    Se llama en cada análisis para obtener el estado actual.
    Devuelve None si no se puede medir (no NVIDIA o sin pynvml).
    """
    try:
        import pynvml
        pynvml.nvmlInit()
        try:
            handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
            return round(mem.free / (1024**3), 2)
        finally:
            pynvml.nvmlShutdown()
    except Exception:
        pass

    # Apple Silicon: memoria libre del sistema
    if platform.system() == "Darwin":
        try:
            import psutil
            return round(psutil.virtual_memory().available / (1024**3), 2)
        except Exception:
            pass

    return None


# ═══════════════════════════════════════════════════════════════
# DETECCIÓN DE OLLAMA
# ═══════════════════════════════════════════════════════════════

OLLAMA_URL = "http://localhost:11434"


def _ollama_instalado() -> bool:
    """Verifica si el ejecutable de Ollama existe en el PATH."""
    return shutil.which("ollama") is not None


def _ollama_corriendo() -> tuple:
    """
    Verifica si Ollama está corriendo haciendo request al API.
    Devuelve (corriendo: bool, version: str|None).
    """
    try:
        import requests
        r = requests.get(f"{OLLAMA_URL}/api/version", timeout=2)
        if r.status_code == 200:
            return True, r.json().get("version", "?")
    except Exception:
        pass
    return False, None


def _ollama_modelos() -> list:
    """Devuelve la lista de modelos descargados en Ollama."""
    try:
        import requests
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        if r.status_code == 200:
            data = r.json()
            return [m.get("name", "") for m in data.get("models", [])]
    except Exception:
        pass
    return []


def detectar_ollama() -> dict:
    """
    Estado completo de Ollama: instalado, corriendo, modelos.
    Determina si los modelos requeridos por ArgoSapiens están disponibles.
    """
    instalado = _ollama_instalado()
    corriendo, version = _ollama_corriendo()
    modelos = _ollama_modelos() if corriendo else []

    # Comprobar modelos requeridos
    modelos_requeridos = ["gemma3:4b", "qwen2.5:7b"]
    modelos_faltantes = []
    for req in modelos_requeridos:
        # Match flexible: 'gemma3:4b' o 'gemma3:4b-instruct-q4_K_M' lo cubre
        prefijo = req.split(":")[0] + ":" + req.split(":")[1].split("-")[0]
        if not any(m.startswith(prefijo) for m in modelos):
            modelos_faltantes.append(req)

    # Estado general
    if not instalado:
        estado = "no_instalado"
    elif not corriendo:
        estado = "no_corriendo"
    elif modelos_faltantes:
        estado = "modelos_faltantes"
    else:
        estado = "ok"

    return {
        "instalado":            instalado,
        "corriendo":            corriendo,
        "version":              version,
        "modelos":              modelos,
        "modelos_requeridos":   modelos_requeridos,
        "modelos_faltantes":    modelos_faltantes,
        "estado":               estado,
        "url":                  OLLAMA_URL,
    }


# ═══════════════════════════════════════════════════════════════
# EVALUACIÓN DE NIVELES SOPORTADOS
# ═══════════════════════════════════════════════════════════════

def evaluar_niveles(vram_disponible_gb: Optional[float] = None) -> dict:
    """
    Para cada nivel, determina si es soportado, recomendado o bloqueado.

    Args:
        vram_disponible_gb: VRAM libre actual (si None, se mide)

    Returns:
        dict con info por nivel:
        {
            "bajo":     {"estado": "ok|advertencia|bloqueado", "mensaje": "..."},
            "estandar": {...},
            "alto":     {...},
            "maximo":   {...},
        }
    """
    if vram_disponible_gb is None:
        vram_disponible_gb = detectar_vram_disponible()

    resultado = {}

    # Si no podemos medir VRAM (Mac, sin GPU), todo es "advertencia"
    if vram_disponible_gb is None or vram_disponible_gb == 0:
        mensaje = "No se pudo verificar VRAM. Procede con precaución."
        for nivel in REQUISITOS_NIVELES:
            resultado[nivel] = {
                "estado": "advertencia",
                "mensaje": mensaje,
                "vram_requerida_gb":   REQUISITOS_NIVELES[nivel]["vram_gb_min"],
                "vram_disponible_gb":  vram_disponible_gb,
            }
        return resultado

    # Evaluar cada nivel
    for nivel, reqs in REQUISITOS_NIVELES.items():
        vram_min = reqs["vram_gb_min"]
        vram_rec = reqs["vram_gb_recomendado"]

        if vram_disponible_gb < vram_min:
            estado = "bloqueado"
            mensaje = (f"VRAM insuficiente ({vram_disponible_gb} GB "
                       f"disponibles, se requieren {vram_min} GB)")
        elif vram_disponible_gb < vram_rec:
            estado = "advertencia"
            mensaje = (f"Cierra otras aplicaciones para mayor estabilidad. "
                       f"Tienes {vram_disponible_gb} GB libres, "
                       f"recomendado {vram_rec} GB")
        else:
            estado = "ok"
            mensaje = "Recomendado para tu equipo"

        resultado[nivel] = {
            "estado":              estado,
            "mensaje":             mensaje,
            "vram_requerida_gb":   vram_min,
            "vram_recomendada_gb": vram_rec,
            "vram_disponible_gb":  vram_disponible_gb,
        }

    return resultado


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def detectar_hardware_fijo(force_refresh: bool = False) -> dict:
    """
    Detecta el hardware FIJO del sistema (no cambia durante la sesión).
    Se cachea la primera vez.
    """
    global _HARDWARE_FIJO_CACHE

    if _HARDWARE_FIJO_CACHE is not None and not force_refresh:
        return _HARDWARE_FIJO_CACHE

    info = {
        "sistema":  _detectar_sistema(),
        "cpu":      _detectar_cpu(),
        "gpu":      _detectar_gpu(),
    }

    _HARDWARE_FIJO_CACHE = info
    return info


def resumen() -> dict:
    """
    Devuelve un resumen completo del estado del sistema.
    Es la función principal que usa el servidor.
    """
    hw = detectar_hardware_fijo()
    return {
        "hardware":          hw,
        "vram_disponible_gb": detectar_vram_disponible(),
        "ollama":            detectar_ollama(),
        "ollama_modelos":    detectar_modelos_ollama_cargados(),
        "niveles":           evaluar_niveles(),
        "energia":           detectar_energia(),
    }


# ═══════════════════════════════════════════════════════════════
# CLI para pruebas
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("\n" + "═" * 60)
    print("  ARGOSAPIENS — DIAGNÓSTICO DE HARDWARE")
    print("═" * 60 + "\n")

    info = resumen()
    print(json.dumps(info, indent=2, ensure_ascii=False))
    print()

    # Resumen humano
    hw = info["hardware"]
    print("─" * 60)
    print(f"  Sistema:  {hw['sistema']['os']} {hw['sistema']['os_version']}")
    print(f"  CPU:      {hw['cpu']['modelo']}  "
          f"({hw['cpu'].get('cores', '?')} cores)")
    print(f"  RAM:      {hw['cpu'].get('ram_total_gb', '?')} GB total · "
          f"{hw['cpu'].get('ram_disponible_gb', '?')} GB disponible")
    print(f"  GPU:      {hw['gpu']['nombre']} ({hw['gpu']['tipo']})")
    if hw['gpu']['vram_total_gb']:
        print(f"  VRAM:     {hw['gpu']['vram_total_gb']} GB total · "
              f"{info['vram_disponible_gb']} GB disponible AHORA")

    print()
    ollama = info["ollama"]
    print(f"  Ollama:   {ollama['estado'].upper()}")
    if ollama['instalado']:
        print(f"     Versión: {ollama.get('version', '?')}")
    print(f"     Modelos descargados: {len(ollama['modelos'])}")
    for m in ollama['modelos']:
        print(f"        • {m}")
    if ollama['modelos_faltantes']:
        print(f"     ⚠  Modelos faltantes:")
        for m in ollama['modelos_faltantes']:
            print(f"        • {m}")

    print()
    print("  Niveles soportados:")
    for nivel, info_nivel in info["niveles"].items():
        icono = {"ok": "✓", "advertencia": "⚠", "bloqueado": "✗"}.get(
            info_nivel["estado"], "?")
        print(f"     {icono} {nivel.capitalize():10s} — "
              f"{info_nivel['mensaje']}")

    print("─" * 60 + "\n")
