from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_employee_pdf(profile: dict) -> bytes:
    """Render only the employee profile fields defined by Hito 2."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm
    )
    base = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ProfileTitle", parent=base["Title"], alignment=TA_LEFT, fontName="Helvetica-Bold"
    )
    heading_style = ParagraphStyle(
        "BlockHeading",
        parent=base["Heading2"],
        textColor=colors.HexColor("#174A62"),
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle("BlockBody", parent=base["BodyText"], leading=14, wordWrap="CJK")
    story = [Paragraph("Ficha técnica del empleado", title_style), Spacer(1, 5 * mm)]

    def safe(value):
        if value is None or value == "":
            return "—"
        if isinstance(value, dict):
            value = (
                ", ".join(
                    f"{key.replace('_', ' ')}: {item}"
                    for key, item in value.items()
                    if item not in (None, "")
                )
                or "—"
            )
        return escape(str(value))

    def add_block(title: str, pairs: list[tuple[str, object]]):
        story.append(Paragraph(escape(title), heading_style))
        if not pairs:
            pairs = [("Información", "Sin información registrada")]
        rows = [
            [Paragraph(f"<b>{escape(label)}</b>", body_style), Paragraph(safe(value), body_style)]
            for label, value in pairs
        ]
        table = Table(rows, colWidths=[52 * mm, 112 * mm], hAlign="LEFT")
        table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(table)

    add_block(
        "Identificación",
        [
            ("ID empleado", profile["id_empleado"]),
            ("Nombres", profile["nombres"]),
            ("Apellidos", profile["apellidos"]),
            ("Cédula", profile.get("cedula")),
            ("Cargo", profile.get("cargo")),
            ("Correo", profile["correo"]),
            ("Rol", profile["rol"]),
        ],
    )
    add_block("1. Datos sociodemográficos", list((profile.get("datos_sociodemograficos") or {}).items()))
    add_block("2. Salud ocupacional", list((profile.get("datos_salud") or {}).items()))
    add_block("3. Contrato y modalidad", list((profile.get("contrato_modalidad") or {}).items()))
    add_block("4. Afiliación ARL", list((profile.get("arl_info") or {}).items()))

    training_pairs: list[tuple[str, object]] = []
    for index, training in enumerate(profile.get("capacitaciones_registradas", []), start=1):
        training_pairs.extend(
            [
                (f"Capacitación {index}", training.get("title")),
                ("Tema / instructor", f"{training.get('topic', '—')} / {training.get('instructor', '—')}"),
                ("Inicio / fin", f"{training.get('starts_at', '—')} / {training.get('ends_at', '—')}"),
                (
                    "Estado / asistencia",
                    f"{training.get('status', '—')} / {'Sí' if training.get('attended') else 'No'}",
                ),
            ]
        )
    add_block("5. Capacitaciones registradas", training_pairs)
    add_block("6. Batería de riesgo psicosocial", list((profile.get("datos_psicosociales") or {}).items()))
    doc.build(story)
    return buffer.getvalue()
