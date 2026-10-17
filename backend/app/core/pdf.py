"""Generacion de PDFs sin dependencias nativas (fpdf2).

WeasyPrint requiere GTK/Pango que en Windows no esta instalable de forma
simple y ademas puede tumbar el proceso al importarse; fpdf2 es Python
puro. Produce documentos de una pagina con titulo centrado, parrafos y
pares etiqueta/valor — suficiente para constancias, cartas y
comprobantes individuales.
"""

from __future__ import annotations

import unicodedata


def _latin1(texto: str) -> str:
    """Las fuentes core de fpdf2 usan latin-1: normaliza caracteres que
    no existen ahi (comillas tipograficas, raya larga...)."""
    texto = texto.replace("“", '"').replace("”", '"').replace("‘", "'")
    texto = texto.replace("’", "'").replace("–", "-").replace("—", "-")
    texto = texto.replace("•", "-")
    return texto.encode("latin-1", errors="replace").decode("latin-1")


def generar_pdf(
    titulo: str,
    cuerpo: str | None = None,
    campos: list[tuple[str, str]] | None = None,
    firma: str | None = "Secretaria",
) -> bytes:
    """PDF de una pagina: encabezado de la iglesia, titulo, parrafo
    opcional (cuerpo), tabla etiqueta/valor opcional y linea de firma."""
    from fpdf import FPDF  # Import diferido: modulo del router
    from fpdf.enums import XPos, YPos

    pdf = FPDF(format="letter")
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()
    pdf.set_left_margin(30)
    pdf.set_right_margin(30)

    pdf.set_font("helvetica", "B", 16)
    pdf.cell(0, 10, _latin1("IGLESIA BAUTISTA BELÉN"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "B", 13)
    pdf.cell(0, 10, _latin1(titulo.upper()), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    if cuerpo:
        pdf.set_font("helvetica", "", 12)
        pdf.multi_cell(0, 7, _latin1(cuerpo), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(4)

    if campos:
        pdf.set_font("helvetica", "", 11)
        for etiqueta, valor in campos:
            pdf.set_font("helvetica", "B", 11)
            pdf.cell(45, 7, _latin1(f"{etiqueta}:"))
            pdf.set_font("helvetica", "", 11)
            pdf.multi_cell(0, 7, _latin1(valor), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    if firma:
        pdf.set_y(-45)
        pdf.cell(0, 7, "____________________________", align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 7, _latin1(firma), align="C")

    return bytes(pdf.output())


def quitar_tildes(texto: str) -> str:
    """Utilidad para datos que deben ir sin acentos (codigos legados)."""
    return "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )
