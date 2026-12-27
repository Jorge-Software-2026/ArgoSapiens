# ArgoSapiens — Snapshot del proyecto

Generado: 2026-06-19 08:38:18

Carpeta base: `C:\Users\Jorge\Desktop\ArgoSapiens`

---

## Estructura del proyecto

```
ArgoSapiens/
├── config/
│   └── perfiles/
│       ├── juan_perez.json
│       └── juana_lopez_lopez.json
├── core/
│   ├── __init__.py
│   ├── audio.py
│   ├── energia.py
│   ├── evaluacion.py
│   ├── frames.py
│   ├── generador_rubrica.py
│   ├── hardware.py
│   ├── modulos.py
│   ├── niveles.py
│   ├── pdf.py
│   ├── perfiles.py
│   ├── rag.py
│   ├── raw.py
│   ├── rubrica_personalizada.py
│   ├── sesion.py
│   └── sintesis.py
├── instrumentos/
│   ├── _rubricas_generales/
│   │   ├── atencion_servicio.txt
│   │   ├── comunicacion_interpersonal.txt
│   │   ├── demostracion_tecnica.txt
│   │   ├── liderazgo_facilitacion.txt
│   │   ├── plantilla_base.txt
│   │   └── presentaciones_exposiciones.txt
│   ├── entrevista_clinica/
│   │   ├── modulo.json
│   │   ├── plantilla.docx
│   │   └── rubrica.txt
│   ├── libre/
│   │   ├── personalizadas/
│   │   │   ├── Entrevista_Asistente_de_fiscalía_Zoom.txt
│   │   │   ├── Evaluación_de_documentales_socio-culturales.txt
│   │   │   └── Video_ensayo_de_obras_literarias-cinematográficas.txt
│   │   └── modulo.json
│   ├── observacion_clase/
│   │   ├── modulo.json
│   │   ├── plantilla.docx
│   │   └── rubrica.txt
│   └── oratoria/
│       ├── modulo.json
│       ├── plantilla.docx
│       └── rubrica.txt
├── web/
│   └── index.html
├── ArgoSapiens.bat
├── cargar_rubrica.py
├── main.py
├── plantilla_rubrica.docx
├── python
├── runner.py
├── server.py
├── test_gemma.py
└── transcribir_cmd.py
```

---

## Contenido de archivos

Total: 41 archivos

### `cargar_rubrica.py`

```python
# -*- coding: utf-8 -*-
"""
cargar_rubrica.py — ArgoSapiens
═══════════════════════════════════════════════════════════════
Convierte una rúbrica en Word (.docx) al formato estructurado
que ArgoSapiens entiende (rubrica.txt).

USO desde Anaconda Prompt:
  conda activate qwen_video
  cd C:\\Users\\Jorge\\Desktop\\ArgoSapiens
  python cargar_rubrica.py "ruta\\al\\tu_rubrica.docx"

O sin argumento (te pedirá la ruta):
  python cargar_rubrica.py

El script:
  1. Lee el Word del usuario
  2. Extrae el texto manteniendo la estructura
  3. Valida que tenga: título, áreas, ítems, niveles
  4. Si todo está bien, lo guarda como instrumento personalizado
     en: instrumentos/<nombre_personalizado>/rubrica.txt
═══════════════════════════════════════════════════════════════
"""

import os
import re
import sys
import shutil
from datetime import datetime


# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ═══════════════════════════════════════════════════════════════

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# ═══════════════════════════════════════════════════════════════
# LECTURA DEL WORD
# ═══════════════════════════════════════════════════════════════

def leer_docx(ruta: str) -> str:
    """
    Lee un .docx y devuelve su contenido como texto plano.
    Mantiene saltos de línea entre párrafos.
    """
    try:
        from docx import Document
    except ImportError:
        print("\n  ✗ Falta la librería python-docx.")
        print("  Instálala con: pip install python-docx\n")
        sys.exit(1)

    if not os.path.exists(ruta):
        raise FileNotFoundError(f"No se encontró el archivo: {ruta}")

    doc = Document(ruta)
    lineas = []
    for p in doc.paragraphs:
        texto = p.text.strip()
        if texto:
            lineas.append(texto)
        else:
            # Mantener una línea en blanco para separar bloques
            if lineas and lineas[-1] != "":
                lineas.append("")
    return "\n".join(lineas)


# ═══════════════════════════════════════════════════════════════
# VALIDACIÓN
# ═══════════════════════════════════════════════════════════════

def validar_rubrica(texto: str) -> tuple[bool, list]:
    """
    Valida que el texto extraído tenga la estructura mínima.
    Devuelve (es_valida, lista_de_advertencias).
    """
    advertencias = []
    errores      = []

    # 1. Título
    if not re.search(r"RÚBRICA:\s*(.+)", texto):
        errores.append(
            "No se encontró el título. Debe empezar con 'RÚBRICA: ...'"
        )

    # 2. Áreas
    areas = re.findall(r"ÁREA\s+(\d+):\s*(.+)", texto)
    if not areas:
        errores.append("No se encontró ninguna ÁREA.")
    elif len(areas) < 2:
        advertencias.append(
            "Solo se encontró 1 área. Se recomienda al menos 2 áreas."
        )
    elif len(areas) > 7:
        advertencias.append(
            f"Se encontraron {len(areas)} áreas. Más de 7 puede dificultar "
            f"la visualización."
        )

    # 3. Descripciones de áreas
    for num_area, _ in areas:
        patron_desc = (
            r"ÁREA\s+" + num_area +
            r":\s*.+?\n+DESCRIPCIÓN:\s*.+"
        )
        if not re.search(patron_desc, texto, re.DOTALL):
            errores.append(
                f"Falta DESCRIPCIÓN para el ÁREA {num_area}."
            )

    # 4. Ítems
    items = re.findall(r"ITEM\s+(\d+)\.(\d+):\s*(.+)", texto)
    if not items:
        errores.append("No se encontró ningún ITEM.")

    # Agrupar ítems por área
    items_por_area = {}
    for area_num, item_num, _ in items:
        items_por_area.setdefault(area_num, []).append(item_num)

    for area_num, items_list in items_por_area.items():
        if len(items_list) < 2:
            advertencias.append(
                f"Área {area_num} tiene solo {len(items_list)} ítem. "
                f"Se recomienda al menos 2."
            )
        elif len(items_list) > 6:
            advertencias.append(
                f"Área {area_num} tiene {len(items_list)} ítems. "
                f"Más de 6 puede complicar la evaluación."
            )

    # Verificar que cada área tenga al menos un ítem
    for num_area, _ in areas:
        if num_area not in items_por_area:
            errores.append(f"El ÁREA {num_area} no tiene ítems.")

    # 5. Descripciones de ítems
    for area_num, item_num, _ in items:
        patron_desc = (
            r"ITEM\s+" + area_num + r"\." + item_num +
            r":\s*.+?\n+DESCRIPCIÓN:\s*.+"
        )
        if not re.search(patron_desc, texto, re.DOTALL):
            errores.append(
                f"Falta DESCRIPCIÓN para el ITEM {area_num}.{item_num}."
            )

    # 6. Niveles por ítem
    for area_num, item_num, _ in items:
        clave_item = f"{area_num}.{item_num}"
        # Buscar la sección de niveles para este ítem
        patron_bloque = (
            r"───\s*ITEM\s+" + re.escape(clave_item) +
            r":\s*.+?(?=───\s*ITEM|\Z)"
        )
        m = re.search(patron_bloque, texto, re.DOTALL)
        if not m:
            errores.append(
                f"No se encontró el bloque de niveles para "
                f"ITEM {clave_item}. Debe empezar con "
                f"'── ITEM {clave_item}: ...'."
            )
            continue

        bloque = m.group(0)
        niveles = re.findall(
            r"NIVEL\s+(\d+)\s*\(([^)]+)\):\s*(.+)",
            bloque
        )
        nums = sorted(set(int(n[0]) for n in niveles))

        if len(nums) < 4:
            errores.append(
                f"ITEM {clave_item}: faltan niveles. "
                f"Encontrados: {nums}. Se requieren 1, 2, 3 y 4."
            )
        elif nums != [1, 2, 3, 4]:
            errores.append(
                f"ITEM {clave_item}: los niveles deben numerarse "
                f"exactamente 1, 2, 3, 4. Encontrados: {nums}."
            )

    return (len(errores) == 0), errores + ["[ADVERTENCIA] " + a for a in advertencias]


# ═══════════════════════════════════════════════════════════════
# NORMALIZACIÓN DEL TEXTO
# ═══════════════════════════════════════════════════════════════

def normalizar_texto(texto: str) -> str:
    """
    Limpia el texto extraído del Word para asegurar el formato.
    - Elimina espacios extra
    - Asegura saltos de línea consistentes
    - Mantiene la estructura
    """
    lineas = []
    for linea in texto.split("\n"):
        l = linea.strip()
        if l:
            lineas.append(l)
        else:
            if lineas and lineas[-1] != "":
                lineas.append("")
    return "\n".join(lineas).strip() + "\n"


# ═══════════════════════════════════════════════════════════════
# GUARDADO
# ═══════════════════════════════════════════════════════════════

def guardar_rubrica(texto: str, nombre_instrumento: str,
                     ruta_origen: str) -> str:
    """
    Guarda la rúbrica como un instrumento personalizado.
    Devuelve la ruta donde se guardó.
    """
    carpeta_instr = os.path.join(BASE_DIR, "instrumentos", nombre_instrumento)
    os.makedirs(carpeta_instr, exist_ok=True)

    ruta_destino = os.path.join(carpeta_instr, "rubrica.txt")

    # Si ya existe, hacer respaldo
    if os.path.exists(ruta_destino):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = os.path.join(carpeta_instr, f"rubrica_backup_{timestamp}.txt")
        shutil.copy2(ruta_destino, backup)
        print(f"  ⚠  Rúbrica anterior respaldada en: {os.path.basename(backup)}")

    # Guardar nueva rúbrica
    with open(ruta_destino, "w", encoding="utf-8") as f:
        f.write(texto)

    # Guardar también el .docx original para referencia
    nombre_archivo = os.path.basename(ruta_origen)
    backup_docx = os.path.join(carpeta_instr, f"original_{nombre_archivo}")
    try:
        shutil.copy2(ruta_origen, backup_docx)
    except Exception:
        pass

    return ruta_destino


# ═══════════════════════════════════════════════════════════════
# RESUMEN
# ═══════════════════════════════════════════════════════════════

def mostrar_resumen(texto: str):
    """Muestra un resumen de lo que se cargó."""
    m_titulo = re.search(r"RÚBRICA:\s*(.+)", texto)
    titulo = m_titulo.group(1).strip() if m_titulo else "(sin título)"

    areas = re.findall(r"ÁREA\s+(\d+):\s*(.+)", texto)
    items = re.findall(r"ITEM\s+(\d+)\.(\d+):", texto)

    print("\n  ── Resumen de la rúbrica cargada ──")
    print(f"  Título: {titulo}")
    print(f"  Áreas:  {len(areas)}")
    print(f"  Ítems:  {len(items)}")
    print()

    items_por_area = {}
    for a, i in items:
        items_por_area.setdefault(a, []).append(i)

    for num_area, nombre_area in areas:
        n = len(items_por_area.get(num_area, []))
        print(f"     Área {num_area}: {nombre_area.strip()} ({n} ítems)")
    print()


# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    print("\n╔══════════════════════════════════════════════════════╗")
    print("║       ARGOSAPIENS — Cargar rúbrica personalizada     ║")
    print("╚══════════════════════════════════════════════════════╝\n")

    # Obtener ruta del Word
    if len(sys.argv) > 1:
        ruta_docx = sys.argv[1]
    else:
        ruta_docx = input(
            "  Arrastra aquí tu archivo .docx (o escribe la ruta completa):\n  → "
        ).strip().strip('"').strip("'")

    if not ruta_docx:
        print("\n  ✗ No se proporcionó ninguna ruta.\n")
        return

    if not os.path.exists(ruta_docx):
        print(f"\n  ✗ No se encontró el archivo: {ruta_docx}\n")
        return

    if not ruta_docx.lower().endswith(".docx"):
        print("\n  ✗ El archivo debe ser .docx (Word).\n")
        return

    print(f"  Leyendo: {os.path.basename(ruta_docx)}")

    # Leer Word
    try:
        texto = leer_docx(ruta_docx)
    except Exception as e:
        print(f"\n  ✗ Error al leer el Word: {e}\n")
        return

    # Normalizar
    texto = normalizar_texto(texto)

    # Validar
    print("  Validando estructura...\n")
    valida, mensajes = validar_rubrica(texto)

    if mensajes:
        for m in mensajes:
            if m.startswith("[ADVERTENCIA]"):
                print(f"  ⚠  {m[14:]}")
            else:
                print(f"  ✗  {m}")
        print()

    if not valida:
        print("  La rúbrica tiene errores que deben corregirse.")
        print("  Edita tu Word y vuelve a ejecutar este script.\n")
        return

    print("  ✓ Estructura válida.")

    # Mostrar resumen
    mostrar_resumen(texto)

    # Pedir nombre del instrumento
    print("  ¿Con qué nombre quieres guardar esta rúbrica?")
    print("  (Se guardará en: instrumentos/<nombre>/rubrica.txt)\n")
    nombre = input(
        "  Nombre del instrumento "
        "(sin espacios, ej: 'mi_rubrica_oratoria'): "
    ).strip()

    if not nombre:
        print("\n  ✗ Se requiere un nombre.\n")
        return

    # Limpiar caracteres no válidos para nombre de carpeta
    nombre = re.sub(r'[\\/:*?"<>|\s]+', '_', nombre).strip("_")

    # Confirmar
    carpeta_dest = os.path.join(BASE_DIR, "instrumentos", nombre)
    if os.path.exists(carpeta_dest):
        print(f"\n  ⚠  Ya existe un instrumento llamado '{nombre}'.")
        resp = input("  ¿Sobrescribir? (s/n): ").strip().lower()
        if resp != "s":
            print("\n  Operación cancelada.\n")
            return

    # Guardar
    ruta_destino = guardar_rubrica(texto, nombre, ruta_docx)

    print("\n  ╔══════════════════════════════════════════════════════╗")
    print("  ║              RÚBRICA CARGADA CON ÉXITO               ║")
    print("  ╚══════════════════════════════════════════════════════╝")
    print(f"\n  Instrumento: {nombre}")
    print(f"  Ubicación:   {ruta_destino}")
    print("\n  Para usarla en main.py, cambia:")
    print(f"     INSTRUMENTO = \"{nombre}\"")
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Operación cancelada por el usuario.\n")
    except Exception as e:
        print(f"\n  ✗ Error inesperado: {e}\n")
```

### `config\perfiles\juan_perez.json`

```json
{
  "nombre": "Juan Pérez",
  "institucion": "Tec Mty",
  "modulo_preferido": "libre",
  "ultima_rubrica": "",
  "ultima_modificacion": "2026-06-17 07:58:17",
  "fecha_creacion": "2026-05-16 09:44:25"
}
```

### `config\perfiles\juana_lopez_lopez.json`

```json
{
  "nombre": "Juana López López",
  "institucion": "20 de Noviembre",
  "modulo_preferido": "oratoria",
  "ultima_rubrica": "rubrica.txt",
  "ultima_modificacion": "2026-05-15 09:59:36",
  "fecha_creacion": "2026-05-15 09:00:02"
}
```

### `core\__init__.py`

```python
# -*- coding: utf-8 -*-

```

### `core\audio.py`

```python
# -*- coding: utf-8 -*-
"""
audio.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Fase 1 — Extracción de audio y transcripción
═══════════════════════════════════════════════════════════════
Responsabilidades:
  - Extraer audio del video con ffmpeg (sin IA)
  - Transcribir con Whisper en GPU
  - Guardar transcripción indexada por tiempo en audio_index.txt
  - Eliminar Whisper de VRAM al terminar
  - Eliminar archivo WAV temporal

Sin Gemma — la GPU queda libre al terminar este módulo.
═══════════════════════════════════════════════════════════════
"""

import os
import re
import gc
import subprocess


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def ejecutar(datos: dict, rutas: dict):
    """
    Punto de entrada llamado por main.py.
    Orquesta la extracción y transcripción de audio.
    """
    _sep("FASE 1 — Extracción de audio y transcripción")

    video_path  = datos["video_path"]
    audio_wav   = rutas["audio_wav"]
    audio_index = rutas["audio_index"]

    # Si ya existe el audio_index, preguntar si regenerar
    if os.path.exists(audio_index):
        print(f"  ⚠  Ya existe: {os.path.basename(audio_index)}")
        resp = input("     ¿Regenerar? (s/n): ").strip().lower()
        if resp != "s":
            print("     Usando transcripción existente.\n")
            n = _contar_segmentos(audio_index)
            print(f"  ✓ {n} segmentos de audio disponibles.\n")
            return
        # Eliminar el existente para regenerar
        os.remove(audio_index)

    # Paso 1a — Extraer audio con ffmpeg
    exito = _extraer_audio(video_path, audio_wav)
    if not exito:
        print("  ⚠  Continuando sin audio — el análisis visual seguirá adelante.\n")
        return

    # Paso 1b — Transcribir con Whisper en GPU
    print("  ⚠  IMPORTANTE: Si el kernel colapsa aquí,")
    print("     usa transcribir.py (script independiente)")
    print("     antes de correr main.py.\n")
    _transcribir_audio(audio_wav, audio_index, datos)

    # Paso 1c — Verificar resultado
    if os.path.exists(audio_index):
        n = _contar_segmentos(audio_index)
        print(f"\n  ✓ Fase 1 completada: {n} segmentos transcritos.")
        print(f"  ✓ Guardado en: {os.path.basename(audio_index)}")
        print("  ✓ Whisper eliminado de VRAM — GPU lista para Gemma.\n")
    else:
        print("  ⚠  No se generó el archivo de transcripción.\n")


# ═══════════════════════════════════════════════════════════════
# PASO 1a — EXTRACCIÓN DE AUDIO
# ═══════════════════════════════════════════════════════════════

def _extraer_audio(video_path: str, audio_wav: str) -> bool:
    """
    Extrae el audio del video a un archivo WAV temporal usando ffmpeg.
    Devuelve True si el archivo fue creado correctamente.
    """
    print("  Paso 1a — Extrayendo audio con ffmpeg...")

    # Asegurar que la carpeta temporal existe
    os.makedirs(os.path.dirname(audio_wav), exist_ok=True)

    # Eliminar WAV anterior si existe
    if os.path.exists(audio_wav):
        os.remove(audio_wav)

    resultado = subprocess.run(
        f'ffmpeg -i "{video_path}" -vn -acodec pcm_s16le '
        f'-ar 16000 -ac 1 "{audio_wav}" -y',
        shell=True,
        capture_output=True
    )

    if not os.path.exists(audio_wav):
        print("  ✗ ffmpeg no pudo extraer el audio.")
        print("    Verifica que ffmpeg está instalado: ejecuta 'ffmpeg -version' en Anaconda Prompt.")
        return False

    size_mb = os.path.getsize(audio_wav) / (1024 * 1024)
    print(f"     ✓ Audio extraído: {size_mb:.1f} MB\n")
    return True


# ═══════════════════════════════════════════════════════════════
# PASO 1b — TRANSCRIPCIÓN CON WHISPER
# ═══════════════════════════════════════════════════════════════

def _transcribir_audio(audio_wav: str, audio_index: str, datos: dict):
    """
    Transcribe el audio con Whisper medium en GPU.
    Guarda el resultado en audio_index.txt con formato [Xs-Ys] texto.
    Elimina Whisper de VRAM y el WAV temporal al terminar.
    """
    print("  Paso 1b — Transcribiendo con Whisper (GPU)...")
    print("  Nota: Gemma no debe estar en VRAM. Si hay problemas,")
    print("  reinicia Spyder y ejecuta solo la Fase 1 primero.\n")

    try:
        from faster_whisper import WhisperModel

        # Cargar Whisper en GPU
        modelo_whisper = WhisperModel("medium", device="cuda", compute_type="float16")

        # Transcribir — task="translate" convierte cualquier idioma a inglés
        # Cambiar a task="transcribe" si se quiere el idioma original
        segmentos, info = modelo_whisper.transcribe(audio_wav, task="translate")

        # Encabezado del archivo de índice
        nombre_video = os.path.basename(datos.get("video_path", "video"))
        docente      = datos.get("nombre_docente", "")
        materia      = datos.get("materia", "")
        tema         = datos.get("tema_clase", "")
        descripcion  = datos.get("descripcion_clase", "")

        with open(audio_index, "w", encoding="utf-8") as f:
            f.write("ÍNDICE DE AUDIO — ArgoSapiens\n")
            f.write(f"Video:    {nombre_video}\n")
            f.write(f"Docente:  {docente}\n")
            f.write(f"Materia:  {materia}")
            if tema:
                f.write(f" — Tema: {tema}")
            f.write("\n")
            if descripcion:
                f.write(f"Contexto: {descripcion}\n")
            f.write("\n")

            count = 0
            for seg in segmentos:
                f.write(f"[{seg.start:.1f}s-{seg.end:.1f}s] {seg.text.strip()}\n")
                count += 1

        # Eliminar Whisper de GPU completamente
        del modelo_whisper
        gc.collect()

        try:
            import torch
            torch.cuda.empty_cache()
            print("     ✓ Caché CUDA liberada.")
        except ImportError:
            pass

    except Exception as e:
        print(f"  ✗ Error en Whisper: {e}")
        print("    El análisis puede continuar sin transcripción de audio.")

    finally:
        # Siempre eliminar el WAV temporal, haya error o no
        if os.path.exists(audio_wav):
            os.remove(audio_wav)
            print("     ✓ Archivo WAV temporal eliminado.")


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN DE LECTURA — usada por otros módulos
# ═══════════════════════════════════════════════════════════════

def leer_audio_index(audio_index: str) -> list:
    """
    Lee el archivo audio_index.txt y devuelve una lista de segmentos.
    Cada segmento es un dict con: start, end, text.

    Usado por raw.py para obtener el contexto de audio por bloque.
    """
    if not os.path.exists(audio_index):
        return []

    patron = re.compile(r'\[(\d+\.?\d*)s-(\d+\.?\d*)s\]\s*(.*)')
    segmentos = []

    with open(audio_index, "r", encoding="utf-8") as f:
        for linea in f:
            m = patron.match(linea.strip())
            if m:
                segmentos.append({
                    "start": float(m.group(1)),
                    "end":   float(m.group(2)),
                    "text":  m.group(3)
                })

    return segmentos


# ═══════════════════════════════════════════════════════════════
# UTILIDADES INTERNAS
# ═══════════════════════════════════════════════════════════════

def _contar_segmentos(audio_index: str) -> int:
    """Cuenta cuántos segmentos tiene el archivo de índice."""
    if not os.path.exists(audio_index):
        return 0
    patron = re.compile(r'\[\d+\.?\d*s-\d+\.?\d*s\]')
    count = 0
    with open(audio_index, "r", encoding="utf-8") as f:
        for linea in f:
            if patron.match(linea.strip()):
                count += 1
    return count


def _sep(titulo: str = ""):
    print(f"\n{'═' * 56}")
    if titulo:
        print(f"  {titulo}")
        print(f"{'═' * 56}")
```

### `core\energia.py`

```python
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
```

### `core\evaluacion.py`

```python
# -*- coding: utf-8 -*-
"""
evaluacion.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Fase 4 — Evaluación ÍTEM POR ÍTEM usando el Raw
═══════════════════════════════════════════════════════════════
Cambios respecto a versiones anteriores:
  - Una llamada por ítem (más confiable que por área completa)
  - Usa el Raw directamente (no la síntesis legacy)
  - Guarda respuesta cruda del modelo en evaluacion_debug.log
  - Valida formato antes de parsear; reintenta hasta MAX_REINTENTOS si falla
  - Reporte se actualiza en tiempo real (visible mientras corre)

Flujo:
  1. Lee Raw Log y lo divide en 3 secciones según los cortes
  2. Para cada ítem (20 ítems × ~10s = ~3-4 min total):
     - Construye prompt con el ítem y las 3 secciones del Raw
     - Llama al modelo
     - Valida el formato; reintenta si es inválido
     - Escribe resultado al reporte (TXT + JSON)
═══════════════════════════════════════════════════════════════
"""

import os
import re
import json
from datetime import datetime
from ollama import chat
from tqdm import tqdm


# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ═══════════════════════════════════════════════════════════════

MAX_REINTENTOS = 2   # intentos extra si el formato es inválido

# ── Contexto y generación para la evaluación con el modelo de texto ──
# num_ctx se mantiene en 16384 a propósito. En una GPU de 8 GB, subirlo
# a 32768 hace que el KV-cache de Qwen 7B (~1.8 GB) no quepa junto al
# modelo (~5.5 GB) y Ollama termine descargando capas a CPU (lentísimo)
# o fallando la asignación. Si algún día se corre en GPU más grande,
# este es el único número que hay que tocar.
NUM_CTX_EVAL     = 16384
# Tope de tokens de SALIDA. La respuesta esperada es corta (3-4 campos
# + nivel); limitarla evita que una generación desbocada del modelo se
# coma el contexto restante y dispare un error de longitud.
NUM_PREDICT_EVAL = 1024


# ═══════════════════════════════════════════════════════════════
# TERMINOLOGÍA POR MÓDULO
# ═══════════════════════════════════════════════════════════════

def _obtener_terminologia(instrumento: dict) -> dict:
    """Extrae la terminología del módulo. Fallback a 'clase'."""
    defaults = {
        "tipo_evento":     "clase",
        "actor":           "docente",
        "verbo_observar":  "una clase",
        "audiencia":       "estudiantes",
    }
    if not instrumento:
        return defaults
    termi = (
        instrumento.get("terminologia")
        or instrumento.get("modulo", {}).get("terminologia")
        or defaults
    )
    return {**defaults, **termi}


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def ejecutar(datos: dict, rutas: dict, instrumento: dict, modelo: str):
    """Punto de entrada llamado por main.py."""
    _sep("FASE 4 — Evaluación ÍTEM POR ÍTEM (IA Local)")

    raw_path     = rutas["raw"]
    audio_idx    = rutas["audio_index"]
    reporte_txt  = rutas["reporte"]
    reporte_json = reporte_txt.replace(".txt", ".json")
    debug_log    = os.path.join(
        os.path.dirname(reporte_txt), "evaluacion_debug.log"
    )

    estructura = instrumento.get("estructura")
    if not estructura or not estructura.get("areas"):
        raise ValueError(
            "La rúbrica no tiene la estructura esperada (áreas/ítems)."
        )

    if not os.path.exists(raw_path):
        raise FileNotFoundError(
            "No se encontró raw_description.txt.\n"
            "Ejecuta la Fase 3 antes de continuar."
        )

    idioma = _detectar_idioma(audio_idx)
    termi  = _obtener_terminologia(instrumento)

    # Si ya existe reporte, preguntar
    if os.path.exists(reporte_txt):
        print("  Ya existe un reporte guardado.")
        resp = input("  ¿Regenerar? (s/n): ").strip().lower()
        if resp != "s":
            print(f"  Reporte existente en: {os.path.basename(reporte_txt)}\n")
            return

    duracion = datos.get("duracion_total", 0)
    n_areas  = len(estructura["areas"])
    n_items  = sum(len(a["items"]) for a in estructura["areas"])

    # Cortes temporales (de sesión anterior o pedidos al usuario)
    cortes = _obtener_cortes(rutas, duracion, termi)

    # Leer Raw y dividirlo
    with open(raw_path, "r", encoding="utf-8") as f:
        raw_texto = f.read()

    secciones_raw = _dividir_raw(raw_texto, cortes)

    usar_secciones = cortes.get("usar_secciones", True)

    # ── Leer transcript (audio_index) para usarlo como fuente de citas ──
    transcript_texto = ""
    if os.path.exists(audio_idx):
        with open(audio_idx, "r", encoding="utf-8") as f:
            transcript_texto = f.read()

    # ── Decidir estrategia de fuentes: texto completo vs RAG ──
    # Videos cortos: ambas fuentes completas (citas perfectas).
    # Videos largos: filtrado por relevancia (RAG) para no desbordar
    # el contexto de Qwen.
    from core import rag as mod_rag
    usar_rag = mod_rag.debe_usar_rag(duracion)
    indices_rag = None
    if usar_rag:
        print(f"  Video largo ({_seg_a_min(duracion)} min): "
              f"activando recuperación por relevancia (RAG)...")
        print(f"    Generando embeddings con {mod_rag.MODELO_EMBED}...")
        indices_rag = mod_rag.construir_indices(raw_texto, transcript_texto)
        print(f"    Índice listo: {indices_rag['n_transcript']} segmentos "
              f"de transcripción, {indices_rag['n_raw']} de registro visual.")
    else:
        print(f"  Video de {_seg_a_min(duracion)} min: "
              f"usando transcripción y registro visual completos.")

    # Contexto de fuentes que se pasa a la construcción de cada prompt
    contexto_fuentes = {
        "usar_rag":         usar_rag,
        "indices_rag":      indices_rag,
        "transcript_texto": transcript_texto,
        "raw_completo":     raw_texto,
    }

    print(f"\n  Modelo de texto:    {modelo}")
    print(f"  Idioma del reporte: "
          f"{'español' if idioma == 'es' else 'English'}")
    print(f"  Estrategia:         1 ítem por llamada ({n_items} llamadas)")
    print(f"  Reintentos máx:     {MAX_REINTENTOS} por ítem si falla formato")
    if usar_secciones:
        print("  Cortes temporales:")
        print(f"    Introducción: 00:00 → {_seg_a_min(cortes['inicio_fin'])} "
              f"({_contar_entradas(secciones_raw['introduccion'])} entradas)")
        print(f"    Desarrollo:   {_seg_a_min(cortes['inicio_fin'])} → "
              f"{_seg_a_min(cortes['desarrollo_fin'])} "
              f"({_contar_entradas(secciones_raw['desarrollo'])} entradas)")
        print(f"    Cierre:       {_seg_a_min(cortes['desarrollo_fin'])} → "
              f"{_seg_a_min(duracion)} "
              f"({_contar_entradas(secciones_raw['cierre'])} entradas)")
    else:
        n_total = _contar_entradas(secciones_raw["completo"])
        print(f"  Modo:               Video completo (sin secciones)")
        print(f"  Total de entradas:  {n_total}")
    print(f"  Debug log:          {os.path.basename(debug_log)}\n")

    # Inicializar archivos
    _escribir_encabezado(
        reporte_txt, datos, duracion, cortes, estructura, termi
    )
    _inicializar_debug_log(debug_log, datos)

    # JSON para dashboard
    evaluacion_json = {
        "version":     "ArgoSapiens v1.0",
        "fecha":       datetime.now().strftime("%Y-%m-%d %H:%M"),
        "modulo":      termi["tipo_evento"],
        "usuario":     datos.get("nombre_docente", ""),
        "institucion": datos.get("institucion", ""),
        # Contexto adaptado al módulo
        "contexto":    {
            k: v for k, v in datos.items()
            if k not in (
                "nombre_docente", "institucion",
                "video_path", "duracion_total",
                "modulo_id", "modulo_nombre"
            )
        },
        "duracion_s":  duracion,
        "rubrica":     estructura.get("titulo", ""),
        "cortes":      cortes,
        "idioma":      idioma,
        "fuente":      ("rag_dos_fuentes" if usar_rag
                        else "completo_dos_fuentes"),
        "areas":       []
    }

    # Evaluar área por área (escribiendo a TXT) e ítem por ítem internamente
    errores_total = 0

    for area in estructura["areas"]:
        # Escribir encabezado del área en el TXT
        _escribir_encabezado_area_txt(reporte_txt, area)

        evaluaciones_area = []

        # Barra de progreso por área
        descripcion_barra = f"  Área {area['numero']}: {area['nombre'][:30]}"
        for item in tqdm(area["items"], desc=descripcion_barra,
                          leave=True):

            # Protección por ítem: si algo escapa de _evaluar_item
            # (ej. error 400 de contexto), se marca como error y se
            # continúa con el resto en lugar de abortar todo el análisis.
            try:
                ev = _evaluar_item(
                    item, area, secciones_raw, cortes, datos,
                    duracion, idioma, modelo, debug_log, termi,
                    contexto_fuentes
                )
            except Exception as e:
                _log_debug(debug_log, item, -1, str(e),
                           estado="EXCEPCION_FATAL")
                ev = _evaluacion_error(
                    item, f"Error inesperado: {e}"
                )

            if ev["nivel_numero"] == 0:
                errores_total += 1

            evaluaciones_area.append(ev)
            _escribir_item_txt(reporte_txt, ev, usar_secciones)

        evaluacion_json["areas"].append({
            "numero":      area["numero"],
            "nombre":      area["nombre"],
            "descripcion": area["descripcion"],
            "items":       evaluaciones_area
        })

    # Guardar JSON (siempre, aunque haya habido ítems con error)
    with open(reporte_json, "w", encoding="utf-8") as f:
        json.dump(evaluacion_json, f, ensure_ascii=False, indent=2)

    # Resumen final
    print("\n  Fase 4 completada:")
    print(f"    Ítems evaluados: {n_items - errores_total}/{n_items}")
    if errores_total:
        print(f"    Ítems con error: {errores_total}")
        print(f"    Revisa {os.path.basename(debug_log)} para detalles.")
    print(f"    Reporte TXT:  {os.path.basename(reporte_txt)}")
    print(f"    Reporte JSON: {os.path.basename(reporte_json)}\n")


# ═══════════════════════════════════════════════════════════════
# EVALUACIÓN DE UN ÍTEM (con reintentos)
# ═══════════════════════════════════════════════════════════════

def _evaluar_item(item: dict, area: dict, secciones_raw: dict,
                   cortes: dict, datos: dict, duracion: int,
                   idioma: str, modelo: str, debug_log: str,
                   termi: dict, contexto_fuentes: dict = None) -> dict:
    """
    Evalúa un solo ítem. Reintenta hasta MAX_REINTENTOS si el
    formato no es válido. Guarda todo en el debug log.
    """
    from core import rag as mod_rag

    # Presupuesto de caracteres por fuente. Si una llamada falla por
    # desbordar el contexto del modelo, se reduce a la mitad y se
    # reintenta con un prompt más pequeño, en lugar de perder el ítem.
    presupuesto = mod_rag.MAX_CHARS_FUENTE

    prompt = _construir_prompt_item(
        item, area, secciones_raw, cortes, datos, duracion, idioma, termi,
        contexto_fuentes=contexto_fuentes, presupuesto_chars=presupuesto
    )

    respuesta_final = ""
    ev = None

    for intento in range(MAX_REINTENTOS + 1):
        try:
            res = chat(
                model=modelo,
                messages=[{"role": "user", "content": prompt}],
                options={
                    "num_ctx":     NUM_CTX_EVAL,
                    "num_predict": NUM_PREDICT_EVAL,
                    "temperature": 0.0,
                },
            )
            respuesta = res.message.content.strip()
            respuesta_final = respuesta

            # Validar formato
            if _es_evaluacion_valida(respuesta):
                ev = _parsear_respuesta_item(respuesta, item)
                _log_debug(
                    debug_log, item, intento, respuesta,
                    estado="OK", prompt=prompt
                )
                break
            else:
                _log_debug(
                    debug_log, item, intento, respuesta,
                    estado="FORMATO_INVALIDO", prompt=prompt
                )
                # Reforzar el prompt en el reintento
                if intento < MAX_REINTENTOS:
                    prompt = _construir_prompt_item(
                        item, area, secciones_raw, cortes, datos,
                        duracion, idioma, termi, reforzar_formato=True,
                        contexto_fuentes=contexto_fuentes,
                        presupuesto_chars=presupuesto
                    )

        except Exception as e:
            msg = str(e)
            _log_debug(
                debug_log, item, intento, msg,
                estado="EXCEPCION", prompt=prompt
            )

            # Si el modelo se quejó de que el prompt excede el contexto,
            # encogemos el presupuesto y reintentamos (no gastamos este
            # intento como "perdido": rearmamos un prompt más chico).
            if _es_error_contexto(msg) and intento < MAX_REINTENTOS:
                presupuesto = max(1500, presupuesto // 2)
                prompt = _construir_prompt_item(
                    item, area, secciones_raw, cortes, datos,
                    duracion, idioma, termi,
                    contexto_fuentes=contexto_fuentes,
                    presupuesto_chars=presupuesto
                )
                continue

            if intento == MAX_REINTENTOS:
                ev = _evaluacion_error(
                    item,
                    f"Error tras {MAX_REINTENTOS+1} intentos: {e}"
                )

    if ev is None:
        ev = _evaluacion_error(
            item,
            "Formato inválido tras todos los reintentos."
        )

    return ev


# ═══════════════════════════════════════════════════════════════
# OBTENER CORTES
# ═══════════════════════════════════════════════════════════════

def _obtener_cortes(rutas: dict, duracion: int,
                     termi: dict = None) -> dict:
    """
    SIEMPRE pregunta al usuario si quiere usar secciones.
    Si responde 'sí', muestra los cortes previos (si existen) como sugerencia.
    Si responde 'no', devuelve un dict con usar_secciones=False.

    EXCEPCIÓN: si cortes.json existe con fuente="web", se respeta sin preguntar
    (el flujo web ya recibió la decisión del usuario en el wizard).
    """
    if termi is None:
        termi = {"tipo_evento": "clase", "actor": "docente"}

    cortes_path = os.path.join(
        os.path.dirname(rutas["sintesis"]), "cortes.json"
    )

    # Cargar cortes previos si existen (para sugerirlos)
    cortes_previos = None
    if os.path.exists(cortes_path):
        try:
            with open(cortes_path, "r", encoding="utf-8") as f:
                cortes_previos = json.load(f)
        except Exception:
            pass

    # Si vienen del flujo web, respetar la decisión sin preguntar
    if cortes_previos and cortes_previos.get("fuente") == "web":
        if cortes_previos.get("usar_secciones", True):
            print("  ✓ Usando cortes definidos en el wizard:")
            print(f"    Introducción: 00:00 → "
                  f"{_seg_a_min(cortes_previos['inicio_fin'])}")
            print(f"    Desarrollo:   "
                  f"{_seg_a_min(cortes_previos['inicio_fin'])} → "
                  f"{_seg_a_min(cortes_previos['desarrollo_fin'])}")
            print(f"    Cierre:       "
                  f"{_seg_a_min(cortes_previos['desarrollo_fin'])} → "
                  f"{_seg_a_min(duracion)}")
        else:
            print("  ✓ Evaluación de video completo (sin secciones).")
        return cortes_previos

    # ── Preguntar al usuario ───────────────────────────────────
    _sep("ESTRUCTURA DEL VIDEO")

    tipo_evento = termi["tipo_evento"]

    print(f"  ¿Tu video de {tipo_evento} tiene momentos diferenciados")
    print(f"  (introducción, desarrollo, cierre) que quieras analizar")
    print(f"  por separado?\n")
    print(f"  [1] Sí, definir los cortes temporales")
    print(f"      (recomendado para clases largas con estructura clara)")
    print(f"  [2] No, evaluar el video completo como un todo")
    print(f"      (recomendado para discursos cortos o entrevistas)")
    print()

    while True:
        op = input("  Tu elección: ").strip()
        if op == "1":
            return _pedir_cortes_usuario(
                duracion, rutas, termi, cortes_previos
            )
        elif op == "2":
            cortes = {
                "usar_secciones": False,
                "inicio_fin":     0,
                "desarrollo_fin": duracion,
                "fuente":         "video_completo",
            }
            # Guardar para referencia
            with open(cortes_path, "w", encoding="utf-8") as f:
                json.dump(cortes, f, ensure_ascii=False, indent=2)
            print("\n  ✓ Se evaluará el video completo como un todo.")
            return cortes
        else:
            print("  ⚠  Elige 1 o 2.")


def _pedir_cortes_usuario(duracion: int, rutas: dict,
                           termi: dict = None,
                           cortes_previos: dict = None) -> dict:
    """Pide al usuario los cortes temporales del video."""
    if termi is None:
        termi = {"tipo_evento": "clase", "actor": "docente"}

    tipo_evento = termi["tipo_evento"]

    _sep("DEFINICIÓN DE LAS SECCIONES DEL VIDEO")

    # Mensaje adaptable al tipo de evento
    if tipo_evento == "clase":
        print("  Una clase típicamente tiene tres momentos pedagógicos:\n")
        print("  • INTRODUCCIÓN: presentación del tema, activación de")
        print("                  conocimientos previos, propósito de la clase.")
        print("  • DESARROLLO:   exposición principal, actividades, práctica.")
        print("  • CIERRE:       conclusiones, recapitulación, evaluación")
        print("                  formativa, anticipación de la próxima clase.\n")
    elif tipo_evento == "discurso":
        print("  Un discurso típicamente tiene tres momentos:\n")
        print("  • INTRODUCCIÓN: apertura, presentación del tema,")
        print("                  captación de la atención inicial.")
        print("  • DESARROLLO:   exposición central de ideas y argumentos.")
        print("  • CIERRE:       conclusión, llamado a la acción o despedida.\n")
    elif tipo_evento == "entrevista clínica":
        print("  Una entrevista clínica típicamente tiene tres momentos:\n")
        print("  • APERTURA:     saludo, presentación, motivo de consulta.")
        print("  • DESARROLLO:   anamnesis, exploración, examen.")
        print("  • CIERRE:       diagnóstico/plan, recomendaciones, despedida.\n")
    else:
        print(f"  Define los tres momentos de este {tipo_evento}:\n")
        print("  • INTRODUCCIÓN")
        print("  • DESARROLLO")
        print("  • CIERRE\n")

    print(f"  Duración total del video: {_seg_a_min(duracion)} min")

    # Si hay cortes previos válidos con secciones, sugerirlos
    sug_inicio = None
    sug_desar  = None
    if (cortes_previos
            and cortes_previos.get("usar_secciones", True)
            and "inicio_fin" in cortes_previos
            and cortes_previos["inicio_fin"] > 0):
        sug_inicio = cortes_previos["inicio_fin"]
        sug_desar  = cortes_previos["desarrollo_fin"]
        print(f"\n  Cortes previos: {_seg_a_min(sug_inicio)} y "
              f"{_seg_a_min(sug_desar)} (Enter para reutilizar)")

    print("\n  Formato: minutos:segundos (ej: 5:30) o segundos (ej: 330)\n")

    inicio_fin     = _pedir_tiempo(
        "¿En qué momento termina la INTRODUCCIÓN?",
        duracion, sugerencia=sug_inicio
    )
    desarrollo_fin = _pedir_tiempo(
        "¿En qué momento termina el DESARROLLO?",
        duracion, minimo=inicio_fin + 1, sugerencia=sug_desar
    )

    cortes = {
        "usar_secciones": True,
        "inicio_fin":     inicio_fin,
        "desarrollo_fin": desarrollo_fin,
        "fuente":         "manual",
    }

    cortes_path = os.path.join(
        os.path.dirname(rutas["sintesis"]), "cortes.json"
    )
    with open(cortes_path, "w", encoding="utf-8") as f:
        json.dump(cortes, f, ensure_ascii=False, indent=2)

    print("\n  ✓ Cortes definidos:")
    print(f"     Introducción: 00:00 → {_seg_a_min(inicio_fin)}")
    print(f"     Desarrollo:   {_seg_a_min(inicio_fin)} → "
          f"{_seg_a_min(desarrollo_fin)}")
    print(f"     Cierre:       {_seg_a_min(desarrollo_fin)} → "
          f"{_seg_a_min(duracion)}")

    return cortes


def _pedir_tiempo(pregunta: str, max_seg: int, minimo: int = 1,
                   sugerencia: int = None) -> int:
    """Pide un tiempo. Si hay sugerencia, Enter la reutiliza."""
    sufijo = ""
    if sugerencia is not None and minimo <= sugerencia < max_seg:
        sufijo = f" [sugerencia: {_seg_a_min(sugerencia)}]"

    while True:
        r = input(f"  {pregunta}{sufijo}\n    → ").strip()

        # Enter sin escribir nada = usar sugerencia
        if not r and sugerencia is not None:
            return sugerencia

        try:
            if ":" in r:
                partes = r.split(":")
                seg = int(partes[0]) * 60 + int(partes[1])
            else:
                seg = int(r)
            if minimo <= seg < max_seg:
                return seg
            print(f"    ⚠  Debe estar entre {_seg_a_min(minimo)} y "
                  f"{_seg_a_min(max_seg-1)}.")
        except (ValueError, IndexError):
            print("    ⚠  Formato no válido.")


# ═══════════════════════════════════════════════════════════════
# DIVISIÓN DEL RAW
# ═══════════════════════════════════════════════════════════════

def _dividir_raw(raw_texto: str, cortes: dict) -> dict:
    """
    Divide el Raw en secciones según los cortes.
    Si usar_secciones=False, devuelve todo en 'completo'.
    """
    usar_secciones = cortes.get("usar_secciones", True)

    # Filtrar solo las líneas con timestamp
    lineas_validas = [
        linea for linea in raw_texto.split("\n")
        if re.match(r'^\[(\d{2}):(\d{2})', linea.strip())
    ]
    raw_completo = "\n".join(lineas_validas)

    if not usar_secciones:
        return {
            "introduccion": "",
            "desarrollo":   "",
            "cierre":       "",
            "completo":     raw_completo,
        }

    inicio_fin     = cortes["inicio_fin"]
    desarrollo_fin = cortes["desarrollo_fin"]
    secciones = {"introduccion": [], "desarrollo": [], "cierre": []}

    for linea in lineas_validas:
        m = re.match(r'^\[(\d{2}):(\d{2})', linea.strip())
        if m:
            seg = int(m.group(1)) * 60 + int(m.group(2))
            if seg < inicio_fin:
                secciones["introduccion"].append(linea)
            elif seg < desarrollo_fin:
                secciones["desarrollo"].append(linea)
            else:
                secciones["cierre"].append(linea)

    return {
        "introduccion": "\n".join(secciones["introduccion"]),
        "desarrollo":   "\n".join(secciones["desarrollo"]),
        "cierre":       "\n".join(secciones["cierre"]),
        "completo":     raw_completo,
    }


def _detectar_idioma(audio_index_path: str) -> str:
    if not os.path.exists(audio_index_path):
        return "es"
    with open(audio_index_path, "r", encoding="utf-8") as f:
        for linea in f:
            l = linea.strip()
            if l.startswith("Idioma:"):
                idioma = l.split(":", 1)[1].strip().lower()[:2]
                if idioma in ("es", "en"):
                    return idioma
            if l.startswith("["):
                break
    return "es"


# ═══════════════════════════════════════════════════════════════
# PROMPT POR ÍTEM
# ═══════════════════════════════════════════════════════════════

def _construir_prompt_item(item: dict, area: dict,
                            secciones_raw: dict, cortes: dict,
                            datos: dict, duracion: int,
                            idioma: str,
                            termi: dict,
                            reforzar_formato: bool = False,
                            contexto_fuentes: dict = None,
                            presupuesto_chars: int = None) -> str:
    """
    Prompt MINIMALISTA para un ítem.
    Filosofía: prompts cortos y directos funcionan mejor con modelos
    pequeños que prompts largos llenos de reglas.

    'presupuesto_chars' es el tope de caracteres por fuente/sección.
    Si es None se usa el valor por defecto del módulo rag. El llamador
    puede reducirlo para reintentar con un prompt más pequeño cuando una
    llamada falla por desbordar el contexto del modelo.
    """
    # Construir contexto según el módulo
    if datos.get("materia"):
        contexto = f"clase de {datos['materia']}"
        if datos.get("grado_grupo"):
            contexto += f" ({datos['grado_grupo']})"
        if datos.get("tema_clase"):
            contexto += f" sobre {datos['tema_clase']}"
    elif datos.get("especialidad") or datos.get("tipo_entrevista"):
        tipo  = datos.get("tipo_entrevista", "")
        esp   = datos.get("especialidad", "")
        partes = ["entrevista clínica"]
        if tipo:
            partes.append(f"de tipo {tipo}")
        if esp:
            partes.append(f"en {esp}")
        contexto = " ".join(partes)
    elif datos.get("tipo_discurso") or datos.get("tema_discurso"):
        tipo  = datos.get("tipo_discurso", "")
        tema  = datos.get("tema_discurso", "")
        partes = ["discurso"]
        if tipo:
            partes.append(tipo.lower())
        if tema:
            partes.append(f"sobre {tema}")
        contexto = " ".join(partes)
    else:
        contexto = termi["verbo_observar"]

    # Niveles del ítem
    niveles_texto = ""
    for n in [1, 2, 3, 4]:
        nivel_data = item["niveles"].get(n, {})
        etiqueta   = nivel_data.get("etiqueta", "")
        descrip    = nivel_data.get("descripcion", "")
        niveles_texto += f"  Nivel {n} ({etiqueta}): {descrip}\n"

    # Rol del evaluador adaptado
    if termi["tipo_evento"] == "clase":
        rol_evaluador = "Como pedagogo, evalúa este aspecto de la clase"
    elif termi["tipo_evento"] == "entrevista clínica":
        rol_evaluador = (
            "Como evaluador clínico experto, evalúa este aspecto "
            "de la entrevista"
        )
    elif termi["tipo_evento"] == "discurso":
        rol_evaluador = (
            "Como evaluador experto en oratoria, evalúa este aspecto "
            "del discurso"
        )
    else:
        rol_evaluador = f"Evalúa este aspecto de {termi['verbo_observar']}"

    usar_secciones = cortes.get("usar_secciones", True)

    if usar_secciones:
        # ─── MODO CON SECCIONES (intro/desarrollo/cierre) ─────────
        from core import rag as mod_rag
        tope = presupuesto_chars or mod_rag.MAX_CHARS_FUENTE
        cf = contexto_fuentes or {}

        if cf.get("usar_rag") and cf.get("indices_rag"):
            # Video largo: recuperar por relevancia DENTRO de cada tramo
            # (en vez de volcar el raw completo, que desborda el contexto).
            sec = mod_rag.recuperar_raw_por_secciones(
                cf["indices_rag"], item["nombre"], item["descripcion"],
                cortes, duracion, max_chars=tope
            )
            intro_raw  = sec["introduccion"]
            desar_raw  = sec["desarrollo"]
            cierre_raw = sec["cierre"]
            nota_rag = ("(Se muestran solo los fragmentos más relevantes "
                        "de cada momento, por la duración del video.)\n\n")
        else:
            # Video corto o sin índices: usar el raw de cada tramo, pero
            # con un tope total repartido proporcionalmente para no
            # desbordar el contexto en ningún caso.
            intro_raw  = secciones_raw.get('introduccion', '')
            desar_raw  = secciones_raw.get('desarrollo', '')
            cierre_raw = secciones_raw.get('cierre', '')
            total = len(intro_raw) + len(desar_raw) + len(cierre_raw)
            tope_total = tope * 2  # presupuesto combinado para las 3 secciones
            if total > tope_total:
                factor = tope_total / total
                intro_raw  = _cap_seccion(intro_raw,  int(len(intro_raw)  * factor))
                desar_raw  = _cap_seccion(desar_raw,  int(len(desar_raw)  * factor))
                cierre_raw = _cap_seccion(cierre_raw, int(len(cierre_raw) * factor))
            nota_rag = ""

        return (
            f"Lee este registro de una {contexto} observada.\n\n"

            f"{nota_rag}"

            f"INTRODUCCIÓN (00:00 – {_seg_a_min(cortes['inicio_fin'])}):\n"
            f"{intro_raw}\n\n"

            f"DESARROLLO ({_seg_a_min(cortes['inicio_fin'])} – "
            f"{_seg_a_min(cortes['desarrollo_fin'])}):\n"
            f"{desar_raw}\n\n"

            f"CIERRE ({_seg_a_min(cortes['desarrollo_fin'])} – "
            f"{_seg_a_min(duracion)}):\n"
            f"{cierre_raw}\n\n"

            f"────────────────────────────────────────\n\n"

            f"{rol_evaluador}:\n\n"
            f"\"{item['nombre']}\" — {item['descripcion']}\n\n"

            f"Responde estas 4 preguntas usando lo que dice el registro:\n\n"
            f"1) ¿Qué pasó en la INTRODUCCIÓN relacionado con esto? "
            f"(describe lo que se observa, con timestamps si los identificas)\n\n"
            f"2) ¿Qué pasó en el DESARROLLO?\n\n"
            f"3) ¿Qué pasó en el CIERRE?\n\n"
            f"4) Considerando todo lo anterior, ¿qué nivel del 1 al 4 "
            f"asignarías? Aquí están las descripciones:\n"
            f"{niveles_texto}\n"

            f"FORMATO de tu respuesta (cuatro líneas más nivel):\n\n"
            f"Introducción: ...\n"
            f"Desarrollo: ...\n"
            f"Cierre: ...\n"
            f"Respuesta general: ...\n"
            f"Nivel de competencia: <1-4> - <etiqueta>\n"
        )
    else:
        # ─── MODO VIDEO COMPLETO (sin secciones) ──────────────────
        # Determinar las dos fuentes (transcript + raw), filtradas por
        # relevancia (RAG) en videos largos, o completas en cortos.
        cf = contexto_fuentes or {}

        if cf.get("usar_rag") and cf.get("indices_rag"):
            # RAG: recuperar solo segmentos relevantes para este ítem
            from core import rag as mod_rag
            tope = presupuesto_chars or mod_rag.MAX_CHARS_FUENTE
            recup = mod_rag.recuperar_para_item(
                cf["indices_rag"], item["nombre"], item["descripcion"],
                max_chars=tope
            )
            transcript_bloque = recup["transcript_texto"]
            raw_bloque        = recup["raw_texto"]
            nota_fuente = (
                "(Se muestran solo los fragmentos más relevantes para "
                "este aspecto, por la duración del video.)"
            )
        else:
            # Texto completo: ambas fuentes enteras (con tope de caracteres
            # por seguridad, reutilizando el presupuesto del módulo rag)
            from core import rag as mod_rag
            tope = presupuesto_chars or mod_rag.MAX_CHARS_FUENTE
            transcript_bloque = _formatear_transcript_completo(
                cf.get("transcript_texto", "")
            )
            if len(transcript_bloque) > tope:
                transcript_bloque = (
                    transcript_bloque[:tope]
                    + "\n(...transcripción truncada por espacio...)"
                )
            raw_bloque = secciones_raw.get("completo", "")
            if len(raw_bloque) > tope:
                raw_bloque = (
                    raw_bloque[:tope]
                    + "\n(...registro visual truncado por espacio...)"
                )
            nota_fuente = ""

        # Si no hay transcript disponible, avisar al modelo
        if not transcript_bloque or transcript_bloque.strip() == "":
            transcript_bloque = "(No hay transcripción de audio disponible.)"

        return (
            f"Eres un evaluador experto. Analizas una {contexto} "
            f"(duración: {_seg_a_min(duracion)} minutos) usando DOS fuentes. "
            f"{nota_fuente}\n\n"

            f"═══ FUENTE 1 — TRANSCRIPCIÓN (lo que se DICE, palabras "
            f"textuales con su tiempo) ═══\n"
            f"{transcript_bloque}\n\n"

            f"═══ FUENTE 2 — REGISTRO VISUAL (lo que se OBSERVA: acciones, "
            f"gestos, objetos, con su tiempo) ═══\n"
            f"{raw_bloque}\n\n"

            f"════════════════════════════════════════\n\n"

            f"{rol_evaluador}:\n\n"
            f"\"{item['nombre']}\" — {item['descripcion']}\n\n"

            f"REGLAS PARA USAR LAS FUENTES:\n"
            f"- Para citar lo que alguien DIJO: usa SOLO la TRANSCRIPCIÓN. "
            f"Copia las palabras textuales entre comillas con su tiempo.\n"
            f"- Para describir una ACCIÓN, GESTO u OBJETO: usa SOLO el "
            f"REGISTRO VISUAL con su tiempo.\n"
            f"- Cada punto de evidencia debe venir de UNA sola fuente. "
            f"No combines una cita hablada y una descripción visual en el "
            f"mismo punto.\n"
            f"- Nunca inventes citas ni tiempos. Si algo no aparece en "
            f"ninguna fuente, no lo afirmes.\n\n"

            f"Responde estas 3 preguntas:\n\n"
            f"1) ANÁLISIS: ¿Cómo se manifestó este aspecto a lo largo "
            f"del video? Describe en 2-3 oraciones.\n\n"
            f"2) EVIDENCIA: Lista de 1 a 3 momentos concretos (cada uno con "
            f"su tiempo MM:SS) que respalden tu análisis, siguiendo las "
            f"reglas de fuentes. NO repitas el nivel ni la etiqueta aquí; "
            f"solo evidencia real del video. Si no hay evidencia clara, "
            f"escribe únicamente 'Sin evidencia observada.'\n\n"
            f"3) NIVEL: ¿Qué nivel del 1 al 4 asignarías? Descripciones:\n"
            f"{niveles_texto}\n"

            f"FORMATO de tu respuesta (tres líneas):\n\n"
            f"Análisis: ...\n"
            f"Evidencia: ...\n"
            f"Nivel de competencia: <1-4> - <etiqueta>\n"
        )


# ═══════════════════════════════════════════════════════════════
# VALIDACIÓN Y PARSEO
# ═══════════════════════════════════════════════════════════════

def _es_evaluacion_valida(texto: str) -> bool:
    """
    Valida que la respuesta sea aprovechable.
    Acepta ambos modos:
      - Con secciones: requiere Nivel + algún campo (Introducción/Desarrollo/Cierre/Respuesta general)
      - Sin secciones: requiere Nivel + Análisis o Evidencia
    """
    # Limpiar negritas, asteriscos, numeración para facilitar el match
    texto_limpio = re.sub(r'[*#`]', '', texto)

    # Requisito CRÍTICO: el nivel de competencia debe estar presente
    if not re.search(r'(?im)Nivel\s+de\s+competencia\s*:', texto_limpio):
        return False

    # Al menos UNO de los campos esperados (ambos modos)
    campos = [
        r'(?im)Introducci[oó]n\s*:',
        r'(?im)Desarrollo\s*:',
        r'(?im)Cierre\s*:',
        r'(?im)Respuesta\s+general\s*:',
        r'(?im)An[aá]lisis\s*:',
        r'(?im)Evidencia\s*:',
    ]
    encontrados = sum(1 for p in campos if re.search(p, texto_limpio))
    return encontrados >= 1


def _parsear_respuesta_item(texto: str, item: dict) -> dict:
    """
    Extrae los campos de la respuesta del modelo (tolerante).
    Funciona tanto en modo con secciones como sin secciones.
    """
    # Limpiar formato markdown que el modelo a veces agrega
    texto_limpio = re.sub(r'\*\*([^*]+)\*\*', r'\1', texto)
    texto_limpio = re.sub(r'\*([^*]+)\*',     r'\1', texto_limpio)
    texto_limpio = re.sub(r'^#+\s*', '', texto_limpio, flags=re.M)

    # Intentar extraer campos de AMBOS modos
    intro      = _extraer_campo(texto_limpio, "Introducción")
    desarrollo = _extraer_campo(texto_limpio, "Desarrollo")
    cierre     = _extraer_campo(texto_limpio, "Cierre")
    general    = _extraer_campo(texto_limpio, "Respuesta general")
    analisis   = _extraer_campo(texto_limpio, "Análisis")
    evidencia  = _extraer_campo(texto_limpio, "Evidencia")
    nivel_raw  = _extraer_campo(texto_limpio, "Nivel de competencia")

    # Si algún campo de evidencia está vacío pero hay Respuesta general,
    # marcarlo como sin evidencia (modo con secciones)
    sin_ev = "Sin evidencia observada."
    if not intro      and general: intro      = sin_ev
    if not desarrollo and general: desarrollo = sin_ev
    if not cierre     and general: cierre     = sin_ev

    nivel_num, nivel_etiq = _parsear_nivel(nivel_raw)

    return {
        "numero":            item["numero"],
        "nombre":            item["nombre"],
        "introduccion":      _convertir_timestamps(intro),
        "desarrollo":        _convertir_timestamps(desarrollo),
        "cierre":            _convertir_timestamps(cierre),
        "respuesta_general": _convertir_timestamps(general),
        "analisis":          _convertir_timestamps(analisis),
        "evidencia":         _convertir_timestamps(evidencia),
        "nivel_numero":      nivel_num,
        "nivel_etiqueta":    nivel_etiq,
    }


def _extraer_campo(texto: str, campo: str) -> str:
    """Extrae un campo (hasta el siguiente o fin)."""
    siguientes = ["Introducción", "Desarrollo", "Cierre",
                  "Respuesta general", "Análisis", "Evidencia",
                  "Nivel de competencia"]
    siguientes = [s for s in siguientes if s != campo]
    patron = (re.escape(campo) + r'\s*:\s*(.*?)(?=\n\s*(?:'
              + '|'.join(re.escape(s) for s in siguientes)
              + r')\s*:|$)')
    m = re.search(patron, texto, re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return ""


def _parsear_nivel(texto: str) -> tuple:
    """Extrae número (1-4) y etiqueta del nivel."""
    m = re.search(r'(\d)\s*[-–]\s*([\w áéíóúñÁÉÍÓÚÑ]+)', texto)
    if m:
        return int(m.group(1)), m.group(2).strip()
    m = re.search(r'\b([1-4])\b', texto)
    if m:
        return int(m.group(1)), ""
    return 0, "No determinado"


def _evaluacion_error(item: dict, mensaje: str) -> dict:
    return {
        "numero":            item["numero"],
        "nombre":            item["nombre"],
        "introduccion":      f"[Error: {mensaje}]",
        "desarrollo":        "",
        "cierre":            "",
        "respuesta_general": f"[Error: {mensaje}]",
        "analisis":          f"[Error: {mensaje}]",
        "evidencia":         "",
        "nivel_numero":      0,
        "nivel_etiqueta":    "Error",
    }


# ═══════════════════════════════════════════════════════════════
# DEBUG LOG
# ═══════════════════════════════════════════════════════════════

def _inicializar_debug_log(debug_log: str, datos: dict):
    """Crea el archivo de debug con encabezado."""
    with open(debug_log, "w", encoding="utf-8") as f:
        f.write("═" * 70 + "\n")
        f.write("EVALUACIÓN DEBUG LOG — ArgoSapiens\n")
        f.write(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write(f"Usuario: {datos.get('nombre_docente', '')}\n")
        f.write("═" * 70 + "\n\n")
        f.write("Este archivo guarda las respuestas crudas del modelo "
                "para depurar.\n")
        f.write("Estados posibles:\n")
        f.write("  OK                = formato válido a la primera\n")
        f.write("  FORMATO_INVALIDO  = el modelo no siguió el formato\n")
        f.write("  EXCEPCION         = error técnico (red, modelo, etc.)\n\n")


def _log_debug(debug_log: str, item: dict, intento: int,
                respuesta: str, estado: str, prompt: str = None):
    """Agrega una entrada al debug log."""
    with open(debug_log, "a", encoding="utf-8") as f:
        f.write("─" * 70 + "\n")
        f.write(f"ÍTEM {item['numero']}: {item['nombre']}\n")
        f.write(f"Intento: {intento + 1}  |  Estado: {estado}\n")
        if prompt is not None:
            chars = len(prompt)
            # Estimación grosera: ~4 chars/token. Sirve para ver si un
            # ítem que falló por contexto traía un prompt anormalmente
            # grande, o si el problema es otro (contexto efectivo menor).
            f.write(f"Prompt enviado: {chars} chars "
                    f"(~{chars // 4} tokens aprox.)\n")
        f.write("─" * 70 + "\n")
        f.write(respuesta + "\n\n")


# ═══════════════════════════════════════════════════════════════
# ESCRITURA DEL REPORTE TXT (en tiempo real)
# ═══════════════════════════════════════════════════════════════

def _escribir_encabezado(ruta: str, datos: dict, duracion: int,
                          cortes: dict, estructura: dict,
                          termi: dict):
    nombre   = datos.get("nombre_docente", "")
    inst     = datos.get("institucion", "")
    fecha    = datetime.now().strftime("%d/%m/%Y %H:%M")

    # Etiqueta del actor según módulo (Docente / Orador / Profesional)
    actor_label = termi["actor"].capitalize()
    tipo_label  = termi["tipo_evento"].capitalize()

    with open(ruta, "w", encoding="utf-8") as f:
        f.write("═" * 60 + "\n")
        f.write(f"REPORTE DE EVALUACIÓN ({tipo_label}) — ArgoSapiens\n")
        f.write("═" * 60 + "\n\n")
        f.write(f"{actor_label:13s} {nombre}\n")
        f.write(f"Institución:  {inst}\n")

        # Línea contextual adaptada al módulo
        if datos.get("materia"):
            nivel   = datos.get("nivel_educativo", "")
            grado   = datos.get("grado_grupo", "")
            materia = datos.get("materia", "")
            tema    = datos.get("tema_clase", "")
            f.write(f"Clase:        {materia}")
            if grado:
                f.write(f" — {grado}")
            if nivel:
                f.write(f" ({nivel})")
            f.write("\n")
            if tema:
                f.write(f"Tema:         {tema}\n")
        elif datos.get("especialidad") or datos.get("tipo_entrevista"):
            esp   = datos.get("especialidad", "")
            tipo  = datos.get("tipo_entrevista", "")
            nivel = datos.get("nivel_formacion", "")
            motivo = datos.get("motivo_consulta", "")
            f.write(f"Especialidad: {esp}")
            if tipo:
                f.write(f" — {tipo}")
            f.write("\n")
            if nivel:
                f.write(f"Nivel:        {nivel}\n")
            if motivo:
                f.write(f"Motivo:       {motivo}\n")
        elif datos.get("tipo_discurso") or datos.get("tema_discurso"):
            tipo    = datos.get("tipo_discurso", "")
            tema    = datos.get("tema_discurso", "")
            publico = datos.get("publico_objetivo", "")
            f.write(f"Tipo:         {tipo}\n")
            if tema:
                f.write(f"Tema:         {tema}\n")
            if publico:
                f.write(f"Audiencia:    {publico}\n")

        f.write(f"Duración:     {_seg_a_min(duracion)} min\n")
        f.write(f"Fecha:        {fecha}\n")
        f.write(f"Rúbrica:      {estructura.get('titulo', '')}\n\n")

        if cortes.get("usar_secciones", True):
            f.write(f"Estructura definida por el {termi['actor']}:\n")
            f.write(f"  • Introducción: 00:00 → "
                    f"{_seg_a_min(cortes['inicio_fin'])}\n")
            f.write(f"  • Desarrollo:   "
                    f"{_seg_a_min(cortes['inicio_fin'])} → "
                    f"{_seg_a_min(cortes['desarrollo_fin'])}\n")
            f.write(f"  • Cierre:       "
                    f"{_seg_a_min(cortes['desarrollo_fin'])} → "
                    f"{_seg_a_min(duracion)}\n\n")
        else:
            f.write("Análisis: video completo (sin secciones)\n\n")


def _escribir_encabezado_area_txt(ruta: str, area: dict):
    with open(ruta, "a", encoding="utf-8") as f:
        f.write("═" * 60 + "\n")
        f.write(f"ÁREA {area['numero']}: {area['nombre']}\n")
        f.write("═" * 60 + "\n")
        f.write(f"{area['descripcion']}\n\n")


def _escribir_item_txt(ruta: str, ev: dict, usar_secciones: bool = True):
    """Escribe un ítem evaluado al reporte (en tiempo real)."""
    with open(ruta, "a", encoding="utf-8") as f:
        f.write("─" * 60 + "\n")
        f.write(f"Ítem {ev['numero']}: {ev['nombre']}\n")
        f.write("─" * 60 + "\n\n")

        if usar_secciones:
            f.write(f"Introducción: {ev['introduccion']}\n\n")
            f.write(f"Desarrollo: {ev['desarrollo']}\n\n")
            f.write(f"Cierre: {ev['cierre']}\n\n")
            f.write(f"Respuesta general: {ev['respuesta_general']}\n\n")
        else:
            f.write(f"Análisis: {ev.get('analisis', '')}\n\n")
            f.write(f"Evidencia: {ev.get('evidencia', '')}\n\n")

        f.write(
            f"Nivel de competencia: "
            f"{ev['nivel_numero']} - {ev['nivel_etiqueta']}\n\n"
        )


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _formatear_transcript_completo(transcript_texto: str) -> str:
    """
    Convierte el audio_index.txt crudo (con encabezados y formato
    [Xs-Ys] texto) en líneas limpias [MM:SS] texto para el prompt.
    Omite las líneas de encabezado (Video:, Docente:, etc.).
    """
    if not transcript_texto:
        return ""
    patron = re.compile(r'\[(\d+\.?\d*)s-(\d+\.?\d*)s\]\s*(.*)')
    lineas = []
    for linea in transcript_texto.splitlines():
        m = patron.match(linea.strip())
        if m:
            ini = int(float(m.group(1)))
            txt = m.group(3).strip()
            if txt:
                lineas.append(f"[{ini//60:02d}:{ini%60:02d}] {txt}")
    return "\n".join(lineas)


def _convertir_timestamps(texto: str) -> str:
    def rango(m):
        t1, t2 = int(m.group(1)), int(m.group(2))
        return f"[{t1//60:02d}:{t1%60:02d}-{t2//60:02d}:{t2%60:02d}]"

    def suelto(m):
        t = int(m.group(1))
        return f"{t//60:02d}:{t%60:02d}"

    texto = re.sub(r'\[(\d+)s\s*-\s*(\d+)s\]', rango, texto)
    texto = re.sub(r'\b(\d+)s\b', suelto, texto)
    return texto


def _contar_entradas(texto: str) -> int:
    return sum(
        1 for l in texto.split("\n")
        if re.match(r'^\[\d{2}:\d{2}', l.strip())
    )


def _cap_seccion(texto: str, tope: int) -> str:
    """
    Recorta una sección de raw a 'tope' caracteres, cortando en el
    último salto de línea para no partir una entrada por la mitad.
    Se usa en modo CON SECCIONES cuando NO hay RAG (videos cortos),
    como red de seguridad anti-desborde.
    """
    if not texto or len(texto) <= tope:
        return texto
    recorte = texto[:tope]
    ultimo_salto = recorte.rfind("\n")
    if ultimo_salto > 0:
        recorte = recorte[:ultimo_salto]
    return recorte + "\n(...se omiten entradas por espacio...)"


def _es_error_contexto(mensaje: str) -> bool:
    """
    True si el mensaje de error de Ollama indica que el prompt superó
    el contexto del modelo (status 400 'input length exceeds context
    length' y variantes). Se usa para reintentar con un prompt más chico.
    """
    m = (mensaje or "").lower()
    return (
        "context length" in m
        or "exceeds the context" in m
        or "input length" in m
        or "context window" in m
        or "too large" in m
    )


def _seg_a_min(s: int) -> str:
    return f"{s//60:02d}:{s%60:02d}"


def _sep(titulo: str = ""):
    print(f"\n{'═'*56}")
    if titulo:
        print(f"  {titulo}")
        print(f"{'═'*56}")
```

### `core\frames.py`

```python
# -*- coding: utf-8 -*-
"""
frames.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Fase 2 — Extracción de frames del video
═══════════════════════════════════════════════════════════════
Responsabilidades:
  - Extraer frames del video según el NIVEL de análisis elegido
  - Guardar todos los frames en la carpeta de temporales
  - Generar un índice de frames (frames_index.json)

PRIORIDAD DE CONFIGURACIÓN:
  1. datos["nivel"]                    ← lo que elige el usuario (web)
  2. instrumento.captura_video         ← legacy (modulo.json)
  3. valores por defecto                ← último recurso

Sin IA — solo OpenCV y PIL.
═══════════════════════════════════════════════════════════════
"""

import os
import json
import cv2
from PIL import Image
from tqdm import tqdm

# Sistema de niveles (Fase B)
from core import niveles as mod_niveles


# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN POR DEFECTO (fallback si no hay nivel ni modulo.json)
# ═══════════════════════════════════════════════════════════════

CHUNK_SEC        = 10  # Coincide con "estandar" del sistema de niveles
FRAMES_PER_CHUNK = 5
MAX_WIDTH        = 640


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def ejecutar(datos: dict, rutas: dict, instrumento: dict = None):
    """
    Punto de entrada llamado por runner.py o main.py.

    Configuración (orden de prioridad):
      1. datos["nivel"]                      → usa core/niveles.py
      2. instrumento.captura_video           → legacy
      3. defaults                             → fallback
    """
    _sep("FASE 2 — Extracción de frames del video")

    # Resolver configuración según prioridad
    config = _obtener_config_captura(datos, instrumento)
    chunk_sec        = config["chunk_sec"]
    frames_per_chunk = config["frames_per_chunk"]
    fuente_config    = config["fuente"]
    nivel_nombre     = config.get("nivel_nombre", "personalizado")

    video_path = datos["video_path"]
    frames_dir = rutas["frames_dir"]
    index_path = os.path.join(
        os.path.dirname(frames_dir), "frames_index.json"
    )

    # Si ya existen frames, preguntar (solo en modo terminal — en web
    # el patch de input() devuelve 'n' y se reusan)
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            idx = json.load(f)
        n = idx.get("total_bloques", 0)
        print(f"  Ya existen frames: {n} bloques.")
        resp = input("  ¿Regenerar? (s/n): ").strip().lower()
        if resp != "s":
            print("  Usando frames existentes.\n")
            _mostrar_resumen(idx)
            return
        _limpiar_frames(frames_dir)

    print(f"  Configuración de captura:")
    print(f"     Nivel: {nivel_nombre}  (fuente: {fuente_config})")
    print(f"     Bloques de {chunk_sec}s")
    print(f"     {frames_per_chunk} frames por bloque  "
          f"({frames_per_chunk / chunk_sec:.1f} fps efectivos)\n")

    indice = _extraer_frames(
        video_path, frames_dir,
        chunk_sec, frames_per_chunk
    )

    # Guardar también el nivel en el índice para trazabilidad
    indice["nivel"]         = config.get("nivel_id", "personalizado")
    indice["nivel_nombre"]  = nivel_nombre
    indice["fuente_config"] = fuente_config

    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(indice, f, ensure_ascii=False, indent=2)

    _mostrar_resumen(indice)


def _obtener_config_captura(datos: dict, instrumento: dict) -> dict:
    """
    Resuelve la configuración de captura siguiendo la prioridad:

      1. datos["nivel"] → consulta core/niveles.py
      2. instrumento["captura_video"] → legacy modulo.json
      3. instrumento["estructura"]["captura_video"] → legacy alternativo
      4. defaults globales

    Devuelve un dict con:
      - chunk_sec
      - frames_per_chunk
      - fuente:         de dónde se obtuvo ('nivel', 'modulo', 'default')
      - nivel_id:       el id del nivel si vino por ese camino
      - nivel_nombre:   nombre legible
    """
    # Prioridad 1: nivel desde datos (flujo web)
    nivel_id = datos.get("nivel") if datos else None
    if nivel_id:
        nivel_config = mod_niveles.resolver(nivel_id)
        return {
            "chunk_sec":        nivel_config["chunk_sec"],
            "frames_per_chunk": nivel_config["frames_per_chunk"],
            "fuente":           "nivel",
            "nivel_id":         nivel_config["id"],
            "nivel_nombre":     nivel_config["nombre"],
        }

    # Prioridad 2 y 3: configuración del módulo (legacy)
    if instrumento:
        captura = None
        if "captura_video" in instrumento:
            captura = instrumento["captura_video"]
        elif "estructura" in instrumento and isinstance(
                instrumento.get("estructura"), dict):
            captura = instrumento["estructura"].get("captura_video")

        if captura and "chunk_sec" in captura:
            return {
                "chunk_sec":        captura.get("chunk_sec", CHUNK_SEC),
                "frames_per_chunk": captura.get("frames_per_chunk", FRAMES_PER_CHUNK),
                "fuente":           "modulo",
                "nivel_id":         None,
                "nivel_nombre":     "personalizado (modulo.json)",
            }

    # Prioridad 4: defaults
    return {
        "chunk_sec":        CHUNK_SEC,
        "frames_per_chunk": FRAMES_PER_CHUNK,
        "fuente":           "default",
        "nivel_id":         None,
        "nivel_nombre":     "default",
    }


# ═══════════════════════════════════════════════════════════════
# EXTRACCIÓN
# ═══════════════════════════════════════════════════════════════

def _extraer_frames(video_path: str, frames_dir: str,
                     chunk_sec: int,
                     frames_per_chunk: int) -> dict:
    """
    Extrae N frames de cada bloque del video.

    Los frames se distribuyen uniformemente dentro del bloque.
    Por ejemplo: chunk_sec=10, frames_per_chunk=5
    → frames en los segundos 0, 2, 4, 6, 8 del bloque
    """
    os.makedirs(frames_dir, exist_ok=True)

    cap          = cv2.VideoCapture(video_path)
    fps          = cap.get(cv2.CAP_PROP_FPS) or 25
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duracion     = int(total_frames / fps)
    f_chunk      = int(fps * chunk_sec)

    # Distribuir frames uniformemente dentro del bloque
    # Si frames_per_chunk = 5 y chunk_sec = 10:
    #   step = 10 / 5 = 2 segundos
    # Si frames_per_chunk = 10 y chunk_sec = 10:
    #   step = 10 / 10 = 1 segundo (1 fps)
    if frames_per_chunk > 0:
        step_seg = chunk_sec / frames_per_chunk
    else:
        step_seg = chunk_sec
    f_step = max(1, int(fps * step_seg))

    n_bloques = len(range(0, total_frames, f_chunk))

    print(f"  Video: {os.path.basename(video_path)}")
    print(f"  Duración: {_seg_a_min(duracion)} min  |  "
          f"Bloques: {n_bloques} x {frames_per_chunk} frames\n")

    bloques = []
    n_ok = n_err = 0

    for idx, i in enumerate(tqdm(range(0, total_frames, f_chunk),
                                  desc="  Extrayendo", total=n_bloques)):
        t0 = i / fps
        t1 = min(t0 + chunk_sec, duracion)

        bloque_dir = os.path.join(frames_dir, f"bloque_{idx:04d}")
        os.makedirs(bloque_dir, exist_ok=True)

        paths = []
        for j in range(frames_per_chunk):
            fp = i + j * f_step
            if fp >= total_frames:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, fp)
            ret, frame = cap.read()
            if not ret:
                continue
            h, w = frame.shape[:2]
            sm = cv2.resize(frame, (MAX_WIDTH, int(h * MAX_WIDTH / w)))
            ruta = os.path.join(bloque_dir, f"frame_{j}.jpg")
            Image.fromarray(
                cv2.cvtColor(sm, cv2.COLOR_BGR2RGB)
            ).save(ruta, quality=85)
            paths.append(ruta)

        bloques.append({
            "bloque":      idx,
            "t_inicio":    round(t0, 2),
            "t_fin":       round(t1, 2),
            "t_inicio_mm": _seg_a_min(int(t0)),
            "t_fin_mm":    _seg_a_min(int(t1)),
            "directorio":  bloque_dir,
            "frames":      paths,
            "n_frames":    len(paths),
        })

        if paths:
            n_ok += 1
        else:
            n_err += 1

    cap.release()

    return {
        "video":         os.path.basename(video_path),
        "duracion_s":    duracion,
        "duracion_mm":   _seg_a_min(duracion),
        "chunk_sec":     chunk_sec,
        "frames_chunk":  frames_per_chunk,
        "step_seg":      round(step_seg, 2),
        "max_width":     MAX_WIDTH,
        "total_bloques": n_bloques,
        "bloques_ok":    n_ok,
        "bloques_error": n_err,
        "frames_dir":    frames_dir,
        "bloques":       bloques,
    }


# ═══════════════════════════════════════════════════════════════
# FUNCIONES DE LECTURA — usadas por raw.py
# ═══════════════════════════════════════════════════════════════

def leer_indice(rutas: dict):
    """Lee el índice de frames. Devuelve dict o None."""
    index_path = os.path.join(
        os.path.dirname(rutas["frames_dir"]), "frames_index.json"
    )
    if not os.path.exists(index_path):
        return None
    with open(index_path, "r", encoding="utf-8") as f:
        return json.load(f)


def obtener_frames_bloque(indice: dict, num_bloque: int) -> list:
    """Rutas de frames de un bloque específico."""
    bloques = indice.get("bloques", [])
    if num_bloque >= len(bloques):
        return []
    return bloques[num_bloque].get("frames", [])


def obtener_metadata_bloque(indice: dict, num_bloque: int) -> dict:
    """Metadata de tiempo de un bloque."""
    bloques = indice.get("bloques", [])
    if num_bloque >= len(bloques):
        return {}
    b = bloques[num_bloque]
    return {
        "t_inicio":    b.get("t_inicio", 0),
        "t_fin":       b.get("t_fin", 0),
        "t_inicio_mm": b.get("t_inicio_mm", "00:00"),
        "t_fin_mm":    b.get("t_fin_mm", "00:00"),
    }


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _limpiar_frames(frames_dir: str):
    import shutil
    if os.path.exists(frames_dir):
        shutil.rmtree(frames_dir)
    os.makedirs(frames_dir, exist_ok=True)
    print("  Frames anteriores eliminados.\n")


def _mostrar_resumen(indice: dict):
    total_f = sum(b.get("n_frames", 0) for b in indice.get("bloques", []))
    tam = _calcular_tamano(indice.get("frames_dir", ""))
    print("  Fase 2 completada:")
    print(f"    Bloques:  {indice.get('bloques_ok', 0)} OK  "
          f"({indice.get('bloques_error', 0)} errores)")
    print(f"    Frames:   {total_f} imágenes")
    if tam:
        print(f"    Tamaño:   {tam:.1f} MB en disco")
    print()


def _calcular_tamano(directorio: str) -> float:
    if not os.path.exists(directorio):
        return 0.0
    total = 0
    for raiz, _, archivos in os.walk(directorio):
        for a in archivos:
            try:
                total += os.path.getsize(os.path.join(raiz, a))
            except OSError:
                pass
    return total / (1024 * 1024)


def _seg_a_min(s: int) -> str:
    return f"{s//60:02d}:{s%60:02d}"


def _sep(titulo: str = ""):
    print(f"\n{'═'*56}")
    if titulo:
        print(f"  {titulo}")
        print(f"{'═'*56}")
```

### `core\generador_rubrica.py`

```python
# -*- coding: utf-8 -*-
"""
generador_rubrica.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Generación de rúbricas con IA (Qwen 2.5:7b).

Estrategia: NO generar toda la rúbrica de un golpe (alucinaría y daría
respuestas inconsistentes). Generar por partes:
  1. Áreas con descripciones
  2. Ítems para cada área
  3. Descripciones de los 4 niveles por ítem

Cada función llama a Qwen una vez y devuelve estructura JSON
para que el frontend muestre progreso y permita edición.
═══════════════════════════════════════════════════════════════
"""
import json
import re
from ollama import chat

MODELO_DEFECTO = "qwen2.5:7b"
TEMPERATURA    = 0.3     # algo de creatividad pero no demasiado
NUM_CTX        = 8192


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _bloque_contexto(contexto: dict) -> str:
    """
    Construye el bloque de contexto estructurado a partir de los 6 campos
    del módulo libre. Se usa al inicio de cada prompt.
    """
    bloque = "CONTEXTO DEL ANÁLISIS:\n"
    bloque += f"- Tipo de evento: {contexto.get('tipo_evento', '—')}\n"
    bloque += f"- Rol del evaluado: {contexto.get('rol_evaluado', '—')}\n"
    if contexto.get("participantes"):
        bloque += f"- Otros participantes: {contexto['participantes']}\n"
    if contexto.get("foco_analisis"):
        bloque += f"- Foco del análisis: {contexto['foco_analisis']}\n"
    if contexto.get("objetivo_evaluacion"):
        bloque += f"- Objetivo de la evaluación: {contexto['objetivo_evaluacion']}\n"
    if contexto.get("contexto_adicional"):
        bloque += f"- Contexto adicional: {contexto['contexto_adicional']}\n"
    return bloque


# Instrucción de idioma que se añade SIEMPRE al final de cada prompt.
# Esto es importante porque Qwen 2.5 está fuertemente entrenado en chino
# y a veces responde en ese idioma sin aviso.
_FORZAR_ESPANOL = (
    "\n\nIDIOMA: Tu respuesta DEBE estar 100% en español. "
    "Nombres, descripciones, etiquetas: TODO en español. "
    "NO uses chino, inglés ni ningún otro idioma."
)


def _llamar_qwen(prompt: str, modelo: str = MODELO_DEFECTO,
                  temperatura: float = TEMPERATURA) -> str:
    """Llamada simple a Qwen, devuelve el texto de la respuesta."""
    res = chat(
        model=modelo,
        messages=[{"role": "user", "content": prompt}],
        options={
            "num_ctx":     NUM_CTX,
            "temperature": temperatura,
            # num_predict alto: evita que la respuesta JSON se corte a
            # la mitad. Generar 4 niveles con descripciones puede superar
            # los 1000 tokens; sin este límite Ollama trunca por defecto.
            "num_predict": 2048,
        }
    )
    return res.message.content.strip()


def _extraer_json(texto: str) -> dict:
    """
    Extrae un objeto JSON de la respuesta del modelo.
    El modelo puede envolverlo en markdown (```json ... ```) o agregar
    texto antes/después. Esta función limpia todo eso.
    """
    # Quitar bloques markdown
    texto = re.sub(r"```(?:json)?\s*", "", texto)
    texto = re.sub(r"```\s*", "", texto)

    # Buscar el primer { y el último }
    inicio = texto.find("{")
    fin    = texto.rfind("}")

    if inicio == -1 or fin == -1:
        raise ValueError(f"No se encontró JSON en la respuesta:\n{texto[:300]}")

    json_texto = texto[inicio:fin+1]

    try:
        return json.loads(json_texto)
    except json.JSONDecodeError:
        # Intento de reparación: la respuesta pudo cortarse a la mitad.
        # Se intenta cerrar strings, arrays y objetos abiertos.
        reparado = _reparar_json_truncado(texto[inicio:])
        if reparado is not None:
            try:
                return json.loads(reparado)
            except json.JSONDecodeError:
                pass
        # Si no se pudo reparar, error claro
        try:
            json.loads(json_texto)
        except json.JSONDecodeError as e:
            raise ValueError(
                f"JSON inválido: {e}\n"
                f"Texto recibido:\n{json_texto[:500]}"
            )


def _reparar_json_truncado(texto: str):
    """
    Intenta reparar un JSON que se cortó a la mitad (respuesta truncada).
    Cierra el string abierto si lo hay, y balancea corchetes/llaves.
    Devuelve el texto reparado o None si no es viable.
    """
    s = texto.strip()
    if not s.startswith("{"):
        return None

    # Recorrer para saber si quedamos dentro de un string y contar
    # llaves/corchetes abiertos (ignorando los que están dentro de strings)
    en_string = False
    escapado = False
    pila = []
    for ch in s:
        if escapado:
            escapado = False
            continue
        if ch == "\\":
            escapado = True
            continue
        if ch == '"':
            en_string = not en_string
            continue
        if en_string:
            continue
        if ch in "{[":
            pila.append(ch)
        elif ch == "}":
            if pila and pila[-1] == "{":
                pila.pop()
        elif ch == "]":
            if pila and pila[-1] == "[":
                pila.pop()

    reparado = s
    # Si quedó un string abierto, cerrarlo
    if en_string:
        reparado += '"'
    # Quitar una posible coma colgante al final
    reparado = re.sub(r",\s*$", "", reparado)
    # Cerrar estructuras abiertas en orden inverso
    for ch in reversed(pila):
        reparado += "}" if ch == "{" else "]"

    return reparado


# ═══════════════════════════════════════════════════════════════
# PASO 1: GENERAR ÁREAS
# ═══════════════════════════════════════════════════════════════

def generar_areas(contexto: dict, num_areas: int = 4) -> list:
    """
    Genera N áreas de evaluación basadas en el contexto del usuario.

    Args:
        contexto: dict con los 6 campos del módulo libre
        num_areas: cantidad de áreas a generar (2-8)

    Returns:
        list de dicts: [{"nombre": "...", "descripcion": "..."}, ...]
    """
    num_areas = max(2, min(8, num_areas))

    prompt = (
        f"{_bloque_contexto(contexto)}\n"
        f"TAREA:\n"
        f"Diseña {num_areas} áreas de evaluación para una rúbrica de evaluación de "
        f"{contexto.get('tipo_evento', 'el evento')}.\n\n"
        f"Las áreas deben:\n"
        f"- Ser dimensiones complementarias (no solapadas) que en conjunto cubran "
        f"el foco del análisis\n"
        f"- Ser observables en video (no requerir información externa)\n"
        f"- Estar formuladas como sustantivos o frases sustantivas (ej: 'Comunicación verbal', "
        f"'Manejo del espacio'), NO como preguntas\n\n"
        f"FORMATO de respuesta — JSON estricto, SIN texto antes ni después:\n"
        f"{{\n"
        f'  "areas": [\n'
        f'    {{"nombre": "Nombre del área", "descripcion": "Descripción breve (1-2 oraciones)"}},\n'
        f'    ...\n'
        f"  ]\n"
        f"}}"
        f"{_FORZAR_ESPANOL}"
    )

    respuesta = _llamar_qwen(prompt)
    data = _extraer_json(respuesta)

    areas = data.get("areas", [])
    if not areas:
        raise ValueError("Qwen no devolvió áreas")

    # Limpieza y validación
    areas_limpias = []
    for a in areas[:num_areas]:
        if isinstance(a, dict) and a.get("nombre"):
            areas_limpias.append({
                "nombre":      str(a.get("nombre", "")).strip(),
                "descripcion": str(a.get("descripcion", "")).strip(),
            })

    if not areas_limpias:
        raise ValueError("Las áreas devueltas no tienen estructura válida")

    return areas_limpias


# ═══════════════════════════════════════════════════════════════
# PASO 2: GENERAR ÍTEMS DE UN ÁREA
# ═══════════════════════════════════════════════════════════════

def generar_items(contexto: dict, area: dict,
                   num_items: int = 4,
                   otras_areas: list = None) -> list:
    """
    Genera N ítems para un área específica.

    Args:
        contexto: dict con los 6 campos
        area: dict con {"nombre", "descripcion"} del área actual
        num_items: cantidad de ítems a generar (2-6)
        otras_areas: lista de las demás áreas (para evitar solapamiento)

    Returns:
        list de dicts: [{"nombre": "...", "descripcion": "..."}, ...]
    """
    num_items = max(2, min(6, num_items))
    otras_areas = otras_areas or []

    otras_areas_txt = ""
    if otras_areas:
        nombres = [a.get("nombre", "") for a in otras_areas if a.get("nombre")]
        if nombres:
            otras_areas_txt = (
                f"\nIMPORTANTE: estas otras áreas YA existen en la rúbrica:\n"
                f"{', '.join(nombres)}\n"
                f"Tus ítems deben enfocarse en '{area['nombre']}' "
                f"sin solaparse con esas otras áreas.\n"
            )

    prompt = (
        f"{_bloque_contexto(contexto)}\n"
        f"ÁREA ACTUAL:\n"
        f"- Nombre: {area['nombre']}\n"
        f"- Descripción: {area.get('descripcion', '—')}\n"
        f"{otras_areas_txt}\n"
        f"TAREA:\n"
        f"Diseña {num_items} ítems específicos y observables dentro del área "
        f"'{area['nombre']}'.\n\n"
        f"Cada ítem debe:\n"
        f"- Evaluar UN solo aspecto concreto del desempeño (no varios mezclados)\n"
        f"- Ser observable en video (verificable mirando o escuchando)\n"
        f"- Estar formulado como sustantivo o frase sustantiva (ej: 'Claridad del mensaje')\n\n"
        f"FORMATO de respuesta — JSON estricto, SIN texto antes ni después:\n"
        f"{{\n"
        f'  "items": [\n'
        f'    {{"nombre": "Nombre del ítem", "descripcion": "Qué evalúa exactamente (1-2 oraciones)"}},\n'
        f'    ...\n'
        f"  ]\n"
        f"}}"
        f"{_FORZAR_ESPANOL}"
    )

    respuesta = _llamar_qwen(prompt)
    data = _extraer_json(respuesta)

    items = data.get("items", [])
    if not items:
        raise ValueError(f"Qwen no devolvió ítems para el área '{area['nombre']}'")

    items_limpios = []
    for it in items[:num_items]:
        if isinstance(it, dict) and it.get("nombre"):
            items_limpios.append({
                "nombre":      str(it.get("nombre", "")).strip(),
                "descripcion": str(it.get("descripcion", "")).strip(),
            })

    if not items_limpios:
        raise ValueError("Los ítems devueltos no tienen estructura válida")

    return items_limpios


# ═══════════════════════════════════════════════════════════════
# PASO 3: GENERAR NIVELES DE UN ÍTEM
# ═══════════════════════════════════════════════════════════════

def generar_niveles(contexto: dict, area: dict, item: dict,
                     etiquetas: list = None) -> list:
    """
    Genera los 4 niveles de dominio para un ítem específico.

    Args:
        contexto: dict con los 6 campos
        area: dict del área padre
        item: dict con {"nombre", "descripcion"} del ítem
        etiquetas: lista opcional de 4 etiquetas a usar.
                   Si None, usa ["Inicial", "Básico", "Competente", "Destacado"]

    Returns:
        list de 4 dicts: [{"numero": 1, "etiqueta": "...", "descripcion": "..."}, ...]
    """
    if not etiquetas or len(etiquetas) != 4:
        etiquetas = ["Inicial", "Básico", "Competente", "Destacado"]

    prompt = (
        f"{_bloque_contexto(contexto)}\n"
        f"ÁREA: {area['nombre']}\n"
        f"ÍTEM A EVALUAR:\n"
        f"- Nombre: {item['nombre']}\n"
        f"- Descripción: {item.get('descripcion', '—')}\n\n"
        f"TAREA:\n"
        f"Diseña los 4 niveles de dominio para este ítem, en orden ascendente "
        f"de calidad.\n\n"
        f"Cada nivel debe:\n"
        f"- Describir un comportamiento OBSERVABLE específico (no abstracto)\n"
        f"- Ser claramente distinguible de los otros niveles\n"
        f"- Tener descripciones de 1-2 oraciones\n"
        f"- Usar las etiquetas: 1={etiquetas[0]}, 2={etiquetas[1]}, "
        f"3={etiquetas[2]}, 4={etiquetas[3]}\n\n"
        f"FORMATO de respuesta — JSON estricto, SIN texto antes ni después:\n"
        f"{{\n"
        f'  "niveles": [\n'
        f'    {{"numero": 1, "etiqueta": "{etiquetas[0]}", "descripcion": "..."}},\n'
        f'    {{"numero": 2, "etiqueta": "{etiquetas[1]}", "descripcion": "..."}},\n'
        f'    {{"numero": 3, "etiqueta": "{etiquetas[2]}", "descripcion": "..."}},\n'
        f'    {{"numero": 4, "etiqueta": "{etiquetas[3]}", "descripcion": "..."}}\n'
        f"  ]\n"
        f"}}"
        f"{_FORZAR_ESPANOL}"
    )

    respuesta = _llamar_qwen(prompt)
    data = _extraer_json(respuesta)

    niveles = data.get("niveles", [])
    if not niveles:
        raise ValueError(f"Qwen no devolvió niveles para '{item['nombre']}'")

    # Asegurar que tenemos exactamente 4 niveles en orden correcto
    niveles_dict = {}
    for n in niveles:
        if isinstance(n, dict):
            num = n.get("numero")
            if num in (1, 2, 3, 4):
                niveles_dict[num] = {
                    "numero":      num,
                    "etiqueta":    str(n.get("etiqueta", etiquetas[num-1])).strip(),
                    "descripcion": str(n.get("descripcion", "")).strip(),
                }

    # Rellenar niveles faltantes con placeholders
    niveles_final = []
    for i in range(1, 5):
        if i in niveles_dict:
            niveles_final.append(niveles_dict[i])
        else:
            niveles_final.append({
                "numero":      i,
                "etiqueta":    etiquetas[i-1],
                "descripcion": "(IA no proporcionó descripción para este nivel — edita manualmente)",
            })

    return niveles_final


# ═══════════════════════════════════════════════════════════════
# REGENERAR UN ÍTEM (Fase C.5 — mejora)
# ═══════════════════════════════════════════════════════════════

def regenerar_item(contexto: dict, area: dict,
                    instruccion_usuario: str,
                    etiquetas: list = None,
                    otros_items: list = None) -> dict:
    """
    Regenera un ítem completo (nombre + descripción + 4 niveles)
    basándose en una instrucción específica del usuario.

    Útil cuando el usuario quiere reemplazar un ítem por algo más
    específico (ej: "evaluar la compostura, que no haga caras ni risas").

    Args:
        contexto: dict con los 6 campos del módulo libre
        area: dict del área padre {"nombre": "...", "descripcion": "..."}
        instruccion_usuario: texto libre describiendo qué quiere evaluar
        etiquetas: lista opcional de 4 etiquetas de niveles
        otros_items: lista opcional de otros ítems del área (para evitar duplicados)

    Returns:
        dict: {
            "nombre": "...",
            "descripcion": "...",
            "niveles": [{"numero": 1, "etiqueta": "...", "descripcion": "..."}, ...]
        }
    """
    if not etiquetas or len(etiquetas) != 4:
        etiquetas = ["Inicial", "Básico", "Competente", "Destacado"]

    otros_items = otros_items or []
    otros_items_txt = ""
    if otros_items:
        nombres = [it.get("nombre", "") for it in otros_items if it.get("nombre")]
        if nombres:
            otros_items_txt = (
                f"\nOtros ítems que ya existen en esta área:\n"
                f"  - {chr(10).join('  - ' + n for n in nombres)}\n"
                f"Tu nuevo ítem NO debe duplicar estos.\n"
            )

    prompt = (
        f"{_bloque_contexto(contexto)}\n"
        f"ÁREA ACTUAL:\n"
        f"- Nombre: {area['nombre']}\n"
        f"- Descripción: {area.get('descripcion', '—')}\n"
        f"{otros_items_txt}\n"
        f"INSTRUCCIÓN DEL USUARIO:\n"
        f'"{instruccion_usuario}"\n\n'
        f"TAREA:\n"
        f"Diseña UN solo ítem específico que se alinee con la instrucción "
        f"del usuario. El ítem debe incluir:\n"
        f"1. Un nombre conciso (sustantivo o frase sustantiva)\n"
        f"2. Una descripción breve de qué evalúa (1-2 oraciones)\n"
        f"3. Los 4 niveles de dominio observables, etiquetados así:\n"
        f"   1={etiquetas[0]}, 2={etiquetas[1]}, 3={etiquetas[2]}, 4={etiquetas[3]}\n\n"
        f"Cada nivel debe describir un comportamiento OBSERVABLE específico.\n\n"
        f"FORMATO de respuesta — JSON estricto, SIN texto antes ni después:\n"
        f"{{\n"
        f'  "nombre": "Nombre del ítem",\n'
        f'  "descripcion": "Qué evalúa este ítem",\n'
        f'  "niveles": [\n'
        f'    {{"numero": 1, "etiqueta": "{etiquetas[0]}", "descripcion": "..."}},\n'
        f'    {{"numero": 2, "etiqueta": "{etiquetas[1]}", "descripcion": "..."}},\n'
        f'    {{"numero": 3, "etiqueta": "{etiquetas[2]}", "descripcion": "..."}},\n'
        f'    {{"numero": 4, "etiqueta": "{etiquetas[3]}", "descripcion": "..."}}\n'
        f"  ]\n"
        f"}}"
        f"{_FORZAR_ESPANOL}"
    )

    respuesta = _llamar_qwen(prompt)
    data = _extraer_json(respuesta)

    nombre = str(data.get("nombre", "")).strip()
    descripcion = str(data.get("descripcion", "")).strip()
    niveles_raw = data.get("niveles", [])

    if not nombre:
        raise ValueError("Qwen no devolvió un nombre válido para el ítem")

    # Procesar niveles igual que en generar_niveles
    niveles_dict = {}
    for n in niveles_raw:
        if isinstance(n, dict):
            num = n.get("numero")
            if num in (1, 2, 3, 4):
                niveles_dict[num] = {
                    "numero":      num,
                    "etiqueta":    str(n.get("etiqueta", etiquetas[num-1])).strip(),
                    "descripcion": str(n.get("descripcion", "")).strip(),
                }

    niveles_final = []
    for i in range(1, 5):
        if i in niveles_dict:
            niveles_final.append(niveles_dict[i])
        else:
            niveles_final.append({
                "numero":      i,
                "etiqueta":    etiquetas[i-1],
                "descripcion": "(IA no proporcionó descripción — edita manualmente)",
            })

    return {
        "nombre":      nombre,
        "descripcion": descripcion,
        "niveles":     niveles_final,
    }


# ═══════════════════════════════════════════════════════════════
# CONVERSIÓN A FORMATO .TXT
# ═══════════════════════════════════════════════════════════════

def rubrica_a_txt(titulo: str, areas: list) -> str:
    """
    Convierte la estructura de rúbrica generada a formato .txt
    compatible con ArgoSapiens.

    Args:
        titulo: nombre de la rúbrica
        areas: lista de áreas, cada una con sus ítems y niveles
               estructura: [
                 {
                   "nombre": "...",
                   "descripcion": "...",
                   "items": [
                     {
                       "nombre": "...",
                       "descripcion": "...",
                       "niveles": [
                         {"numero": 1, "etiqueta": "...", "descripcion": "..."},
                         ...
                       ]
                     },
                     ...
                   ]
                 },
                 ...
               ]

    Returns:
        str con el contenido .txt formateado
    """
    lines = [
        f"RÚBRICA: {titulo}",
        "",
        "=" * 63,
        "ÁREAS GENERALES",
        "=" * 63,
        "",
    ]

    for i, area in enumerate(areas, 1):
        lines.append(f"ÁREA {i}: {area['nombre']}")
        lines.append(f"DESCRIPCIÓN: {area.get('descripcion', '')}")
        lines.append("")

    lines.extend([
        "",
        "=" * 63,
        "ITEMS POR ÁREA",
        "=" * 63,
        "",
    ])

    for i, area in enumerate(areas, 1):
        lines.append("-" * 45)
        lines.append(f"ÁREA {i}: {area['nombre']}")
        lines.append("-" * 45)
        lines.append("")
        for j, item in enumerate(area.get("items", []), 1):
            lines.append(f"ITEM {i}.{j}: {item['nombre']}")
            lines.append(f"DESCRIPCIÓN: {item.get('descripcion', '')}")
            lines.append("")
        lines.append("")

    lines.extend([
        "=" * 63,
        "NIVELES DE DOMINIO POR ITEM",
        "=" * 63,
        "",
    ])

    # Construir cabecera con las etiquetas del primer ítem (todos deberían usar las mismas)
    primer_item = None
    for area in areas:
        for item in area.get("items", []):
            if item.get("niveles"):
                primer_item = item
                break
        if primer_item:
            break

    if primer_item and len(primer_item.get("niveles", [])) == 4:
        etiquetas = [n.get("etiqueta", "") for n in primer_item["niveles"]]
        lines.append(
            f"NIVELES: 1={etiquetas[0]} | 2={etiquetas[1]} | "
            f"3={etiquetas[2]} | 4={etiquetas[3]}"
        )
    else:
        lines.append("NIVELES: 1=Inicial | 2=Básico | 3=Competente | 4=Destacado")

    lines.append("")
    lines.append("")

    for i, area in enumerate(areas, 1):
        for j, item in enumerate(area.get("items", []), 1):
            lines.append(f"--- ITEM {i}.{j}: {item['nombre']} ---")
            for nivel in item.get("niveles", []):
                num = nivel.get("numero", "?")
                etq = nivel.get("etiqueta", "")
                desc = nivel.get("descripcion", "")
                lines.append(f"NIVEL {num} ({etq}): {desc}")
            lines.append("")
            lines.append("")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════
# CLI de prueba
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    contexto_prueba = {
        "tipo_evento": "sesión de mentoría profesional",
        "rol_evaluado": "mentor",
        "participantes": "mentee universitario",
        "foco_analisis": "técnicas de coaching, escucha activa, retroalimentación",
        "objetivo_evaluacion": "evaluar calidad del acompañamiento del mentor",
        "contexto_adicional": "primera sesión de mentoría del semestre",
    }

    print("Generando áreas...")
    areas = generar_areas(contexto_prueba, num_areas=3)
    for a in areas:
        print(f"  - {a['nombre']}: {a['descripcion'][:80]}...")

    print("\nGenerando ítems para primera área...")
    items = generar_items(contexto_prueba, areas[0], num_items=3, otras_areas=areas[1:])
    for it in items:
        print(f"  - {it['nombre']}: {it['descripcion'][:80]}...")

    print("\nGenerando niveles para primer ítem...")
    niveles = generar_niveles(contexto_prueba, areas[0], items[0])
    for n in niveles:
        print(f"  - Nivel {n['numero']} ({n['etiqueta']}): {n['descripcion'][:80]}...")
```

### `core\hardware.py`

```python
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
```

### `core\modulos.py`

```python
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
```

### `core\niveles.py`

```python
# -*- coding: utf-8 -*-
"""
niveles.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Sistema de niveles de complejidad de análisis.

Cada nivel determina cuántos frames se extraen del video y se
envían a Gemma para análisis visual. Los modelos NO cambian
entre niveles — eso se decidió como una sección "Avanzado" futura.

NIVELES DEFINIDOS:
  - bajo     : 0.2 fps (chunks de 10s, 2 frames)
  - estandar : 0.5 fps (chunks de 10s, 5 frames)
  - alto     : 1.0 fps (chunks de 10s, 10 frames)
  - maximo   : 2.0 fps (chunks de 5s, 10 frames)

USO:
  from core import niveles
  config = niveles.resolver("estandar")
  # config = {"chunk_sec": 10, "frames_per_chunk": 5, ...}

═══════════════════════════════════════════════════════════════
"""

# ═══════════════════════════════════════════════════════════════
# DEFINICIONES DE NIVELES
# ═══════════════════════════════════════════════════════════════
# Cada nivel es la combinación de:
#   - chunk_sec:        duración de cada bloque de video (en segundos)
#   - frames_per_chunk: cuántos frames se envían a Gemma por bloque
#
# La frecuencia efectiva (fps) se deriva: frames_per_chunk / chunk_sec
#
# Mantener la regla: ningún chunk supera 10 frames simultáneos
# (limitación práctica de Gemma 4B con múltiples imágenes).

NIVELES = {
    "bajo": {
        "id":              "bajo",
        "nombre":          "Bajo",
        "descripcion":     "Análisis ligero, ideal para pruebas o equipos modestos.",
        "chunk_sec":       10,
        "frames_per_chunk": 2,
        "fps":             0.2,
        "frames_por_min":  12,
        "color":           "#6B7280",  # gris
    },
    "estandar": {
        "id":              "estandar",
        "nombre":          "Estándar",
        "descripcion":     "Análisis equilibrado para uso general. Recomendado por defecto.",
        "chunk_sec":       10,
        "frames_per_chunk": 5,
        "fps":             0.5,
        "frames_por_min":  30,
        "color":           "#2563EB",  # azul
    },
    "alto": {
        "id":              "alto",
        "nombre":          "Alto",
        "descripcion":     "Análisis detallado, captura matices de gestualidad.",
        "chunk_sec":       10,
        "frames_per_chunk": 10,
        "fps":             1.0,
        "frames_por_min":  60,
        "color":           "#D97706",  # ámbar
    },
    "maximo": {
        "id":              "maximo",
        "nombre":          "Máximo",
        "descripcion":     "Análisis exhaustivo para investigación. Tiempo de procesamiento alto.",
        "chunk_sec":       5,    # chunks más cortos para no saturar Gemma con 20 frames
        "frames_per_chunk": 10,
        "fps":             2.0,
        "frames_por_min":  120,
        "color":           "#B91C1C",  # rojo
    },
}


# Recomendaciones por módulo
# Estas indican qué nivel viene preseleccionado en el wizard
NIVELES_RECOMENDADOS = {
    "observacion_clase":  "estandar",
    "entrevista_clinica": "alto",
    "oratoria":           "estandar",
    "libre":              "estandar",  # módulo libre futuro
}


# Nivel por defecto si todo lo demás falla
NIVEL_DEFECTO = "estandar"


# ═══════════════════════════════════════════════════════════════
# FUNCIONES PÚBLICAS
# ═══════════════════════════════════════════════════════════════

def resolver(nivel_id: str) -> dict:
    """
    Devuelve la configuración completa de un nivel.

    Args:
        nivel_id: 'bajo' | 'estandar' | 'alto' | 'maximo'

    Returns:
        dict con la configuración del nivel.
        Si nivel_id no es válido, devuelve el nivel por defecto (estándar).

    Ejemplo:
        config = resolver("alto")
        # → {"chunk_sec": 10, "frames_per_chunk": 10, "fps": 1.0, ...}
    """
    if not nivel_id:
        return NIVELES[NIVEL_DEFECTO]

    nivel_id = nivel_id.strip().lower()
    if nivel_id not in NIVELES:
        return NIVELES[NIVEL_DEFECTO]

    return NIVELES[nivel_id]


def recomendado_para_modulo(modulo_id: str) -> str:
    """
    Devuelve el nivel recomendado para un módulo específico.

    Args:
        modulo_id: 'observacion_clase' | 'entrevista_clinica' | 'oratoria' | 'libre'

    Returns:
        nombre del nivel recomendado (string).
        Si el módulo no existe, devuelve 'estandar'.
    """
    if not modulo_id:
        return NIVEL_DEFECTO
    return NIVELES_RECOMENDADOS.get(modulo_id.strip().lower(), NIVEL_DEFECTO)


def listar() -> list:
    """
    Devuelve la lista completa de niveles, ordenados de menor a mayor.
    Útil para el frontend (mostrar opciones en el wizard).
    """
    return [NIVELES[k] for k in ["bajo", "estandar", "alto", "maximo"]]


def estimar_frames_totales(nivel_id: str, duracion_segundos: int) -> int:
    """
    Estima cuántos frames se extraerán de un video de duración dada
    para un nivel específico.

    Útil para mostrar al usuario "se procesarán N frames" en la confirmación.

    Args:
        nivel_id: nombre del nivel
        duracion_segundos: duración total del video en segundos

    Returns:
        número estimado de frames
    """
    config = resolver(nivel_id)
    chunks = max(1, duracion_segundos // config["chunk_sec"])
    return chunks * config["frames_per_chunk"]


def estimar_tiempo_analisis(nivel_id: str, duracion_segundos: int,
                              num_items_rubrica: int = 15) -> dict:
    """
    Estima el tiempo total que tomará el análisis en este nivel.

    Estimaciones calibradas con mediciones REALES en RTX 4060:
      - Whisper transcripción: ~8% del tiempo del video
      - Frames extraction: ~1 seg / 10 frames
      - Gemma raw analysis: ~1.1 seg / FRAME (escala con frames_per_chunk)
      - Qwen evaluation: ~10 seg / ítem de rúbrica

    Calibración basada en análisis real:
      - Video 11:47 min, nivel Alto (71 bloques × 10 frames):
        Gemma tardó 13:09 (~11.1 s/bloque = 1.11 s/frame)
        Qwen tardó 2:36 (~10.4 s/ítem)
        Whisper tardó 57s (~8% del video)
      - Video 21:51 min, nivel Estándar (132 bloques × 5 frames):
        Gemma tardó 15:32 (~7.07 s/bloque = 1.41 s/frame)
        Qwen tardó 3:45 (~15 s/ítem)
        Whisper tardó 96s (~7% del video)

    Args:
        nivel_id:              nombre del nivel
        duracion_segundos:     duración del video
        num_items_rubrica:     cantidad de ítems en la rúbrica

    Returns:
        dict con desglose y total
    """
    config = resolver(nivel_id)
    chunks = max(1, duracion_segundos // config["chunk_sec"])
    frames_totales = chunks * config["frames_per_chunk"]

    # Fases calibradas con datos reales
    seg_whisper  = duracion_segundos * 0.08            # 8% de duración
    seg_frames   = frames_totales / 10                 # 1s por cada 10 frames
    seg_gemma    = frames_totales * 1.2                # ~1.2s por frame
    seg_qwen     = num_items_rubrica * 12              # ~12s por ítem
    seg_overhead = 30                                  # carga modelos, PDF, etc.

    total = seg_whisper + seg_frames + seg_gemma + seg_qwen + seg_overhead

    return {
        "nivel":               nivel_id,
        "chunks":              chunks,
        "frames_totales":      frames_totales,
        "seg_whisper":         round(seg_whisper),
        "seg_frames":          round(seg_frames),
        "seg_gemma":           round(seg_gemma),
        "seg_qwen":            round(seg_qwen),
        "seg_overhead":        round(seg_overhead),
        "seg_total":           round(total),
        "min_total":           round(total / 60, 1),
    }


# ═══════════════════════════════════════════════════════════════
# CLI para pruebas
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("\n" + "═" * 60)
    print("  ARGOSAPIENS — SISTEMA DE NIVELES")
    print("═" * 60 + "\n")

    print("  Niveles disponibles:")
    print("  " + "─" * 56)
    for nivel in listar():
        print(f"  {nivel['nombre']:10s} {nivel['fps']:4.1f} fps  "
              f"({nivel['chunk_sec']}s/{nivel['frames_per_chunk']} frames)  "
              f"= {nivel['frames_por_min']:3d} frames/min")
    print()

    print("  Recomendaciones por módulo:")
    print("  " + "─" * 56)
    for mod, nivel in NIVELES_RECOMENDADOS.items():
        print(f"    {mod:25s} → {nivel}")
    print()

    print("  Ejemplo: Video de 15 minutos (900s) con 15 ítems:")
    print("  " + "─" * 56)
    for nivel_id in ["bajo", "estandar", "alto", "maximo"]:
        est = estimar_tiempo_analisis(nivel_id, 900, 15)
        print(f"    {nivel_id:10s}: {est['frames_totales']:4d} frames, "
              f"~{est['min_total']:5.1f} min")
    print()
```

### `core\pdf.py`

```python
# -*- coding: utf-8 -*-
"""
pdf.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Generador de reportes PDF profesionales.

Estilo: sobrio profesional (azul marino + grises corporativos).
Lee desde reporte.json (no del TXT) para soportar ambos modos:
  - Con secciones (Introducción/Desarrollo/Cierre)
  - Sin secciones (Análisis/Evidencia)

USO:
  from core import pdf as mod_pdf
  mod_pdf.generar(ruta_json, ruta_pdf_salida)
═══════════════════════════════════════════════════════════════
"""

import os
import json
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak,
    Table, TableStyle, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas


# ═══════════════════════════════════════════════════════════════
# PALETA CORPORATIVA
# ═══════════════════════════════════════════════════════════════

AZUL_MARINO  = colors.HexColor("#1B2A4E")   # Primario
AZUL_MEDIO   = colors.HexColor("#3A5683")   # Secundario
GRIS_OSCURO  = colors.HexColor("#2C2C2C")   # Texto principal
GRIS_MEDIO   = colors.HexColor("#6B7280")   # Texto secundario
GRIS_CLARO   = colors.HexColor("#E5E7EB")   # Fondos
GRIS_MUY_CLARO = colors.HexColor("#F7F8FA")  # Filas alternas
BLANCO       = colors.HexColor("#FFFFFF")

# Colores para niveles de competencia
COLOR_NIVEL = {
    1: colors.HexColor("#B91C1C"),  # Rojo oscuro
    2: colors.HexColor("#D97706"),  # Naranja
    3: colors.HexColor("#2563EB"),  # Azul
    4: colors.HexColor("#15803D"),  # Verde oscuro
    0: GRIS_MEDIO,                  # Error
}


# ═══════════════════════════════════════════════════════════════
# ESTILOS
# ═══════════════════════════════════════════════════════════════

def _crear_estilos() -> dict:
    """Define los estilos tipográficos del reporte."""
    base = getSampleStyleSheet()

    return {
        "titulo_portada": ParagraphStyle(
            "TituloPortada", parent=base["Title"],
            fontName="Helvetica-Bold", fontSize=28,
            textColor=AZUL_MARINO, alignment=TA_CENTER,
            spaceAfter=8, leading=34,
        ),
        "subtitulo_portada": ParagraphStyle(
            "SubtituloPortada", parent=base["Normal"],
            fontName="Helvetica", fontSize=14,
            textColor=GRIS_MEDIO, alignment=TA_CENTER,
            spaceAfter=24, leading=18,
        ),
        "etiqueta_portada": ParagraphStyle(
            "EtiquetaPortada", parent=base["Normal"],
            fontName="Helvetica-Bold", fontSize=10,
            textColor=AZUL_MEDIO, alignment=TA_LEFT,
            spaceBefore=12, spaceAfter=2,
        ),
        "valor_portada": ParagraphStyle(
            "ValorPortada", parent=base["Normal"],
            fontName="Helvetica", fontSize=12,
            textColor=GRIS_OSCURO, alignment=TA_LEFT,
            spaceAfter=2,
        ),
        "h1_area": ParagraphStyle(
            "H1Area", parent=base["Heading1"],
            fontName="Helvetica-Bold", fontSize=16,
            textColor=BLANCO, alignment=TA_LEFT,
            backColor=AZUL_MARINO,
            leftIndent=10, rightIndent=10,
            spaceBefore=16, spaceAfter=8,
            borderPadding=(8, 10, 8, 10),
        ),
        "h1_simple": ParagraphStyle(
            "H1Simple", parent=base["Heading1"],
            fontName="Helvetica-Bold", fontSize=16,
            textColor=AZUL_MARINO, alignment=TA_LEFT,
            spaceBefore=12, spaceAfter=8,
        ),
        "h2_item": ParagraphStyle(
            "H2Item", parent=base["Heading2"],
            fontName="Helvetica-Bold", fontSize=12,
            textColor=AZUL_MARINO, alignment=TA_LEFT,
            spaceBefore=10, spaceAfter=4,
        ),
        "h3_campo": ParagraphStyle(
            "H3Campo", parent=base["Normal"],
            fontName="Helvetica-Bold", fontSize=10,
            textColor=AZUL_MEDIO, alignment=TA_LEFT,
            spaceBefore=4, spaceAfter=2,
        ),
        "descripcion_area": ParagraphStyle(
            "DescArea", parent=base["Normal"],
            fontName="Helvetica-Oblique", fontSize=10,
            textColor=GRIS_MEDIO, alignment=TA_JUSTIFY,
            spaceBefore=2, spaceAfter=10, leading=14,
        ),
        "cuerpo": ParagraphStyle(
            "Cuerpo", parent=base["Normal"],
            fontName="Helvetica", fontSize=10,
            textColor=GRIS_OSCURO, alignment=TA_JUSTIFY,
            spaceAfter=4, leading=14,
        ),
        "cuerpo_evidencia": ParagraphStyle(
            "CuerpoEv", parent=base["Normal"],
            fontName="Helvetica", fontSize=9,
            textColor=GRIS_OSCURO, alignment=TA_LEFT,
            spaceAfter=4, leading=12,
            leftIndent=6,
        ),
        "metadata": ParagraphStyle(
            "Metadata", parent=base["Normal"],
            fontName="Helvetica", fontSize=9,
            textColor=GRIS_MEDIO, alignment=TA_LEFT,
            spaceAfter=2, leading=12,
        ),
    }


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def generar(ruta_json: str, ruta_pdf: str) -> str:
    """
    Genera el reporte PDF a partir del JSON.

    Args:
        ruta_json: ruta al archivo reporte.json
        ruta_pdf:  ruta donde guardar el PDF

    Returns:
        ruta_pdf si se generó correctamente.
    """
    if not os.path.exists(ruta_json):
        raise FileNotFoundError(f"No se encontró: {ruta_json}")

    with open(ruta_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    estilos = _crear_estilos()

    doc = SimpleDocTemplate(
        ruta_pdf,
        pagesize=letter,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title=f"Reporte de Evaluación — {data.get('usuario', '')}",
        author="ArgoSapiens",
    )

    story = []
    _agregar_portada(story, data, estilos)
    story.append(PageBreak())
    _agregar_resumen_ejecutivo(story, data, estilos)
    story.append(PageBreak())
    _agregar_evaluacion_detallada(story, data, estilos)
    story.append(PageBreak())
    _agregar_metadatos(story, data, estilos)

    doc.build(story, onFirstPage=_pie_pagina, onLaterPages=_pie_pagina)

    return ruta_pdf


# ═══════════════════════════════════════════════════════════════
# SECCIÓN 1 — PORTADA
# ═══════════════════════════════════════════════════════════════

def _agregar_portada(story, data, estilos):
    """Genera la primera página: portada."""
    modulo  = data.get("modulo", "evaluación")
    usuario = data.get("usuario", "")
    inst    = data.get("institucion", "")
    fecha   = data.get("fecha", "")
    rubrica = data.get("rubrica", "")
    contexto = data.get("contexto", {})
    duracion_s = data.get("duracion_s", 0)

    # Espaciado superior
    story.append(Spacer(1, 3*cm))

    # Marca / logo placeholder
    story.append(Paragraph(
        "ARGOSAPIENS",
        ParagraphStyle(
            "Marca", fontName="Helvetica-Bold", fontSize=10,
            textColor=AZUL_MEDIO, alignment=TA_CENTER, spaceAfter=2,
        )
    ))
    story.append(Paragraph(
        "Análisis de video con IA local",
        ParagraphStyle(
            "MarcaSub", fontName="Helvetica-Oblique", fontSize=9,
            textColor=GRIS_MEDIO, alignment=TA_CENTER, spaceAfter=40,
        )
    ))

    # Título principal
    story.append(Paragraph(
        "Reporte de Evaluación",
        estilos["titulo_portada"]
    ))
    story.append(Paragraph(
        modulo.capitalize(),
        estilos["subtitulo_portada"]
    ))

    # Línea decorativa
    story.append(HRFlowable(
        width="40%", thickness=2, color=AZUL_MARINO,
        spaceBefore=10, spaceAfter=30, hAlign="CENTER"
    ))

    # Tabla de datos
    filas_portada = []
    filas_portada.append(_fila_portada("Evaluado:", usuario))
    if inst:
        filas_portada.append(_fila_portada("Institución:", inst))

    # Datos contextuales relevantes según módulo
    if contexto.get("materia"):
        materia = contexto["materia"]
        if contexto.get("grado_grupo"):
            materia += f" — {contexto['grado_grupo']}"
        if contexto.get("nivel_educativo"):
            materia += f" ({contexto['nivel_educativo']})"
        filas_portada.append(_fila_portada("Clase:", materia))
        if contexto.get("tema_clase"):
            filas_portada.append(_fila_portada("Tema:", contexto["tema_clase"]))
    elif contexto.get("especialidad") or contexto.get("tipo_entrevista"):
        esp = contexto.get("especialidad", "")
        tipo = contexto.get("tipo_entrevista", "")
        if esp and tipo:
            filas_portada.append(_fila_portada("Especialidad:", f"{esp} ({tipo})"))
        elif esp:
            filas_portada.append(_fila_portada("Especialidad:", esp))
        if contexto.get("motivo_consulta"):
            filas_portada.append(_fila_portada("Motivo:", contexto["motivo_consulta"]))
    elif contexto.get("tipo_discurso") or contexto.get("tema_discurso"):
        if contexto.get("tipo_discurso"):
            filas_portada.append(_fila_portada("Tipo:", contexto["tipo_discurso"]))
        if contexto.get("tema_discurso"):
            filas_portada.append(_fila_portada("Tema:", contexto["tema_discurso"]))
        if contexto.get("publico_objetivo"):
            filas_portada.append(_fila_portada("Audiencia:", contexto["publico_objetivo"]))

    filas_portada.append(_fila_portada(
        "Duración:",
        f"{duracion_s//60:02d}:{duracion_s%60:02d} min"
    ))
    filas_portada.append(_fila_portada("Fecha del análisis:", fecha))
    filas_portada.append(_fila_portada("Rúbrica utilizada:", rubrica))

    tabla = Table(filas_portada, colWidths=[5*cm, 11*cm])
    tabla.setStyle(TableStyle([
        ("VALIGN",      (0, 0), (-1, -1), "TOP"),
        ("ALIGN",       (0, 0), (0, -1),  "RIGHT"),
        ("ALIGN",       (1, 0), (1, -1),  "LEFT"),
        ("TOPPADDING",  (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW",   (0, 0), (-1, -1), 0.5, GRIS_CLARO),
    ]))
    story.append(tabla)


def _fila_portada(etiqueta: str, valor: str):
    """Crea una fila de la tabla de portada."""
    return [
        Paragraph(
            etiqueta,
            ParagraphStyle(
                "Et", fontName="Helvetica-Bold", fontSize=10,
                textColor=AZUL_MEDIO, alignment=TA_LEFT,
            )
        ),
        Paragraph(
            _escape(valor or "—"),
            ParagraphStyle(
                "Va", fontName="Helvetica", fontSize=11,
                textColor=GRIS_OSCURO, alignment=TA_LEFT,
            )
        ),
    ]


# ═══════════════════════════════════════════════════════════════
# SECCIÓN 2 — RESUMEN EJECUTIVO
# ═══════════════════════════════════════════════════════════════

def _agregar_resumen_ejecutivo(story, data, estilos):
    """Página de resumen: tabla de áreas con nivel promedio."""
    story.append(Paragraph(
        "Resumen Ejecutivo", estilos["h1_simple"]
    ))
    story.append(HRFlowable(
        width="100%", thickness=1.5, color=AZUL_MARINO,
        spaceBefore=2, spaceAfter=14
    ))

    story.append(Paragraph(
        "Esta sección muestra los niveles de competencia alcanzados en "
        "cada área evaluada de la rúbrica. Los detalles ítem por ítem "
        "se encuentran en las páginas siguientes.",
        estilos["cuerpo"]
    ))
    story.append(Spacer(1, 14))

    # Tabla resumen
    areas = data.get("areas", [])

    encabezado = [
        Paragraph("<b>Área</b>",
                  ParagraphStyle("h", fontName="Helvetica-Bold",
                                  fontSize=10, textColor=BLANCO)),
        Paragraph("<b>Ítems</b>",
                  ParagraphStyle("h", fontName="Helvetica-Bold",
                                  fontSize=10, textColor=BLANCO,
                                  alignment=TA_CENTER)),
        Paragraph("<b>Nivel promedio</b>",
                  ParagraphStyle("h", fontName="Helvetica-Bold",
                                  fontSize=10, textColor=BLANCO,
                                  alignment=TA_CENTER)),
    ]
    filas = [encabezado]

    sumas_niveles = []
    for area in areas:
        items = area.get("items", [])
        niveles_validos = [i["nivel_numero"] for i in items
                            if i.get("nivel_numero", 0) > 0]
        if niveles_validos:
            promedio = sum(niveles_validos) / len(niveles_validos)
            sumas_niveles.extend(niveles_validos)
        else:
            promedio = 0

        nivel_redondeado = round(promedio) if promedio > 0 else 0
        color_nivel = COLOR_NIVEL.get(nivel_redondeado, GRIS_MEDIO)

        filas.append([
            Paragraph(
                _escape(f"{area['numero']}. {area['nombre']}"),
                ParagraphStyle("c", fontName="Helvetica", fontSize=10,
                                textColor=GRIS_OSCURO, leading=13)
            ),
            Paragraph(
                str(len(items)),
                ParagraphStyle("c", fontName="Helvetica", fontSize=10,
                                textColor=GRIS_OSCURO, alignment=TA_CENTER)
            ),
            Paragraph(
                f"<font color='{color_nivel.hexval()}'><b>"
                f"{promedio:.1f} / 4.0</b></font>" if promedio > 0
                else "<font color='#999999'>—</font>",
                ParagraphStyle("c", fontName="Helvetica", fontSize=11,
                                alignment=TA_CENTER)
            ),
        ])

    # Promedio global
    promedio_global = (sum(sumas_niveles) / len(sumas_niveles)
                        if sumas_niveles else 0)
    nivel_global = round(promedio_global) if promedio_global > 0 else 0
    color_global = COLOR_NIVEL.get(nivel_global, GRIS_MEDIO)

    filas.append([
        Paragraph(
            "<b>PROMEDIO GLOBAL</b>",
            ParagraphStyle("c", fontName="Helvetica-Bold", fontSize=10,
                            textColor=AZUL_MARINO)
        ),
        Paragraph(
            f"<b>{len(sumas_niveles)}</b>",
            ParagraphStyle("c", fontName="Helvetica-Bold", fontSize=10,
                            textColor=AZUL_MARINO, alignment=TA_CENTER)
        ),
        Paragraph(
            f"<font color='{color_global.hexval()}'><b>"
            f"{promedio_global:.2f} / 4.0</b></font>" if promedio_global > 0
            else "—",
            ParagraphStyle("c", fontName="Helvetica-Bold", fontSize=11,
                            alignment=TA_CENTER)
        ),
    ])

    tabla = Table(filas, colWidths=[10*cm, 2.5*cm, 4.5*cm])
    tabla.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, 0),  AZUL_MARINO),
        ("BACKGROUND",   (0, -1), (-1, -1), GRIS_CLARO),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",   (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 8),
        ("LEFTPADDING",  (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2),
            [BLANCO, GRIS_MUY_CLARO]),
        ("LINEBELOW",    (0, 0), (-1, 0), 1, AZUL_MARINO),
        ("LINEABOVE",    (0, -1), (-1, -1), 1, AZUL_MARINO),
    ]))
    story.append(tabla)

    story.append(Spacer(1, 20))

    # Leyenda de niveles
    story.append(Paragraph(
        "<b>Leyenda de niveles de competencia:</b>",
        estilos["h3_campo"]
    ))

    # Leer las etiquetas reales desde el primer ítem (si existe)
    etiquetas = _obtener_etiquetas_niveles(data)

    leyenda_filas = [[
        Paragraph(
            f"<font color='{COLOR_NIVEL[n].hexval()}'><b>"
            f"Nivel {n}</b></font><br/>{_escape(etiquetas.get(n, ''))}",
            ParagraphStyle("ley", fontName="Helvetica", fontSize=9,
                            alignment=TA_CENTER, leading=12)
        )
        for n in [1, 2, 3, 4]
    ]]
    tabla_ley = Table(leyenda_filas, colWidths=[4.2*cm]*4)
    tabla_ley.setStyle(TableStyle([
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",   (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 8),
        ("BOX",          (0, 0), (-1, -1), 0.5, GRIS_CLARO),
        ("INNERGRID",    (0, 0), (-1, -1), 0.5, GRIS_CLARO),
    ]))
    story.append(tabla_ley)


def _obtener_etiquetas_niveles(data: dict) -> dict:
    """Obtiene las etiquetas de los 4 niveles del primer ítem."""
    etiquetas = {}
    for area in data.get("areas", []):
        for item in area.get("items", []):
            n = item.get("nivel_numero", 0)
            etq = item.get("nivel_etiqueta", "")
            if n > 0 and etq and n not in etiquetas:
                etiquetas[n] = etq
            if len(etiquetas) == 4:
                return etiquetas
    # Defaults si no hay suficientes
    return {
        1: etiquetas.get(1, "Inicial"),
        2: etiquetas.get(2, "Básico"),
        3: etiquetas.get(3, "Competente"),
        4: etiquetas.get(4, "Destacado"),
    }


# ═══════════════════════════════════════════════════════════════
# SECCIÓN 3 — EVALUACIÓN DETALLADA
# ═══════════════════════════════════════════════════════════════

def _agregar_evaluacion_detallada(story, data, estilos):
    """Evaluación ítem por ítem, agrupada por área."""
    story.append(Paragraph(
        "Evaluación Detallada", estilos["h1_simple"]
    ))
    story.append(HRFlowable(
        width="100%", thickness=1.5, color=AZUL_MARINO,
        spaceBefore=2, spaceAfter=14
    ))

    usar_secciones = data.get("cortes", {}).get("usar_secciones", True)
    areas = data.get("areas", [])

    for area in areas:
        # Encabezado del área
        story.append(Paragraph(
            f"Área {area['numero']}: {_escape(area['nombre'])}",
            estilos["h1_area"]
        ))
        story.append(Paragraph(
            _escape(area.get("descripcion", "")),
            estilos["descripcion_area"]
        ))

        # Ítems del área
        for item in area.get("items", []):
            _agregar_item(story, item, usar_secciones, estilos)


def _agregar_item(story, item, usar_secciones, estilos):
    """Agrega un ítem con su evaluación, en bloque que no se rompe."""
    nivel_num = item.get("nivel_numero", 0)
    nivel_etq = item.get("nivel_etiqueta", "")
    color_nivel = COLOR_NIVEL.get(nivel_num, GRIS_MEDIO)

    elementos = []

    # Cabecera del ítem
    elementos.append(Paragraph(
        f"Ítem {item['numero']}: {_escape(item['nombre'])}",
        estilos["h2_item"]
    ))

    # Línea con el nivel destacado
    nivel_str = (f"<b>Nivel {nivel_num}</b> — {_escape(nivel_etq)}"
                  if nivel_num > 0 else "<b>—</b>")

    tabla_nivel = Table(
        [[Paragraph(
            f"<font color='{color_nivel.hexval()}'>{nivel_str}</font>",
            ParagraphStyle("n", fontName="Helvetica", fontSize=11,
                            alignment=TA_LEFT)
        )]],
        colWidths=[16*cm]
    )
    tabla_nivel.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, -1), GRIS_MUY_CLARO),
        ("LEFTPADDING",  (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING",   (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
        ("LINEBEFORE",   (0, 0), (0, 0), 3, color_nivel),
    ]))
    elementos.append(tabla_nivel)
    elementos.append(Spacer(1, 6))

    # Contenido según modo
    if usar_secciones:
        for campo, etiqueta in [
            ("introduccion",      "Introducción"),
            ("desarrollo",        "Desarrollo"),
            ("cierre",            "Cierre"),
            ("respuesta_general", "Respuesta general"),
        ]:
            valor = item.get(campo, "").strip()
            if valor:
                elementos.append(Paragraph(
                    etiqueta + ":",
                    estilos["h3_campo"]
                ))
                elementos.append(Paragraph(
                    _escape(valor),
                    estilos["cuerpo"]
                ))
    else:
        analisis  = item.get("analisis", "").strip()
        evidencia = item.get("evidencia", "").strip()
        if analisis:
            elementos.append(Paragraph(
                "Análisis:", estilos["h3_campo"]
            ))
            elementos.append(Paragraph(
                _escape(analisis), estilos["cuerpo"]
            ))
        if evidencia:
            elementos.append(Paragraph(
                "Evidencia:", estilos["h3_campo"]
            ))
            elementos.append(Paragraph(
                _escape(evidencia), estilos["cuerpo_evidencia"]
            ))

    elementos.append(Spacer(1, 12))

    # Tratar de mantener juntos en una página (si caben)
    story.append(KeepTogether(elementos))


# ═══════════════════════════════════════════════════════════════
# SECCIÓN 4 — METADATOS
# ═══════════════════════════════════════════════════════════════

def _agregar_metadatos(story, data, estilos):
    """Última página con información técnica del análisis."""
    story.append(Paragraph(
        "Información Técnica", estilos["h1_simple"]
    ))
    story.append(HRFlowable(
        width="100%", thickness=1.5, color=AZUL_MARINO,
        spaceBefore=2, spaceAfter=14
    ))

    duracion_s = data.get("duracion_s", 0)
    cortes = data.get("cortes", {})

    filas_meta = []
    filas_meta.append(_fila_portada(
        "Versión del software:", data.get("version", "—")
    ))
    filas_meta.append(_fila_portada(
        "Tipo de análisis:", data.get("modulo", "—").capitalize()
    ))
    filas_meta.append(_fila_portada(
        "Idioma del reporte:",
        "Español" if data.get("idioma", "es") == "es" else "English"
    ))
    filas_meta.append(_fila_portada(
        "Duración del video:",
        f"{duracion_s//60:02d}:{duracion_s%60:02d} min"
    ))

    if cortes.get("usar_secciones", True):
        intro_fin = cortes.get("inicio_fin", 0)
        des_fin   = cortes.get("desarrollo_fin", 0)
        filas_meta.append(_fila_portada(
            "Modo de análisis:", "Por secciones (intro/desarrollo/cierre)"
        ))
        filas_meta.append(_fila_portada(
            "Introducción:",
            f"00:00 → {intro_fin//60:02d}:{intro_fin%60:02d}"
        ))
        filas_meta.append(_fila_portada(
            "Desarrollo:",
            f"{intro_fin//60:02d}:{intro_fin%60:02d} → "
            f"{des_fin//60:02d}:{des_fin%60:02d}"
        ))
        filas_meta.append(_fila_portada(
            "Cierre:",
            f"{des_fin//60:02d}:{des_fin%60:02d} → "
            f"{duracion_s//60:02d}:{duracion_s%60:02d}"
        ))
    else:
        filas_meta.append(_fila_portada(
            "Modo de análisis:", "Video completo (sin secciones)"
        ))

    filas_meta.append(_fila_portada(
        "Rúbrica:", data.get("rubrica", "—")
    ))
    n_areas = len(data.get("areas", []))
    n_items = sum(len(a.get("items", [])) for a in data.get("areas", []))
    filas_meta.append(_fila_portada(
        "Áreas evaluadas:", f"{n_areas} áreas, {n_items} ítems en total"
    ))

    tabla = Table(filas_meta, colWidths=[5*cm, 11*cm])
    tabla.setStyle(TableStyle([
        ("VALIGN",      (0, 0), (-1, -1), "TOP"),
        ("ALIGN",       (0, 0), (0, -1),  "LEFT"),
        ("ALIGN",       (1, 0), (1, -1),  "LEFT"),
        ("TOPPADDING",  (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW",   (0, 0), (-1, -1), 0.3, GRIS_CLARO),
    ]))
    story.append(tabla)

    story.append(Spacer(1, 20))

    # Disclaimer
    story.append(HRFlowable(
        width="100%", thickness=0.5, color=GRIS_CLARO,
        spaceBefore=20, spaceAfter=8
    ))
    story.append(Paragraph(
        "<i>Este reporte fue generado por ArgoSapiens, un sistema de "
        "análisis local con inteligencia artificial. La evaluación es "
        "una herramienta de apoyo y debe ser interpretada por un "
        "profesional cualificado. Los datos del video no salen del "
        "equipo donde se realiza el análisis.</i>",
        estilos["metadata"]
    ))


# ═══════════════════════════════════════════════════════════════
# PIE DE PÁGINA
# ═══════════════════════════════════════════════════════════════

def _pie_pagina(canvas_obj: canvas.Canvas, doc):
    """Dibuja el pie de página y número de página."""
    canvas_obj.saveState()

    ancho, _ = letter

    # Línea decorativa
    canvas_obj.setStrokeColor(GRIS_CLARO)
    canvas_obj.setLineWidth(0.5)
    canvas_obj.line(2*cm, 1.5*cm, ancho - 2*cm, 1.5*cm)

    # Texto izquierda
    canvas_obj.setFillColor(GRIS_MEDIO)
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.drawString(
        2*cm, 1*cm,
        f"ArgoSapiens · Análisis de video con IA local"
    )

    # Número de página derecha
    canvas_obj.drawRightString(
        ancho - 2*cm, 1*cm,
        f"Página {doc.page}"
    )

    canvas_obj.restoreState()


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _escape(texto: str) -> str:
    """Escapa caracteres especiales para reportlab Paragraph."""
    if not texto:
        return ""
    return (
        texto.replace("&",  "&amp;")
             .replace("<",  "&lt;")
             .replace(">",  "&gt;")
             .replace("\n", "<br/>")
    )
```

### `core\perfiles.py`

```python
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
```

### `core\rag.py`

```python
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
```

### `core\raw.py`

```python
# -*- coding: utf-8 -*-
"""
raw.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Fase 3 — Raw description
═══════════════════════════════════════════════════════════════
Responsabilidades:
  - Leer frames ya extraídos por Fase 2 (no extrae nada nuevo)
  - Combinar frames con contexto de audio por bloque
  - Llamar a Gemma una vez por bloque
  - Escribir el Raw Log línea por línea conforme avanza
  - Gemma permanece en VRAM durante todo el ciclo

Gemma entra aquí por primera vez.
La VRAM debe estar limpia al iniciar esta fase.
═══════════════════════════════════════════════════════════════
"""

import os
import re
from ollama import chat
from tqdm import tqdm

from core import audio as mod_audio
from core import frames as mod_frames


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def ejecutar(datos: dict, rutas: dict, instrumento: dict, modelo: str):
    """Punto de entrada llamado por main.py."""
    _sep("FASE 3 — Raw description (Gemma)")

    raw_path = rutas["raw"]

    # Si ya existe el Raw, preguntar
    if os.path.exists(raw_path):
        n = _contar_lineas_raw(raw_path)
        print(f"  Ya existe un Raw Log: {n} entradas.")
        resp = input("  ¿Regenerar? (s/n): ").strip().lower()
        if resp != "s":
            print("  Usando Raw Log existente.\n")
            return

    # Cargar audio indexado
    audio_segs = mod_audio.leer_audio_index(rutas["audio_index"])
    if not audio_segs:
        print("  ⚠  No se encontró audio_index.txt.")
        print("  El análisis continuará solo con información visual.\n")

    # Cargar índice de frames
    indice_frames = mod_frames.leer_indice(rutas)
    if indice_frames is None:
        raise FileNotFoundError(
            "No se encontró el índice de frames.\n"
            "Ejecuta la Fase 2 antes de continuar."
        )

    n_bloques = indice_frames.get("total_bloques", 0)
    duracion  = indice_frames.get("duracion_mm", "?")

    # Obtener terminología del módulo
    termi = _obtener_terminologia(instrumento)

    # Contexto enriquecido para el prompt
    contexto = _construir_contexto(datos, instrumento, termi)

    print(f"  Bloques a analizar: {n_bloques}")
    print(f"  Duración del video: {duracion} min")
    print(f"  Modelo: {modelo}")
    print(f"  Contexto cargado: {'Sí' if contexto else 'No'}\n")

    # Inicializar Raw Log con terminología adaptada
    actor_label = termi["actor"].capitalize()
    tipo_label  = termi["tipo_evento"].capitalize()

    with open(raw_path, "w", encoding="utf-8") as f:
        f.write(f"RAW LOG — ArgoSapiens ({tipo_label})\n")
        f.write(f"{actor_label}:  {datos.get('nombre_docente', '')}\n")
        # Datos contextuales relevantes según módulo
        if datos.get('materia'):
            f.write(f"Materia:  {datos.get('materia', '')}")
            tema = datos.get('tema_clase', '')
            if tema:
                f.write(f" — Tema: {tema}")
            f.write("\n")
        elif datos.get('especialidad'):
            f.write(f"Especialidad:  {datos.get('especialidad', '')}")
            motivo = datos.get('motivo_consulta', '')
            if motivo:
                f.write(f" — Motivo: {motivo}")
            f.write("\n")
        elif datos.get('tipo_discurso'):
            f.write(f"Tipo:  {datos.get('tipo_discurso', '')}")
            tema = datos.get('tema_discurso', '')
            if tema:
                f.write(f" — Tema: {tema}")
            f.write("\n")
        f.write("\n")

    # Ciclo principal — Gemma permanece en VRAM
    ok = err = 0

    for idx in tqdm(range(n_bloques), desc="  Analizando bloques"):

        # Obtener frames y metadata del bloque
        frames   = mod_frames.obtener_frames_bloque(indice_frames, idx)
        metadata = mod_frames.obtener_metadata_bloque(indice_frames, idx)

        if not frames:
            continue

        t0     = metadata.get("t_inicio", 0)
        t1     = metadata.get("t_fin", 0)
        t0_mm  = metadata.get("t_inicio_mm", "00:00")
        t1_mm  = metadata.get("t_fin_mm", "00:00")

        # Obtener texto de audio para este bloque
        audio_txt = _obtener_audio_bloque(audio_segs, t0, t1)

        # Construir prompt
        prompt = _construir_prompt_raw(
            frames, t0_mm, t1_mm, audio_txt, contexto, datos, termi
        )

        # Llamar a Gemma
        # keep_alive="10m" mantiene el modelo cargado en VRAM durante todo
        # el análisis, evitando que Ollama lo descargue y recargue entre
        # bloques (la recarga en frío cuesta ~90s).
        try:
            res = chat(
                model=modelo,
                messages=[{
                    "role":    "user",
                    "content": prompt,
                    "images":  frames,
                }],
                keep_alive="10m"
            )
            descripcion = res.message.content.strip()
            # Limpiar respuestas que empiecen con saludos o preambulosn
            descripcion = _limpiar_respuesta(descripcion)
            linea = f"[{t0_mm}-{t1_mm}]: {descripcion}\n"
            ok += 1

        except Exception as e:
            linea = f"[{t0_mm}-{t1_mm}]: Error al procesar: {e}\n"
            err += 1

        # Escribir al Raw Log inmediatamente
        with open(raw_path, "a", encoding="utf-8") as f:
            f.write(linea)

    # Resumen
    print("\n  Fase 3 completada:")
    print(f"    Bloques analizados: {ok}/{n_bloques}")
    if err:
        print(f"    Errores: {err}")
    print(f"    Raw Log guardado en: {os.path.basename(raw_path)}\n")


# ═══════════════════════════════════════════════════════════════
# CONSTRUCCIÓN DE PROMPTS
# ═══════════════════════════════════════════════════════════════

def _obtener_terminologia(instrumento: dict) -> dict:
    """
    Extrae la terminología del módulo activo.
    Si no la tiene definida, usa fallback de 'clase'.
    """
    defaults = {
        "tipo_evento":     "clase",
        "actor":           "docente",
        "verbo_observar":  "una clase",
        "audiencia":       "estudiantes",
    }
    if not instrumento:
        return defaults

    # La terminología puede venir en instrumento o en su módulo asociado
    termi = (
        instrumento.get("terminologia")
        or instrumento.get("modulo", {}).get("terminologia")
        or defaults
    )
    # Asegurar que tenga todas las claves
    return {**defaults, **termi}


def _construir_contexto(datos: dict, instrumento: dict,
                         termi: dict) -> str:
    """
    Construye el contexto a partir de los datos del usuario,
    adaptado al tipo de módulo (clase / entrevista / discurso / otro).
    """
    partes = []

    # ── Módulo de clase ─────────────────────────────────────────
    if datos.get("nivel_educativo") or datos.get("materia"):
        nivel   = datos.get("nivel_educativo", "")
        grado   = datos.get("grado_grupo", "")
        materia = datos.get("materia", "")
        tema    = datos.get("tema_clase", "")
        desc    = datos.get("descripcion_clase", "")

        if nivel and materia:
            partes.append(
                f"Esta es una clase de {materia} de {nivel}, {grado}."
            )
        elif materia:
            partes.append(f"Esta es una clase de {materia}.")
        if tema:
            partes.append(f"El tema de la clase es: {tema}.")
        if desc:
            partes.append(f"Descripción: {desc}")

    # ── Módulo de entrevista clínica ────────────────────────────
    elif datos.get("especialidad") or datos.get("tipo_entrevista"):
        especialidad = datos.get("especialidad", "")
        nivel_form   = datos.get("nivel_formacion", "")
        tipo_entr    = datos.get("tipo_entrevista", "")
        motivo       = datos.get("motivo_consulta", "")
        desc         = datos.get("descripcion_entrevista", "")

        if tipo_entr and especialidad:
            partes.append(
                f"Esta es una entrevista clínica de tipo {tipo_entr} "
                f"en {especialidad}."
            )
        elif especialidad:
            partes.append(f"Entrevista clínica de {especialidad}.")
        if nivel_form:
            partes.append(f"El profesional es: {nivel_form}.")
        if motivo:
            partes.append(f"Motivo de consulta: {motivo}.")
        if desc:
            partes.append(f"Contexto: {desc}")

    # ── Módulo de oratoria ──────────────────────────────────────
    elif datos.get("tipo_discurso") or datos.get("tema_discurso"):
        tipo_disc = datos.get("tipo_discurso", "")
        publico   = datos.get("publico_objetivo", "")
        tema      = datos.get("tema_discurso", "")
        desc      = datos.get("descripcion_discurso", "")

        if tipo_disc and tema:
            partes.append(
                f"Este es un discurso {tipo_disc} sobre: {tema}."
            )
        elif tema:
            partes.append(f"Discurso sobre: {tema}.")
        if publico:
            partes.append(f"Dirigido a: {publico}.")
        if desc:
            partes.append(f"Contexto: {desc}")

    # ── Fallback genérico ───────────────────────────────────────
    else:
        partes.append(
            f"Observación de {termi['verbo_observar']} a cargo del "
            f"{termi['actor']}."
        )

    return " ".join(partes)


def _construir_prompt_raw(frames: list, t0: str, t1: str,
                           audio: str, contexto: str,
                           datos: dict, termi: dict) -> str:
    """
    Construye el prompt para el análisis visual de un bloque.
    Usa terminología específica del módulo (clase / discurso / entrevista).
    """
    n_frames        = len(frames)
    tipo_evento     = termi["tipo_evento"]
    actor           = termi["actor"]
    verbo_observar  = termi["verbo_observar"]
    audiencia       = termi["audiencia"]

    prompt = (
        f"Estás observando una grabación de {verbo_observar}. "
        f"Estos {n_frames} fotogramas cubren del minuto {t0} al {t1}.\n"
    )

    if contexto:
        prompt += f"Contexto: {contexto}\n"

    if audio:
        prompt += f"Audio transcrito: {audio}\n"
    else:
        prompt += "Audio: no disponible para este segmento.\n"

    prompt += (
        f"\nDescribe en 2-3 oraciones concisas LO QUE OBSERVAS:\n"
        f"- Acciones específicas del {actor} (qué hace exactamente, "
        f"gestos, postura, expresiones)\n"
        f"- Reacción o comportamiento de {audiencia}\n"
        f"- Materiales, recursos, apoyos visuales o herramientas visibles\n"
        f"- Contenido identificable (qué se está comunicando o discutiendo)\n\n"
        f"REGLAS:\n"
        f"- Sé objetivo y específico. No evalúes ni juzgues.\n"
        f"- Si el audio menciona términos específicos relevantes, inclúyelos.\n"
        f"- Escribe en español.\n"
        f"- No uses saludos ni introducciones. Comienza directamente con la descripción."
    )

    return prompt


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _obtener_audio_bloque(audio_segs: list,
                           t0: float, t1: float) -> str:
    """
    Extrae el texto de audio que corresponde al rango t0-t1.
    """
    if not audio_segs:
        return ""
    textos = [
        s["text"] for s in audio_segs
        if s["start"] <= t1 and s["end"] >= t0
    ]
    return " ".join(textos).strip()


def _limpiar_respuesta(texto: str) -> str:
    """
    Elimina saludos o preambulosn comunes de Gemma.
    """
    frases_inicio = [
        "Okay, ", "Okay. ", "Sure, ", "Sure. ",
        "Here is", "Here's", "Aquí", "Claro,",
        "En este ", "En estos ",
    ]
    for frase in frases_inicio:
        if texto.startswith(frase):
            # Buscar el primer punto y empezar desde ahí si es muy corto
            if len(frase) > 20:
                idx = texto.find(". ")
                if idx > 0 and idx < 80:
                    texto = texto[idx + 2:]
            else:
                texto = texto[len(frase):]
            texto = texto[0].upper() + texto[1:] if texto else texto
            break
    return texto.strip()


def _contar_lineas_raw(raw_path: str) -> int:
    """Cuenta las entradas del Raw Log."""
    patron = re.compile(r'^\[\d{2}:\d{2}')
    count = 0
    try:
        with open(raw_path, "r", encoding="utf-8") as f:
            for linea in f:
                if patron.match(linea):
                    count += 1
    except Exception:
        pass
    return count


def _sep(titulo: str = ""):
    print(f"\n{'═'*56}")
    if titulo:
        print(f"  {titulo}")
        print(f"{'═'*56}")
```

### `core\rubrica_personalizada.py`

```python
# -*- coding: utf-8 -*-
"""
rubrica_personalizada.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Sistema de rúbricas personalizadas.

Dos operaciones:
  1. DESCARGAR PLANTILLA → copia plantilla.docx del módulo a Descargas
  2. CARGAR RÚBRICA      → lee Word del usuario, valida, convierte a TXT,
                            guarda en instrumentos/<modulo>/personalizadas/

Las rúbricas personalizadas viven en:
  instrumentos/<modulo_id>/personalizadas/<nombre>.txt
═══════════════════════════════════════════════════════════════
"""

import os
import re
import shutil
from datetime import datetime


# ═══════════════════════════════════════════════════════════════
# DETECCIÓN DE CARPETA DESCARGAS (Windows / Linux / Mac)
# ═══════════════════════════════════════════════════════════════

def detectar_carpeta_descargas() -> str:
    """
    Detecta la carpeta de Descargas del usuario.
    En Windows prueba 'Downloads' y 'Descargas'.
    """
    home = os.path.expanduser("~")
    candidatos = [
        os.path.join(home, "Downloads"),
        os.path.join(home, "Descargas"),
    ]
    for ruta in candidatos:
        if os.path.exists(ruta):
            return ruta

    # Fallback: crear una carpeta Descargas en home
    fallback = os.path.join(home, "Descargas")
    os.makedirs(fallback, exist_ok=True)
    return fallback


# ═══════════════════════════════════════════════════════════════
# OPERACIÓN 1: DESCARGAR PLANTILLA
# ═══════════════════════════════════════════════════════════════

def descargar_plantilla(modulo: dict) -> str:
    """
    Copia la plantilla.docx del módulo a la carpeta Descargas.

    Args:
        modulo: dict del módulo activo (con '_carpeta')

    Returns:
        Ruta donde se copió la plantilla, o "" si falló.
    """
    carpeta_modulo = modulo.get("_carpeta")
    if not carpeta_modulo:
        print("  ✗ No se identificó la carpeta del módulo.")
        return ""

    plantilla_origen = os.path.join(carpeta_modulo, "plantilla.docx")
    if not os.path.exists(plantilla_origen):
        print("  ✗ No se encontró plantilla.docx en el módulo.")
        print(f"     Ruta esperada: {plantilla_origen}")
        return ""

    # Detectar Descargas
    descargas = detectar_carpeta_descargas()

    # Nombre del archivo destino — incluye módulo y fecha para no sobrescribir
    fecha = datetime.now().strftime("%Y%m%d")
    nombre_archivo = f"plantilla_{modulo['id']}_{fecha}.docx"
    destino = os.path.join(descargas, nombre_archivo)

    # Si ya existe, añadir índice
    contador = 1
    while os.path.exists(destino):
        nombre_archivo = (
            f"plantilla_{modulo['id']}_{fecha}_{contador}.docx"
        )
        destino = os.path.join(descargas, nombre_archivo)
        contador += 1

    try:
        shutil.copy2(plantilla_origen, destino)
        print("\n  ✓ Plantilla descargada en:")
        print(f"     {os.path.normpath(destino)}\n")
        print("  PRÓXIMOS PASOS:")
        print("  1. Abre el archivo en Word")
        print("  2. Reemplaza los ejemplos con tus propios criterios")
        print("  3. Guarda el archivo modificado")
        print("  4. Vuelve aquí y elige 'Cargar plantilla'\n")
        return destino
    except Exception as e:
        print(f"  ✗ Error al copiar: {e}")
        return ""

# ═══════════════════════════════════════════════════════════════
# OPERACIÓN 2: CARGAR RÚBRICA PERSONALIZADA
# ═══════════════════════════════════════════════════════════════

def cargar_plantilla(modulo: dict, base_dir: str) -> str:
    """
    Flujo interactivo para cargar la rúbrica del usuario.

    Args:
        modulo:   dict del módulo activo
        base_dir: ruta raíz de ArgoSapiens

    Returns:
        Ruta del archivo rubrica.txt generado, o "" si falló/canceló.
    """
    print("\n  Indica la ruta completa del archivo Word con tu rúbrica:")
    print("  (puedes arrastrarlo aquí o pegar la ruta)")
    print("  Escribe 'cancelar' para volver atrás.\n")

    while True:
        ruta = input("  → ").strip().strip('"').strip("'")
        if not ruta:
            continue
        if ruta.lower() == "cancelar":
            print("\n  Operación cancelada.\n")
            return ""
        if not os.path.exists(ruta):
            print(f"  ✗ No se encontró: {ruta}")
            print("    Intenta de nuevo o escribe 'cancelar'.")
            continue
        if not ruta.lower().endswith(".docx"):
            print("  ✗ El archivo debe ser .docx (Word).")
            continue
        break

    print(f"\n  Leyendo: {os.path.basename(ruta)}")

    # Leer el Word
    try:
        texto = _leer_docx(ruta)
    except ImportError:
        print("  ✗ Falta la librería python-docx.")
        print("    Instálala con: pip install python-docx\n")
        return ""
    except Exception as e:
        print(f"  ✗ Error al leer el Word: {e}\n")
        return ""

    # Normalizar
    texto = _normalizar_texto(texto)

    # Validar estructura — modo ESTRICTO (rechaza si hay errores críticos)
    print("  Validando estructura...\n")
    errores, advertencias = _validar_rubrica(texto)

    # Mostrar advertencias informativamente
    if advertencias:
        for a in advertencias:
            print(f"  ⚠  {a}")
        print()

    # Errores críticos → rechazar
    if errores:
        print("  ✗ La rúbrica tiene errores que deben corregirse:\n")
        for e in errores:
            print(f"     • {e}")
        print("\n  Edita tu Word, corrige los errores y vuelve a intentarlo.\n")
        return ""

    print("  ✓ Estructura válida.\n")

    # Mostrar resumen
    _mostrar_resumen(texto)

    # Pedir nombre del instrumento (con sugerencia del título)
    titulo = _extraer_titulo(texto)
    nombre_sugerido = _sugerir_nombre(titulo)

    print("\n  Nombre para guardar esta rúbrica:")
    print(f"  (Enter para usar: '{nombre_sugerido}')")

    while True:
        nombre = input("  → ").strip()
        if not nombre:
            nombre = nombre_sugerido
            break
        # Limpiar el nombre
        nombre_limpio = re.sub(r'[\\/:*?"<>|\s]+', '_', nombre).strip("_")
        if nombre_limpio:
            nombre = nombre_limpio
            break
        print("  ⚠  Nombre inválido. Inténtalo de nuevo.")

    # Guardar
    carpeta_pers = os.path.join(
        modulo["_carpeta"], "personalizadas"
    )
    os.makedirs(carpeta_pers, exist_ok=True)

    ruta_destino = os.path.join(carpeta_pers, f"{nombre}.txt")

    if os.path.exists(ruta_destino):
        print("\n  ⚠  Ya existe una rúbrica con ese nombre.")
        resp = input("     ¿Sobrescribir? (s/n): ").strip().lower()
        if resp != "s":
            print("\n  Operación cancelada.\n")
            return ""
        # Respaldar la anterior
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        respaldo = ruta_destino.replace(
            ".txt", f"_backup_{timestamp}.txt"
        )
        shutil.copy2(ruta_destino, respaldo)
        print(f"  Versión anterior respaldada como: "
              f"{os.path.basename(respaldo)}\n")

    with open(ruta_destino, "w", encoding="utf-8") as f:
        f.write(texto)

    # Guardar copia del Word original como referencia
    try:
        copia_docx = os.path.join(
            carpeta_pers, f"original_{nombre}.docx"
        )
        shutil.copy2(ruta, copia_docx)
    except Exception:
        pass

    print("\n  ✓ Rúbrica guardada exitosamente:")
    print(f"     {os.path.normpath(ruta_destino)}\n")

    return ruta_destino

# ═══════════════════════════════════════════════════════════════
# LECTURA DEL WORD
# ═══════════════════════════════════════════════════════════════

def _leer_docx(ruta: str) -> str:
    """Lee un .docx y devuelve su texto manteniendo saltos."""
    from docx import Document

    doc = Document(ruta)
    lineas = []
    for p in doc.paragraphs:
        texto = p.text.strip()
        if texto:
            lineas.append(texto)
        else:
            if lineas and lineas[-1] != "":
                lineas.append("")
    return "\n".join(lineas)


def _normalizar_texto(texto: str) -> str:
    """Limpia el texto: espacios, saltos de línea."""
    lineas = []
    for linea in texto.split("\n"):
        l = linea.strip()
        if l:
            lineas.append(l)
        else:
            if lineas and lineas[-1] != "":
                lineas.append("")
    return "\n".join(lineas).strip() + "\n"

# ═══════════════════════════════════════════════════════════════
# VALIDACIÓN
# ═══════════════════════════════════════════════════════════════

def _validar_rubrica(texto: str) -> tuple:
    """
    Devuelve (errores_criticos, advertencias).
    Los errores impiden cargar la rúbrica.
    Las advertencias son sugerencias informativas.
    """
    errores      = []
    advertencias = []

    # 1. Título
    if not re.search(r"RÚBRICA:\s*(.+)", texto):
        errores.append(
            "Falta el título. Debe empezar con 'RÚBRICA: <título>'."
        )

    # 2. Áreas (deduplicar — aparecen en sección de definición y como separadores)
    areas_raw = re.findall(r"ÁREA\s+(\d+):\s*(.+)", texto)
    areas_vistas = set()
    areas = []
    for num, nombre in areas_raw:
        if num not in areas_vistas:
            areas_vistas.add(num)
            areas.append((num, nombre))

    if not areas:
        errores.append(
            "No se encontró ninguna ÁREA. "
            "Se requiere al menos una con formato 'ÁREA N: <nombre>'."
        )
    elif len(areas) < 2:
        advertencias.append(
            "Solo se encontró 1 área. Se recomienda al menos 2."
        )
    elif len(areas) > 7:
        advertencias.append(
            f"Se encontraron {len(areas)} áreas. "
            f"Más de 7 puede dificultar la visualización."
        )

    # 3. Descripciones de áreas
    for num_area, _ in areas:
        patron_desc = (
            r"ÁREA\s+" + num_area +
            r":\s*.+?\n+DESCRIPCIÓN:\s*.+"
        )
        if not re.search(patron_desc, texto, re.DOTALL):
            errores.append(
                f"Falta DESCRIPCIÓN para el ÁREA {num_area}."
            )

    # 4. Ítems (deduplicar — pueden aparecer en la tabla de definición y en los bloques de niveles)
    items_raw = re.findall(r"ITEM\s+(\d+)\.(\d+):\s*(.+)", texto)
    # Deduplicar manteniendo solo el primer match de cada clave
    items_vistos = set()
    items = []
    for area_num, item_num, nombre in items_raw:
        clave = f"{area_num}.{item_num}"
        if clave not in items_vistos:
            items_vistos.add(clave)
            items.append((area_num, item_num, nombre))

    if not items:
        errores.append(
            "No se encontró ningún ITEM. "
            "Se requiere formato 'ITEM N.M: <nombre>'."
        )

    # Agrupar ítems por área
    items_por_area = {}
    for area_num, item_num, _ in items:
        items_por_area.setdefault(area_num, []).append(item_num)

    for area_num, items_list in items_por_area.items():
        if len(items_list) < 2:
            advertencias.append(
                f"Área {area_num} tiene solo {len(items_list)} ítem. "
                f"Se recomienda al menos 2."
            )

    # Verificar que cada área tenga al menos un ítem
    for num_area, _ in areas:
        if num_area not in items_por_area:
            errores.append(f"El ÁREA {num_area} no tiene ítems.")

    # 5. Descripciones de ítems
    for area_num, item_num, _ in items:
        patron_desc = (
            r"ITEM\s+" + area_num + r"\." + item_num +
            r":\s*.+?\n+DESCRIPCIÓN:\s*.+"
        )
        if not re.search(patron_desc, texto, re.DOTALL):
            errores.append(
                f"Falta DESCRIPCIÓN para ITEM {area_num}.{item_num}."
            )

    # 6. Niveles por ítem — buscar el bloque "─── ITEM N.M: ... ───" y los NIVEL adentro
    for area_num, item_num, _ in items:
        clave_item = f"{area_num}.{item_num}"

        # El bloque de niveles SIEMPRE empieza con: "─── ITEM N.M: <nombre> ───"
        # (con guiones a ambos lados de la línea, no es solo un separador)
        # Hay que buscar específicamente esa estructura: ───[espacio]ITEM N.M:...───
        patron_inicio = (
            r"─{2,}\s*ITEM\s+" + re.escape(clave_item) +
            r"\s*:\s*[^─\n]+─{2,}"
        )
        m_inicio = re.search(patron_inicio, texto)
        if not m_inicio:
            errores.append(
                f"No se encontró el bloque de niveles para "
                f"ITEM {clave_item}. Debe empezar con "
                f"'─── ITEM {clave_item}: <nombre> ───'."
            )
            continue

        # Extraer desde el final del separador hasta el siguiente "─── ITEM" o final
        desde = m_inicio.end()
        m_siguiente = re.search(r"─{2,}\s*ITEM\s+\d+\.\d+", texto[desde:])
        bloque = texto[desde:desde + m_siguiente.start()] if m_siguiente else texto[desde:]

        # Buscar NIVEL 1, 2, 3, 4 en el bloque
        niveles = re.findall(
            r"NIVEL\s+(\d+)\s*\(([^)]+)\)\s*:",
            bloque
        )
        nums = sorted(set(int(n[0]) for n in niveles))

        if len(nums) < 4:
            errores.append(
                f"ITEM {clave_item}: faltan niveles. "
                f"Encontrados: {nums}. Se requieren 1, 2, 3 y 4."
            )
        elif nums != [1, 2, 3, 4]:
            errores.append(
                f"ITEM {clave_item}: niveles deben ser 1, 2, 3, 4. "
                f"Encontrados: {nums}."
            )

    return errores, advertencias

# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _extraer_titulo(texto: str) -> str:
    m = re.search(r"RÚBRICA:\s*(.+)", texto)
    return m.group(1).strip() if m else "rubrica_personalizada"

def _sugerir_nombre(titulo: str) -> str:
    """Convierte el título en un nombre de archivo válido."""
    nombre = titulo.lower()
    nombre = re.sub(r'[áàä]', 'a', nombre)
    nombre = re.sub(r'[éèë]', 'e', nombre)
    nombre = re.sub(r'[íìï]', 'i', nombre)
    nombre = re.sub(r'[óòö]', 'o', nombre)
    nombre = re.sub(r'[úùü]', 'u', nombre)
    nombre = re.sub(r'ñ', 'n', nombre)
    nombre = re.sub(r'[^a-z0-9]+', '_', nombre)
    nombre = nombre.strip("_")[:50]
    return nombre or "rubrica_personalizada"

def _mostrar_resumen(texto: str):
    """Imprime un resumen del contenido de la rúbrica."""
    titulo = _extraer_titulo(texto)
    areas = re.findall(r"ÁREA\s+(\d+):\s*(.+)", texto)
    items = re.findall(r"ITEM\s+(\d+)\.(\d+):", texto)

    print("  ── Resumen de tu rúbrica ──")
    print(f"     Título: {titulo}")
    print(f"     Áreas:  {len(areas)}")
    print(f"     Ítems:  {len(items)}")
    print()

    items_por_area = {}
    for a, i in items:
        items_por_area.setdefault(a, []).append(i)

    for num_area, nombre_area in areas:
        n = len(items_por_area.get(num_area, []))
        print(f"     Área {num_area}: {nombre_area.strip()} ({n} ítems)")
```

### `core\sesion.py`

```python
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
```

### `core\sintesis.py`

```python
# -*- coding: utf-8 -*-
"""
sintesis.py — ArgoSapiens / core
═══════════════════════════════════════════════════════════════
Fase 4 — Síntesis pedagógica por sección
═══════════════════════════════════════════════════════════════
Responsabilidades:
  - Pedir al usuario los cortes pedagógicos de la clase
    (inicio / desarrollo / cierre)
  - Dividir el Raw Log en 3 secciones según esos cortes
  - Generar una narrativa pedagógica de cada sección
    (no solo descripción visual — incluye estrategias,
     intenciones pedagógicas, contenido académico)
  - Guardar síntesis estructurada en 3 secciones
  - Detectar idioma del video y generar todo en ese idioma
═══════════════════════════════════════════════════════════════
"""

import os
import re
import json
from ollama import chat


# ═══════════════════════════════════════════════════════════════
# DETECCIÓN DE IDIOMA
# ═══════════════════════════════════════════════════════════════

def detectar_idioma(audio_index_path: str) -> str:
    """
    Detecta el idioma del video leyendo audio_index.txt.
    Primero busca 'Idioma:' en el header. Si no está, usa heurística.
    Devuelve 'es' o 'en'.
    """
    if not os.path.exists(audio_index_path):
        return "es"  # fallback

    # Intentar leer 'Idioma:' en el header
    with open(audio_index_path, "r", encoding="utf-8") as f:
        for linea in f:
            l = linea.strip()
            if l.startswith("Idioma:"):
                idioma = l.split(":", 1)[1].strip().lower()[:2]
                if idioma in ("es", "en"):
                    return idioma
            if l.startswith("["):
                break

    # Heurística: contar palabras comunes
    with open(audio_index_path, "r", encoding="utf-8") as f:
        contenido = f.read().lower()

    palabras_es = [" el ", " la ", " los ", " las ", " que ",
                   " para ", " con ", " una ", " está ", " son "]
    palabras_en = [" the ", " and ", " is ", " are ", " this ",
                   " that ", " with ", " for ", " was ", " were "]

    count_es = sum(contenido.count(p) for p in palabras_es)
    count_en = sum(contenido.count(p) for p in palabras_en)

    return "es" if count_es >= count_en else "en"


def textos_idioma(idioma: str) -> dict:
    """Devuelve los textos del prompt según el idioma detectado."""
    if idioma == "en":
        return {
            "narrativa_titulo":   "PEDAGOGICAL NARRATIVE",
            "intro_label":        "INTRODUCTION",
            "desarrollo_label":   "DEVELOPMENT",
            "cierre_label":       "CLOSING",
            "language_name":      "English",
        }
    return {
        "narrativa_titulo":   "NARRATIVA PEDAGÓGICA",
        "intro_label":        "INTRODUCCIÓN",
        "desarrollo_label":   "DESARROLLO",
        "cierre_label":       "CIERRE",
        "language_name":      "español",
    }


# ═══════════════════════════════════════════════════════════════
# SOLICITUD DE CORTES AL USUARIO
# ═══════════════════════════════════════════════════════════════

def pedir_cortes_usuario(duracion_total: int) -> dict:
    """
    Pide al usuario que defina los cortes pedagógicos de la clase.
    Explica brevemente qué es cada sección.
    """
    _sep("DEFINICIÓN DE LAS SECCIONES DE LA CLASE")

    print("  Una clase típicamente tiene tres momentos pedagógicos:\n")
    print("  • INTRODUCCIÓN: presentación del tema, activación de")
    print("                  conocimientos previos, propósito de la clase.")
    print("  • DESARROLLO:   exposición principal, actividades, práctica,")
    print("                  trabajo individual o grupal.")
    print("  • CIERRE:       conclusiones, recapitulación, evaluación")
    print("                  formativa, anticipación de la próxima clase.\n")

    print(f"  Duración total del video: {_seg_a_min(duracion_total)} min\n")
    print("  Indica en qué minuto y segundo termina cada sección de TU clase.")
    print("  Formato: minutos:segundos (ej: 5:30) o solo segundos (ej: 330)\n")

    inicio_fin     = _pedir_tiempo(
        "¿En qué momento termina la INTRODUCCIÓN?", duracion_total
    )
    desarrollo_fin = _pedir_tiempo(
        "¿En qué momento termina el DESARROLLO (inicia el cierre)?",
        duracion_total, minimo=inicio_fin + 1
    )

    cortes = {
        "inicio_fin":     inicio_fin,
        "desarrollo_fin": desarrollo_fin,
        "fuente":         "manual_docente",
    }

    print(f"\n  ✓ Cortes definidos:")
    print(f"     Introducción: 00:00 → {_seg_a_min(inicio_fin)}")
    print(f"     Desarrollo:   {_seg_a_min(inicio_fin)} → "
          f"{_seg_a_min(desarrollo_fin)}")
    print(f"     Cierre:       {_seg_a_min(desarrollo_fin)} → "
          f"{_seg_a_min(duracion_total)}\n")

    return cortes


def _pedir_tiempo(pregunta: str, max_seg: int,
                   minimo: int = 1) -> int:
    """Pide un tiempo en formato MM:SS o solo segundos."""
    while True:
        r = input(f"  {pregunta}\n    → ").strip()
        try:
            if ":" in r:
                partes = r.split(":")
                seg = int(partes[0]) * 60 + int(partes[1])
            else:
                seg = int(r)

            if minimo <= seg < max_seg:
                return seg
            print(f"    ⚠  Debe estar entre {_seg_a_min(minimo)} y "
                  f"{_seg_a_min(max_seg-1)}.")
        except (ValueError, IndexError):
            print("    ⚠  Formato no válido. Usa MM:SS o solo segundos.")


# ═══════════════════════════════════════════════════════════════
# DIVISIÓN DEL RAW POR SECCIONES
# ═══════════════════════════════════════════════════════════════

def dividir_raw(raw_texto: str, cortes: dict,
                duracion: int) -> dict:
    """
    Divide el Raw Log en 3 secciones según los cortes.
    Devuelve dict con texto de cada sección.
    """
    inicio_fin     = cortes["inicio_fin"]
    desarrollo_fin = cortes["desarrollo_fin"]

    secciones = {
        "introduccion": [],
        "desarrollo":   [],
        "cierre":       [],
        "encabezado":   [],
    }

    for linea in raw_texto.split("\n"):
        m = re.match(r'^\[(\d{2}):(\d{2})', linea.strip())
        if m:
            seg = int(m.group(1)) * 60 + int(m.group(2))
            if seg < inicio_fin:
                secciones["introduccion"].append(linea)
            elif seg < desarrollo_fin:
                secciones["desarrollo"].append(linea)
            else:
                secciones["cierre"].append(linea)
        elif linea.strip():
            secciones["encabezado"].append(linea)

    return {
        "encabezado":   "\n".join(secciones["encabezado"]),
        "introduccion": "\n".join(secciones["introduccion"]),
        "desarrollo":   "\n".join(secciones["desarrollo"]),
        "cierre":       "\n".join(secciones["cierre"]),
    }


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def ejecutar(datos: dict, rutas: dict, instrumento: dict, modelo: str):
    """Punto de entrada llamado por main.py."""
    _sep("FASE 4 — Síntesis pedagógica (Gemma)")

    raw_path      = rutas["raw"]
    audio_idx     = rutas["audio_index"]
    sintesis_path = rutas["sintesis"]
    cortes_path   = os.path.join(
        os.path.dirname(sintesis_path), "cortes.json"
    )

    # Verificar Raw
    if not os.path.exists(raw_path):
        raise FileNotFoundError(
            "No se encontró raw_description.txt.\n"
            "Ejecuta la Fase 3 antes de continuar."
        )

    # Si ya existe síntesis, preguntar
    if os.path.exists(sintesis_path) and os.path.exists(cortes_path):
        print(f"  Ya existe una síntesis y cortes guardados.")
        resp = input("  ¿Regenerar? (s/n): ").strip().lower()
        if resp != "s":
            print("  Usando archivos existentes.\n")
            return

    # Detectar idioma
    idioma = detectar_idioma(audio_idx)
    txt    = textos_idioma(idioma)
    print(f"  Idioma detectado: {txt['language_name']}")

    # Pedir cortes al usuario
    duracion = datos.get("duracion_total", 0)
    cortes   = pedir_cortes_usuario(duracion)

    # Guardar cortes
    with open(cortes_path, "w", encoding="utf-8") as f:
        json.dump(cortes, f, ensure_ascii=False, indent=2)

    # Leer Raw y dividir por secciones
    with open(raw_path, "r", encoding="utf-8") as f:
        raw_texto = f.read()

    secciones = dividir_raw(raw_texto, cortes, duracion)

    # Mostrar tamaños
    n_intro    = _contar_lineas(secciones["introduccion"])
    n_desarr   = _contar_lineas(secciones["desarrollo"])
    n_cierre   = _contar_lineas(secciones["cierre"])

    print(f"  Entradas del Raw por sección:")
    print(f"    Introducción: {n_intro}")
    print(f"    Desarrollo:   {n_desarr}")
    print(f"    Cierre:       {n_cierre}\n")

    # Generar síntesis de cada sección
    print(f"  Generando síntesis pedagógica en {txt['language_name']}...\n")

    sintesis_intro  = _sintetizar_seccion(
        secciones["introduccion"], "introduccion",
        cortes, datos, idioma, modelo
    )
    print(f"     ✓ Introducción sintetizada.")

    sintesis_desarr = _sintetizar_seccion(
        secciones["desarrollo"], "desarrollo",
        cortes, datos, idioma, modelo
    )
    print(f"     ✓ Desarrollo sintetizado.")

    sintesis_cierre = _sintetizar_seccion(
        secciones["cierre"], "cierre",
        cortes, datos, idioma, modelo
    )
    print(f"     ✓ Cierre sintetizado.")

    # Armar documento final
    docente   = datos.get("nombre_docente", "")
    materia   = datos.get("materia", "")
    tema      = datos.get("tema_clase", "")

    documento = (
        f"{txt['narrativa_titulo']} — ArgoSapiens\n"
        f"Docente: {docente}\n"
        f"Clase:   {materia}"
        + (f" — {tema}" if tema else "") + "\n"
        f"Duración: {_seg_a_min(duracion)}\n"
        f"Idioma:   {idioma}\n\n"
        f"{'═'*60}\n"
        f"── {txt['intro_label']} "
        f"(00:00 – {_seg_a_min(cortes['inicio_fin'])}) ──\n\n"
        f"{sintesis_intro}\n\n"
        f"── {txt['desarrollo_label']} "
        f"({_seg_a_min(cortes['inicio_fin'])} – "
        f"{_seg_a_min(cortes['desarrollo_fin'])}) ──\n\n"
        f"{sintesis_desarr}\n\n"
        f"── {txt['cierre_label']} "
        f"({_seg_a_min(cortes['desarrollo_fin'])} – "
        f"{_seg_a_min(duracion)}) ──\n\n"
        f"{sintesis_cierre}\n"
    )

    with open(sintesis_path, "w", encoding="utf-8") as f:
        f.write(documento)

    print(f"\n  ✓ Síntesis guardada: {os.path.basename(sintesis_path)}")
    print(f"  ✓ Cortes guardados:  {os.path.basename(cortes_path)}\n")


# ═══════════════════════════════════════════════════════════════
# SÍNTESIS POR SECCIÓN
# ═══════════════════════════════════════════════════════════════

def _sintetizar_seccion(texto_seccion: str, nombre: str,
                         cortes: dict, datos: dict,
                         idioma: str, modelo: str) -> str:
    """
    Genera una narrativa pedagógica de una sección del Raw.
    """
    if not texto_seccion.strip():
        if idioma == "en":
            return "No data recorded for this section."
        return "Sin información registrada en esta sección."

    prompt = _construir_prompt_sintesis(
        texto_seccion, nombre, cortes, datos, idioma
    )

    try:
        res = chat(
            model=modelo,
            messages=[{"role": "user", "content": prompt}],
            options={"num_ctx": 8192, "temperature": 0.0}
        )
        return _limpiar_preambulo(res.message.content.strip())
    except Exception as e:
        return f"[Error: {e}]"


def _construir_prompt_sintesis(texto: str, nombre: str,
                                cortes: dict, datos: dict,
                                idioma: str) -> str:
    """Construye el prompt para sintetizar una sección."""
    materia = datos.get("materia", "")
    tema    = datos.get("tema_clase", "")
    desc    = datos.get("descripcion_clase", "")
    nivel   = datos.get("nivel_educativo", "")
    grado   = datos.get("grado_grupo", "")

    if idioma == "en":
        nombres_es = {
            "introduccion": "INTRODUCTION",
            "desarrollo":   "DEVELOPMENT",
            "cierre":       "CLOSING"
        }
        seccion_nombre = nombres_es[nombre]

        contexto = f"This is a {materia} class"
        if nivel and grado:
            contexto += f" for {nivel}, {grado}"
        if tema:
            contexto += f". Topic: {tema}"
        if desc:
            contexto += f". Context: {desc}"

        return (
            f"You are an expert pedagogue writing the {seccion_nombre} "
            f"section of a structured pedagogical narrative.\n\n"
            f"CLASS CONTEXT: {contexto}\n\n"
            f"Read the following timestamped log of the class "
            f"({seccion_nombre}) and write a coherent pedagogical "
            f"narrative that captures:\n"
            f"- WHAT the teacher does (specific actions)\n"
            f"- WHY the teacher does it (pedagogical intention)\n"
            f"- HOW students respond and engage\n"
            f"- WHAT academic content is being taught\n"
            f"- Pedagogical strategies used (questioning, modeling, "
            f"group work, scaffolding, etc.)\n\n"
            f"STRICT RULES:\n"
            f"1. Write in ENGLISH only.\n"
            f"2. Preserve key timestamps in the narrative "
            f"(e.g., 'At 03:15, the teacher introduces...').\n"
            f"3. Aim for approximately 1/3 the length of the original log.\n"
            f"4. Write narrative paragraphs, NOT a list of timestamps.\n"
            f"5. Focus on pedagogical meaning, not just physical "
            f"description.\n"
            f"6. Start DIRECTLY with the narrative. No greetings, "
            f"no preambles.\n\n"
            f"LOG TO SYNTHESIZE:\n{texto}"
        )

    # Español
    nombres_es = {
        "introduccion": "INTRODUCCIÓN",
        "desarrollo":   "DESARROLLO",
        "cierre":       "CIERRE"
    }
    seccion_nombre = nombres_es[nombre]

    contexto = f"Es una clase de {materia}"
    if nivel and grado:
        contexto += f" de {nivel}, {grado}"
    if tema:
        contexto += f". Tema: {tema}"
    if desc:
        contexto += f". Contexto: {desc}"

    return (
        f"Eres un pedagogo experto escribiendo la sección de "
        f"{seccion_nombre} de una narrativa pedagógica estructurada.\n\n"
        f"CONTEXTO DE LA CLASE: {contexto}\n\n"
        f"Lee el siguiente registro cronológico de la clase "
        f"({seccion_nombre}) y escribe una narrativa pedagógica "
        f"coherente que capture:\n"
        f"- QUÉ hace el docente (acciones específicas)\n"
        f"- POR QUÉ lo hace (intención pedagógica)\n"
        f"- CÓMO responden y participan los estudiantes\n"
        f"- QUÉ contenido académico se está enseñando\n"
        f"- Estrategias pedagógicas usadas (preguntas, modelado, "
        f"trabajo grupal, andamiaje, etc.)\n\n"
        f"REGLAS ESTRICTAS:\n"
        f"1. Escribe ÚNICAMENTE en ESPAÑOL.\n"
        f"2. Conserva los timestamps clave en la narrativa "
        f"(ej: 'A las 03:15, la docente introduce...').\n"
        f"3. Apunta a aproximadamente 1/3 del tamaño del registro.\n"
        f"4. Escribe párrafos narrativos, NO una lista de timestamps.\n"
        f"5. Enfócate en el significado pedagógico, no solo en la "
        f"descripción física.\n"
        f"6. Comienza DIRECTAMENTE con la narrativa. Sin saludos "
        f"ni preámbulos.\n\n"
        f"REGISTRO A SINTETIZAR:\n{texto}"
    )


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def leer_sintesis_y_cortes(rutas: dict) -> tuple[dict, dict, str]:
    """
    Lee la síntesis y los cortes guardados.
    Devuelve (secciones_dict, cortes_dict, idioma).
    Usado por evaluacion.py (Fase 5).
    """
    sintesis_path = rutas["sintesis"]
    cortes_path   = os.path.join(
        os.path.dirname(sintesis_path), "cortes.json"
    )

    if not os.path.exists(sintesis_path):
        raise FileNotFoundError(
            "No se encontró sintesis.txt. Ejecuta la Fase 4 primero."
        )
    if not os.path.exists(cortes_path):
        raise FileNotFoundError(
            "No se encontró cortes.json. Ejecuta la Fase 4 primero."
        )

    with open(sintesis_path, "r", encoding="utf-8") as f:
        contenido = f.read()
    with open(cortes_path, "r", encoding="utf-8") as f:
        cortes = json.load(f)

    # Detectar idioma desde el header de la síntesis
    idioma = "es"
    for linea in contenido.split("\n")[:10]:
        if linea.startswith("Idioma:"):
            idioma = linea.split(":", 1)[1].strip().lower()[:2]
            break

    # Separar las 3 secciones por los marcadores ── XXX ──
    secciones = _parsear_secciones(contenido, idioma)

    return secciones, cortes, idioma


def _parsear_secciones(contenido: str, idioma: str) -> dict:
    """Extrae las 3 secciones de la síntesis."""
    if idioma == "en":
        labels = ["INTRODUCTION", "DEVELOPMENT", "CLOSING"]
    else:
        labels = ["INTRODUCCIÓN", "DESARROLLO", "CIERRE"]

    secciones = {"introduccion": "", "desarrollo": "", "cierre": ""}
    claves    = ["introduccion", "desarrollo", "cierre"]

    # Patrón: ── LABEL (...) ──
    patron = re.compile(
        r'──\s*(' + "|".join(labels) + r')\s*\([^)]*\)\s*──'
    )

    matches = list(patron.finditer(contenido))
    for i, m in enumerate(matches):
        inicio = m.end()
        fin    = matches[i+1].start() if i+1 < len(matches) else len(contenido)
        texto  = contenido[inicio:fin].strip()
        secciones[claves[i]] = texto

    return secciones


def _contar_lineas(texto: str) -> int:
    return sum(
        1 for l in texto.split("\n")
        if re.match(r'^\[\d{2}:\d{2}', l.strip())
    )


def _limpiar_preambulo(texto: str) -> str:
    """Elimina saludos comunes."""
    for frase in ["Okay, ", "Okay. ", "Sure, ", "Claro, ",
                  "Aquí ", "Here ", "En esta ", "In this "]:
        if texto.startswith(frase):
            idx = texto.find(". ")
            if 0 < idx < 100:
                texto = texto[idx + 2:]
            else:
                texto = texto[len(frase):]
            texto = texto[0].upper() + texto[1:] if texto else texto
            break
    return texto.strip()


def _seg_a_min(s: int) -> str:
    return f"{s//60:02d}:{s%60:02d}"


def _sep(titulo: str = ""):
    print(f"\n{'═'*56}")
    if titulo:
        print(f"  {titulo}")
        print(f"{'═'*56}")
```

### `instrumentos\_rubricas_generales\atencion_servicio.txt`

```text
RÚBRICA: Atención y servicio (general)

═══════════════════════════════════════════════════════════════
NOTA: Rúbrica genérica para análisis libre.
Apta para ventas, atención al cliente, recepción, asesoría comercial
y otros eventos centrados en la atención a personas externas.

Esta es una rúbrica PLACEHOLDER inicial. Personalízala según
el caso específico que vayas a evaluar.
═══════════════════════════════════════════════════════════════

═══════════════════════════════════════════════════════════════
ÁREAS GENERALES
═══════════════════════════════════════════════════════════════

ÁREA 1: Acogida y saludo
DESCRIPCIÓN: Evalúa la primera impresión, la bienvenida y la disposición del prestador del servicio.

ÁREA 2: Conocimiento y solución
DESCRIPCIÓN: Evalúa el dominio del tema, productos o servicios, y la capacidad de resolver.

ÁREA 3: Cierre y seguimiento
DESCRIPCIÓN: Evalúa el desenlace del encuentro, despedida y compromisos.


═══════════════════════════════════════════════════════════════
ITEMS POR ÁREA
═══════════════════════════════════════════════════════════════

─────────────────────────────────────────────
ÁREA 1: Acogida y saludo
─────────────────────────────────────────────

ITEM 1.1: Saludo y bienvenida
DESCRIPCIÓN: Saluda con cordialidad y muestra disponibilidad genuina.

ITEM 1.2: Identificación de necesidades
DESCRIPCIÓN: Indaga activamente sobre lo que la persona necesita o busca.

ITEM 1.3: Actitud y empatía
DESCRIPCIÓN: Muestra interés sincero y empatía hacia la situación del otro.


─────────────────────────────────────────────
ÁREA 2: Conocimiento y solución
─────────────────────────────────────────────

ITEM 2.1: Dominio del producto/servicio
DESCRIPCIÓN: Conoce con precisión el producto, servicio o proceso que ofrece.

ITEM 2.2: Capacidad de resolución
DESCRIPCIÓN: Ofrece soluciones concretas, alternativas y viables.

ITEM 2.3: Claridad de la información
DESCRIPCIÓN: Explica condiciones, precios o procesos de forma transparente y comprensible.


─────────────────────────────────────────────
ÁREA 3: Cierre y seguimiento
─────────────────────────────────────────────

ITEM 3.1: Confirmación de acuerdos
DESCRIPCIÓN: Verifica que la persona comprendió y aceptó los términos o solución.

ITEM 3.2: Despedida cordial
DESCRIPCIÓN: Cierra el encuentro con calidez y agradecimiento.

ITEM 3.3: Compromiso de seguimiento
DESCRIPCIÓN: Si aplica, ofrece pasos siguientes o canales de contacto posterior.


═══════════════════════════════════════════════════════════════
NIVELES DE DOMINIO POR ITEM
═══════════════════════════════════════════════════════════════

NIVELES: 1=Insuficiente | 2=Básico | 3=Bueno | 4=Excelente


─── ITEM 1.1: Saludo y bienvenida ───
NIVEL 1 (Insuficiente): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Bueno): Desempeño sólido y consistente.
NIVEL 4 (Excelente): Desempeño sobresaliente y modélico.


─── ITEM 1.2: Identificación de necesidades ───
NIVEL 1 (Insuficiente): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Bueno): Desempeño sólido y consistente.
NIVEL 4 (Excelente): Desempeño sobresaliente y modélico.


─── ITEM 1.3: Actitud y empatía ───
NIVEL 1 (Insuficiente): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Bueno): Desempeño sólido y consistente.
NIVEL 4 (Excelente): Desempeño sobresaliente y modélico.


─── ITEM 2.1: Dominio del producto/servicio ───
NIVEL 1 (Insuficiente): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Bueno): Desempeño sólido y consistente.
NIVEL 4 (Excelente): Desempeño sobresaliente y modélico.


─── ITEM 2.2: Capacidad de resolución ───
NIVEL 1 (Insuficiente): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Bueno): Desempeño sólido y consistente.
NIVEL 4 (Excelente): Desempeño sobresaliente y modélico.


─── ITEM 2.3: Claridad de la información ───
NIVEL 1 (Insuficiente): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Bueno): Desempeño sólido y consistente.
NIVEL 4 (Excelente): Desempeño sobresaliente y modélico.


─── ITEM 3.1: Confirmación de acuerdos ───
NIVEL 1 (Insuficiente): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Bueno): Desempeño sólido y consistente.
NIVEL 4 (Excelente): Desempeño sobresaliente y modélico.


─── ITEM 3.2: Despedida cordial ───
NIVEL 1 (Insuficiente): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Bueno): Desempeño sólido y consistente.
NIVEL 4 (Excelente): Desempeño sobresaliente y modélico.


─── ITEM 3.3: Compromiso de seguimiento ───
NIVEL 1 (Insuficiente): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Bueno): Desempeño sólido y consistente.
NIVEL 4 (Excelente): Desempeño sobresaliente y modélico.

```

### `instrumentos\_rubricas_generales\comunicacion_interpersonal.txt`

```text
RÚBRICA: Comunicación interpersonal (general)

═══════════════════════════════════════════════════════════════
NOTA: Rúbrica genérica para análisis libre.
Apta para sesiones de terapia, coaching, consultoría,
entrevistas, mentoría y otros eventos de diálogo uno-a-uno
o grupos pequeños donde la comunicación es central.

Esta es una rúbrica PLACEHOLDER inicial. Personalízala según
el caso específico que vayas a evaluar.
═══════════════════════════════════════════════════════════════

═══════════════════════════════════════════════════════════════
ÁREAS GENERALES
═══════════════════════════════════════════════════════════════

ÁREA 1: Escucha y comprensión
DESCRIPCIÓN: Evalúa la capacidad de atender, comprender y validar lo que comunica la otra persona, tanto en su contenido como en sus emociones.

ÁREA 2: Expresión verbal
DESCRIPCIÓN: Evalúa la claridad, precisión y adecuación del lenguaje utilizado al transmitir ideas, preguntas o respuestas.

ÁREA 3: Lenguaje no verbal
DESCRIPCIÓN: Evalúa el uso de contacto visual, postura, gestos y expresiones faciales que acompañan y refuerzan la comunicación.

ÁREA 4: Regulación del diálogo
DESCRIPCIÓN: Evalúa la capacidad de gestionar el ritmo, los turnos y la dirección de la conversación de forma efectiva.


═══════════════════════════════════════════════════════════════
ITEMS POR ÁREA
═══════════════════════════════════════════════════════════════

─────────────────────────────────────────────
ÁREA 1: Escucha y comprensión
─────────────────────────────────────────────

ITEM 1.1: Escucha activa
DESCRIPCIÓN: Presta atención plena sin interrumpir innecesariamente, refleja comprensión mediante señales verbales y no verbales.

ITEM 1.2: Validación emocional
DESCRIPCIÓN: Reconoce y nombra las emociones expresadas por la otra persona, mostrando empatía sin juicios.

ITEM 1.3: Parafraseo y verificación
DESCRIPCIÓN: Reformula lo escuchado para confirmar comprensión y evitar malentendidos.


─────────────────────────────────────────────
ÁREA 2: Expresión verbal
─────────────────────────────────────────────

ITEM 2.1: Claridad del mensaje
DESCRIPCIÓN: Expresa ideas de forma comprensible, sin ambigüedades ni jerga innecesaria.

ITEM 2.2: Adecuación al interlocutor
DESCRIPCIÓN: Adapta el vocabulario y el tono al nivel de comprensión y al estado emocional de la otra persona.

ITEM 2.3: Estructura del discurso
DESCRIPCIÓN: Organiza las ideas de forma lógica con apertura, desarrollo y cierre.


─────────────────────────────────────────────
ÁREA 3: Lenguaje no verbal
─────────────────────────────────────────────

ITEM 3.1: Contacto visual
DESCRIPCIÓN: Mantiene contacto visual apropiado, sin invadir ni evitar la mirada.

ITEM 3.2: Postura corporal
DESCRIPCIÓN: Postura abierta, orientada hacia la otra persona, que transmite disponibilidad.

ITEM 3.3: Gestos y expresividad facial
DESCRIPCIÓN: Acompaña el discurso con gestos coherentes y expresiones faciales que refuerzan el mensaje.


─────────────────────────────────────────────
ÁREA 4: Regulación del diálogo
─────────────────────────────────────────────

ITEM 4.1: Gestión de turnos
DESCRIPCIÓN: Respeta los turnos, evita interrupciones y da espacio para que el otro se exprese.

ITEM 4.2: Manejo de silencios
DESCRIPCIÓN: Tolera y aprovecha los silencios cuando son necesarios para la reflexión.

ITEM 4.3: Dirección de la conversación
DESCRIPCIÓN: Reconduce el diálogo cuando se aparta del foco, sin imponer ni cortar abruptamente.


═══════════════════════════════════════════════════════════════
NIVELES DE DOMINIO POR ITEM
═══════════════════════════════════════════════════════════════

NIVELES: 1=Inicial | 2=Básico | 3=Competente | 4=Destacado


─── ITEM 1.1: Escucha activa ───
NIVEL 1 (Inicial): Interrumpe constantemente o muestra desatención evidente.
NIVEL 2 (Básico): Escucha de forma intermitente, con distracciones ocasionales.
NIVEL 3 (Competente): Escucha con atención sostenida y señales claras de comprensión.
NIVEL 4 (Destacado): Escucha activa ejemplar que invita al otro a profundizar.


─── ITEM 1.2: Validación emocional ───
NIVEL 1 (Inicial): Ignora o minimiza las emociones del otro.
NIVEL 2 (Básico): Reconoce emociones evidentes pero no las nombra explícitamente.
NIVEL 3 (Competente): Identifica y valida emociones de forma apropiada.
NIVEL 4 (Destacado): Detecta matices emocionales sutiles y los valida con sensibilidad excepcional.


─── ITEM 1.3: Parafraseo y verificación ───
NIVEL 1 (Inicial): No verifica comprensión, asume malentendiendo.
NIVEL 2 (Básico): Parafrasea ocasionalmente, sin sistematicidad.
NIVEL 3 (Competente): Verifica comprensión en momentos clave con paráfrasis precisa.
NIVEL 4 (Destacado): Verificación constante y elegante que enriquece el diálogo.


─── ITEM 2.1: Claridad del mensaje ───
NIVEL 1 (Inicial): Mensajes confusos, ambiguos o con jerga innecesaria.
NIVEL 2 (Básico): Claridad aceptable con ocasionales imprecisiones.
NIVEL 3 (Competente): Mensajes claros, precisos y comprensibles.
NIVEL 4 (Destacado): Claridad excepcional que facilita la comunicación.


─── ITEM 2.2: Adecuación al interlocutor ───
NIVEL 1 (Inicial): No ajusta el lenguaje al interlocutor.
NIVEL 2 (Básico): Adaptación básica del tono o vocabulario.
NIVEL 3 (Competente): Adapta lenguaje y tono según contexto y receptor.
NIVEL 4 (Destacado): Adaptación fluida, contextual y respetuosa.


─── ITEM 2.3: Estructura del discurso ───
NIVEL 1 (Inicial): Discurso desordenado, sin estructura clara.
NIVEL 2 (Básico): Estructura básica con algunos saltos lógicos.
NIVEL 3 (Competente): Estructura clara con apertura, desarrollo y cierre.
NIVEL 4 (Destacado): Estructura impecable que facilita la comprensión y el flujo.


─── ITEM 3.1: Contacto visual ───
NIVEL 1 (Inicial): Evita la mirada o establece contacto invasivo.
NIVEL 2 (Básico): Contacto visual intermitente o inconsistente.
NIVEL 3 (Competente): Mantiene contacto visual apropiado y natural.
NIVEL 4 (Destacado): Contacto visual cálido que transmite presencia plena.


─── ITEM 3.2: Postura corporal ───
NIVEL 1 (Inicial): Postura cerrada, defensiva o desinteresada.
NIVEL 2 (Básico): Postura neutral, sin transmitir apertura clara.
NIVEL 3 (Competente): Postura abierta y orientada hacia el otro.
NIVEL 4 (Destacado): Postura que transmite disponibilidad y conexión plena.


─── ITEM 3.3: Gestos y expresividad facial ───
NIVEL 1 (Inicial): Gestos rígidos, ausentes o incongruentes con el discurso.
NIVEL 2 (Básico): Algunos gestos pero limitada congruencia.
NIVEL 3 (Competente): Gestos y expresiones coherentes con el mensaje.
NIVEL 4 (Destacado): Expresividad rica que enriquece la comunicación.


─── ITEM 4.1: Gestión de turnos ───
NIVEL 1 (Inicial): Interrumpe o monopoliza la conversación.
NIVEL 2 (Básico): Respeta turnos pero con interrupciones ocasionales.
NIVEL 3 (Competente): Respeta turnos de forma consistente.
NIVEL 4 (Destacado): Gestión fluida y respetuosa que invita al diálogo.


─── ITEM 4.2: Manejo de silencios ───
NIVEL 1 (Inicial): Llena cualquier silencio o lo evita con ansiedad.
NIVEL 2 (Básico): Tolera silencios cortos pero no los aprovecha.
NIVEL 3 (Competente): Usa silencios para dar espacio a la reflexión.
NIVEL 4 (Destacado): Aprovecha los silencios como recurso comunicativo estratégico.


─── ITEM 4.3: Dirección de la conversación ───
NIVEL 1 (Inicial): No reconduce la conversación o lo hace abruptamente.
NIVEL 2 (Básico): Reconduce con esfuerzo y poca naturalidad.
NIVEL 3 (Competente): Dirige la conversación con habilidad sin imponer.
NIVEL 4 (Destacado): Dirección sutil y efectiva que mantiene el foco respetando al otro.
```

### `instrumentos\_rubricas_generales\demostracion_tecnica.txt`

```text
RÚBRICA: Demostración técnica o práctica (general)

═══════════════════════════════════════════════════════════════
NOTA: Rúbrica genérica para análisis libre.
Apta para tutoriales, demostraciones de producto, capacitaciones
prácticas, talleres técnicos y procedimientos paso a paso.

Esta es una rúbrica PLACEHOLDER inicial. Personalízala según
el caso específico que vayas a evaluar.
═══════════════════════════════════════════════════════════════

═══════════════════════════════════════════════════════════════
ÁREAS GENERALES
═══════════════════════════════════════════════════════════════

ÁREA 1: Preparación y materiales
DESCRIPCIÓN: Evalúa la organización previa y los recursos utilizados.

ÁREA 2: Ejecución de la demostración
DESCRIPCIÓN: Evalúa cómo se realiza el procedimiento, paso a paso.

ÁREA 3: Verificación de comprensión
DESCRIPCIÓN: Evalúa cómo se asegura de que la audiencia comprendió.


═══════════════════════════════════════════════════════════════
ITEMS POR ÁREA
═══════════════════════════════════════════════════════════════

─────────────────────────────────────────────
ÁREA 1: Preparación y materiales
─────────────────────────────────────────────

ITEM 1.1: Disponibilidad de materiales
DESCRIPCIÓN: Cuenta con todos los materiales o herramientas necesarias.

ITEM 1.2: Organización del espacio
DESCRIPCIÓN: El espacio está preparado para que la demostración sea visible y comprensible.

ITEM 1.3: Conocimiento del proceso
DESCRIPCIÓN: Domina los pasos y el contenido que va a demostrar.


─────────────────────────────────────────────
ÁREA 2: Ejecución de la demostración
─────────────────────────────────────────────

ITEM 2.1: Secuencia lógica
DESCRIPCIÓN: Sigue una secuencia ordenada y comprensible para quien observa.

ITEM 2.2: Explicación verbal acompañante
DESCRIPCIÓN: Verbaliza lo que hace, explica el porqué y los puntos clave.

ITEM 2.3: Manejo de imprevistos
DESCRIPCIÓN: Si surge un problema, lo resuelve con calma o lo aprovecha como aprendizaje.


─────────────────────────────────────────────
ÁREA 3: Verificación de comprensión
─────────────────────────────────────────────

ITEM 3.1: Pausas para preguntas
DESCRIPCIÓN: Da espacio para que la audiencia pregunte o aclare dudas.

ITEM 3.2: Reforzamiento de puntos clave
DESCRIPCIÓN: Identifica y enfatiza los aspectos más críticos del procedimiento.

ITEM 3.3: Práctica guiada o repetición
DESCRIPCIÓN: Cuando aplica, invita a quien aprende a repetir o practicar bajo supervisión.


═══════════════════════════════════════════════════════════════
NIVELES DE DOMINIO POR ITEM
═══════════════════════════════════════════════════════════════

NIVELES: 1=Inicial | 2=Básico | 3=Competente | 4=Experto


─── ITEM 1.1: Disponibilidad de materiales ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Experto): Desempeño sobresaliente y modélico.


─── ITEM 1.2: Organización del espacio ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Experto): Desempeño sobresaliente y modélico.


─── ITEM 1.3: Conocimiento del proceso ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Experto): Desempeño sobresaliente y modélico.


─── ITEM 2.1: Secuencia lógica ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Experto): Desempeño sobresaliente y modélico.


─── ITEM 2.2: Explicación verbal acompañante ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Experto): Desempeño sobresaliente y modélico.


─── ITEM 2.3: Manejo de imprevistos ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Experto): Desempeño sobresaliente y modélico.


─── ITEM 3.1: Pausas para preguntas ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Experto): Desempeño sobresaliente y modélico.


─── ITEM 3.2: Reforzamiento de puntos clave ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Experto): Desempeño sobresaliente y modélico.


─── ITEM 3.3: Práctica guiada o repetición ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Experto): Desempeño sobresaliente y modélico.

```

### `instrumentos\_rubricas_generales\liderazgo_facilitacion.txt`

```text
RÚBRICA: Liderazgo y facilitación grupal (general)

═══════════════════════════════════════════════════════════════
NOTA: Rúbrica genérica para análisis libre.
Apta para talleres, juntas, dinámicas grupales, capacitaciones
y otros eventos donde alguien guía o facilita a un grupo.

Esta es una rúbrica PLACEHOLDER inicial. Personalízala según
el caso específico que vayas a evaluar.
═══════════════════════════════════════════════════════════════

═══════════════════════════════════════════════════════════════
ÁREAS GENERALES
═══════════════════════════════════════════════════════════════

ÁREA 1: Apertura y encuadre
DESCRIPCIÓN: Evalúa cómo se inicia la sesión, se establecen objetivos y se genera clima.

ÁREA 2: Conducción y dinámicas
DESCRIPCIÓN: Evalúa la habilidad para conducir actividades, mantener foco y gestionar al grupo.

ÁREA 3: Síntesis y cierre
DESCRIPCIÓN: Evalúa el cierre de la sesión, conclusiones y acuerdos finales.


═══════════════════════════════════════════════════════════════
ITEMS POR ÁREA
═══════════════════════════════════════════════════════════════

─────────────────────────────────────────────
ÁREA 1: Apertura y encuadre
─────────────────────────────────────────────

ITEM 1.1: Establecimiento del propósito
DESCRIPCIÓN: Comunica con claridad el objetivo y la agenda de la sesión.

ITEM 1.2: Creación de clima de trabajo
DESCRIPCIÓN: Genera un ambiente seguro, respetuoso y productivo.

ITEM 1.3: Reglas y acuerdos iniciales
DESCRIPCIÓN: Establece o recuerda normas de participación cuando es necesario.


─────────────────────────────────────────────
ÁREA 2: Conducción y dinámicas
─────────────────────────────────────────────

ITEM 2.1: Manejo del tiempo
DESCRIPCIÓN: Distribuye el tiempo entre actividades y respeta los plazos previstos.

ITEM 2.2: Activación de la participación
DESCRIPCIÓN: Invita a participar a distintos miembros, no solo a los más visibles.

ITEM 2.3: Gestión de conflictos y diferencias
DESCRIPCIÓN: Aborda desacuerdos con respeto sin evitar temas difíciles.


─────────────────────────────────────────────
ÁREA 3: Síntesis y cierre
─────────────────────────────────────────────

ITEM 3.1: Síntesis de aportes
DESCRIPCIÓN: Resume los puntos clave y los acuerdos alcanzados.

ITEM 3.2: Validación con el grupo
DESCRIPCIÓN: Verifica que el grupo se siente representado en las conclusiones.

ITEM 3.3: Definición de próximos pasos
DESCRIPCIÓN: Cierra con compromisos claros, plazos y responsables si aplica.


═══════════════════════════════════════════════════════════════
NIVELES DE DOMINIO POR ITEM
═══════════════════════════════════════════════════════════════

NIVELES: 1=Inicial | 2=Básico | 3=Competente | 4=Destacado


─── ITEM 1.1: Establecimiento del propósito ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Destacado): Desempeño sobresaliente y modélico.


─── ITEM 1.2: Creación de clima de trabajo ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Destacado): Desempeño sobresaliente y modélico.


─── ITEM 1.3: Reglas y acuerdos iniciales ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Destacado): Desempeño sobresaliente y modélico.


─── ITEM 2.1: Manejo del tiempo ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Destacado): Desempeño sobresaliente y modélico.


─── ITEM 2.2: Activación de la participación ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Destacado): Desempeño sobresaliente y modélico.


─── ITEM 2.3: Gestión de conflictos y diferencias ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Destacado): Desempeño sobresaliente y modélico.


─── ITEM 3.1: Síntesis de aportes ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Destacado): Desempeño sobresaliente y modélico.


─── ITEM 3.2: Validación con el grupo ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Destacado): Desempeño sobresaliente y modélico.


─── ITEM 3.3: Definición de próximos pasos ───
NIVEL 1 (Inicial): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Básico): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Competente): Desempeño sólido y consistente.
NIVEL 4 (Destacado): Desempeño sobresaliente y modélico.

```

### `instrumentos\_rubricas_generales\plantilla_base.txt`

```text
RÚBRICA: Plantilla base (rúbrica vacía)

═══════════════════════════════════════════════════════════════
NOTA: Rúbrica genérica para análisis libre.
Plantilla mínima con estructura genérica para que la personalices
desde cero según tu caso específico. Modifica los nombres de áreas,
ítems y descripciones para que se ajusten a lo que quieres evaluar.

Esta es una rúbrica PLACEHOLDER inicial. Personalízala según
el caso específico que vayas a evaluar.
═══════════════════════════════════════════════════════════════

═══════════════════════════════════════════════════════════════
ÁREAS GENERALES
═══════════════════════════════════════════════════════════════

ÁREA 1: Área 1 — Personaliza este nombre
DESCRIPCIÓN: Describe aquí lo que evalúa esta área.

ÁREA 2: Área 2 — Personaliza este nombre
DESCRIPCIÓN: Describe aquí lo que evalúa esta área.

ÁREA 3: Área 3 — Personaliza este nombre
DESCRIPCIÓN: Describe aquí lo que evalúa esta área.


═══════════════════════════════════════════════════════════════
ITEMS POR ÁREA
═══════════════════════════════════════════════════════════════

─────────────────────────────────────────────
ÁREA 1: Área 1 — Personaliza este nombre
─────────────────────────────────────────────

ITEM 1.1: Item 1.1 — Personaliza
DESCRIPCIÓN: Describe aquí qué evalúa este ítem.

ITEM 1.2: Item 1.2 — Personaliza
DESCRIPCIÓN: Describe aquí qué evalúa este ítem.

ITEM 1.3: Item 1.3 — Personaliza
DESCRIPCIÓN: Describe aquí qué evalúa este ítem.


─────────────────────────────────────────────
ÁREA 2: Área 2 — Personaliza este nombre
─────────────────────────────────────────────

ITEM 2.1: Item 2.1 — Personaliza
DESCRIPCIÓN: Describe aquí qué evalúa este ítem.

ITEM 2.2: Item 2.2 — Personaliza
DESCRIPCIÓN: Describe aquí qué evalúa este ítem.

ITEM 2.3: Item 2.3 — Personaliza
DESCRIPCIÓN: Describe aquí qué evalúa este ítem.


─────────────────────────────────────────────
ÁREA 3: Área 3 — Personaliza este nombre
─────────────────────────────────────────────

ITEM 3.1: Item 3.1 — Personaliza
DESCRIPCIÓN: Describe aquí qué evalúa este ítem.

ITEM 3.2: Item 3.2 — Personaliza
DESCRIPCIÓN: Describe aquí qué evalúa este ítem.

ITEM 3.3: Item 3.3 — Personaliza
DESCRIPCIÓN: Describe aquí qué evalúa este ítem.


═══════════════════════════════════════════════════════════════
NIVELES DE DOMINIO POR ITEM
═══════════════════════════════════════════════════════════════

NIVELES: 1=Bajo | 2=Medio | 3=Alto | 4=Sobresaliente


─── ITEM 1.1: Item 1.1 — Personaliza ───
NIVEL 1 (Bajo): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Medio): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Alto): Desempeño sólido y consistente.
NIVEL 4 (Sobresaliente): Desempeño sobresaliente y modélico.


─── ITEM 1.2: Item 1.2 — Personaliza ───
NIVEL 1 (Bajo): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Medio): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Alto): Desempeño sólido y consistente.
NIVEL 4 (Sobresaliente): Desempeño sobresaliente y modélico.


─── ITEM 1.3: Item 1.3 — Personaliza ───
NIVEL 1 (Bajo): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Medio): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Alto): Desempeño sólido y consistente.
NIVEL 4 (Sobresaliente): Desempeño sobresaliente y modélico.


─── ITEM 2.1: Item 2.1 — Personaliza ───
NIVEL 1 (Bajo): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Medio): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Alto): Desempeño sólido y consistente.
NIVEL 4 (Sobresaliente): Desempeño sobresaliente y modélico.


─── ITEM 2.2: Item 2.2 — Personaliza ───
NIVEL 1 (Bajo): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Medio): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Alto): Desempeño sólido y consistente.
NIVEL 4 (Sobresaliente): Desempeño sobresaliente y modélico.


─── ITEM 2.3: Item 2.3 — Personaliza ───
NIVEL 1 (Bajo): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Medio): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Alto): Desempeño sólido y consistente.
NIVEL 4 (Sobresaliente): Desempeño sobresaliente y modélico.


─── ITEM 3.1: Item 3.1 — Personaliza ───
NIVEL 1 (Bajo): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Medio): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Alto): Desempeño sólido y consistente.
NIVEL 4 (Sobresaliente): Desempeño sobresaliente y modélico.


─── ITEM 3.2: Item 3.2 — Personaliza ───
NIVEL 1 (Bajo): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Medio): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Alto): Desempeño sólido y consistente.
NIVEL 4 (Sobresaliente): Desempeño sobresaliente y modélico.


─── ITEM 3.3: Item 3.3 — Personaliza ───
NIVEL 1 (Bajo): Desempeño básico o insuficiente en este aspecto.
NIVEL 2 (Medio): Desempeño aceptable con áreas claras de mejora.
NIVEL 3 (Alto): Desempeño sólido y consistente.
NIVEL 4 (Sobresaliente): Desempeño sobresaliente y modélico.

```

### `instrumentos\_rubricas_generales\presentaciones_exposiciones.txt`

```text
RÚBRICA: Presentaciones y exposiciones (general)

═══════════════════════════════════════════════════════════════
NOTA: Rúbrica genérica para análisis libre.
Apta para charlas, ponencias, defensas de tesis, conferencias,
pitches y presentaciones académicas o profesionales.

Esta es una rúbrica PLACEHOLDER inicial. Personalízala según
el caso específico que vayas a evaluar.
═══════════════════════════════════════════════════════════════

═══════════════════════════════════════════════════════════════
ÁREAS GENERALES
═══════════════════════════════════════════════════════════════

ÁREA 1: Contenido y estructura
DESCRIPCIÓN: Evalúa la calidad, organización y profundidad del contenido presentado.

ÁREA 2: Habilidades expresivas
DESCRIPCIÓN: Evalúa la voz, dicción, expresividad y manejo del lenguaje corporal.

ÁREA 3: Apoyos visuales y conexión con audiencia
DESCRIPCIÓN: Evalúa el uso de recursos visuales y el manejo de la relación con quienes escuchan.


═══════════════════════════════════════════════════════════════
ITEMS POR ÁREA
═══════════════════════════════════════════════════════════════

─────────────────────────────────────────────
ÁREA 1: Contenido y estructura
─────────────────────────────────────────────

ITEM 1.1: Claridad del objetivo
DESCRIPCIÓN: El objetivo de la presentación se comunica de forma clara desde el inicio.

ITEM 1.2: Organización del contenido
DESCRIPCIÓN: Las ideas están organizadas lógicamente con introducción, desarrollo y conclusión.

ITEM 1.3: Profundidad y rigor
DESCRIPCIÓN: El contenido es preciso, sustentado y apropiado para el nivel de la audiencia.


─────────────────────────────────────────────
ÁREA 2: Habilidades expresivas
─────────────────────────────────────────────

ITEM 2.1: Proyección vocal y dicción
DESCRIPCIÓN: Volumen, entonación y articulación son adecuados y agradables al oído.

ITEM 2.2: Fluidez y ritmo
DESCRIPCIÓN: Habla con fluidez, sin muletillas excesivas ni pausas incómodas.

ITEM 2.3: Lenguaje corporal
DESCRIPCIÓN: Postura, gestos y movimiento refuerzan el mensaje sin distraer.


─────────────────────────────────────────────
ÁREA 3: Apoyos visuales y conexión con audiencia
─────────────────────────────────────────────

ITEM 3.1: Calidad de apoyos visuales
DESCRIPCIÓN: Diapositivas, materiales y recursos visuales son claros, legibles y pertinentes.

ITEM 3.2: Contacto con la audiencia
DESCRIPCIÓN: Mantiene contacto visual con distintos sectores de la audiencia.

ITEM 3.3: Manejo de preguntas e interacción
DESCRIPCIÓN: Responde con seguridad, claridad y respeto a las intervenciones de la audiencia.


═══════════════════════════════════════════════════════════════
NIVELES DE DOMINIO POR ITEM
═══════════════════════════════════════════════════════════════

NIVELES: 1=Insuficiente | 2=Básico | 3=Bueno | 4=Excelente


─── ITEM 1.1: Claridad del objetivo ───
NIVEL 1 (Insuficiente): No se identifica el objetivo de la presentación.
NIVEL 2 (Básico): El objetivo se intuye pero no se explicita.
NIVEL 3 (Bueno): El objetivo se comunica con claridad.
NIVEL 4 (Excelente): El objetivo se enuncia de forma memorable y se reafirma a lo largo.


─── ITEM 1.2: Organización del contenido ───
NIVEL 1 (Insuficiente): Contenido desorganizado, sin estructura visible.
NIVEL 2 (Básico): Estructura mínima con algunos saltos.
NIVEL 3 (Bueno): Estructura clara con secciones bien diferenciadas.
NIVEL 4 (Excelente): Estructura impecable con transiciones fluidas y memorables.


─── ITEM 1.3: Profundidad y rigor ───
NIVEL 1 (Insuficiente): Contenido superficial o con errores notorios.
NIVEL 2 (Básico): Contenido correcto pero superficial.
NIVEL 3 (Bueno): Contenido sólido con buen nivel de profundidad.
NIVEL 4 (Excelente): Contenido riguroso, profundo y con valor agregado.


─── ITEM 2.1: Proyección vocal y dicción ───
NIVEL 1 (Insuficiente): Voz inaudible o monótona, dicción deficiente.
NIVEL 2 (Básico): Voz audible pero con poca variación tonal.
NIVEL 3 (Bueno): Voz clara con buena entonación y dicción.
NIVEL 4 (Excelente): Voz expresiva que cautiva y mantiene atención.


─── ITEM 2.2: Fluidez y ritmo ───
NIVEL 1 (Insuficiente): Muchas muletillas, pausas largas o ritmo errático.
NIVEL 2 (Básico): Fluidez aceptable con algunas muletillas.
NIVEL 3 (Bueno): Fluidez consistente con ritmo apropiado.
NIVEL 4 (Excelente): Fluidez impecable, ritmo variado y estratégico.


─── ITEM 2.3: Lenguaje corporal ───
NIVEL 1 (Insuficiente): Postura rígida, sin movimiento o con gestos distractores.
NIVEL 2 (Básico): Lenguaje corporal limitado pero correcto.
NIVEL 3 (Bueno): Gestos y movimientos refuerzan el mensaje.
NIVEL 4 (Excelente): Lenguaje corporal expresivo y estratégico.


─── ITEM 3.1: Calidad de apoyos visuales ───
NIVEL 1 (Insuficiente): Apoyos ausentes, ilegibles o irrelevantes.
NIVEL 2 (Básico): Apoyos correctos pero con limitaciones visuales.
NIVEL 3 (Bueno): Apoyos claros, legibles y pertinentes.
NIVEL 4 (Excelente): Apoyos visuales sobresalientes que potencian el mensaje.


─── ITEM 3.2: Contacto con la audiencia ───
NIVEL 1 (Insuficiente): Mira solo a las notas o a un punto fijo.
NIVEL 2 (Básico): Contacto visual ocasional con la audiencia.
NIVEL 3 (Bueno): Contacto visual distribuido con la audiencia.
NIVEL 4 (Excelente): Conexión visual constante y estratégica con toda la audiencia.


─── ITEM 3.3: Manejo de preguntas e interacción ───
NIVEL 1 (Insuficiente): No maneja bien preguntas o las evita.
NIVEL 2 (Básico): Responde con dudas o de forma incompleta.
NIVEL 3 (Bueno): Responde con seguridad y claridad.
NIVEL 4 (Excelente): Maneja preguntas con maestría, profundizando y enriqueciendo.
```

### `instrumentos\entrevista_clinica\modulo.json`

```json
{
  "id": "entrevista_clinica",
  "nombre_display": "Observación de entrevista clínica",
  "descripcion": "Evaluación de habilidades y competencias de profesionales o estudiantes de medicina durante una entrevista clínica real o simulada.",
  "duracion_recomendada_min": "10-15",
  "terminologia": {
    "tipo_evento": "entrevista clínica",
    "actor": "profesional",
    "verbo_observar": "una entrevista clínica",
    "audiencia": "paciente"
  },
  "nivel_recomendado": "alto",
  "preguntas_contexto": [
    {
      "campo": "nombre_profesional",
      "pregunta": "Nombre completo del profesional o estudiante evaluado",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "institucion",
      "pregunta": "Institución (hospital, universidad, clínica)",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "especialidad",
      "pregunta": "Especialidad o área médica (ej: Medicina interna, Pediatría)",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "nivel_formacion",
      "pregunta": "Nivel de formación (ej: Estudiante 4° año, Residente R2, Especialista)",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "tipo_entrevista",
      "pregunta": "Tipo de entrevista (Real / Simulada con paciente estandarizado / OSCE)",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "motivo_consulta",
      "pregunta": "Motivo de consulta o caso clínico abordado",
      "obligatorio": false,
      "tipo": "texto"
    },
    {
      "campo": "descripcion_entrevista",
      "pregunta": "Descripción breve del contexto de la entrevista",
      "obligatorio": false,
      "tipo": "texto_largo"
    }
  ]
}
```

### `instrumentos\entrevista_clinica\rubrica.txt`

```text
RÚBRICA: Rúbrica básica de entrevista clínica (placeholder)

═══════════════════════════════════════════════════════════════
ÁREAS GENERALES
═══════════════════════════════════════════════════════════════

ÁREA 1: Comunicación con el paciente
DESCRIPCIÓN: Evalúa la calidad de la comunicación verbal y no verbal del profesional con el paciente durante la entrevista.

ÁREA 2: Anamnesis y exploración clínica
DESCRIPCIÓN: Evalúa la capacidad del profesional para obtener información clínica relevante de forma sistemática y estructurada.


═══════════════════════════════════════════════════════════════
ITEMS POR ÁREA
═══════════════════════════════════════════════════════════════

─────────────────────────────────────────────
ÁREA 1: Comunicación con el paciente
─────────────────────────────────────────────

ITEM 1.1: Saludo y presentación
DESCRIPCIÓN: El profesional se presenta, saluda al paciente y explica el propósito de la entrevista.

ITEM 1.2: Escucha activa
DESCRIPCIÓN: El profesional muestra atención plena, evita interrupciones innecesarias y refleja comprensión.


─────────────────────────────────────────────
ÁREA 2: Anamnesis y exploración clínica
─────────────────────────────────────────────

ITEM 2.1: Estructuración de la anamnesis
DESCRIPCIÓN: El profesional explora antecedentes y motivo de consulta de manera ordenada.

ITEM 2.2: Preguntas abiertas y cerradas
DESCRIPCIÓN: Uso adecuado de preguntas abiertas para explorar y cerradas para precisar información.


═══════════════════════════════════════════════════════════════
NIVELES DE DOMINIO POR ITEM
═══════════════════════════════════════════════════════════════

NIVELES: 1=Inicial | 2=Básico | 3=Competente | 4=Destacado


─── ITEM 1.1: Saludo y presentación ───
NIVEL 1 (Inicial): No se presenta o lo hace de forma confusa, sin contextualizar la entrevista.
NIVEL 2 (Básico): Saluda pero no se presenta completamente o no explica el propósito.
NIVEL 3 (Competente): Se presenta de forma adecuada, saluda y explica el motivo de la entrevista.
NIVEL 4 (Destacado): Crea un ambiente de confianza desde el inicio con presentación clara, cálida y profesional.


─── ITEM 1.2: Escucha activa ───
NIVEL 1 (Inicial): Interrumpe constantemente, muestra desatención o desinterés.
NIVEL 2 (Básico): Escucha de forma intermitente, con interrupciones que afectan la fluidez.
NIVEL 3 (Competente): Escucha con atención, parafrasea cuando es necesario y respeta los turnos.
NIVEL 4 (Destacado): Demuestra escucha empática, valida emociones y favorece que el paciente se exprese.


─── ITEM 2.1: Estructuración de la anamnesis ───
NIVEL 1 (Inicial): La anamnesis es desordenada y omite áreas importantes.
NIVEL 2 (Básico): Cubre áreas básicas pero con saltos lógicos o duplicaciones.
NIVEL 3 (Competente): Explora de forma estructurada antecedentes, motivo de consulta y síntomas asociados.
NIVEL 4 (Destacado): Sigue una secuencia lógica integradora con hipótesis diagnósticas que orientan la exploración.


─── ITEM 2.2: Preguntas abiertas y cerradas ───
NIVEL 1 (Inicial): Solo utiliza preguntas cerradas o únicamente abiertas, sin balance.
NIVEL 2 (Básico): Mezcla ambos tipos pero con poca intención clínica.
NIVEL 3 (Competente): Usa preguntas abiertas para explorar y cerradas para precisar de forma intencional.
NIVEL 4 (Destacado): Alterna magistralmente ambos tipos para profundizar progresivamente en el caso.


═══════════════════════════════════════════════════════════════
NOTA: Esta es una rúbrica PLACEHOLDER de ejemplo, con solo 2 áreas
y 2 ítems por área. Servirá para probar el flujo del módulo de
entrevista clínica. Una rúbrica completa basada en literatura
(p.ej. Calgary-Cambridge, MAAS-Global) puede tener 5-8 áreas con
3-6 ítems cada una. El usuario puede cargar la suya con
'cargar_rubrica.py'.
═══════════════════════════════════════════════════════════════
```

### `instrumentos\libre\modulo.json`

```json
{
  "id": "libre",
  "nombre_display": "Análisis libre",
  "descripcion": "Análisis personalizable para cualquier tipo de evento o contexto. Tú defines qué se evalúa y bajo qué criterios.",
  "duracion_recomendada_min": "5-30",
  "nivel_recomendado": "estandar",
  "es_modulo_libre": true,
  "preguntas_contexto": [
    {
      "campo": "tipo_evento",
      "pregunta": "Tipo de evento a analizar (ej: sesión de terapia, presentación corporativa, clase de yoga)",
      "obligatorio": true,
      "tipo": "texto",
      "placeholder": "Ej: sesión de terapia cognitivo-conductual"
    },
    {
      "campo": "rol_evaluado",
      "pregunta": "Rol o función de la persona evaluada (ej: terapeuta, presentador, instructor)",
      "obligatorio": true,
      "tipo": "texto",
      "placeholder": "Ej: terapeuta"
    },
    {
      "campo": "participantes",
      "pregunta": "Otros participantes presentes (audiencia, paciente, alumnos, etc.)",
      "obligatorio": false,
      "tipo": "texto",
      "placeholder": "Ej: paciente adulto en consulta individual"
    },
    {
      "campo": "foco_analisis",
      "pregunta": "¿En qué aspectos del evento quieres enfocar el análisis?",
      "obligatorio": true,
      "tipo": "texto_largo",
      "placeholder": "Ej: técnicas de escucha activa, intervenciones terapéuticas, manejo del silencio"
    },
    {
      "campo": "objetivo_evaluacion",
      "pregunta": "¿Qué objetivo tiene esta evaluación?",
      "obligatorio": false,
      "tipo": "texto_largo",
      "placeholder": "Ej: identificar fortalezas y áreas de mejora en la práctica clínica"
    },
    {
      "campo": "contexto_adicional",
      "pregunta": "Contexto adicional relevante (institucional, profesional, situacional)",
      "obligatorio": false,
      "tipo": "texto_largo",
      "placeholder": "Ej: terapeuta con 3 años de experiencia, sesión grabada con consentimiento del paciente"
    }
  ]
}
```

### `instrumentos\libre\personalizadas\Entrevista_Asistente_de_fiscalía_Zoom.txt`

```text
RÚBRICA: Entrevista Asistente de fiscalía Zoom

===============================================================
ÁREAS GENERALES
===============================================================

ÁREA 1: Comunicación verbal
DESCRIPCIÓN: Calidad y claridad del lenguaje utilizado durante la entrevista.

ÁREA 2: Interacción no verbal
DESCRIPCIÓN: Expresividad, postura corporal y contacto visual durante el diálogo


===============================================================
ITEMS POR ÁREA
===============================================================

---------------------------------------------
ÁREA 1: Comunicación verbal
---------------------------------------------

ITEM 1.1: Claridad del mensaje
DESCRIPCIÓN: Evaluación de la claridad y precisión con que el entrevistado expresa sus ideas y respuestas.

ITEM 1.2: Uso adecuado del lenguaje jurídico
DESCRIPCIÓN: Evaluación de la capacidad para utilizar un vocabulario apropiado y correcto en el contexto legal y judicial.

ITEM 1.3: Fluidez y coherencia
DESCRIPCIÓN: Evaluación de la fluidez con que se articulan las ideas y la coherencia entre respuestas.

ITEM 1.4: Adaptabilidad al tono formal
DESCRIPCIÓN: Evaluación de la capacidad para mantener un tono adecuado y profesional durante toda la entrevista.


---------------------------------------------
ÁREA 2: Interacción no verbal
---------------------------------------------

ITEM 2.1: Contacto visual
DESCRIPCIÓN: La cantidad y duración del contacto visual con el entrevistador durante la conversación

ITEM 2.2: Postura corporal
DESCRIPCIÓN: La postura adoptada por el aspirante, incluyendo si mantiene una posición erguida o se muestra relajado en la silla

ITEM 2.3: Fluidez en la interacción
DESCRIPCIÓN: Evalúa la capacidad del entrevistado para mantener una conversación fluida y coherente sin interrupciones innecesarias o silencios prolongados.

ITEM 2.4: Movimientos de manos
DESCRIPCIÓN: Los gestos y movimientos de las manos mientras el aspirante responde a las preguntas, si utilizan estos para enfatizar puntos importantes


===============================================================
NIVELES DE DOMINIO POR ITEM
===============================================================

NIVELES: 1=Inicial | 2=Básico | 3=Competente | 4=Destacado


--- ITEM 1.1: Claridad del mensaje ---
NIVEL 1 (Inicial): El entrevistado tiene dificultades para formular sus ideas de manera clara y precisa, a menudo resultando en respuestas confusas o incoherentes.
NIVEL 2 (Básico): El entrevistado intenta expresar sus ideas con claridad pero frecuentemente comete errores gramaticales o de lógica, lo que dificulta la comprensión de su mensaje.
NIVEL 3 (Competente): El entrevistado mantiene una comunicación clara y precisa, aunque puede tener algunos momentos donde se pierde el hilo del tema o comete errores menores en la gramática.
NIVEL 4 (Destacado): El entrevistado comunica sus ideas con gran claridad y precisión, utilizando un lenguaje fluido y coherente que facilita la comprensión de su mensaje sin errores significativos en la gramática o el contenido


--- ITEM 1.2: Uso adecuado del lenguaje jurídico ---
NIVEL 1 (Inicial): Utiliza un lenguaje jurídico básico pero incierto, con frecuentes errores gramaticales y ortográficos.
NIVEL 2 (Básico): Puede usar términos legales simples de manera correcta, aunque hay momentos en que el uso del lenguaje jurídico es inapropiado o confuso.
NIVEL 3 (Competente): Muestra una comprensión adecuada y correcta del vocabulario jurídico, utilizando términos legales de manera apropiada en la mayoría de las respuestas.
NIVEL 4 (Destacado): Demuestra un dominio excepcional del lenguaje jurídico, utilizando una variedad de términos y frases legales con precisión y claridad en todas sus respuestas.


--- ITEM 1.3: Fluidez y coherencia ---
NIVEL 1 (Inicial): El entrevistado presenta dificultades para articular sus ideas y muestra poca coherencia entre respuestas.
NIVEL 2 (Básico): El entrevistado tiene problemas para fluir con naturalidad en la conversación, pero logra mantener una cierta coherencia entre las respuestas.
NIVEL 3 (Competente): El entrevistado muestra una buena fluidez y coherencia en sus respuestas, aunque ocasionalmente puede interrumpirse o desviarse del tema.
NIVEL 4 (Destacado): El entrevistado se expresa con gran fluidez y coherencia, manteniendo una conversación fluida y clara sin interrupciones ni desvíos innecesarios de tema.


--- ITEM 1.4: Adaptabilidad al tono formal ---
NIVEL 1 (Inicial): El entrevistado usa un tono informal y casual, intercalando frases coloquiales que no son apropiadas para una entrevista formal.
NIVEL 2 (Básico): El entrevistado mantiene un tono generalmente adecuado pero a veces se desvía hacia el informal, especialmente en momentos de relajación o desconexión.
NIVEL 3 (Competente): El entrevistado mantiene un tono formal y profesional durante la mayor parte del tiempo, aunque ocasionalmente puede caer en lenguaje más informal.
NIVEL 4 (Destacado): El entrevistado mantiene consistentemente un tono formal y profesional, adaptándose a situaciones formales sin perder la naturalidad y respetando siempre el contexto de la entrevista de trabajo.


--- ITEM 2.1: Contacto visual ---
NIVEL 1 (Inicial): El entrevistado evita el contacto visual, mirando frecuentemente hacia abajo o a los lados.
NIVEL 2 (Básico): El entrevistado mantiene un contacto visual ocasional pero inconstante, interrumpiendo la conversación con miradas fugaces.
NIVEL 3 (Competente): El entrevistado mantiene un contacto visual adecuado, aproximadamente el 60% del tiempo, evitando mirar fijamente al entrevistador y manteniendo una expresión natural.
NIVEL 4 (Destacado): El entrevistado mantiene un contacto visual constante y fluido durante la mayor parte de la conversación, mostrando interés genuino y confianza en sí mismo


--- ITEM 2.2: Postura corporal ---
NIVEL 1 (Inicial): El aspirante se muestra incómodo y con postura desordenada, inclinándose hacia adelante o hacia atrás en la silla de manera inestable.
NIVEL 2 (Básico): El aspirante mantiene una postura básica pero no muy erguida, con las piernas cruzadas y los hombros ligeramente relajados.
NIVEL 3 (Competente): El aspirante muestra una postura más erguida y controlada, manteniendo la espalda recta y los pies firmemente en el suelo, aunque puede haber pequeñas variaciones en la posición.
NIVEL 4 (Destacado): El aspirante mantiene una postura erguida y firme durante todo el tiempo de la entrevista, con las piernas ligeramente separadas y los hombros relajados pero firmes, transmitiendo confianza y atención al interlocutor.


--- ITEM 2.3: Fluidez en la interacción ---
NIVEL 1 (Inicial): El entrevistado presenta frecuentes interrupciones en la conversación de los entrevistadores y silencios largos que rompen el flujo natural del diálogo.
NIVEL 2 (Básico): El entrevistado mantiene un diálogo moderadamente fluido pero tiene algunos momentos donde interrumpe a los entrevistadores o se queda en silencio por cortos periodos de tiempo.
NIVEL 3 (Competente): El entrevistado muestra una buena capacidad para escuchar y responder sin interrumpir innecesariamente. Aunque puede haber algunos momentos de pausa breve, mantiene un flujo generalmente fluido de la conversación.
NIVEL 4 (Destacado): El entrevistado demuestra una excelente habilidad para mantener una interacción fluida y coherente. Evita interrupciones innecesarias y mantiene un diálogo constante sin silencios prolongados o pausas innecesarias, demostrando alta competencia en la comunicación efectiva.


--- ITEM 2.4: Movimientos de manos ---
NIVEL 1 (Inicial): El aspirante no utiliza movimientos de manos al responder las preguntas o solo realiza movimientos muy limitados y poco significativos.
NIVEL 2 (Básico): El aspirante utiliza movimientos de manos ocasionalmente para enfatizar puntos importantes, pero estos son generalmente simples y no se asocian con la respuesta en cuestión.
NIVEL 3 (Competente): El aspirante utiliza movimientos de manos de manera apropiada para enfatizar puntos relevantes durante las respuestas, manteniendo una coherencia entre los gestos y el contenido de la conversación.
NIVEL 4 (Destacado): El aspirante utiliza movimientos de manos con gran efectividad y precisión para enfatizar puntos importantes, complementando perfectamente su discurso y manteniendo una expresividad natural que aporta claridad y confianza en sus respuestas.

```

### `instrumentos\libre\personalizadas\Evaluación_de_documentales_socio-culturales.txt`

```text
RÚBRICA: Evaluación de documentales socio-culturales

===============================================================
ÁREAS GENERALES
===============================================================

ÁREA 1: Narrativa
DESCRIPCIÓN: Coherencia y estructura de la narración

ÁREA 2: Investigación
DESCRIPCIÓN: Profundidad e integridad del contenido investigado

ÁREA 3: Estilismo
DESCRIPCIÓN: Uso de técnicas visuales y sonoras para transmitir el contexto cultural o social

ÁREA 4: Interpretación
DESCRIPCIÓN: 


===============================================================
ITEMS POR ÁREA
===============================================================

---------------------------------------------
ÁREA 1: Narrativa
---------------------------------------------

ITEM 1.1: Fluidez narrativa
DESCRIPCIÓN: La facilidad con que el documental fluye de una escena a otra sin interrupciones o saltos temporales innecesarios.

ITEM 1.2: Coherencia temática
DESCRIPCIÓN: La consistencia en el tema central del documental, asegurando que todas las partes se relacionen y contribuyan al propósito general.

ITEM 1.3: Construcción de atmósfera
DESCRIPCIÓN: La capacidad para crear un ambiente o sensación que refleje la cultura o contexto social explorado por el documental.

ITEM 1.4: Uso efectivo del diálogo
DESCRIPCIÓN: La selección y presentación de diálogos que aporten información valiosa, profundicen en los temas o ilustren las experiencias de los participantes


---------------------------------------------
ÁREA 2: Investigación
---------------------------------------------

ITEM 2.1: Amplitud de la investigación
DESCRIPCIÓN: La extensión y profundidad con que el documental aborda los aspectos sociales y culturales investigados.

ITEM 2.2: Fuentes primarias utilizadas
DESCRIPCIÓN: La cantidad y relevancia de fuentes primarias consultadas para la elaboración del documental.

ITEM 2.3: Consistencia de la información
DESCRIPCIÓN: La coherencia y precisión con que se presentan los datos e informaciones en el documental.

ITEM 2.4: Ética de la investigación
DESCRIPCIÓN: El respeto y cuidado con que se manejan las tradiciones, costumbres y perspectivas de la comunidad estudiada en el documental.


---------------------------------------------
ÁREA 3: Estilismo
---------------------------------------------

ITEM 3.1: Uso de la iluminación
DESCRIPCIÓN: Calidad y efectividad del uso de la iluminación para resaltar los elementos culturales o sociales

ITEM 3.2: Selección de la música
DESCRIPCIÓN: Adecuación y relevancia de la música en el contexto cultural o social presentado

ITEM 3.3: Estilismo visual
DESCRIPCIÓN: Consistencia y precisión del estilismo visual para reflejar la cultura o sociedad retratada

ITEM 3.4: Uso de los efectos visuales
DESCRIPCIÓN: Efectividad y relevancia de los efectos visuales en el transmisión del contexto cultural o social


---------------------------------------------
ÁREA 4: Interpretación
---------------------------------------------

ITEM 4.1: Claridad del argumento
DESCRIPCIÓN: La claridad con la que el documental presenta su argumento principal y cómo este se desarrolla a lo largo de la pieza.

ITEM 4.2: Consistencia en el tono
DESCRIPCIÓN: La coherencia del tono utilizado por el director para transmitir la intención del documental, desde el inicio hasta el final.

ITEM 4.3: Narración
DESCRIPCIÓN: Evalúa la calidad y efectividad de la narración utilizada para guiar al público a través del contenido del documental.

ITEM 4.4: Interpretación subyacente en el montaje
DESCRIPCIÓN: La manera en que el montaje visual y audiovisual refleja interpretaciones más profundo sobre los temas sociales y culturales presentados.


===============================================================
NIVELES DE DOMINIO POR ITEM
===============================================================

NIVELES: 1=Inicial | 2=Básico | 3=Competente | 4=Destacado


--- ITEM 1.1: Fluidez narrativa ---
NIVEL 1 (Inicial): Las transiciones entre escenas son abruptas y poco lógicas, lo que dificulta la comprensión del flujo de la historia.
NIVEL 2 (Básico): Se presentan transiciones básicas pero con saltos temporales que pueden interrumpir el ritmo narrativo.
NIVEL 3 (Competente): Las transiciones son fluidas y lógicas, aunque aún puede haber algunos saltos temporales menores que afectan levemente la cohesión de la narrativa.
NIVEL 4 (Destacado): La fluidez narrativa es excepcional, con transiciones suaves y naturales que mantienen un ritmo constante y una cohesión perfecta entre las escenas sin interrupciones innecesarias


--- ITEM 1.2: Coherencia temática ---
NIVEL 1 (Inicial): El documental muestra varios temas sin una clara conexión entre ellos, lo que resulta en una falta de coherencia temática.
NIVEL 2 (Básico): Se intenta establecer un tema central pero las partes del documental no se relacionan estrechamente entre sí, causando inconsistencias.
NIVEL 3 (Competente): El documental tiene un tema principal que se mantiene a lo largo de la producción, aunque algunas secuencias pueden parecer menos relevantes al propósito general.
NIVEL 4 (Destacado): El documental presenta una coherencia temática fuerte y consistente, donde cada parte contribuye claramente al desarrollo del tema central sin desviaciones innecesarias


--- ITEM 1.3: Construcción de atmósfera ---
NIVEL 1 (Inicial): El documental carece de una atmósfera coherente y no refleja adecuadamente el contexto social o cultural explorado.
NIVEL 2 (Básico): Se intenta crear un ambiente que se relaciona con el tema, pero la consistencia es irregular y los elementos visuales e informativos son poco efectivos.
NIVEL 3 (Competente): El documental presenta una atmósfera coherente que refleja parcialmente el contexto social o cultural. Los elementos visuales y narrativos contribuyen de manera moderada a la transmisión del mensaje.
NIVEL 4 (Destacado): El documental construye una atmósfera poderosa que perfectamente refleja el contexto social o cultural explorado. Los elementos visuales e informativos son consistentes y efectivamente complementan la narrativa para transmitir el mensaje con gran impacto emocional y cognitivo


--- ITEM 1.4: Uso efectivo del diálogo ---
NIVEL 1 (Inicial): El uso del diálogo es escaso y no contribuye significativamente al desarrollo de la narrativa o a la comprensión de los temas abordados.
NIVEL 2 (Básico): Se incluyen diálogos que son relevantes para el tema, pero su selección y presentación son limitadas y no profundizan en las experiencias o perspectivas de los participantes.
NIVEL 3 (Competente): El diálogo se utiliza efectivamente para ilustrar la experiencia de los participantes y contribuye a la comprensión del contexto social y cultural, aunque no siempre esté perfectamente integrado en la narrativa.
NIVEL 4 (Destacado): Los diálogos son seleccionados y presentados con gran efectividad, profundizando significativamente en los temas y experiencias de los participantes. Contribuyen de manera crucial a la transmisión del contexto social y cultural del documental.


--- ITEM 2.1: Amplitud de la investigación ---
NIVEL 1 (Inicial): El documental muestra solo breves menciones de aspectos sociales y culturales sin profundizar en ellos.
NIVEL 2 (Básico): Se presentan algunos elementos culturales y sociales, pero con una cobertura superficial e incoherente.
NIVEL 3 (Competente): El documental aborda varios aspectos de la cultura y la sociedad, aunque no siempre en un orden lógico o cohesivo.
NIVEL 4 (Destacado): Se realiza una investigación exhaustiva que explora diversos aspectos sociales y culturales de manera coherente y detallada, proporcionando una comprensión profunda del tema


--- ITEM 2.2: Fuentes primarias utilizadas ---
NIVEL 1 (Inicial): El documental no menciona fuentes primarias utilizadas o solo hace una mención superficial.
NIVEL 2 (Básico): Se identifican algunas fuentes primarias, pero su relevancia y cantidad son limitadas.
NIVEL 3 (Competente): Se utilizan varias fuentes primarias relevantes, aunque no se explique en profundidad su importancia o contribución al documental.
NIVEL 4 (Destacado): Se identifican y explican detalladamente múltiples fuentes primarias de alta relevancia, demostrando un profundo conocimiento y una fuerte integración con el contenido del documental


--- ITEM 2.3: Consistencia de la información ---
NIVEL 1 (Inicial): El documental presenta datos y información sin una estructura clara o lógica, lo que dificulta la comprensión del tema.
NIVEL 2 (Básico): Se presentan datos e informaciones de manera desordenada pero con cierta coherencia temática, aunque pueden contener errores menores de precisión.
NIVEL 3 (Competente): El documental mantiene una estructura lógica y coherente en la presentación de datos e informaciones, con un nivel aceptable de precisión y relevancia al tema.
NIVEL 4 (Destacado): Se presenta información de manera clara, precisa y bien organizada, reflejando una comprensión profunda del tema y una interpretación sólida que contribuye significativamente a la transmisión del contexto social y cultural explorado.


--- ITEM 2.4: Ética de la investigación ---
NIVEL 1 (Inicial): El documental muestra signos de falta de respeto hacia la comunidad estudiada, utilizando imágenes o testimonios sin consentimiento explícito.
NIVEL 2 (Básico): Se incluyen entrevistas y escenas que parecen haber sido filmadas con el consentimiento informado, pero no se evidencia un enfoque cuidadoso para preservar las tradiciones y costumbres de la comunidad.
NIVEL 3 (Competente): El documental muestra una comprensión adecuada de los aspectos culturales y sociales de la comunidad, utilizando un lenguaje respetuoso y evitando generalizaciones o estereotipos negativos.
NIVEL 4 (Destacado): El documental destaca por su ética de investigación, incorporando directamente a la comunidad en el proceso creativo, asegurándose de que sus perspectivas sean representadas con precisión y respeto, y colaborando para garantizar que las tradiciones no se distorsionen o se trivialicen en el contenido final.


--- ITEM 3.1: Uso de la iluminación ---
NIVEL 1 (Inicial): La iluminación es escasa y generalmente no se utiliza de manera estratégica para resaltar elementos culturales o sociales.
NIVEL 2 (Básico): Se intenta utilizar la iluminación para destacar algunos elementos clave, pero sin una coherencia o planificación clara.
NIVEL 3 (Competente): La iluminación se utiliza de manera efectiva para resaltar los aspectos culturales y sociales del documental, aunque puede haber momentos donde la iluminación no sea perfecta.
NIVEL 4 (Destacado): La iluminación es utilizada con maestría para resaltar de manera efectiva todos los elementos culturales y sociales, creando un ambiente visual coherente y atractivo que mejora significativamente la transmisión del contexto del documental.


--- ITEM 3.2: Selección de la música ---
NIVEL 1 (Inicial): La selección de la música no está claramente relacionada con el contexto cultural o social presentado; la elección es aleatoria y no contribuye significativamente al mensaje del documental.
NIVEL 2 (Básico): La música seleccionada tiene una ligera relación con el contexto cultural o social, pero esta conexión no es fuerte ni coherente a lo largo del documental; la elección de la música puede ser ocasional y no siempre adecuada.
NIVEL 3 (Competente): La música seleccionada tiene una relación moderadamente clara con el contexto cultural o social presentado; la elección es coherente en partes del documental, pero hay momentos donde la música podría ser mejor adaptada al contenido.
NIVEL 4 (Destacado): La selección de la música está perfectamente integrada con el contexto cultural o social presentado; cada pieza musical es cuidadosamente elegida y contribuye de manera significativa a la narración y al tono del documental, creando una experiencia inmersiva para el espectador


--- ITEM 3.3: Estilismo visual ---
NIVEL 1 (Inicial): El estilismo visual es inconsistente y no refleja adecuadamente la cultura o sociedad retratada.
NIVEL 2 (Básico): Se intenta reflejar la cultura o sociedad, pero el estilismo visual es superficial y no transmite con precisión los aspectos culturales o sociales.
NIVEL 3 (Competente): El estilismo visual es coherente y refleja de manera adecuada la cultura o sociedad retratada, aunque puede haber algunas áreas donde el detalle podría mejorar.
NIVEL 4 (Destacado): El estilismo visual es excepcionalmente consistente y preciso, transmitiendo con maestría los aspectos culturales o sociales de la comunidad retratada, lo que contribuye significativamente a la comprensión del contexto presentado en el documental.


--- ITEM 3.4: Uso de los efectos visuales ---
NIVEL 1 (Inicial): El uso de efectos visuales es escaso y generalmente no contribuye significativamente al contenido del documental. Los efectos son básicos y a menudo desaprovechados.
NIVEL 2 (Básico): Se utilizan algunos efectos visuales simples que complementan el contenido básico del documental. Estos efectos son adecuados pero no sobresalen ni profundizan en el tema explorado.
NIVEL 3 (Competente): Los efectos visuales son utilizados de manera efectiva para ilustrar y complementar la narrativa. Son relevantes y ayudan a transmitir el contexto cultural o social del documental sin ser excesivos.
NIVEL 4 (Destacado): Los efectos visuales son innovadores, creativos y profundamente integrados en la narrativa. Contribuyen de manera significativa al entendimiento del contexto cultural o social, mejorando considerablemente la experiencia visual y emocional del espectador.


--- ITEM 4.1: Claridad del argumento ---
NIVEL 1 (Inicial): El argumento es confuso y no se desarrolla claramente a lo largo del documental; la narrativa es desordenada e incoherente.
NIVEL 2 (Básico): Hay un intento de presentar un argumento principal, pero este no está bien estructurado y se pierde a lo largo del documental; los temas son introducidos de manera desorganizada.
NIVEL 3 (Competente): El argumento es presentado de manera clara aunque puede haber algunos momentos donde la coherencia se ve interrumpida; el desarrollo del tema es lógico pero no siempre fluido.
NIVEL 4 (Destacado): El argumento es presentado con claridad y coherencia a lo largo de toda la pieza; la narrativa fluye de manera natural y los temas se desarrollan de manera lógica e interconectada, proporcionando una experiencia de visualización fluida y satisfactoria para el espectador.


--- ITEM 4.2: Consistencia en el tono ---
NIVEL 1 (Inicial): El tono del documental cambia frecuentemente y a menudo no se mantiene coherente a lo largo de la historia.
NIVEL 2 (Básico): Se intenta mantener un tono generalmente consistente, pero hay momentos donde el tono puede variar sin una razón clara o lógica.
NIVEL 3 (Competente): El tono es coherente y se mantiene consistentemente a lo largo del documental, aunque puede haber pequeñas fluctuaciones que no alteren significativamente la narrativa principal.
NIVEL 4 (Destacado): El tono es altamente consistente y coherente en todo el documental. El director ha logrado mantener una línea narrativa clara y efectiva que refuerza la intención del documental sin interrupciones o cambios innecesarios de tono.


--- ITEM 4.3: Narración ---
NIVEL 1 (Inicial): La narración es escasa o inexistente, lo que dificulta seguir el flujo del documental.
NIVEL 2 (Básico): Hay una narración mínima que proporciona información básica, pero no se integra bien con el contenido visual.
NIVEL 3 (Competente): La narración es coherente y complementa eficazmente el contenido visual, ayudando a mantener la atención del público y facilitar su comprensión.
NIVEL 4 (Destacado): La narración es fluida, emocionalmente resonante y profundamente integrada con el contenido visual. Ayuda a transmitir el contexto cultural/social de manera efectiva y mantendrá al público enganchado hasta el final del documental.


--- ITEM 4.4: Interpretación subyacente en el montaje ---
NIVEL 1 (Inicial): El montaje visual y audiovisual es básico, sin una interpretación clara o profunda de los temas sociales y culturales. Los elementos visuales y sonoros se utilizan de manera superficial.
NIVEL 2 (Básico): Se intenta presentar una interpretación básica de los temas, pero esta no es muy profunda o compleja. El montaje muestra algunas conexiones entre el audiovisual y los temas sociales y culturales, aunque de manera limitada.
NIVEL 3 (Competente): El montaje visual y audiovisual refleja una interpretación más profunda y compleja de los temas. Se establecen conexiones significativas entre el contenido presentado y las interpretaciones subyacentes, aunque aún puede haber algunas áreas donde la profundidad podría mejorar.
NIVEL 4 (Destacado): El montaje visual y audiovisual demuestra una interpretación excepcionalmente profunda y compleja de los temas sociales y culturales. Se establecen conexiones innovadoras e inspiradoras entre el contenido presentado y las interpretaciones subyacentes, reflejando un alto nivel de comprensión y análisis

```

### `instrumentos\libre\personalizadas\Video_ensayo_de_obras_literarias-cinematográficas.txt`

```text
RÚBRICA: Video ensayo de obras literarias-cinematográficas

===============================================================
ÁREAS GENERALES
===============================================================

ÁREA 1: Estructura lógica
DESCRIPCIÓN: La coherencia y claridad con que se desarrolla el video ensayo, incluyendo la transición entre ideas y segmentos.

ÁREA 2: Uso de imágenes
DESCRIPCIÓN: La relevancia y calidad de las imágenes utilizadas para ilustrar los puntos clave del ensayo.

ÁREA 3: Interpretación del texto
DESCRIPCIÓN: La precisión y profundidad con que se analiza el contenido de la novela, reflejando una comprensión adecuada de la obra.

ÁREA 4: Presentación visual
DESCRIPCIÓN: El aspecto estético del video, incluyendo la calidad de imagen, iluminación y diseño gráfico utilizado para mejorar la experiencia visual.


===============================================================
ITEMS POR ÁREA
===============================================================

---------------------------------------------
ÁREA 1: Estructura lógica
---------------------------------------------

ITEM 1.1: Transición fluida
DESCRIPCIÓN: La facilidad con que se realizan las transiciones entre los diferentes segmentos del video ensayo.

ITEM 1.2: Coherencia argumental
DESCRIPCIÓN: La cohesión y lógica en la presentación de ideas, asegurando que el argumento fluya de manera natural.

ITEM 1.3: Organización cronológica
DESCRIPCIÓN: La adecuada disposición del material según el orden temporal de los eventos descritos en la novela.

ITEM 1.4: Conectores apropiados
DESCRIPCIÓN: El uso efectivo de conectores y palabras clave para vincular ideas y segmentos entre sí, garantizando una estructura lógica.


---------------------------------------------
ÁREA 2: Uso de imágenes
---------------------------------------------

ITEM 2.1: Relevancia de las imágenes
DESCRIPCIÓN: La pertinencia y relevancia de las imágenes utilizadas para ilustrar los puntos clave del ensayo.

ITEM 2.2: Calidad visual
DESCRIPCIÓN: La calidad técnica de las imágenes, incluyendo nitidez, contraste y claridad.

ITEM 2.3: Conexión con el texto
DESCRIPCIÓN: La capacidad de las imágenes para complementar y aclarar la interpretación del texto en el ensayo.

ITEM 2.4: Consistencia visual
DESCRIPCIÓN: La coherencia y consistencia estética entre las diferentes imágenes utilizadas en el video ensayo.


---------------------------------------------
ÁREA 3: Interpretación del texto
---------------------------------------------

ITEM 3.1: Claridad del análisis
DESCRIPCIÓN: La precisión y coherencia con que se explica el contenido de la novela, reflejando una comprensión adecuada de las intenciones del autor.

ITEM 3.2: Profundidad del análisis
DESCRIPCIÓN: El grado en que se exploran temas subyacentes o aspectos complejos de la obra, mostrando un entendimiento más allá de lo superficial.

ITEM 3.3: Conexión entre el texto y el video
DESCRIPCIÓN: La relevancia y pertinencia de los puntos analizados en relación con las imágenes y elementos visuales presentados en el ensayo.

ITEM 3.4: Uso de citas literales
DESCRIPCIÓN: El uso adecuado y significativo de fragmentos del texto original para respaldar o ilustrar los argumentos presentados en el video ensayo.


---------------------------------------------
ÁREA 4: Presentación visual
---------------------------------------------

ITEM 4.1: Calidad de la imagen
DESCRIPCIÓN: La nitidez y claridad del video, incluyendo el contraste y el brillo.

ITEM 4.2: Iluminación adecuada
DESCRIPCIÓN: La correcta iluminación que no distorsiona ni desvanece los detalles importantes en pantalla.

ITEM 4.3: Diseño gráfico coherente
DESCRIPCIÓN: El uso de elementos visuales que complementan la narrativa y refuerzan el tema de la novela.

ITEM 4.4: Estética general
DESCRIPCIÓN: La armonía entre los colores, la composición y los efectos visuales utilizados en el video ensayo.


===============================================================
NIVELES DE DOMINIO POR ITEM
===============================================================

NIVELES: 1=Inicial | 2=Básico | 3=Competente | 4=Destacado


--- ITEM 1.1: Transición fluida ---
NIVEL 1 (Inicial): Las transiciones son poco claras y frecuentemente abruptas, lo que dificulta seguir la secuencia del video ensayo.
NIVEL 2 (Básico): Se presentan transiciones básicas pero con algunas dificultades en su ejecución, lo que ocasionalmente interrumpe el flujo de la narración.
NIVEL 3 (Competente): Las transiciones son fluidas y coherentes, permitiendo una comprensión clara del video ensayo. Sin embargo, hay momentos donde se podría mejorar la variedad en las técnicas utilizadas.
NIVEL 4 (Destacado): Se emplean transiciones innovadoras y fluidas que no solo mantienen el ritmo sino que también acentúan los puntos clave del video ensayo. La coherencia entre segmentos es excepcionalmente alta.


--- ITEM 1.2: Coherencia argumental ---
NIVEL 1 (Inicial): El video ensayo presenta ideas sin una clara conexión entre ellas, lo que resulta en un argumento confuso y desordenado.
NIVEL 2 (Básico): Se intenta presentar una estructura lógica pero las transiciones son poco fluidas y hay brechas en la coherencia del argumento.
NIVEL 3 (Competente): El video ensayo muestra un esfuerzo por organizar ideas de manera lógica con transiciones adecuadas, aunque algunas conexiones entre las ideas podrían mejorar.
NIVEL 4 (Destacado): El video ensayo presenta una estructura argumental clara y coherente, con transiciones fluidas que permiten un seguimiento natural del argumento y una comprensión completa de las intenciones del autor.


--- ITEM 1.3: Organización cronológica ---
NIVEL 1 (Inicial): El video no muestra una secuencia clara de los eventos temporales de la novela; los momentos se presentan de manera desordenada o sin conexión lógica.
NIVEL 2 (Básico): Se intenta mostrar el orden temporal de los eventos, pero hay confusiones o saltos en la narración que dificultan la comprensión del desarrollo de la trama.
NIVEL 3 (Competente): El video presenta una secuencia lógica de los eventos temporales, aunque puede haber algunos momentos donde el flujo no es perfectamente claro o coherente.
NIVEL 4 (Destacado): La organización cronológica del video es clara y fluida, mostrando una secuencia lógica de los eventos que refleja fielmente la trama de la novela. Las transiciones entre escenas son naturales y ayudan a mantener el interés del espectador en el desarrollo de la historia.


--- ITEM 1.4: Conectores apropiados ---
NIVEL 1 (Inicial): El video ensayo carece de conectores y palabras clave que vinculen ideas y segmentos entre sí, resultando en una estructura lógica incoherente.
NIVEL 2 (Básico): Se utilizan algunos conectores básicos para unir ideas, pero la transición entre segmentos es poco clara y lógica.
NIVEL 3 (Competente): El uso de conectores y palabras clave es adecuado para vincular ideas y segmentos, aunque hay momentos en que la estructura podría mejorar con mayor coherencia.
NIVEL 4 (Destacado): El video ensayo muestra un uso efectivo y fluido de conectores y palabras clave que garantizan una estructura lógica clara y ordenada, facilitando la comprensión del análisis de la novela.


--- ITEM 2.1: Relevancia de las imágenes ---
NIVEL 1 (Inicial): Las imágenes son escasas y no están relacionadas con el contenido del ensayo, lo que dificulta la comprensión de los puntos clave.
NIVEL 2 (Básico): Se utilizan algunas imágenes que intentan ilustrar los puntos clave, pero son poco relevantes y no contribuyen significativamente a la comprensión del ensayo.
NIVEL 3 (Competente): Las imágenes están relacionadas con el contenido del ensayo y ayudan a ilustrar algunos puntos clave, aunque pueden ser insuficientes para cubrir todos los aspectos analizados.
NIVEL 4 (Destacado): Las imágenes son pertinentes, relevantes y de alta calidad, contribuyendo significativamente a la comprensión del ensayo. Están bien integradas con el contenido y ayudan a ilustrar todos los aspectos analizados de manera efectiva.


--- ITEM 2.2: Calidad visual ---
NIVEL 1 (Inicial): Las imágenes son borrosas y desenfocadas, con poca nitidez y contrastes insuficientes.
NIVEL 2 (Básico): Se presentan imágenes de calidad aceptable con nitidez suficiente y un contraste básico, pero pueden haber algunos problemas técnicos visibles.
NIVEL 3 (Competente): Las imágenes son claras y nítidas, con un buen contraste que ayuda a destacar los elementos importantes del video. La calidad técnica es adecuada para transmitir la información necesaria.
NIVEL 4 (Destacado): Se utilizan imágenes de alta calidad con gran nitidez y contrastes óptimos. Las imágenes son perfectas para acompañar el contenido del video ensayo, mejorando significativamente su comprensión y reflexión sobre la novela.


--- ITEM 2.3: Conexión con el texto ---
NIVEL 1 (Inicial): Las imágenes no están presentes o son irrelevantes al texto del ensayo.
NIVEL 2 (Básico): Se incluyen imágenes que son básicamente relevantes pero no complementan eficazmente la interpretación del texto.
NIVEL 3 (Competente): Las imágenes están presentes y ayudan a ilustrar el contenido del ensayo, aunque pueden ser un poco genéricas o no estar perfectamente alineadas con el texto.
NIVEL 4 (Destacado): Las imágenes son esenciales para la comprensión del ensayo y están perfectamente alineadas con el contenido, complementando de manera efectiva la interpretación del texto y aportando un valor adicional a la reflexión sobre la novela.


--- ITEM 2.4: Consistencia visual ---
NIVEL 1 (Inicial): Se utilizan imágenes que no están relacionadas con el contenido del video ensayo, lo cual resulta en una falta de coherencia visual.
NIVEL 2 (Básico): Las imágenes son relevantes al tema, pero la transición entre ellas es abrupta y no se logra un flujo visual fluido.
NIVEL 3 (Competente): Se observa una coherencia en las imágenes utilizadas, que acompañan de manera adecuada el contenido del video ensayo. Las transiciones son suaves y ayudan a mantener la atención del espectador.
NIVEL 4 (Destacado): Las imágenes no solo son relevantes y coherentes con el contenido, sino que también se utilizan de manera creativa para ilustrar puntos clave. La transición entre ellas es fluida y mejora significativamente la comprensión del video ensayo, logrando un alto nivel de engagement visual.


--- ITEM 3.1: Claridad del análisis ---
NIVEL 1 (Inicial): El análisis es escaso y no refleja una comprensión clara del contenido de la novela. Las ideas presentadas son confusas e incoherentes.
NIVEL 2 (Básico): Se intenta explicar el contenido de la novela, pero la coherencia y precisión son limitadas. Hay errores en la comprensión del texto original.
NIVEL 3 (Competente): El análisis es coherente y refleja una comprensión adecuada del contenido de la novela. Se presentan ideas claras y relevantes sobre las intenciones del autor.
NIVEL 4 (Destacado): El análisis es preciso, coherente y profundamente reflexivo. Muestra una comprensión excepcional del contenido de la novela y sus intenciones, reflejando un alto nivel de entendimiento crítico y perspicacia


--- ITEM 3.2: Profundidad del análisis ---
NIVEL 1 (Inicial): El video ensayo presenta una explicación básica de la trama sin explorar temas subyacentes o aspectos complejos.
NIVEL 2 (Básico): Se mencionan brevemente algunos temas subyacentes pero no se profundiza en su análisis ni se relacionan con el texto original.
NIVEL 3 (Competente): El video ensayo identifica y analiza varios temas subyacentes de la novela, proporcionando una interpretación más profunda que refleja un entendimiento del texto.
NIVEL 4 (Destacado): Se realiza un análisis detallado y crítico de los temas subyacentes, mostrando una comprensión profunda y original del texto, con conexiones claras a la obra original y al contexto literario


--- ITEM 3.3: Conexión entre el texto y el video ---
NIVEL 1 (Inicial): El video ensayo no muestra una conexión clara entre el texto y las imágenes presentadas; los puntos analizados en la novela no se relacionan con los elementos visuales mostrados.
NIVEL 2 (Básico): Se intenta establecer algunas conexiones entre el texto y las imágenes, pero estas son散漫且不连贯，缺乏逻辑性。
NIVEL 3 (Competente): Las conexiones entre el texto y las imágenes se hacen de manera más coherente; los puntos analizados en la novela se relacionan con los elementos visuales presentados de forma lógica y ordenada.
NIVEL 4 (Destacado): Las conexiones entre el texto y las imágenes son profundas y significativas; el video ensayo demuestra una comprensión profunda del texto y utiliza imágenes que refuerzan eficazmente la interpretación presentada en cada punto analizado.


--- ITEM 3.4: Uso de citas literales ---
NIVEL 1 (Inicial): El video ensayo carece de citas literales o las que existen son irrelevantes y no contribuyen al argumento presentado.
NIVEL 2 (Básico): Se incluyen citas literales en el video ensayo pero estas son escasas y suelen ser cortas, sin una relación clara con los puntos argumentativos expuestos.
NIVEL 3 (Competente): El video ensayo presenta citas literales que son relevantes para respaldar los argumentos presentados. Las citas son suficientemente largas y se explican brevemente su relación con el tema.
NIVEL 4 (Destacado): Las citas literales en el video ensayo son bien seleccionadas, relevantes y profundamente analizadas para respaldar los argumentos. Se integran de manera fluida y complementan la narrativa visual del ensayo con precisión y efectividad.


--- ITEM 4.1: Calidad de la imagen ---
NIVEL 1 (Inicial): La imagen es borrosa y desenfocada, con poca nitidez y contrastes insuficientes.
NIVEL 2 (Básico): La imagen tiene una calidad aceptable pero presenta problemas de claridad y contrastes moderadamente bajos.
NIVEL 3 (Competente): La imagen es clara con un buen contraste y brillo, permitiendo una visualización fluida del contenido.
NIVEL 4 (Destacado): La imagen es de alta calidad, presentando una nitidez excepcional, contrastes óptimos y un brillo que resalta los detalles sin sobrecargar la visión


--- ITEM 4.2: Iluminación adecuada ---
NIVEL 1 (Inicial): La iluminación es inconstante y a menudo distorsiona o desvanece detalles importantes en la pantalla.
NIVEL 2 (Básico): Se intenta mantener una iluminación adecuada pero hay momentos donde los detalles se ven afectados por la falta de consistencia.
NIVEL 3 (Competente): La iluminación es generalmente correcta y no distorsiona ni desvanece los detalles importantes, aunque puede haber algunas variaciones menores en calidad.
NIVEL 4 (Destacado): La iluminación es consistente y excelente, nunca distorsiona ni desvanece los detalles importantes, asegurando una presentación visual de alta calidad.


--- ITEM 4.3: Diseño gráfico coherente ---
NIVEL 1 (Inicial): El video carece de diseño gráfico coherente; las imágenes no están relacionadas con la narrativa y el tema de la novela.
NIVEL 2 (Básico): Se utilizan imágenes que intentan complementar la narrativa pero son poco relevantes o no se integran bien con el tema de la novela.
NIVEL 3 (Competente): Las imágenes están relacionadas con la narrativa y ayudan a refuerzar el tema de la novela; sin embargo, su uso es limitado y no siempre se integran perfectamente con la estructura del video.
NIVEL 4 (Destacado): El diseño gráfico es coherente y las imágenes son cruciales para complementar la narrativa y refuerzar el tema de la novela; están bien integradas en la estructura del video y ayudan significativamente a transmitir la intención del autor.


--- ITEM 4.4: Estética general ---
NIVEL 1 (Inicial): El video ensayo presenta colores desiguales y una composición poco armoniosa, con efectos visuales que no se integran correctamente con el contenido.
NIVEL 2 (Básico): Se utilizan colores básicamente coherentes pero la composición es simple y los efectos visuales son limitados, sin un gran impacto visual.
NIVEL 3 (Competente): Los colores se combinan de manera más armoniosa y la composición es más estructurada. Los efectos visuales ayudan a ilustrar el contenido pero no superan en calidad o creatividad.
NIVEL 4 (Destacado): El video ensayo muestra una estética general excepcional con un uso sofisticado de colores, composición y efectos visuales que se integran perfectamente con el contenido. Crea una experiencia visual impactante y atractiva que refuerza la comprensión del texto original.

```

### `instrumentos\observacion_clase\modulo.json`

```json
{
  "id": "observacion_clase",
  "nombre_display": "Observación de la práctica docente",
  "descripcion": "Análisis de videos de clases reales para evaluar prácticas pedagógicas del docente en el aula.",
  "duracion_recomendada_min": "20-60",
  "terminologia": {
    "tipo_evento": "clase",
    "actor": "docente",
    "verbo_observar": "una clase",
    "audiencia": "estudiantes"
  },
  "nivel_recomendado": "estandar",
  "preguntas_contexto": [
    {
      "campo": "nombre_docente",
      "pregunta": "Nombre completo del docente",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "institucion",
      "pregunta": "Institución educativa",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "nivel_educativo",
      "pregunta": "Nivel educativo (ej: Primaria, Secundaria, Universidad)",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "grado_grupo",
      "pregunta": "Grado y grupo (ej: 3° B, Semestre 2)",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "materia",
      "pregunta": "Materia o asignatura",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "tema_clase",
      "pregunta": "Tema específico de la clase (ej: Coordenadas cartesianas)",
      "obligatorio": false,
      "tipo": "texto"
    },
    {
      "campo": "descripcion_clase",
      "pregunta": "Descripción breve de lo que ocurrió en la clase",
      "obligatorio": false,
      "tipo": "texto_largo"
    }
  ]
}
```

### `instrumentos\observacion_clase\rubrica.txt`

```text
RÚBRICA: Rúbrica observacional de la práctica docente en el aula - Arriola-Mendoza

═══════════════════════════════════════════════════════════════
ÁREAS GENERALES
═══════════════════════════════════════════════════════════════

ÁREA 1: Gestión del Aula y Productividad
DESCRIPCIÓN: Esta área evalúa la capacidad del docente para establecer un entorno seguro, organizado y respetuoso. Se observa la fluidez de las transiciones, el cumplimiento de normas de convivencia y el tono positivo de las interacciones. Un clima óptimo permite que el tiempo se centre en la tarea y no en la corrección de conductas. Se centra en el aprovechamiento del tiempo y la estructura operativa de la clase.

ÁREA 2: Claridad y Estructuración Instruccional
DESCRIPCIÓN: Se enfoca en cómo el docente organiza la enseñanza para hacerla comprensible. Incluye la comunicación explícita de los objetivos de aprendizaje, la calidad de las explicaciones y la capacidad de realizar síntesis o cierres que conecten los conceptos clave. Es el "esqueleto" que da sentido a la sesión. Evalúa cómo se comunica y organiza el contenido para hacerlo comprensible.

ÁREA 3: Apoyo Emocional y Clima del Aula
DESCRIPCIÓN: Esta dimensión mide la calidad de las interacciones y el bienestar de los estudiantes. No se limita a la presencia física, sino a la calidad del vínculo: el tono respetuoso, la atención a las necesidades individuales y el manejo constructivo del error como puente hacia el aprendizaje.

ÁREA 4: Participación Activa y Activación Cognitiva
DESCRIPCIÓN: Evalúa la profundidad pedagógica de las tareas propuestas y el nivel de involucramiento del estudiante. Se observa si el docente plantea problemas que requieren razonamiento, pensamiento de alto nivel y resolución de desafíos, evitando que la clase se limite a rutinas mecánicas o de simple memorización. Incluye la "voz del alumnado": el uso de preguntas, el trabajo colaborativo y la disposición de los estudiantes para asumir un rol protagónico en la clase.


═══════════════════════════════════════════════════════════════
ITEMS POR ÁREA
═══════════════════════════════════════════════════════════════

─────────────────────────────────────────────
ÁREA 1: Gestión del Aula y Productividad
─────────────────────────────────────────────

ITEM 1.1: Transiciones entre actividades
DESCRIPCIÓN: Observación de la fluidez y rapidez con la que el grupo cambia de una dinámica a otra sin perder el enfoque.

ITEM 1.2: Cumplimiento de normas
DESCRIPCIÓN: Aplicación de reglas y acuerdos de convivencia que permiten el flujo de la sesión sin interrupciones constantes.

ITEM 1.3: Tiempo en tarea
DESCRIPCIÓN: Proporción de la clase en la que los estudiantes están efectivamente realizando actividades de aprendizaje.

ITEM 1.4: Manejo de materiales
DESCRIPCIÓN: Disposición y entrega eficiente de los recursos didácticos para evitar tiempos muertos o caos.

ITEM 1.5: Monitoreo del grupo
DESCRIPCIÓN: Capacidad del docente para desplazarse y supervisar a todos los alumnos mientras trabajan.


─────────────────────────────────────────────
ÁREA 2: Claridad y Estructuración Instruccional
─────────────────────────────────────────────

ITEM 2.1: Comunicación de objetivos
DESCRIPCIÓN: El docente explica explícitamente qué se va a aprender y por qué es importante.

ITEM 2.2: Calidad de las explicaciones
DESCRIPCIÓN: Uso de lenguaje adecuado, ejemplos claros y analogías que facilitan la comprensión de conceptos.

ITEM 2.3: Secuencia lógica
DESCRIPCIÓN: Presentación de los contenidos en un orden jerárquico que permite construir sobre conocimientos previos.

ITEM 2.4: Cierre y síntesis
DESCRIPCIÓN: Espacio dedicado al final de la clase para resumir las ideas principales y conectar aprendizajes.

ITEM 2.5: Instrucciones de tareas
DESCRIPCIÓN: Claridad en las indicaciones sobre qué debe hacer el alumno, minimizando la confusión posterior.


─────────────────────────────────────────────
ÁREA 3: Apoyo Emocional y Clima del Aula
─────────────────────────────────────────────

ITEM 3.1: Tono de voz y gestualidad
DESCRIPCIÓN: Uso de una comunicación no verbal y verbal que denota respeto, calma y apertura.

ITEM 3.2: Atención a necesidades individuales
DESCRIPCIÓN: Capacidad de identificar y responder a dudas o estados emocionales específicos durante la clase.

ITEM 3.3: Manejo constructivo del error
DESCRIPCIÓN: Reacción del docente ante las respuestas incorrectas, utilizándolas como puente para el aprendizaje en lugar de sanción.

ITEM 3.4: Fomento de la seguridad
DESCRIPCIÓN: Creación de un entorno donde los estudiantes se sienten cómodos para preguntar y participar sin miedo.

ITEM 3.5: Interacciones positivas
DESCRIPCIÓN: Frecuencia de refuerzos verbales y reconocimiento del esfuerzo o progreso del grupo.


─────────────────────────────────────────────
ÁREA 4: Participación Activa y Activación Cognitiva
─────────────────────────────────────────────

ITEM 4.1: Preguntas de alto nivel
DESCRIPCIÓN: Planteamiento de interrogantes que requieren análisis, evaluación o creación, más allá de la simple memoria.

ITEM 4.2: Interacción entre pares
DESCRIPCIÓN: Organización de dinámicas que obligan a los estudiantes a colaborar, discutir o debatir ideas.

ITEM 4.3: Voz del alumnado
DESCRIPCIÓN: Proporción de tiempo en que los estudiantes hablan, explican o proponen, frente al tiempo de habla del docente.

ITEM 4.4: Resolución de desafíos
DESCRIPCIÓN: Tareas que sitúan al alumno frente a problemas complejos que exigen razonamiento y persistencia.

ITEM 4.5: Uso formativo de la retroalimentación
DESCRIPCIÓN: Diálogo docente-alumno orientado a mejorar el proceso de pensamiento mientras se realiza la actividad.


═══════════════════════════════════════════════════════════════
NIVELES DE DOMINIO POR ITEM
═══════════════════════════════════════════════════════════════

NIVELES: 1=Inicial | 2=Básico | 3=Competente | 4=Destacado


─── ITEM 1.1: Transiciones entre actividades ───
NIVEL 1 (Inicial): El cambio de una actividad a otra es caótico, provocando una pérdida significativa de tiempo instruccional.
NIVEL 2 (Básico): Las transiciones presentan organización parcial, pero ocurren interrupciones frecuentes que cortan el ritmo de la clase.
NIVEL 3 (Competente): Las transiciones son fluidas; los estudiantes saben qué hacer al cambiar de dinámica, optimizando el tiempo.
NIVEL 4 (Destacado): Las transiciones son casi imperceptibles y automáticas; los alumnos muestran autonomía en los cambios de ritmo.


─── ITEM 1.2: Cumplimiento de normas ───
NIVEL 1 (Inicial): Las normas de convivencia son inexistentes o se ignoran, resultando en un ambiente de clase desorganizado.
NIVEL 2 (Básico): Existe un intento de aplicar normas, pero su seguimiento es inconsistente y requiere llamadas de atención constantes.
NIVEL 3 (Competente): Las normas de aula son claras, se aplican de forma consistente y el grupo las sigue con regularidad.
NIVEL 4 (Destacado): El aula está muy bien gestionada; existe una autorregulación grupal donde el respeto a las normas es natural.


─── ITEM 1.3: Tiempo en tarea ───
NIVEL 1 (Inicial): Una gran parte del alumnado se encuentra desatento o realizando actividades ajenas al aprendizaje propuesto.
NIVEL 2 (Básico): El tiempo efectivo de trabajo es intermitente; el docente logra captar la atención solo por periodos breves.
NIVEL 3 (Competente): La mayor parte del tiempo se dedica efectivamente a tareas de aprendizaje con un enfoque claro en los objetivos.
NIVEL 4 (Destacado): Se observa una alta implicación y un flujo de trabajo constante; el tiempo muerto es prácticamente inexistente.


─── ITEM 1.4: Manejo de materiales ───
NIVEL 1 (Inicial): La distribución o uso de materiales es desordenada, generando confusión y distracciones prolongadas.
NIVEL 2 (Básico): Se cuenta con los materiales, pero su entrega o recolección genera pausas innecesarias en la instrucción.
NIVEL 3 (Competente): El docente gestiona los recursos de forma ordenada y funcional, facilitando el inicio rápido de las actividades.
NIVEL 4 (Destacado): Los materiales están listos y se distribuyen con agilidad; los alumnos los utilizan y cuidan con autonomía.


─── ITEM 1.5: Monitoreo del grupo ───
NIVEL 1 (Inicial): El docente permanece estático o ignora conductas y necesidades del grupo durante la realización de tareas.
NIVEL 2 (Básico): La supervisión es limitada a un sector del aula o se interrumpe por atender situaciones aisladas de forma reactiva.
NIVEL 3 (Competente): El docente se desplaza y monitorea activamente a todo el grupo, interviniendo de manera oportuna cuando es necesario.
NIVEL 4 (Destacado): Existe una presencia proactiva; el docente anticipa y previene distracciones mediante un monitoreo constante y sutil.


─── ITEM 2.1: Comunicación de objetivos ───
NIVEL 1 (Inicial): El docente no plantea objetivos o estos resultan totalmente confusos para el grupo.
NIVEL 2 (Básico): Se enuncian objetivos de forma superficial o poco clara, sin que los alumnos comprendan qué se espera de ellos.
NIVEL 3 (Competente): Los objetivos de aprendizaje son claros, comprensibles y orientan efectivamente el desarrollo de la sesión.
NIVEL 4 (Destacado): Los objetivos son explícitos y se retoman durante la clase; los alumnos demuestran entender el propósito de lo aprendido.


─── ITEM 2.2: Calidad de las explicaciones ───
NIVEL 1 (Inicial): Las explicaciones son confusas, desordenadas o contienen errores que impiden la comprensión.
NIVEL 2 (Básico): Se ofrecen explicaciones parciales que requieren aclaraciones constantes por parte de los estudiantes para avanzar.
NIVEL 3 (Competente): Las explicaciones son comprensibles, precisas y emplean ejemplos pertinentes al contenido.
NIVEL 4 (Destacado): Las explicaciones son sumamente claras, están muy bien estructuradas y facilitan la asimilación de conceptos complejos.


─── ITEM 2.3: Secuencia lógica ───
NIVEL 1 (Inicial): La clase carece de una estructura lógica, presentándose de forma fragmentada o desorganizada.
NIVEL 2 (Básico): Existe una organización básica, pero se perciben saltos bruscos entre temas que generan desconexión.
NIVEL 3 (Competente): La sesión sigue una secuencia lógica y estructurada que favorece la construcción del conocimiento.
NIVEL 4 (Destacado): La estructura es fluida y coherente; cada momento de la clase conecta perfectamente con el anterior y el posterior.


─── ITEM 2.4: Cierre y síntesis ───
NIVEL 1 (Inicial): La sesión termina abruptamente sin realizar ningún tipo de síntesis o cierre de lo aprendido.
NIVEL 2 (Básico): El cierre es apresurado o se limita a aspectos administrativos, sin recapitular los puntos clave de la clase.
NIVEL 3 (Competente): Se dedica tiempo al final de la sesión para realizar una síntesis clara de los conceptos principales tratados.
NIVEL 4 (Destacado): El cierre es reflexivo y consolida los aprendizajes mediante una síntesis integral en diálogo con los estudiantes.


─── ITEM 2.5: Instrucciones de tareas ───
NIVEL 1 (Inicial): Las instrucciones para las actividades son confusas, provocando desorientación y múltiples dudas simultáneas.
NIVEL 2 (Básico): Las indicaciones son breves o incompletas, lo que genera dudas frecuentes sobre el procedimiento a seguir.
NIVEL 3 (Competente): El docente proporciona instrucciones claras y precisas, permitiendo que el grupo comience a trabajar con facilidad.
NIVEL 4 (Destacado): Las instrucciones son ejemplares y están modeladas, asegurando que todos los alumnos comprendan qué y cómo deben trabajar.


─── ITEM 3.1: Tono de voz y gestualidad ───
NIVEL 1 (Inicial): El docente utiliza un tono autoritario, sarcástico o indiferente que genera tensión o distanciamiento.
NIVEL 2 (Básico): El tono es mayormente neutro, pero carece de calidez o se vuelve impaciente ante dificultades del grupo.
NIVEL 3 (Competente): El docente emplea un tono de voz respetuoso y una gestualidad abierta que invita a la comunicación.
NIVEL 4 (Destacado): La comunicación verbal y no verbal es cálida, empática y proyecta una seguridad que tranquiliza al grupo.


─── ITEM 3.2: Atención a necesidades individuales ───
NIVEL 1 (Inicial): Se ignora por completo la diversidad del grupo o las dudas específicas de los estudiantes.
NIVEL 2 (Básico): El docente responde a dudas solo si los alumnos insisten, mostrando una atención reactiva y limitada.
NIVEL 3 (Competente): Se observa una atención oportuna a las inquietudes de los estudiantes, mostrando respeto por sus ritmos.
NIVEL 4 (Destacado): El docente anticipa necesidades y personaliza el apoyo, demostrando un alto conocimiento de sus alumnos.


─── ITEM 3.3: Manejo constructivo del error ───
NIVEL 1 (Inicial): El error es sancionado o ridiculizado, provocando que los alumnos eviten participar por temor.
NIVEL 2 (Básico): El docente corrige el error de forma directa sin aprovecharlo para profundizar en la comprensión.
NIVEL 3 (Competente): Se trata el error como una parte natural del proceso, guiando al alumno hacia la respuesta correcta.
NIVEL 4 (Destacado): El error se utiliza como una oportunidad de aprendizaje grupal, fomentando el análisis y la reflexión.


─── ITEM 3.4: Fomento de la seguridad ───
NIVEL 1 (Inicial): El clima es negativo o punitivo; los estudiantes se muestran tensos o temerosos de expresarse.
NIVEL 2 (Básico): Existe una seguridad básica, pero la participación sigue siendo cautelosa por parte de la mayoría.
NIVEL 3 (Competente): Los estudiantes se sienten cómodos para preguntar y participar, confiando en la recepción del docente.
NIVEL 4 (Destacado): Se percibe un entorno de total confianza donde el riesgo intelectual es valorado y celebrado por todos.


─── ITEM 3.5: Interacciones positivas ───
NIVEL 1 (Inicial): Las interacciones son escasas o predominantemente negativas (regaños, críticas destructivas).
NIVEL 2 (Básico): Los refuerzos positivos son genéricos o poco frecuentes, predominando la instrucción plana.
NIVEL 3 (Competente): El docente reconoce el esfuerzo y los logros de los estudiantes de manera genuina y frecuente.
NIVEL 4 (Destacado): Existe un flujo constante de interacciones positivas y prácticas explícitamente humanizantes.


─── ITEM 4.1: Preguntas de alto nivel ───
NIVEL 1 (Inicial): El docente no realiza preguntas o estas solo requieren respuestas de "sí" o "no".
NIVEL 2 (Básico): Se plantean preguntas que solo exigen memoria o repetición de datos, con una participación limitada.
NIVEL 3 (Competente): El docente lanza preguntas que requieren razonamiento, análisis y explicación por parte de los alumnos.
NIVEL 4 (Destacado): Las preguntas provocan un pensamiento crítico profundo y los estudiantes generan sus propias interrogantes complejas.


─── ITEM 4.2: Interacción entre pares ───
NIVEL 1 (Inicial): Los estudiantes trabajan de forma aislada; no existen espacios para la colaboración o el diálogo entre ellos.
NIVEL 2 (Básico): Se organiza trabajo en grupo, pero la interacción es superficial o los alumnos trabajan en paralelo sin cooperar.
NIVEL 3 (Competente): El diseño de las actividades fomenta el intercambio de ideas y la resolución conjunta de problemas.
NIVEL 4 (Destacado): Se observa una colaboración de alta calidad donde los estudiantes construyen conocimiento colectivo y debaten ideas.


─── ITEM 4.3: Voz del alumnado ───
NIVEL 1 (Inicial): El docente acapara el tiempo de habla; los estudiantes permanecen pasivos y receptivos.
NIVEL 2 (Básico): Los alumnos participan brevemente cuando se les solicita, pero el discurso sigue centrado en el docente.
NIVEL 3 (Competente): Los estudiantes tienen oportunidades frecuentes para expresar sus ideas, dudas y propuestas durante la clase.
NIVEL 4 (Destacado): El alumnado asume un rol protagónico, liderando discusiones o explicando procesos a sus compañeros.


─── ITEM 4.4: Resolución de desafíos ───
NIVEL 1 (Inicial): Las tareas propuestas son puramente rutinarias, mecánicas y carecen de desafío intelectual.
NIVEL 2 (Básico): Las actividades presentan una dificultad mínima que no exige un esfuerzo cognitivo significativo por parte del grupo.
NIVEL 3 (Competente): El docente plantea desafíos que requieren que los alumnos apliquen lo aprendido en situaciones nuevas.
NIVEL 4 (Destacado): Las tareas exigen un pensamiento de alto nivel, persistencia y la búsqueda de soluciones creativas a problemas complejos.


─── ITEM 4.5: Uso formativo de la retroalimentación ───
NIVEL 1 (Inicial): No hay retroalimentación o esta es punitiva, centrándose únicamente en si el resultado es correcto o incorrecto.
NIVEL 2 (Básico): La retroalimentación es genérica ("buen trabajo") y no ofrece pistas claras sobre cómo mejorar el proceso.
NIVEL 3 (Competente): El docente dialoga con los estudiantes sobre su desempeño, orientándolos para mejorar su comprensión mientras trabajan.
NIVEL 4 (Destacado): La retroalimentación es un proceso constante que impulsa la autorreflexión y el refinamiento autónomo de las tareas.
```

### `instrumentos\oratoria\modulo.json`

```json
{
  "id": "oratoria",
  "nombre_display": "Observación de oratoria y discurso",
  "descripcion": "Evaluación de la técnica de oratoria y del material de apoyo utilizado en un discurso académico, comercial o motivacional.",
  "duracion_recomendada_min": "10-15",
  "terminologia": {
    "tipo_evento": "discurso",
    "actor": "orador",
    "verbo_observar": "un discurso",
    "audiencia": "audiencia"
  },
  "nivel_recomendado": "estandar",
  "preguntas_contexto": [
    {
      "campo": "nombre_orador",
      "pregunta": "Nombre completo del orador",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "institucion",
      "pregunta": "Institución u organización (opcional)",
      "obligatorio": false,
      "tipo": "texto"
    },
    {
      "campo": "tipo_discurso",
      "pregunta": "Tipo de discurso (Académico / Comercial / Motivacional / Político / Informativo / Otro)",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "publico_objetivo",
      "pregunta": "Público objetivo (ej: estudiantes universitarios, ejecutivos, público general)",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "tema_discurso",
      "pregunta": "Tema o título del discurso",
      "obligatorio": true,
      "tipo": "texto"
    },
    {
      "campo": "duracion_estimada",
      "pregunta": "Duración estimada del discurso en minutos",
      "obligatorio": false,
      "tipo": "texto"
    },
    {
      "campo": "descripcion_discurso",
      "pregunta": "Descripción breve del contexto y objetivo del discurso",
      "obligatorio": false,
      "tipo": "texto_largo"
    }
  ]
}
```

### `instrumentos\oratoria\rubrica.txt`

```text
RÚBRICA: Rúbrica de Observación Oratoria en un Discurso - Arriola Mendoza

═══════════════════════════════════════════════════════════════
ÁREAS GENERALES
═══════════════════════════════════════════════════════════════

ÁREA 1: Contenido y Organización
DESCRIPCIÓN: Esta área evalúa la sustancia del mensaje, la claridad de los objetivos y la secuencia lógica de las ideas presentadas durante el discurso.

ÁREA 2: Lengua y Fluidez
DESCRIPCIÓN: Se centra en la competencia lingüística del orador, abarcando la riqueza del vocabulario y la continuidad del habla.

ÁREA 3: Voz y Expresión
DESCRIPCIÓN: Analiza el uso de los recursos vocales para proyectar seguridad y mantener el interés de la audiencia a través de variaciones auditivas.

ÁREA 4: Lenguaje Corporal y Contacto con la Audiencia
DESCRIPCIÓN: Evalúa la comunicación no verbal, incluyendo el uso del espacio, los gestos y la conexión visual con los presentes.

ÁREA 5: Interacción e Impacto
DESCRIPCIÓN: Se enfoca en la capacidad del orador para involucrar a la audiencia, persuadirla y cumplir con las restricciones temporales.


═══════════════════════════════════════════════════════════════
ITEMS POR ÁREA
═══════════════════════════════════════════════════════════════

─────────────────────────────────────────────
ÁREA 1: Contenido y Organización
─────────────────────────────────────────────

ITEM 1.1: Claridad del tema y objetivo
DESCRIPCIÓN: Se comprende claramente de qué trata el discurso y cuál es su intención principal.

ITEM 1.2: Estructura
DESCRIPCIÓN: Presenta una introducción, desarrollo y conclusión definidos, con ideas conectadas lógicamente.

ITEM 1.3: Apoyo y ejemplos
DESCRIPCIÓN: Utiliza datos, ejemplos o historias pertinentes para fortalecer los argumentos.


─────────────────────────────────────────────
ÁREA 2: Lengua y Fluidez
─────────────────────────────────────────────

ITEM 2.1: Fluidez
DESCRIPCIÓN: Mantiene un ritmo adecuado con un uso mínimo de muletillas o pausas dudosas.

ITEM 2.2: Corrección gramatical y léxica
DESCRIPCIÓN: Emplea estructuras gramaticales y un vocabulario precisos y apropiados al contexto.

ITEM 2.3: Pronunciación e inteligibilidad
DESCRIPCIÓN: Muestra una entonación y acento que permiten que el mensaje sea fácilmente comprendido.


─────────────────────────────────────────────
ÁREA 3: Voz y Expresión
─────────────────────────────────────────────

ITEM 3.1: Proyección y volumen
DESCRIPCIÓN: El discurso se escucha con claridad en todo el espacio sin necesidad de gritar.

ITEM 3.2: Entonación y ritmo
DESCRIPCIÓN: Varía el tono y la velocidad del habla para enfatizar puntos clave y evitar la monotonía.

ITEM 3.3: Claridad articulatoria
DESCRIPCIÓN: Articula bien las palabras, facilitando el seguimiento del mensaje.


─────────────────────────────────────────────
ÁREA 4: Lenguaje Corporal y Contacto con la Audiencia
─────────────────────────────────────────────

ITEM 4.1: Postura y gestos
DESCRIPCIÓN: Muestra una postura segura y utiliza gestos naturales que complementan el mensaje.

ITEM 4.2: Contacto visual
DESCRIPCIÓN: Distribuye la mirada entre el público de forma equilibrada en lugar de leer notas.

ITEM 4.3: Expresión facial
DESCRIPCIÓN: La expresión del rostro es coherente con las emociones y el contenido del discurso.


─────────────────────────────────────────────
ÁREA 5: Interacción e Impacto
─────────────────────────────────────────────

ITEM 5.1: Adaptación a la audiencia
DESCRIPCIÓN: Ajusta el lenguaje y los ejemplos al nivel de conocimiento y expectativas del público.

ITEM 5.2: Enganche y persuasión
DESCRIPCIÓN: Capta la atención desde el inicio y genera un interés genuino en el tema.

ITEM 5.3: Manejo del tiempo
DESCRIPCIÓN: El discurso se ajusta de manera precisa al tiempo asignado para la presentación.


═══════════════════════════════════════════════════════════════
NIVELES DE DOMINIO POR ITEM
═══════════════════════════════════════════════════════════════

NIVELES: 1=Insuficiente | 2=Básico | 3=Bueno | 4=Excelente


─── ITEM 1.1: Claridad del tema y objetivo ───
NIVEL 1 (Insuficiente): El tema es confuso, lo que impide comprender el objetivo del orador.
NIVEL 2 (Básico): Existen problemas de claridad que afectan el impacto de la intención del discurso.
NIVEL 3 (Bueno): El tema es claro y eficaz, aunque con algunos aspectos menores que podrían precisarse.
NIVEL 4 (Excelente): El tema y el objetivo son evidentes, muy efectivos y consistentes en todo el discurso.


─── ITEM 1.2: Estructura ───
NIVEL 1 (Insuficiente): Falta una estructura clara, impidiendo seguir la lógica del mensaje.
NIVEL 2 (Básico): La organización tiene fallas que dificultan seguir la secuencia de ideas.
NIVEL 3 (Bueno): La estructura es clara y eficaz, con conexiones lógicas en la mayoría del discurso.
NIVEL 4 (Excelente): Introducción, desarrollo y conclusión están perfectamente definidos y conectados.


─── ITEM 1.3: Apoyo y ejemplos ───
NIVEL 1 (Insuficiente): La ausencia o inadecuación de ejemplos impide respaldar el contenido.
NIVEL 2 (Básico): Los ejemplos son escasos o poco claros, afectando la solidez del argumento.
NIVEL 3 (Bueno): Incluye ejemplos pertinentes de manera eficaz, con margen de mejora en la relevancia.
NIVEL 4 (Excelente): Uso excelente y consistente de datos o historias que fortalecen el discurso.


─── ITEM 2.1: Fluidez ───
NIVEL 1 (Insuficiente): La falta de fluidez impide seguir el hilo del discurso.
NIVEL 2 (Básico): Presencia frecuente de muletillas o pausas que afectan la continuidad.
NIVEL 3 (Bueno): Fluidez eficaz con pocas pausas que no interrumpen el flujo general.
NIVEL 4 (Excelente): Mantiene un ritmo muy efectivo y constante; sin muletillas ni pausas dudosas.


─── ITEM 2.2: Corrección gramatical y léxica ───
NIVEL 1 (Insuficiente): Errores graves que impiden la comprensión del mensaje.
NIVEL 2 (Básico): Errores gramaticales o léxicos que afectan la claridad del mensaje.
NIVEL 3 (Bueno): Lenguaje eficaz y correcto en su mayoría, con errores menores aislados.
NIVEL 4 (Excelente): Uso excelente de vocabulario y estructuras gramaticales apropiadas al contexto.


─── ITEM 2.3: Pronunciación e inteligibilidad ───
NIVEL 1 (Insuficiente): La pronunciación es ininteligible, impidiendo seguir el discurso.
NIVEL 2 (Básico): Dificultades de pronunciación que restan claridad a ciertas frases.
NIVEL 3 (Bueno): Pronunciación eficaz que permite entender el discurso sin mayor esfuerzo.
NIVEL 4 (Excelente): Pronunciación impecable y entonación que facilita la comprensión absoluta.


─── ITEM 3.1: Proyección y volumen ───
NIVEL 1 (Insuficiente): El volumen es demasiado bajo o inaudible, impidiendo la escucha.
NIVEL 2 (Básico): Volumen bajo o inconstante que dificulta la audición en partes del salón.
NIVEL 3 (Bueno): Audible y eficaz, con variaciones leves que no afectan la audición.
NIVEL 4 (Excelente): Volumen muy efectivo y constante, audible para toda la audiencia.


─── ITEM 3.2: Entonación y ritmo ───
NIVEL 1 (Insuficiente): Entonación plana o ritmo inadecuado que impide mantener la atención.
NIVEL 2 (Básico): Ritmo monótono o poco variado que afecta el impacto del mensaje.
NIVEL 3 (Bueno): Entonación eficaz para el contexto, aunque con momentos de monotonía.
NIVEL 4 (Excelente): Variación excelente de tono y velocidad que mantiene un alto interés.


─── ITEM 3.3: Claridad articulatoria ───
NIVEL 1 (Insuficiente): Mala articulación que impide la comprensión de las palabras.
NIVEL 2 (Básico): Problemas de dicción que obligan al oyente a esforzarse por entender.
NIVEL 3 (Bueno): Articulación eficaz en la mayor parte del discurso.
NIVEL 4 (Excelente): Articulación excelente; cada palabra es nítida y fácil de seguir.


─── ITEM 4.1: Postura y gestos ───
NIVEL 1 (Insuficiente): Ausencia de gestos o postura inadecuada que impide la comunicación.
NIVEL 2 (Básico): Postura incómoda o gestos que distraen del mensaje principal.
NIVEL 3 (Bueno): Postura y gestos eficaces, con rigidez ocasional que no distrae.
NIVEL 4 (Excelente): Postura segura y gestos naturales que apoyan el mensaje con excelencia.


─── ITEM 4.2: Contacto visual ───
NIVEL 1 (Insuficiente): Evita el contacto visual por completo, impidiendo la conexión.
NIVEL 2 (Básico): Mirada fija en un solo punto o excesiva dependencia de las notas.
NIVEL 3 (Bueno): Contacto visual eficaz con la mayoría del público.
NIVEL 4 (Excelente): Establece contacto visual excelente con toda la audiencia de forma constante.


─── ITEM 4.3: Expresión facial ───
NIVEL 1 (Insuficiente): Expresión facial que contradice el mensaje o distrae al público.
NIVEL 2 (Básico): Incoherencia facial o falta de expresión que afecta el impacto emocional.
NIVEL 3 (Bueno): Expresión facial eficaz que apoya el tono general del discurso.
NIVEL 4 (Excelente): Expresión facial excelente y coherente con el contenido y la emoción.


─── ITEM 5.1: Adaptación a la audiencia ───
NIVEL 1 (Insuficiente): Falta total de adaptación al contexto, impidiendo la conexión.
NIVEL 2 (Básico): Uso de términos o ejemplos que el público difícilmente comprende.
NIVEL 3 (Bueno): Lenguaje y ejemplos adecuados de forma eficaz.
NIVEL 4 (Excelente): Adaptación excelente del lenguaje y ejemplos al nivel del público.


─── ITEM 5.2: Enganche y persuasión ───
NIVEL 1 (Insuficiente): El discurso no genera interés ni impacto en la audiencia.
NIVEL 2 (Básico): Dificultades para mantener la atención, afectando el impacto final.
NIVEL 3 (Bueno): Capta y mantiene el interés de forma eficaz en la mayor parte del tiempo.
NIVEL 4 (Excelente): Logra enganchar y persuadir a la audiencia de manera excelente.


─── ITEM 5.3: Manejo del tiempo ───
NIVEL 1 (Insuficiente): Ignora las restricciones de tiempo, afectando la estructura o el cierre.
NIVEL 2 (Básico): Problemas de tiempo que obligan a omitir partes o excederse notablemente.
NIVEL 3 (Bueno): Manejo del tiempo eficaz, con variaciones mínimas aceptables.
NIVEL 4 (Excelente): Se ajusta al tiempo asignado de forma perfecta y consistente.
```

### `main.py`

```python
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
```

### `runner.py`

```python
# -*- coding: utf-8 -*-
"""
runner.py — ArgoSapiens / Web
═══════════════════════════════════════════════════════════════
Ejecutor sin interactividad para análisis vía web.

Lee toda la configuración de un archivo JSON y corre las 4 fases
sin pedir nada al usuario. Toda la salida va a un archivo de log
para que el servidor pueda hacer streaming al navegador.

USO (interno, llamado por server.py):
  python runner.py <ruta-config.json> <ruta-log.txt>

CONFIG JSON esperado:
{
  "session_id":   "abc123",
  "video_path":   "C:/path/to/video.mp4",
  "perfil":       {...},
  "modulo_id":    "oratoria",
  "rubrica":      "ruta/a/rubrica.txt",
  "contexto":     {nombre_docente: "...", ...},
  "usar_secciones": true|false,
  "cortes":       {inicio_fin: 180, desarrollo_fin: 720},  # opcional
  "generar_pdf":  true|false,
  "modelo_vision": "gemma3:4b",
  "modelo_texto":  "qwen2.5:7b"
}
═══════════════════════════════════════════════════════════════
"""

import os
import sys
import json
import time
import traceback
import subprocess
from pathlib import Path
from datetime import datetime

# ─── FORZAR UTF-8 EN STDOUT/STDERR (Windows) ──────────────────
# Sin esto, Windows usa cp1252 y los caracteres como ✓, ─, → fallan.
# Esto debe pasar ANTES de cualquier print().
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Evita que el equipo se suspenda durante el análisis (ver core/energia.py).
# El import va después de fijar sys.path para que 'core' sea importable.
try:
    from core import energia as mod_energia
except Exception:
    mod_energia = None


# ═══════════════════════════════════════════════════════════════
# LOGGER QUE ESCRIBE A ARCHIVO Y A STDOUT
# ═══════════════════════════════════════════════════════════════

class StreamLogger:
    """
    Captura los prints y escribe a archivo + stdout original.
    Cada línea se prefija con timestamp para parseo desde el server.
    """
    def __init__(self, log_path: str, original_stdout):
        self.log_path = log_path
        self.original = original_stdout
        self.buffer = ""

    def write(self, mensaje):
        # Pasarlo al stdout original (que ya está en UTF-8)
        try:
            self.original.write(mensaje)
            self.original.flush()
        except (UnicodeEncodeError, UnicodeError):
            # Fallback: escribir sin los caracteres problemáticos
            try:
                self.original.write(
                    mensaje.encode("ascii", "replace").decode("ascii")
                )
                self.original.flush()
            except Exception:
                pass

        # Y escribirlo al archivo de log
        try:
            with open(self.log_path, "a", encoding="utf-8",
                      errors="replace") as f:
                f.write(mensaje)
        except Exception:
            pass

    def flush(self):
        try:
            self.original.flush()
        except Exception:
            pass


def emit_evento(tipo: str, **kwargs):
    """
    Emite un evento estructurado en el log (JSON en una línea).
    El servidor parsea estos eventos para enviar al WebSocket.

    Formato: ##EVENT## {"tipo": "fase", "fase": 1, "mensaje": "..."}
    """
    evento = {
        "tipo": tipo,
        "timestamp": datetime.now().isoformat(),
        **kwargs
    }
    print(f"##EVENT## {json.dumps(evento, ensure_ascii=False)}", flush=True)


# ═══════════════════════════════════════════════════════════════
# WHISPER EN SUBPROCESO
# ═══════════════════════════════════════════════════════════════

def transcribir_con_whisper(video_path: str, rutas: dict, contexto: dict):
    """
    Lanza Whisper en un proceso separado para evitar problemas de VRAM.
    Usa un script auxiliar que solo hace transcripción.
    """
    audio_index = rutas["audio_index"]

    if os.path.exists(audio_index):
        n = _contar_segmentos(audio_index)
        emit_evento("info", mensaje=f"Transcripción existente encontrada: {n} segmentos. Reutilizando.")
        return True

    emit_evento("info", mensaje="Iniciando transcripción en subproceso (Whisper)...")

    # Crear el script auxiliar en /tmp con la config necesaria
    # Lo regeneramos SIEMPRE para evitar problemas con versiones antiguas cacheadas
    script_path = BASE_DIR / "_whisper_subproc.py"
    _crear_script_whisper(script_path)

    # Pasar parámetros vía JSON
    config = {
        "video_path":  video_path,
        "audio_wav":   rutas["audio_wav"],
        "audio_index": audio_index,
        "contexto":    contexto,
    }
    config_path = Path(rutas["temporales"]) / "whisper_config.json"
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False)

    # Lanzar subproceso
    try:
        # Forzar UTF-8 en el entorno del subproceso (igual que en server.py)
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"

        resultado = subprocess.run(
            [sys.executable, str(script_path), str(config_path)],
            capture_output=True, text=True, timeout=600,
            encoding="utf-8", errors="replace",
            env=env
        )

        # ─── VERIFICAR ÉXITO ────────────────────────────────────
        # NO confiamos solo en returncode. Por bugs conocidos de CUDA/PyTorch
        # en Windows (código 3221226505 / 0xC0000409 al liberar VRAM),
        # un subproceso puede terminar con código de error AUNQUE la
        # transcripción haya sido exitosa.
        #
        # Verificación real: el archivo audio_index.txt existe y tiene
        # contenido válido.
        transcripcion_ok = False
        if os.path.exists(audio_index):
            try:
                num_segs = _contar_segmentos(audio_index)
                if num_segs > 0:
                    transcripcion_ok = True
                    emit_evento("info",
                        mensaje=f"Transcripción exitosa: {num_segs} segmentos")
                    # Si returncode != 0 pero la transcripción está OK,
                    # solo loggear como advertencia (no error)
                    if resultado.returncode != 0:
                        emit_evento("log",
                            mensaje=(f"  (Nota: subproceso terminó con código "
                                    f"{resultado.returncode}, pero la "
                                    f"transcripción se completó. Esto es un "
                                    f"comportamiento conocido de CUDA en Windows "
                                    f"y no afecta el resultado.)"))
            except Exception:
                pass

        if transcripcion_ok:
            # Mostrar últimas líneas del log para feedback
            for linea in resultado.stdout.splitlines()[-5:]:
                if linea.strip():
                    emit_evento("log", mensaje=f"  [Whisper] {linea.strip()}")
            return True

        # ─── REPORTAR FALLO REAL ────────────────────────────────
        # Si llegamos aquí: el subproceso falló Y no hay transcripción válida
        salida_completa = ""
        if resultado.stdout:
            salida_completa += "STDOUT:\n" + resultado.stdout
        if resultado.stderr:
            salida_completa += "\nSTDERR:\n" + resultado.stderr
        if not salida_completa.strip():
            salida_completa = f"(Sin output. Return code: {resultado.returncode})"

        emit_evento("error",
            mensaje=f"Whisper falló (código {resultado.returncode}).")
        # Loggear cada línea del error para diagnóstico
        for linea in salida_completa.splitlines()[-30:]:
            if linea.strip():
                emit_evento("log", mensaje=f"  [Whisper] {linea.strip()}")
        return False

    except subprocess.TimeoutExpired:
        emit_evento("error", mensaje="Whisper excedió el tiempo límite (10 min)")
        return False
    except Exception as e:
        emit_evento("error", mensaje=f"Error lanzando Whisper: {e}")
        import traceback
        for linea in traceback.format_exc().splitlines()[-10:]:
            emit_evento("log", mensaje=f"  [TB] {linea}")
        return False


def _crear_script_whisper(ruta: Path):
    """Crea/regenera el script auxiliar de Whisper."""
    contenido = '''# -*- coding: utf-8 -*-
"""Subproceso de Whisper — generado por runner.py"""
import os
import sys
import json
import gc
import subprocess
import traceback

# Forzar UTF-8 en Windows
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

try:
    config_path = sys.argv[1]
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    video_path  = config["video_path"]
    audio_wav   = config["audio_wav"]
    audio_index = config["audio_index"]
    contexto    = config.get("contexto", {})

    print(f"[1/3] Configuración cargada", flush=True)
    print(f"      Video: {video_path}", flush=True)
    print(f"      Audio destino: {audio_wav}", flush=True)

    # Verificar que existe el video
    if not os.path.exists(video_path):
        print(f"ERROR: No existe el video: {video_path}", flush=True)
        sys.exit(2)

    # Paso 1: ffmpeg
    print(f"[2/3] Extrayendo audio con ffmpeg...", flush=True)
    os.makedirs(os.path.dirname(audio_wav), exist_ok=True)
    if os.path.exists(audio_wav):
        os.remove(audio_wav)

    resultado_ffmpeg = subprocess.run(
        f\'ffmpeg -i "{video_path}" -vn -acodec pcm_s16le \'
        f\'-ar 16000 -ac 1 "{audio_wav}" -y\',
        shell=True, capture_output=True, text=True,
        encoding="utf-8", errors="replace"
    )

    if not os.path.exists(audio_wav):
        print(f"ERROR: ffmpeg no extrajo audio", flush=True)
        print(f"FFMPEG stderr: {resultado_ffmpeg.stderr[-1000:]}", flush=True)
        sys.exit(3)

    tamaño_mb = os.path.getsize(audio_wav) / (1024 * 1024)
    print(f"      Audio extraído: {tamaño_mb:.1f} MB", flush=True)

    # Paso 2: Whisper
    print(f"[3/3] Cargando Whisper (medium, CUDA, float16)...", flush=True)
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        print(f"ERROR: faster-whisper no está instalado: {e}", flush=True)
        sys.exit(4)

    try:
        modelo = WhisperModel("medium", device="cuda", compute_type="float16")
        print(f"      Modelo cargado. Iniciando transcripción...", flush=True)
    except Exception as e:
        print(f"ERROR al cargar Whisper: {e}", flush=True)
        # Fallback a CPU si CUDA falla
        print(f"      Reintentando con CPU...", flush=True)
        try:
            modelo = WhisperModel("medium", device="cpu", compute_type="int8")
            print(f"      Modelo cargado en CPU.", flush=True)
        except Exception as e2:
            print(f"ERROR fatal al cargar Whisper: {e2}", flush=True)
            sys.exit(5)

    try:
        segs, info = modelo.transcribe(audio_wav, task="transcribe")
        idioma = info.language if info else "es"
        print(f"      Idioma detectado: {idioma}", flush=True)
    except Exception as e:
        print(f"ERROR al iniciar transcripción: {e}", flush=True)
        sys.exit(6)

    count = 0
    with open(audio_index, "w", encoding="utf-8") as f:
        f.write("ÍNDICE DE AUDIO — ArgoSapiens\\n")
        f.write(f"Idioma:   {idioma}\\n")
        f.write(f"Usuario:  {contexto.get(\'nombre_docente\', \'\')}\\n\\n")
        for seg in segs:
            f.write(f"[{seg.start:.1f}s-{seg.end:.1f}s] {seg.text.strip()}\\n")
            count += 1
            if count % 50 == 0:
                m = int(seg.end // 60)
                s = int(seg.end % 60)
                print(f"      Progreso: {m:02d}:{s:02d} ({count} segs)", flush=True)

    print(f"Transcripción completa: {count} segmentos", flush=True)

    # Liberar VRAM
    del modelo
    gc.collect()
    try:
        import torch
        torch.cuda.empty_cache()
    except ImportError:
        pass

    # Limpiar WAV temporal
    if os.path.exists(audio_wav):
        os.remove(audio_wav)

    sys.exit(0)

except Exception as e:
    print(f"ERROR INESPERADO: {e}", flush=True)
    print(traceback.format_exc(), flush=True)
    sys.exit(99)
'''
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(contenido)


def _contar_segmentos(ruta: str) -> int:
    import re
    patron = re.compile(r'\[\d+\.?\d*s-\d+\.?\d*s\]')
    count = 0
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            for linea in f:
                if patron.match(linea.strip()):
                    count += 1
    except Exception:
        pass
    return count


# ═══════════════════════════════════════════════════════════════
# CONSTRUIR LA SESIÓN SIN INTERACCIÓN
# ═══════════════════════════════════════════════════════════════

def crear_sesion(config: dict) -> tuple:
    """
    Crea la estructura de sesión sin preguntar nada al usuario.
    Devuelve (datos, rutas, num_sesion).
    """
    from core import sesion as mod_sesion
    from core import modulos as mod_modulos
    import cv2

    video_path = config["video_path"]
    contexto   = config["contexto"]
    modulo_id  = config["modulo_id"]
    perfil     = config["perfil"]

    # Datos del video
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    duracion_total = int(total_frames / fps)

    # Advertencia para videos muy largos. El análisis sigue funcionando
    # (el RAG filtra por relevancia), pero más allá de ~60 min la
    # cobertura y precisión de las citas puede degradarse en hardware
    # de 8 GB de VRAM. Se avisa sin bloquear.
    LIMITE_ADVERTENCIA_MIN = 60
    dur_min = duracion_total / 60
    if dur_min > LIMITE_ADVERTENCIA_MIN:
        emit_evento(
            "log",
            mensaje=(
                f"  AVISO: el video dura {int(dur_min)} min. "
                f"ArgoSapiens está optimizado para videos de hasta "
                f"{LIMITE_ADVERTENCIA_MIN} min. El análisis continuará, "
                f"pero en videos más largos la precisión de las citas "
                f"y la cobertura pueden reducirse. Para mejores "
                f"resultados, considera dividir el video en partes."
            )
        )

    # Cargar el módulo
    modulo = mod_modulos.cargar_modulo(modulo_id)

    # Construir los datos a partir del contexto
    datos = dict(contexto)

    # Asegurar campos clave de compatibilidad
    if "nombre_docente" not in datos:
        for campo_alt in ["nombre_profesional", "nombre_orador", "nombre"]:
            if campo_alt in datos:
                datos["nombre_docente"] = datos[campo_alt]
                break
        else:
            # Fase C: en módulo libre, usar nombre del perfil + tipo_evento
            es_libre = modulo.get("es_modulo_libre", False)
            if es_libre and datos.get("tipo_evento"):
                nombre_perfil = perfil.get("nombre", "Usuario")
                tipo_ev = datos["tipo_evento"]
                datos["nombre_docente"] = f"{nombre_perfil} - {tipo_ev}"
            else:
                datos["nombre_docente"] = perfil.get("nombre", "Usuario")

    if "institucion" not in datos:
        datos["institucion"] = perfil.get("institucion", "")

    nombre_id = datos.get("nombre_docente", "Usuario")
    carpeta_docente = os.path.join(
        mod_sesion.CARPETA_DATOS,
        mod_sesion._limpiar(nombre_id)
    )

    num_sesion = mod_sesion.determinar_sesion(datos, carpeta_docente)
    rutas      = mod_sesion.crear_estructura_carpetas(datos, num_sesion)

    datos["video_path"]     = video_path
    datos["duracion_total"] = duracion_total
    datos["modulo_id"]      = modulo.get("id", "")
    datos["modulo_nombre"]  = modulo.get("nombre_display", "")

    # Fase B: nivel de complejidad enviado desde el wizard.
    # Si no viene, frames.py caerá a su default.
    if config.get("nivel"):
        datos["nivel"] = config.get("nivel")

    # Fase C: para módulo libre, construir terminología dinámica
    # a partir de los 6 campos que el usuario llenó.
    # Esto permite que raw.py / evaluacion.py / pdf.py funcionen
    # sin modificación.
    if modulo.get("es_modulo_libre"):
        tipo_evento_usr = datos.get("tipo_evento", "evento")
        rol_evaluado    = datos.get("rol_evaluado", "persona evaluada")
        participantes   = datos.get("participantes", "audiencia")
        foco            = datos.get("foco_analisis", "")
        objetivo        = datos.get("objetivo_evaluacion", "")
        contexto_adic   = datos.get("contexto_adicional", "")

        # Inyectar terminología en el módulo (no modifica modulo.json en disco)
        modulo["terminologia"] = {
            "tipo_evento":    tipo_evento_usr,
            "actor":          rol_evaluado,
            "verbo_observar": f"un{'a' if tipo_evento_usr[:1].lower() in 'aeiou' else ''} {tipo_evento_usr}",
            "audiencia":      participantes,
        }

        # Construir descripción enriquecida para que raw.py/evaluacion.py
        # tengan contexto. Esta descripción se inyecta como `descripcion_clase`
        # que es el campo que el fallback de raw.py NO usa, así que aquí
        # construimos un texto que se sumará al fallback genérico.
        partes_desc = []
        if foco:
            partes_desc.append(f"Foco del análisis: {foco}.")
        if objetivo:
            partes_desc.append(f"Objetivo de la evaluación: {objetivo}.")
        if contexto_adic:
            partes_desc.append(f"Contexto adicional: {contexto_adic}.")
        if participantes:
            partes_desc.append(f"Otros participantes: {participantes}.")

        # Guardar la descripción enriquecida como campo libre
        if partes_desc:
            datos["_descripcion_libre"] = " ".join(partes_desc)

    mod_sesion.guardar_metadata(datos, rutas, num_sesion, duracion_total)

    return datos, rutas, num_sesion, modulo


# ═══════════════════════════════════════════════════════════════
# CARGAR RÚBRICA (igual que main.py)
# ═══════════════════════════════════════════════════════════════

def cargar_rubrica(ruta_rubrica: str, modulo: dict) -> dict:
    import re as _re

    with open(ruta_rubrica, "r", encoding="utf-8") as f:
        contenido = f.read()

    rubrica = {"titulo": "", "areas": []}

    m = _re.search(r"RÚBRICA:\s*(.+)", contenido)
    if m:
        rubrica["titulo"] = m.group(1).strip()

    # Áreas (deduplicar)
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
        if clave in items_por_num:
            continue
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

    items_planos = []
    for area in rubrica["areas"]:
        for item in area["items"]:
            items_planos.append(
                f"Item {item['numero']}: {item['nombre']}. {item['descripcion']}"
            )

    return {
        "nombre":         modulo["id"],
        "items":          items_planos,
        "estructura":     rubrica,
        "prompts":        {},
        "ruta":           ruta_rubrica,
        "captura_video":  modulo.get("captura_video"),
        "modulo":         modulo,
        "terminologia":   modulo.get("terminologia"),
    }


# ═══════════════════════════════════════════════════════════════
# GUARDAR CORTES SIN PEDIRLOS
# ═══════════════════════════════════════════════════════════════

def guardar_cortes_pre(rutas: dict, config: dict, duracion: int):
    """
    Guarda cortes.json antes de que evaluacion.py lo busque,
    de modo que no intente preguntar al usuario.
    """
    usar_secciones = config.get("usar_secciones", True)
    cortes = {
        "usar_secciones": usar_secciones,
        "inicio_fin":     0,
        "desarrollo_fin": duracion,
        "fuente":         "web",
    }
    if usar_secciones and "cortes" in config:
        cortes["inicio_fin"]     = config["cortes"]["inicio_fin"]
        cortes["desarrollo_fin"] = config["cortes"]["desarrollo_fin"]

    cortes_path = os.path.join(
        os.path.dirname(rutas["sintesis"]), "cortes.json"
    )
    with open(cortes_path, "w", encoding="utf-8") as f:
        json.dump(cortes, f, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════════════
# PATCH PARA evaluar SIN preguntar al usuario
# ═══════════════════════════════════════════════════════════════

def _patch_input():
    """
    Reemplaza input() globalmente para que devuelva respuestas seguras
    cuando alguna fase pregunte si regenerar archivos existentes.
    Esto es seguro porque ya validamos en el wizard si queremos
    rehacer cosas.

    Protección: si se llama más de 50 veces sin avanzar (loop infinito),
    aborta con error claro.
    """
    import builtins
    _input_original = builtins.input

    # Contador para detectar loops infinitos
    estado = {"call_count": 0, "ultimas_prompts": []}

    def input_silencioso(prompt=""):
        estado["call_count"] += 1
        prompt_str = prompt.strip() if isinstance(prompt, str) else ""

        # Detectar loops: si los últimos 5 prompts son iguales, abortar
        estado["ultimas_prompts"].append(prompt_str)
        estado["ultimas_prompts"] = estado["ultimas_prompts"][-5:]

        if estado["call_count"] > 50:
            emit_evento("error",
                mensaje=f"Loop infinito detectado en input(). "
                        f"Último prompt: {prompt_str}")
            raise RuntimeError(
                "Loop infinito en input(). El flujo intentó "
                "preguntar algo no anticipado por el wizard web."
            )

        # Heurística: responder según el prompt
        prompt_lower = prompt_str.lower()

        # Pregunta del tipo "elige 1 o 2" (estructura del video)
        if "1 o 2" in prompt_lower or "[1]" in prompt_lower:
            # Buscar en cortes.json si existe, o decidir por contexto
            respuesta = "2"  # default: video completo
        # Pregunta sí/no
        elif "s/n" in prompt_lower or "(s/n)" in prompt_lower:
            respuesta = "n"
        else:
            # Fallback genérico
            respuesta = "n"

        emit_evento("log",
            mensaje=f"[Auto-resp] {prompt_str} → {respuesta}")
        return respuesta

    builtins.input = input_silencioso
    return _input_original


# ═══════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ═══════════════════════════════════════════════════════════════

def ejecutar_analisis(config: dict):
    """
    Ejecuta las 4 fases del análisis basadas en la config.
    Emite eventos de progreso al stdout en formato ##EVENT##.
    """
    t_inicio = time.time()

    # Interceptar input() para que no bloquee
    _patch_input()

    # ── Mantener el equipo despierto durante TODO el análisis ────
    # Sin esto, el temporizador de energía de Windows suspende la
    # laptop tras unos minutos de inactividad (la Fase 3 es autónoma
    # y nadie toca el equipo), lo que CONGELA este subproceso y deja
    # el análisis a medias. Lo activamos aquí y lo liberamos en el
    # 'finally' pase lo que pase.
    _energia_activa = False
    if mod_energia is not None:
        try:
            _energia_activa = mod_energia.prevenir_suspension()
        except Exception:
            _energia_activa = False
    if _energia_activa:
        emit_evento("info",
            mensaje="Suspensión del equipo desactivada durante el análisis.")
    else:
        emit_evento("info",
            mensaje=("AVISO: no se pudo bloquear la suspensión automática. "
                     "Si la laptop se duerme, el análisis se detendrá. "
                     "Conéctala a la corriente y pon la suspensión en "
                     "'Nunca' en Configuración de Windows."))

    try:
        # ── PREPARACIÓN ──────────────────────────────────────
        emit_evento("estado", estado="iniciando", mensaje="Preparando sesión...")

        datos, rutas, num_sesion, modulo = crear_sesion(config)
        emit_evento("info",
            mensaje=f"Sesión {num_sesion} creada",
            sesion=str(rutas['sesion']))

        instrumento = cargar_rubrica(config["rubrica"], modulo)
        emit_evento("info",
            mensaje=f"Rúbrica cargada: {len(instrumento['items'])} ítems")

        # Guardar cortes ANTES de que evaluación los pida
        guardar_cortes_pre(rutas, config, datos["duracion_total"])

        # ── FASE 1: Whisper en subproceso ────────────────────
        emit_evento("fase", fase=1, total=4, nombre="Transcripción de audio")

        # Si ya existe transcripción, reusar
        if not os.path.exists(rutas["audio_index"]):
            ok = transcribir_con_whisper(
                config["video_path"], rutas, datos
            )
            if not ok:
                emit_evento("error",
                    mensaje="Falló la transcripción. Abortando.")
                return
        else:
            emit_evento("info",
                mensaje="Transcripción ya existe, reusando.")

        # ── HELPER: reportar modelos activos en Ollama ───────
        def _log_ollama_estado(momento: str):
            """Imprime qué modelos tiene Ollama cargados en VRAM."""
            try:
                import subprocess as _sp
                r = _sp.run(["ollama", "ps"], capture_output=True,
                            text=True, timeout=5,
                            encoding="utf-8", errors="ignore")
                lineas = [l.strip() for l in r.stdout.strip().split("\n")
                          if l.strip()]
                if len(lineas) <= 1:
                    print(f"  [{momento}] Ollama: sin modelos cargados en VRAM")
                else:
                    print(f"  [{momento}] Ollama: modelos activos en VRAM:")
                    for l in lineas[1:]:
                        partes = l.split()
                        nombre = partes[0] if partes else "?"
                        # Buscar tamaño (número seguido de GB/MB)
                        tamano = ""
                        for i, t in enumerate(partes):
                            if t in ("GB", "MB") and i > 0:
                                tamano = f"{partes[i-1]} {t}"
                                break
                        print(f"    → {nombre}  {tamano}")
            except Exception:
                pass  # No crítico

        emit_evento("fase_completa", fase=1)

        # ── FASE 2: Frames ───────────────────────────────────
        emit_evento("fase", fase=2, total=4, nombre="Extracción de frames")
        from core import frames as mod_frames
        mod_frames.ejecutar(datos, rutas, instrumento)
        emit_evento("fase_completa", fase=2)

        # ── FASE 3: Raw con Gemma ────────────────────────────
        emit_evento("fase", fase=3, total=4,
            nombre="Análisis visual (Gemma)")
        _log_ollama_estado("INICIO Fase 3")
        from core import raw as mod_raw
        mod_raw.ejecutar(
            datos, rutas, instrumento,
            config.get("modelo_vision", "gemma3:4b")
        )
        _log_ollama_estado("FIN Fase 3")
        emit_evento("fase_completa", fase=3)

        # ── FASE 4: Evaluación con Qwen ──────────────────────
        emit_evento("fase", fase=4, total=4,
            nombre="Evaluación por ítem (Qwen)")
        _log_ollama_estado("INICIO Fase 4")
        from core import evaluacion as mod_eval
        mod_eval.ejecutar(
            datos, rutas, instrumento,
            config.get("modelo_texto", "qwen2.5:7b")
        )
        _log_ollama_estado("FIN Fase 4")
        emit_evento("fase_completa", fase=4)

        # ── GENERAR PDF ──────────────────────────────────────
        reporte_json = rutas["reporte"].replace(".txt", ".json")
        reporte_pdf  = rutas["reporte"].replace(".txt", ".pdf")

        if config.get("generar_pdf", True) and os.path.exists(reporte_json):
            emit_evento("info", mensaje="Generando reporte en PDF...")
            try:
                from core import pdf as mod_pdf
                mod_pdf.generar(reporte_json, reporte_pdf)
                emit_evento("info", mensaje="PDF generado.")
            except Exception as e:
                emit_evento("error",
                    mensaje=f"Error generando PDF: {e}")

        # ── COMPLETADO ───────────────────────────────────────
        elapsed = time.time() - t_inicio
        emit_evento("completado",
            mensaje=f"Análisis completo en {int(elapsed//60)} min {int(elapsed%60)} seg",
            reporte_json=reporte_json,
            reporte_pdf=reporte_pdf if os.path.exists(reporte_pdf) else None,
            duracion_s=int(elapsed)
        )

    except Exception as e:
        tb = traceback.format_exc()
        emit_evento("error",
            mensaje=str(e),
            traceback=tb[-1500:])

    finally:
        # Restaurar el comportamiento normal de energía, termine el
        # análisis bien, con error, o por cancelación del usuario.
        if _energia_activa and mod_energia is not None:
            try:
                mod_energia.permitir_suspension()
            except Exception:
                pass
            emit_evento("info",
                mensaje="Configuración de energía restaurada a la normalidad.")


# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python runner.py <config.json> <log.txt>")
        sys.exit(1)

    config_path = sys.argv[1]
    log_path    = sys.argv[2]

    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    # Redirigir stdout al logger
    sys.stdout = StreamLogger(log_path, sys.__stdout__)
    sys.stderr = StreamLogger(log_path, sys.__stderr__)

    emit_evento("inicio",
        mensaje="ArgoSapiens — Análisis iniciado",
        config=config)

    try:
        ejecutar_analisis(config)
    except KeyboardInterrupt:
        emit_evento("cancelado", mensaje="Análisis cancelado por el usuario")
        sys.exit(130)
    except Exception as e:
        emit_evento("error",
            mensaje=f"Error fatal: {e}",
            traceback=traceback.format_exc()[-1500:])
        sys.exit(1)
```

### `server.py`

```python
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
```

### `test_gemma.py`

```python
"""
test_gemma.py - Compara gemma3:4b vs gemma3:4b-it-qat
Ejecutar: python test_gemma.py
"""
from ollama import chat
import time
import os
import subprocess

print("=== TEST: comparar modelo normal vs QAT ===")
print()

# Buscar frames de varios bloques diferentes
base_frames = None
for root, dirs, files in os.walk("datos"):
    bloques = [d for d in dirs if d.startswith("bloque_")]
    if len(bloques) >= 3:
        base_frames = root
        break

if not base_frames:
    base_frames = input("Pega ruta a la carpeta 'frames': ").strip().strip('"')

bloques = sorted([d for d in os.listdir(base_frames)
                  if d.startswith("bloque_")])[:3]

prompt = """Estas observando una entrevista de trabajo.
Describe en 2-3 oraciones lo que observas. Escribe en espanol."""

def probar_modelo(modelo):
    print(f"\n--- Modelo: {modelo} ---")
    print("Liberando VRAM...")
    subprocess.run(["ollama", "stop", "gemma3:4b"], capture_output=True, timeout=10)
    subprocess.run(["ollama", "stop", "gemma3:4b-it-qat"], capture_output=True, timeout=10)
    time.sleep(2)
    for n, bloque in enumerate(bloques, 1):
        carpeta = os.path.join(base_frames, bloque)
        jpgs = sorted([os.path.join(carpeta, f)
                       for f in os.listdir(carpeta) if f.endswith(".jpg")])[:5]
        t = time.time()
        try:
            res = chat(
                model=modelo,
                messages=[{"role": "user", "content": prompt, "images": jpgs}],
                keep_alive="10m"
            )
            print(f"  {bloque}: {time.time()-t:.1f}s")
        except Exception as e:
            print(f"  {bloque}: Error {e}")

# Probar el normal
probar_modelo("gemma3:4b")

# Probar el QAT
probar_modelo("gemma3:4b-it-qat")

print()
print("=== INTERPRETACION ===")
print("Si el QAT da bloques rapidos (~5s) y el normal lentos (~90s):")
print("  -> El QAT resuelve el problema. Cambiamos a ese modelo.")
print("Si ambos lentos:")
print("  -> El QAT no ayuda. Toca downgrade de Ollama.")
print()
input("Presiona Enter para salir...")
```

### `transcribir_cmd.py`

```python
# -*- coding: utf-8 -*-
"""
transcribir_cmd.py — ArgoSapiens
═══════════════════════════════════════════════════════════════
Script de transcripción para ejecutar desde Anaconda Prompt.
NO desde Spyder — desde la terminal directamente.

INSTRUCCIONES:
  1. Corre main.py en Spyder → elige S → cierra Spyder
  2. Abre Anaconda Prompt
  3. Escribe:
     conda activate qwen_video
     cd C:/Users/Jorge/Desktop/ArgoSapiens
     python transcribir_cmd.py
  4. El script detecta automáticamente la sesión a transcribir
     (lee la ruta del video desde metadata.json)
  5. Espera 2-4 minutos
  6. Abre Spyder → corre main.py → fases 2, 3, 4

Compatible con TODOS los módulos:
  - Observación de clase
  - Entrevista clínica
  - Oratoria

¿Por qué desde Anaconda Prompt?
  Whisper al procesar audio consume toda la VRAM disponible.
  Desde Anaconda Prompt corre en su propio proceso limpio,
  sin interferir con el kernel de Spyder.
═══════════════════════════════════════════════════════════════
"""

import os
import gc
import re
import json
import subprocess


# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ═══════════════════════════════════════════════════════════════

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# ═══════════════════════════════════════════════════════════════
# BUSCAR SESIONES
# ═══════════════════════════════════════════════════════════════

def buscar_sesiones(base_dir: str) -> list:
    """
    Recorre la carpeta datos/ y devuelve todas las sesiones
    con su metadata, ordenadas por fecha de creación.
    """
    carpeta_datos = os.path.join(base_dir, "datos")
    if not os.path.exists(carpeta_datos):
        return []

    sesiones = []
    for raiz, _, archivos in os.walk(carpeta_datos):
        if "metadata.json" in archivos:
            try:
                with open(os.path.join(raiz, "metadata.json"),
                          "r", encoding="utf-8") as f:
                    meta = json.load(f)
                meta["_ruta_sesion"] = raiz

                # Verificar si la transcripción ya existe
                audio_idx = os.path.join(raiz, "audio_index.txt")
                meta["_transcrita"] = os.path.exists(audio_idx)

                sesiones.append(meta)
            except Exception:
                pass

    sesiones.sort(key=lambda m: m.get("fecha", ""), reverse=True)
    return sesiones


def descripcion_sesion(sesion: dict) -> str:
    """
    Construye una descripción legible de la sesión adaptada
    al tipo de módulo.
    """
    usuario  = sesion.get("usuario", {}).get("nombre",
              sesion.get("docente", {}).get("nombre", "?"))
    modulo   = sesion.get("modulo_nombre", "")
    contexto = sesion.get("contexto", {})

    # Compatibilidad con formato antiguo (sesiones anteriores al cambio)
    if not contexto and "clase" in sesion:
        contexto = sesion["clase"]

    # Construir descripción según el módulo
    detalle = ""
    if contexto.get("materia"):
        detalle = f"{contexto['materia']}"
        if contexto.get("grado_grupo"):
            detalle += f" — {contexto['grado_grupo']}"
    elif contexto.get("especialidad"):
        detalle = f"{contexto['especialidad']}"
        if contexto.get("tipo_entrevista"):
            detalle += f" — {contexto['tipo_entrevista']}"
    elif contexto.get("tipo_discurso") or contexto.get("tema_discurso"):
        detalle = contexto.get("tipo_discurso", "")
        if contexto.get("tema_discurso"):
            detalle += f" — {contexto['tema_discurso']}"

    n_sesion = sesion.get("num_sesion", "?")
    marca    = "✓" if sesion.get("_transcrita") else "○"

    partes = [f"  {marca} [{usuario}]"]
    if modulo:
        partes.append(f"({modulo})")
    if detalle:
        partes.append(f"— {detalle}")
    partes.append(f"| Sesión {n_sesion}")

    return " ".join(partes)


def seleccionar_sesion(sesiones: list) -> dict:
    """
    Permite al usuario elegir una sesión.
    Si solo hay una sin transcribir, va directo a esa.
    """
    pendientes  = [s for s in sesiones if not s.get("_transcrita")]
    transcritas = [s for s in sesiones if s.get("_transcrita")]

    if len(pendientes) == 1 and not transcritas:
        s = pendientes[0]
        print("\n  Solo hay una sesión pendiente:")
        print(descripcion_sesion(s))
        return s

    print("\n  Sesiones disponibles:")
    print("  (○ = sin transcribir, ✓ = ya transcrita)\n")

    todas = pendientes + transcritas
    for i, s in enumerate(todas, 1):
        print(f"  [{i}]" + descripcion_sesion(s)[2:])

    print()
    while True:
        try:
            op = int(input("  ¿Cuál sesión transcribir? → ").strip())
            if 1 <= op <= len(todas):
                return todas[op - 1]
        except ValueError:
            pass
        print(f"  ⚠  Elige entre 1 y {len(todas)}.")


# ═══════════════════════════════════════════════════════════════
# OBTENER RUTA DEL VIDEO
# ═══════════════════════════════════════════════════════════════

def obtener_video_path(sesion: dict, base_dir: str) -> str:
    """
    Obtiene la ruta del video de la sesión.
    Si está guardada en metadata, la usa. Si no, la pide al usuario.
    """
    # Buscar en distintas ubicaciones posibles del metadata
    video_path = (
        sesion.get("video_path")
        or sesion.get("contexto", {}).get("video_path")
        or sesion.get("clase", {}).get("video_path")
        or ""
    )

    # Si no está, ver si hay un video_path.txt en la carpeta de sesión
    if not video_path:
        archivo_video = os.path.join(
            sesion["_ruta_sesion"], "video_path.txt"
        )
        if os.path.exists(archivo_video):
            with open(archivo_video, "r", encoding="utf-8") as f:
                video_path = f.read().strip()

    # Si tampoco, preguntar al usuario
    if not video_path or not os.path.exists(video_path):
        print("\n  ⚠  No se encontró la ruta del video en la sesión.")
        if video_path:
            print(f"  Ruta guardada (no existe): {video_path}")
        print("\n  Indica la ruta completa del video:")
        print("  (puedes arrastrarlo aquí o pegar la ruta)")

        while True:
            video_path = input("  → ").strip().strip('"').strip("'")
            if os.path.exists(video_path):
                # Guardar para futuras corridas
                archivo_video = os.path.join(
                    sesion["_ruta_sesion"], "video_path.txt"
                )
                with open(archivo_video, "w", encoding="utf-8") as f:
                    f.write(video_path)
                print("  ✓ Ruta guardada para futuras corridas.")
                break
            print(f"  ✗ No se encontró: {video_path}")
            print("  Intenta de nuevo:")

    return video_path


# ═══════════════════════════════════════════════════════════════
# TRANSCRIPCIÓN
# ═══════════════════════════════════════════════════════════════

def ejecutar(sesion: dict, video_path: str):
    """Ejecuta la extracción de audio y transcripción con Whisper."""
    ruta_sesion = sesion["_ruta_sesion"]
    usuario     = sesion.get("usuario", {}).get("nombre",
                  sesion.get("docente", {}).get("nombre", ""))

    # Información de contexto para el encabezado del audio_index
    contexto = sesion.get("contexto", sesion.get("clase", {}))

    carpeta_temp = os.path.join(
        BASE_DIR, "datos", _limpiar(usuario), "temporales"
    )
    os.makedirs(carpeta_temp, exist_ok=True)

    audio_wav   = os.path.join(carpeta_temp, "audio.wav")
    audio_index = os.path.join(ruta_sesion, "audio_index.txt")

    # Si ya existe transcripción
    if os.path.exists(audio_index):
        n = _contar_segmentos(audio_index)
        print(f"\n  ⚠  Ya existe una transcripción ({n} segmentos).")
        resp = input("     ¿Regenerar? (s/n): ").strip().lower()
        if resp != "s":
            print("  ✓ Usando transcripción existente.")
            _siguiente_paso()
            return
        os.remove(audio_index)

    # ── Paso 1: Extraer audio ─────────────────────────────────
    print(f"\n  Video: {os.path.basename(video_path)}")
    print("  Paso 1 — Extrayendo audio con ffmpeg...")
    if os.path.exists(audio_wav):
        os.remove(audio_wav)

    subprocess.run(
        f'ffmpeg -i "{video_path}" -vn -acodec pcm_s16le '
        f'-ar 16000 -ac 1 "{audio_wav}" -y',
        shell=True, capture_output=True
    )

    if not os.path.exists(audio_wav):
        print("  ✗ ffmpeg no pudo extraer el audio.")
        print("    Verifica con: ffmpeg -version")
        return

    size_mb = os.path.getsize(audio_wav) / (1024 * 1024)
    print(f"     ✓ Audio extraído: {size_mb:.1f} MB\n")

    # ── Paso 2: Transcribir ───────────────────────────────────
    print("  Paso 2 — Transcribiendo con Whisper medium (GPU)...")
    print("  Procesando... (2-4 minutos)\n")

    try:
        from faster_whisper import WhisperModel

        modelo = WhisperModel("medium", device="cuda", compute_type="float16")
        segs, info = modelo.transcribe(audio_wav, task="transcribe")
        idioma_detectado = info.language if info else "es"

        count = 0
        with open(audio_index, "w", encoding="utf-8") as f:
            f.write("ÍNDICE DE AUDIO — ArgoSapiens\n")
            f.write(f"Idioma:   {idioma_detectado}\n")
            f.write(f"Usuario:  {usuario}\n")

            # Encabezado adaptado al módulo
            if contexto.get("materia"):
                f.write(f"Materia:  {contexto['materia']}")
                if contexto.get("tema_clase"):
                    f.write(f" — Tema: {contexto['tema_clase']}")
                f.write("\n")
            elif contexto.get("especialidad"):
                f.write(f"Especialidad: {contexto['especialidad']}")
                if contexto.get("motivo_consulta"):
                    f.write(f" — Motivo: {contexto['motivo_consulta']}")
                f.write("\n")
            elif contexto.get("tipo_discurso"):
                f.write(f"Discurso: {contexto['tipo_discurso']}")
                if contexto.get("tema_discurso"):
                    f.write(f" — Tema: {contexto['tema_discurso']}")
                f.write("\n")

            descripcion = (
                contexto.get("descripcion_clase")
                or contexto.get("descripcion_entrevista")
                or contexto.get("descripcion_discurso")
                or ""
            )
            if descripcion:
                f.write(f"Contexto: {descripcion}\n")
            f.write("\n")

            for seg in segs:
                line = f"[{seg.start:.1f}s-{seg.end:.1f}s] {seg.text.strip()}\n"
                f.write(line)
                count += 1
                if count % 50 == 0:
                    mins = int(seg.end // 60)
                    segs_t = int(seg.end % 60)
                    print(f"     Procesado hasta: {mins:02d}:{segs_t:02d} "
                          f"({count} segmentos)...")

        # Limpiar GPU
        del modelo
        gc.collect()
        try:
            import torch
            torch.cuda.empty_cache()
        except ImportError:
            pass

        # Eliminar WAV temporal
        if os.path.exists(audio_wav):
            os.remove(audio_wav)

        print(f"\n  ✓ Transcripción completa: {count} segmentos")
        print("  ✓ Guardada en:")
        print(f"    {audio_index}")
        _siguiente_paso()

    except Exception as e:
        print(f"\n  ✗ Error: {e}")
        if os.path.exists(audio_wav):
            os.remove(audio_wav)


# ═══════════════════════════════════════════════════════════════
# UTILIDADES
# ═══════════════════════════════════════════════════════════════

def _siguiente_paso():
    print("\n" + "═"*56)
    print("  SIGUIENTE PASO:")
    print("  1. Abre Spyder")
    print("  2. Corre main.py")
    print("  3. Selecciona el mismo perfil")
    print("  4. Elige analizar y continúa el flujo")
    print("  5. En Fase 1 responde 'n' (no regenerar audio)")
    print("  6. Continúa con fases 2, 3, 4")
    print("═"*56)
    input("\n  Presiona Enter para cerrar...")


def _contar_segmentos(ruta: str) -> int:
    patron = re.compile(r'\[\d+\.?\d*s-\d+\.?\d*s\]')
    count = 0
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            for linea in f:
                if patron.match(linea.strip()):
                    count += 1
    except Exception:
        pass
    return count


def _limpiar(texto: str) -> str:
    for c in r'\/:*?"<>|':
        texto = texto.replace(c, "_")
    return texto.strip()


# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    print("\n╔══════════════════════════════════════════════════════╗")
    print("║         ARGOSAPIENS — Transcripción de audio         ║")
    print("║            (ejecutar desde Anaconda Prompt)          ║")
    print("╚══════════════════════════════════════════════════════╝\n")

    print("  Buscando sesiones...")
    sesiones = buscar_sesiones(BASE_DIR)

    if not sesiones:
        print("  ✗ No se encontraron sesiones.")
        print("  Corre main.py primero y elige la opción [S].")
        input("\n  Presiona Enter para cerrar...")
        return

    sesion = seleccionar_sesion(sesiones)

    # Mostrar info de la sesión seleccionada
    usuario  = sesion.get("usuario", {}).get("nombre",
              sesion.get("docente", {}).get("nombre", "?"))
    modulo   = sesion.get("modulo_nombre", "")
    print(f"\n  Sesión: {usuario}")
    if modulo:
        print(f"  Módulo: {modulo}")
    print(f"  Carpeta: {os.path.normpath(sesion['_ruta_sesion'])}")

    resp = input("\n  ¿Proceder con la transcripción? (s/n): ").strip().lower()
    if resp != "s":
        print("\n  Cancelado.\n")
        return

    # Obtener ruta del video (puede preguntar al usuario si no la encuentra)
    video_path = obtener_video_path(sesion, BASE_DIR)

    if not video_path:
        print("\n  ✗ No se pudo obtener la ruta del video.")
        input("  Presiona Enter para cerrar...")
        return

    ejecutar(sesion, video_path)


if __name__ == "__main__":
    main()
```

### `web\index.html`

_Archivo muy grande (242.9 KB)_

---

Fin del snapshot. 41 archivos · 787 KB total.
