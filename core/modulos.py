# -*- coding: utf-8 -*-
"""
modulos.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Descubrimiento y carga de módulos (tipos de análisis).

Cada módulo es una carpeta en instrumentos/ con:
  - modulo.json    (configuración del módulo)
  - rubrica.txt    (rúbrica por defecto)
  - personalizadas/ (rúbricas del usuario, opcional)
═══════════════════════════════════════════════════════════════
"""

import os
import json

# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ═══════════════════════════════════════════════════════════════

CARPETA_INSTRUMENTOS = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "instrumentos")
)

# ═══════════════════════════════════════════════════════════════
# DESCUBRIMIENTO DE MÓDULOS
# ═══════════════════════════════════════════════════════════════

def listar_modulos() -> list:
    """
    Recorre instrumentos/ y devuelve la lista de módulos disponibles.
    Cada módulo es un dict con la info de su modulo.json + 'id' del directorio.
    """
    if not os.path.exists(CARPETA_INSTRUMENTOS):
        return []

    modulos = []
    for nombre in sorted(os.listdir(CARPETA_INSTRUMENTOS)):
        ruta_modulo = os.path.join(CARPETA_INSTRUMENTOS, nombre)
        if not os.path.isdir(ruta_modulo):
            continue

        modulo_json = os.path.join(ruta_modulo, "modulo.json")
        if not os.path.exists(modulo_json):
            # Si no tiene modulo.json, lo ignoramos (compatibilidad)
            continue

        try:
            with open(modulo_json, "r", encoding="utf-8") as f:
                config = json.load(f)
            config["_carpeta"] = ruta_modulo
            # Asegurar que el id coincida con el nombre de la carpeta
            if "id" not in config:
                config["id"] = nombre
            modulos.append(config)
        except (json.JSONDecodeError, OSError):
            pass

    return modulos

def cargar_modulo(modulo_id: str) -> dict:
    """Carga un módulo específico por su ID."""
    modulos = listar_modulos()
    for m in modulos:
        if m["id"] == modulo_id:
            return m
    raise FileNotFoundError(f"Módulo no encontrado: {modulo_id}")

# ═══════════════════════════════════════════════════════════════
# RÚBRICAS DEL MÓDULO
# ═══════════════════════════════════════════════════════════════

def listar_rubricas_modulo(modulo: dict) -> list:
    """
    Devuelve las rúbricas disponibles para un módulo:
      - La rúbrica por defecto (rubrica.txt)
      - Las personalizadas (personalizadas/*.txt)

    Cada rúbrica es un dict con:
      - 'nombre' (display)
      - 'ruta' (absoluta)
      - 'tipo' ('default' o 'personalizada')
    """
    rubricas = []
    carpeta = modulo.get("_carpeta")
    if not carpeta:
        return rubricas

    # Rúbrica por defecto
    ruta_default = os.path.join(carpeta, "rubrica.txt")
    if os.path.exists(ruta_default):
        titulo = _leer_titulo_rubrica(ruta_default)
        rubricas.append({
            "nombre": f"{titulo} (por defecto)",
            "ruta":   ruta_default,
            "tipo":   "default"
        })

    # Rúbricas personalizadas
    carpeta_pers = os.path.join(carpeta, "personalizadas")
    if os.path.exists(carpeta_pers):
        for archivo in sorted(os.listdir(carpeta_pers)):
            if archivo.endswith(".txt"):
                ruta = os.path.join(carpeta_pers, archivo)
                titulo = _leer_titulo_rubrica(ruta)
                rubricas.append({
                    "nombre":  titulo,
                    "ruta":    ruta,
                    "tipo":    "personalizada",
                    "archivo": archivo
                })

    return rubricas


def _leer_titulo_rubrica(ruta: str) -> str:
    """Lee la primera línea 'RÚBRICA: <título>' del archivo."""
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            for linea in f:
                if linea.startswith("RÚBRICA:"):
                    return linea.replace("RÚBRICA:", "").strip()
        return os.path.basename(ruta)
    except OSError:
        return os.path.basename(ruta)

# ═══════════════════════════════════════════════════════════════
# FLUJO INTERACTIVO
# ═══════════════════════════════════════════════════════════════

def confirmar_o_cambiar_modulo(modulo_actual: dict,
                                 modulos_disponibles: list) -> dict:
    """
    Muestra el módulo actual y pregunta si confirmar o cambiar.
    """
    print(f"\n  Módulo activo: {modulo_actual['nombre_display']}")
    print(f"  {modulo_actual.get('descripcion', '')}\n")

    if len(modulos_disponibles) == 1:
        return modulo_actual

    print("  [1] Continuar con este módulo")
    print("  [2] Cambiar de módulo")
    print()

    while True:
        try:
            op = int(input("  Tu elección: ").strip())
            if op == 1:
                return modulo_actual
            elif op == 2:
                return _menu_seleccionar_modulo(modulos_disponibles)
            print("  ⚠  Elige 1 o 2.")
        except ValueError:
            print("  ⚠  Ingresa un número.")

def _menu_seleccionar_modulo(modulos: list) -> dict:
    """Menú para elegir un módulo de la lista."""
    print("\n  Módulos disponibles:\n")
    for i, m in enumerate(modulos, 1):
        print(f"  [{i}] {m['nombre_display']}")
        print(f"      {m.get('descripcion', '')}")
    print()

    while True:
        try:
            op = int(input("  Tu elección: ").strip())
            if 1 <= op <= len(modulos):
                return modulos[op - 1]
            print(f"  ⚠  Elige entre 1 y {len(modulos)}.")
        except ValueError:
            print("  ⚠  Ingresa un número.")

def seleccionar_rubrica(modulo: dict, base_dir: str = None) -> str:
    """
    Muestra las rúbricas del módulo y devuelve la ruta de la elegida.
    Incluye opción [N] Nueva rúbrica con submenú descargar/cargar.

    Args:
        modulo:   dict del módulo activo
        base_dir: ruta raíz de ArgoSapiens (para guardar personalizadas)
    """
    if base_dir is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    while True:
        print(f"\n  Rúbricas disponibles para {modulo['nombre_display']}:\n")

        rubricas = listar_rubricas_modulo(modulo)

        for i, r in enumerate(rubricas, 1):
            marca = "  📋" if r["tipo"] == "default" else "  ✏️ "
            print(f"  [{i}]{marca} {r['nombre']}")

        opcion_nueva = len(rubricas) + 1
        print(f"\n  [{opcion_nueva}]  ➕ Nueva rúbrica personalizada\n")

        entrada = input("  Tu elección: ").strip()

        try:
            op = int(entrada)
        except ValueError:
            print("  ⚠  Ingresa un número.")
            continue

        if 1 <= op <= len(rubricas):
            return rubricas[op - 1]["ruta"]
        elif op == opcion_nueva:
            # Submenú Nueva rúbrica
            resultado = _submenu_nueva_rubrica(modulo, base_dir)
            if resultado:
                # Si se cargó una nueva, ofrecerla para selección inmediata
                return resultado
            # Si volvió sin cargar, regresar al menú de rúbricas
            continue
        else:
            print(f"  ⚠  Elige entre 1 y {opcion_nueva}.")


def _submenu_nueva_rubrica(modulo: dict, base_dir: str) -> str:
    """
    Submenú para crear una rúbrica personalizada.
    Devuelve la ruta de la rúbrica recién cargada (para uso inmediato)
    o "" si el usuario solo descargó plantilla o canceló.
    """
    from core import rubrica_personalizada as mod_rp

    while True:
        print("\n  ╭─────────────────────────────────────╮")
        print("  │      NUEVA RÚBRICA PERSONALIZADA    │")
        print("  ╰─────────────────────────────────────╯\n")
        print(f"  Módulo: {modulo['nombre_display']}\n")
        print("  [1] Descargar plantilla Word")
        print("      (te guiará para crear tu rúbrica desde cero)")
        print()
        print("  [2] Cargar plantilla completada")
        print("      (importa un Word que ya editaste con tu rúbrica)")
        print()
        print("  [3] Volver al menú anterior\n")

        op = input("  Tu elección: ").strip()

        if op == "1":
            mod_rp.descargar_plantilla(modulo)
            input("  Presiona Enter para continuar...")
        elif op == "2":
            ruta = mod_rp.cargar_plantilla(modulo, base_dir)
            if ruta:
                # Rúbrica cargada exitosamente — preguntar si usarla ya
                print("  ¿Usar esta rúbrica ahora para el análisis? (s/n): ", end="")
                resp = input().strip().lower()
                if resp == "s":
                    return ruta
                # Si no, volver al submenú para seguir trabajando
        elif op == "3":
            return ""
        else:
            print("  ⚠  Elige 1, 2 o 3.")

# ═══════════════════════════════════════════════════════════════
# RECOPILACIÓN DE CONTEXTO (preguntas del módulo)
# ═══════════════════════════════════════════════════════════════

def recopilar_contexto(modulo: dict, perfil: dict = None) -> dict:
    """
    Pide al usuario las preguntas de contexto definidas en el módulo.
    Si hay perfil, precarga la institución como sugerencia.
    """
    preguntas = modulo.get("preguntas_contexto", [])
    if not preguntas:
        return {}

    print(f"\n{'═'*56}")
    print(f"  CONTEXTO DEL ANÁLISIS — {modulo['nombre_display']}")
    print(f"{'═'*56}\n")

    datos = {}

    # Sugerencias del perfil
    sugerencias = {}
    if perfil:
        if perfil.get("institucion"):
            sugerencias["institucion"] = perfil["institucion"]

    for p in preguntas:
        campo       = p["campo"]
        pregunta    = p["pregunta"]
        obligatorio = p.get("obligatorio", False)
        sugerencia  = sugerencias.get(campo, "")

        marca = " *" if obligatorio else ""
        if sugerencia:
            prompt = f"  {pregunta}{marca} [{sugerencia}]: "
        elif obligatorio:
            prompt = f"  {pregunta}{marca}: "
        else:
            prompt = f"  {pregunta} [opcional, Enter para omitir]: "

        while True:
            respuesta = input(prompt).strip()
            if not respuesta and sugerencia:
                respuesta = sugerencia
            if respuesta or not obligatorio:
                datos[campo] = respuesta
                break
            print("  ⚠  Este campo es obligatorio.")

    return datos
