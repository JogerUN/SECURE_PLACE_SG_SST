"""Freeze the documented FT-SST-014 v002 layout before collecting detached signatures."""

from contextlib import closing
from datetime import datetime
from io import BytesIO
from itertools import zip_longest
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

from pypdfium2 import PdfDocument
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.domains.meetings.ai_minutes import (
    AGENDA,
    CONTROL_SECTIONS,
    FORM,
    HEADER,
    PENDING,
)
from app.storage.validation import pdfium_lock


def approved_sections(content: str) -> list[list[str]] | None:
    """Recover the ordered, human-reviewed 5B fields, leaving free-form minutes intact."""
    lines = content.splitlines()
    if lines[:2] != [HEADER, FORM]:
        return None
    sections = []
    position = 2
    try:
        for title in CONTROL_SECTIONS:
            index = lines.index(title, position)
            sections.append(lines[position:index])
            position = index + 1
    except ValueError:
        return None
    sections.append(lines[position:])
    # Unexpected introductory text belongs to the approved record; render it verbatim.
    return sections[1:] if not sections[0] and sections[1] else None


def field_rows(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        label, separator, value = line.partition(":")
        if separator:
            rows.append([label, value.strip()])
        elif rows:
            rows[-1][1] += "\n" + line
        else:
            rows.append(["", line])
    return rows


def local_time(timestamp: str) -> str:
    instant = datetime.fromisoformat(timestamp).astimezone(ZoneInfo("America/Bogota"))
    return instant.strftime("%d/%m/%Y %H:%M:%S") + " (Bogotá)"


def render_official_pdf(snapshot: dict) -> bytes:
    out = BytesIO()
    doc = SimpleDocTemplate(
        out,
        pagesize=letter,
        title="Acta de reunión del COPASST",
        leftMargin=17 * mm,
        rightMargin=17 * mm,
        topMargin=14 * mm,
        bottomMargin=18 * mm,
    )
    styles = getSampleStyleSheet()
    story = []

    def para(value, style="BodyText"):
        return Paragraph(escape(str(value)).replace("\n", "<br/>"), styles[style])

    def table(rows, widths, *, header=False):
        cells = [[para(v) for v in row] for row in rows]
        block = Table(cells, colWidths=[doc.width * w for w in widths], repeatRows=int(header), splitInRow=1)
        block.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6eef1")),
                ]
            )
        )
        story.extend([block, Spacer(1, 3 * mm)])

    table(
        [
            [
                "Secure Place",
                "Sistema de Gestión de la Seguridad y Salud en el Trabajo",
                "FT-SST-014\nVersión 002\nEmisión 12/04/2021",
            ]
        ],
        [0.22, 0.51, 0.27],
    )
    story.append(para("Acta de reunión del COPASST", "Title"))
    story.append(para("Datos generales de la reunión", "Heading2"))
    meeting = snapshot["meeting"]
    sections = approved_sections(snapshot["content"]) if snapshot["approved_revision_id"] else None
    if sections:
        table(field_rows(sections[0]), [0.34, 0.66])
    else:
        table(
            [
                ["Acta N.º institucional", "Véase el texto aprobado si consta"],
                ["Reunión", meeting["title"]],
                ["Lugar", meeting["location"]],
                ["Tipo", meeting["type"] or PENDING],
                ["Modalidad", meeting["modality"] or PENDING],
                ["Inicio programado", local_time(meeting["starts_at"])],
                ["Fin programado", local_time(meeting["ends_at"])],
                ["Inicio y cierre efectivos", "Véase el texto aprobado si consta"],
                [
                    "Quórum registrado al aprobar",
                    meeting["quorum_at_approval"] or "Sin verificación registrada",
                ],
                ["Tema", meeting["topic"]],
                ["Orden del día convocado", meeting["agenda"]],
            ],
            [0.34, 0.66],
        )

    story.append(para("Agenda establecida y asistentes", "Heading2"))
    rows = [["Agenda establecida", "Asistentes", "Cargo en el comité"]]
    if sections:
        for line in sections[1]:
            values = [v.strip() for v in line.split("|", 2)]
            rows.append(values + [""] * (3 - len(values)))
    else:
        for point, member in zip_longest(enumerate(AGENDA.values(), 1), snapshot["signers"]):
            rows.append(
                [
                    f"{point[0]}. {point[1]}" if point else "",
                    member["name"] if member else "",
                    "Véase el texto aprobado si consta" if member else "",
                ]
            )
    table(rows, [0.47, 0.30, 0.23], header=True)
    story.append(para("Desarrollo de la agenda del comité", "Heading2"))
    for line in sections[2] if sections else snapshot["content"].splitlines():
        story.append(para(line))
    if sections:
        story.append(para(CONTROL_SECTIONS[3], "Heading2"))
        story.extend(para(line) for line in sections[3])
        original_notes = [
            line
            for line in sections[4]
            if line.strip() and line not in {"Firmante | Cargo | Firma", " | ".join([PENDING] * 3)}
        ]
        if original_notes:
            story.append(para("Anotaciones de firma del texto aprobado", "Heading3"))
            story.extend(para(line) for line in original_notes)

    story.append(para("Verificación de firmas digitales", "Heading2"))
    story.append(
        para(
            f"Edición {snapshot['version']}. El comprobante del expediente contiene las firmas "
            "Ed25519 y sus fechas de registro."
        )
    )
    table(
        [["Firmante requerido según asistencia", "Cuenta", "Mecanismo"]]
        + [[s["name"], s["user_id"], "Ed25519"] for s in snapshot["signers"]],
        [0.53, 0.20, 0.27],
        header=True,
    )
    story.append(para("Control de cambios y aprobación", "Heading2"))
    controls = (
        field_rows(sections[5])
        if sections
        else [
            ["Elaboró", "Véase el texto aprobado si consta"],
            ["Revisó", "Véase el texto aprobado si consta"],
        ]
    )
    controls = [row for row in controls if row != ["Aprobó", PENDING]]
    controls.extend(
        [
            ["Aprobó en el sistema", snapshot["approver_name"]],
            ["Fecha de aprobación", local_time(snapshot["approved_at"])],
        ]
    )
    table(controls, [0.34, 0.66])

    def footer(canvas, document):
        canvas.setFont("Helvetica", 8)
        canvas.drawString(17 * mm, 10 * mm, f"FT-SST-014 v002   |   {snapshot['version']}")
        canvas.drawRightString(letter[0] - 17 * mm, 10 * mm, f"Página {document.page}")

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return out.getvalue()


# PDFium requires serial access even for independent documents within one process.


def render_page(pdf: bytes, number: int) -> tuple[bytes, int]:
    with pdfium_lock, closing(PdfDocument(pdf)) as document:
        count = len(document)
        if not 1 <= number <= count:
            raise IndexError("Página fuera del documento")
        with closing(document[number - 1]) as page, closing(page.render(scale=1.5)) as bitmap:
            out = BytesIO()
            with bitmap.to_pil() as frame:
                frame.save(out, format="PNG")
    return out.getvalue(), count
