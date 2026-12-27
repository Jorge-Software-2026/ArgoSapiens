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
