# -*- coding: utf-8 -*-
"""
perfiles.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Gestión de perfiles de usuario (docentes, profesionales, oradores).

Cada perfil guarda:
  - Nombre completo
  - Institución
  - Módulo preferido (id)
  - Última rúbrica usada (opcional)
  - Fecha de creación y última modificación

Estructura de archivos:
  config/perfiles/<nombre_limpio>.json
═══════════════════════════════════════════════════════════════
"""

import os
import json
from datetime import datetime


# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ═══════════════════════════════════════════════════════════════

CARPETA_PERFILES = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "config", "perfiles")
)


# ═══════════════════════════════════════════════════════════════
# OPERACIONES BÁSICAS
# ═══════════════════════════════════════════════════════════════

def listar_perfiles() -> list:
    """
    Devuelve la lista de perfiles guardados, ordenados por
    fecha de uso más reciente primero.
    """
    if not os.path.exists(CARPETA_PERFILES):
        return []

    perfiles = []
    for archivo in os.listdir(CARPETA_PERFILES):
        if archivo.endswith(".json"):
            ruta = os.path.join(CARPETA_PERFILES, archivo)
            try:
                with open(ruta, "r", encoding="utf-8") as f:
                    perfil = json.load(f)
                perfil["_archivo"] = archivo
                perfiles.append(perfil)
            except (json.JSONDecodeError, OSError):
                pass

    # Ordenar por fecha de última modificación
    perfiles.sort(
        key=lambda p: p.get("ultima_modificacion", ""),
        reverse=True
    )
    return perfiles


def cargar_perfil(nombre_archivo: str) -> dict:
    """Carga un perfil específico por su nombre de archivo."""
    ruta = os.path.join(CARPETA_PERFILES, nombre_archivo)
    if not os.path.exists(ruta):
        raise FileNotFoundError(f"Perfil no encontrado: {nombre_archivo}")
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def guardar_perfil(perfil: dict) -> str:
    """
    Guarda un perfil. Si es nuevo, crea el archivo.
    Si ya existe, lo actualiza.
    Devuelve el nombre del archivo.
    """
    os.makedirs(CARPETA_PERFILES, exist_ok=True)

    nombre_limpio = _limpiar_nombre(perfil["nombre"])
    archivo = f"{nombre_limpio}.json"
    ruta = os.path.join(CARPETA_PERFILES, archivo)

    perfil["ultima_modificacion"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if "fecha_creacion" not in perfil:
        perfil["fecha_creacion"] = perfil["ultima_modificacion"]

    # Quitar campos internos antes de guardar
    perfil_a_guardar = {k: v for k, v in perfil.items() if not k.startswith("_")}

    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(perfil_a_guardar, f, ensure_ascii=False, indent=2)

    return archivo


def actualizar_modulo_perfil(perfil: dict, nuevo_modulo: str) -> dict:
    """Cambia el módulo preferido del perfil y lo guarda."""
    perfil["modulo_preferido"] = nuevo_modulo
    guardar_perfil(perfil)
    return perfil


def actualizar_rubrica_perfil(perfil: dict, nombre_rubrica: str) -> dict:
    """Actualiza la última rúbrica usada y guarda."""
    perfil["ultima_rubrica"] = nombre_rubrica
    guardar_perfil(perfil)
    return perfil


# ═══════════════════════════════════════════════════════════════
# FLUJO INTERACTIVO
# ═══════════════════════════════════════════════════════════════

def seleccionar_perfil(modulos_disponibles: list) -> dict:
    """
    Flujo interactivo para elegir o crear un perfil.
    Devuelve el perfil seleccionado.

    modulos_disponibles: lista de dicts con 'id' y 'nombre_display'
    """
    _sep("PERFIL DE USUARIO")

    perfiles = listar_perfiles()

    if not perfiles:
        print("  No hay perfiles guardados. Vamos a crear uno nuevo.\n")
        return crear_nuevo_perfil(modulos_disponibles)

    # Mostrar perfiles existentes
    print(f"  Perfiles guardados ({len(perfiles)}):\n")
    for i, p in enumerate(perfiles, 1):
        nombre   = p.get("nombre", "?")
        modulo   = _nombre_modulo(p.get("modulo_preferido", ""), modulos_disponibles)
        ultima   = p.get("ultima_modificacion", "")[:10]
        print(f"  [{i}] {nombre}")
        print(f"      Módulo: {modulo}  |  Último uso: {ultima}")

    print(f"\n  [{len(perfiles)+1}] Crear nuevo perfil")
    print()

    while True:
        try:
            op = int(input("  Tu elección: ").strip())
            if 1 <= op <= len(perfiles):
                perfil = perfiles[op - 1]
                print(f"\n  ✓ Perfil cargado: {perfil['nombre']}")
                return perfil
            elif op == len(perfiles) + 1:
                return crear_nuevo_perfil(modulos_disponibles)
            print(f"  ⚠  Elige entre 1 y {len(perfiles)+1}.")
        except ValueError:
            print("  ⚠  Ingresa un número.")


def crear_nuevo_perfil(modulos_disponibles: list) -> dict:
    """Crea un perfil nuevo desde cero."""
    _sep("CREAR NUEVO PERFIL")

    print("  Vamos a configurar tu perfil de usuario.")
    print("  Estos datos se recordarán para futuras sesiones.\n")

    # Nombre
    while True:
        nombre = input("  Nombre completo: ").strip()
        if nombre:
            break
        print("  ⚠  El nombre es obligatorio.")

    # Institución
    institucion = input("  Institución (opcional): ").strip()

    # Módulo preferido
    print("\n  Selecciona tu módulo principal de trabajo:")
    print("  (Podrás cambiar entre módulos en cualquier momento)\n")
    for i, m in enumerate(modulos_disponibles, 1):
        print(f"  [{i}] {m['nombre_display']}")
        print(f"      {m.get('descripcion', '')}")
    print()

    while True:
        try:
            op = int(input("  Tu elección: ").strip())
            if 1 <= op <= len(modulos_disponibles):
                modulo_id = modulos_disponibles[op - 1]["id"]
                break
            print(f"  ⚠  Elige entre 1 y {len(modulos_disponibles)}.")
        except ValueError:
            print("  ⚠  Ingresa un número.")

    # Crear perfil
    perfil = {
        "nombre":           nombre,
        "institucion":      institucion,
        "modulo_preferido": modulo_id,
        "ultima_rubrica":   "",
    }

    archivo = guardar_perfil(perfil)
    perfil["_archivo"] = archivo

    print(f"\n  ✓ Perfil creado: {nombre}")
    return perfil


def menu_cambiar_perfil(perfil_actual: dict,
                         modulos_disponibles: list) -> dict:
    """
    Menú para cambiar a otro perfil sin reiniciar el programa.
    Devuelve el nuevo perfil (o el actual si cancela).
    """
    print("\n  Perfil actual: " + perfil_actual.get("nombre", "?"))
    print("  ¿Cambiar a otro perfil?\n")

    nuevo = seleccionar_perfil(modulos_disponibles)
    return nuevo


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _limpiar_nombre(nombre: str) -> str:
    """Convierte el nombre en algo válido para nombre de archivo."""
    import re
    nombre = nombre.lower().strip()
    # Reemplazar caracteres no válidos
    nombre = re.sub(r'[áàä]', 'a', nombre)
    nombre = re.sub(r'[éèë]', 'e', nombre)
    nombre = re.sub(r'[íìï]', 'i', nombre)
    nombre = re.sub(r'[óòö]', 'o', nombre)
    nombre = re.sub(r'[úùü]', 'u', nombre)
    nombre = re.sub(r'ñ', 'n', nombre)
    nombre = re.sub(r'[^a-z0-9]+', '_', nombre)
    nombre = nombre.strip('_')
    return nombre


def _nombre_modulo(modulo_id: str, modulos_disponibles: list) -> str:
    """Convierte un ID de módulo en su nombre legible."""
    for m in modulos_disponibles:
        if m.get("id") == modulo_id:
            return m.get("nombre_display", modulo_id)
    return modulo_id or "(no definido)"


def _sep(titulo: str = ""):
    print(f"\n{'═'*56}")
    if titulo:
        print(f"  {titulo}")
        print(f"{'═'*56}")
