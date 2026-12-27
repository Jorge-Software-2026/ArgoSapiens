# -*- coding: utf-8 -*-
"""
snapshot.py — ArgoSapiens
═══════════════════════════════════════════════════════════════
Genera un archivo Markdown con la estructura completa del proyecto
y el contenido de todos los archivos de código y configuración.

Útil para compartir el estado actual del proyecto con Claude o
cualquier asistente, sin tener que subir archivos uno por uno.

USO:
  cd C:\\Users\\Jorge\\Desktop\\ArgoSapiens
  python snapshot.py

GENERA:
  proyecto_snapshot.md  (en la carpeta actual)

EXCLUYE AUTOMÁTICAMENTE:
  - Carpeta 'datos/' (videos, audios, frames, reportes)
  - Carpeta '__pycache__/'
  - Archivos .pyc
  - Logs
  - vendor/ y fonts/ (son archivos generados estáticos)
  - El propio archivo de snapshot
═══════════════════════════════════════════════════════════════
"""

import os
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent

# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ═══════════════════════════════════════════════════════════════

# Extensiones de archivo cuyo CONTENIDO incluiremos
EXTENSIONES_INCLUIR = {
    ".py",      # Python
    ".js",      # JavaScript (si hubiera)
    ".html",    # HTML
    ".css",     # CSS
    ".json",    # JSON (config, modulo.json, reportes pequeños)
    ".md",      # Markdown
    ".txt",     # Texto plano (rúbricas, prompts)
    ".yml",     # YAML
    ".yaml",
    ".toml",
    ".ini",
}

# Carpetas a EXCLUIR completamente (ni listar ni mostrar contenido)
CARPETAS_EXCLUIR = {
    "datos",            # Datos generados (videos, audios, frames, reportes)
    "__pycache__",      # Caché de Python
    ".git",             # Git
    ".vscode",          # VS Code
    ".idea",            # PyCharm
    "node_modules",     # Por si acaso
    "vendor",           # Archivos estáticos descargados (Tailwind, Alpine)
    "fonts",            # Fuentes locales
    "_sesiones_web",    # Sesiones temporales de la web
    "_uploads",         # Videos subidos
}

# Archivos individuales a EXCLUIR
ARCHIVOS_EXCLUIR = {
    "snapshot.py",
    "proyecto_snapshot.md",
    "_whisper_subproc.py",  # Se regenera automáticamente
    ".gitignore",
    ".env",
}

# Tamaño máximo de archivo a incluir (en KB)
# Si un archivo es más grande, solo se nota su existencia
TAM_MAX_KB = 200


# ═══════════════════════════════════════════════════════════════
# FUNCIONES
# ═══════════════════════════════════════════════════════════════

def listar_arbol(base: Path, prefijo: str = "") -> list:
    """
    Genera una lista de líneas que representan el árbol del proyecto.
    Excluye las carpetas y archivos definidos arriba.
    """
    lineas = []

    try:
        items = sorted(base.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except PermissionError:
        return [prefijo + "  [Sin permisos]"]

    # Filtrar elementos a mostrar
    items_visibles = []
    for item in items:
        if item.is_dir() and item.name in CARPETAS_EXCLUIR:
            continue
        if item.is_file() and item.name in ARCHIVOS_EXCLUIR:
            continue
        items_visibles.append(item)

    for i, item in enumerate(items_visibles):
        es_ultimo = (i == len(items_visibles) - 1)
        rama = "└── " if es_ultimo else "├── "
        lineas.append(prefijo + rama + item.name + ("/" if item.is_dir() else ""))

        if item.is_dir():
            extension = "    " if es_ultimo else "│   "
            lineas.extend(listar_arbol(item, prefijo + extension))

    return lineas


def recolectar_archivos(base: Path) -> list:
    """
    Recopila todas las rutas de archivos cuyo contenido se va a incluir.
    Devuelve una lista de Path ordenada.
    """
    archivos = []

    for raiz, dirs, ficheros in os.walk(base):
        # Excluir carpetas (modificando dirs en sitio)
        dirs[:] = [d for d in dirs if d not in CARPETAS_EXCLUIR]

        for f in ficheros:
            if f in ARCHIVOS_EXCLUIR:
                continue

            ruta = Path(raiz) / f
            ext = ruta.suffix.lower()

            if ext not in EXTENSIONES_INCLUIR:
                continue

            archivos.append(ruta)

    return sorted(archivos)


def leer_archivo_seguro(ruta: Path) -> tuple:
    """
    Lee un archivo de forma segura, manejando errores de encoding.
    Devuelve (contenido, tamaño_kb, error).
    """
    try:
        tam_bytes = ruta.stat().st_size
        tam_kb = tam_bytes / 1024

        if tam_kb > TAM_MAX_KB:
            return None, tam_kb, f"Archivo muy grande ({tam_kb:.1f} KB)"

        with open(ruta, "r", encoding="utf-8", errors="replace") as f:
            contenido = f.read()
        return contenido, tam_kb, None
    except Exception as e:
        return None, 0, str(e)


def lenguaje_markdown(ruta: Path) -> str:
    """Devuelve el identificador de lenguaje para los bloques de código."""
    ext = ruta.suffix.lower()
    mapa = {
        ".py":   "python",
        ".js":   "javascript",
        ".html": "html",
        ".css":  "css",
        ".json": "json",
        ".md":   "markdown",
        ".txt":  "text",
        ".yml":  "yaml",
        ".yaml": "yaml",
        ".toml": "toml",
        ".ini":  "ini",
    }
    return mapa.get(ext, "")


# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    print("\n  Generando snapshot del proyecto...")
    print(f"  Carpeta base: {BASE_DIR}\n")

    salida = BASE_DIR / "proyecto_snapshot.md"

    # Recolectar info
    arbol  = listar_arbol(BASE_DIR)
    archivos = recolectar_archivos(BASE_DIR)

    # Generar el markdown
    with open(salida, "w", encoding="utf-8") as f:
        # Encabezado
        f.write(f"# ArgoSapiens — Snapshot del proyecto\n\n")
        f.write(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"Carpeta base: `{BASE_DIR}`\n\n")
        f.write(f"---\n\n")

        # Árbol
        f.write(f"## Estructura del proyecto\n\n")
        f.write("```\n")
        f.write(BASE_DIR.name + "/\n")
        for linea in arbol:
            f.write(linea + "\n")
        f.write("```\n\n")
        f.write(f"---\n\n")

        # Archivos
        f.write(f"## Contenido de archivos\n\n")
        f.write(f"Total: {len(archivos)} archivos\n\n")

        for ruta in archivos:
            ruta_relativa = ruta.relative_to(BASE_DIR)
            f.write(f"### `{ruta_relativa}`\n\n")

            contenido, tam_kb, error = leer_archivo_seguro(ruta)

            if error:
                f.write(f"_{error}_\n\n")
                continue

            lang = lenguaje_markdown(ruta)
            f.write(f"```{lang}\n")
            f.write(contenido)
            if not contenido.endswith("\n"):
                f.write("\n")
            f.write("```\n\n")

        f.write(f"---\n\n")
        f.write(f"Fin del snapshot. {len(archivos)} archivos · "
                f"{sum(r.stat().st_size for r in archivos) // 1024} KB total.\n")

    # Resumen en consola
    tam_total = salida.stat().st_size / 1024
    print(f"  ✓ Archivo generado: {salida.name}")
    print(f"  ✓ {len(archivos)} archivos incluidos")
    print(f"  ✓ Tamaño: {tam_total:.1f} KB")
    print(f"\n  Ubicación completa:")
    print(f"    {salida}\n")


if __name__ == "__main__":
    main()
