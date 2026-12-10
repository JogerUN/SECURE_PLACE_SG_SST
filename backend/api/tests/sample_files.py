import wave
from io import BytesIO

from reportlab.pdfgen.canvas import Canvas


def wav():
    stream = BytesIO()
    with wave.open(stream, "wb") as audio:
        audio.setparams((1, 2, 8000, 0, "NONE", ""))
        audio.writeframes(bytes(1600))
    return stream.getvalue()


def pdf():
    stream = BytesIO()
    canvas = Canvas(stream)
    canvas.drawString(40, 700, "Documento de prueba")
    canvas.save()
    return stream.getvalue()
