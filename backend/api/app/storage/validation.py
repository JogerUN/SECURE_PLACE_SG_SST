import warnings
from contextlib import closing
from io import BytesIO
from threading import Lock

import av
from fastapi import HTTPException
from PIL import Image
from pypdfium2 import PdfDocument, PdfiumError

# All PDFium calls in this process share the same lock, including official previews.
pdfium_lock = Lock()


def validate_document(data: bytes, extension: str):
    try:
        if extension == ".pdf":
            if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
                raise ValueError
            with pdfium_lock, closing(PdfDocument(data)) as pdf:
                if not len(pdf):
                    raise ValueError
                with closing(pdf[0]) as page:
                    page.get_size()
        else:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(BytesIO(data)) as image:
                    if (
                        image.format != {".png": "PNG", ".jpg": "JPEG"}[extension]
                        or image.width * image.height > 24_000_000
                    ):
                        raise ValueError
                    image.verify()
                with Image.open(BytesIO(data)) as image:
                    image.load()
    except (
        OSError,
        SyntaxError,
        ValueError,
        PdfiumError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        raise HTTPException(415, "Contenido de documento o imagen inválido") from None


def validate_audio(data: bytes, extension: str):
    try:
        with av.open(
            BytesIO(data),
            format={".wav": "wav", ".mp3": "mp3", ".webm": "webm"}[extension],
            options={"protocol_whitelist": "pipe"},
        ) as audio:
            if not audio.streams.audio or next(audio.decode(audio=0), None) is None:
                raise ValueError
    except (ValueError, OSError, EOFError, av.FFmpegError):
        raise HTTPException(415, "El audio no puede decodificarse en el formato indicado") from None
