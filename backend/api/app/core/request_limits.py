from fastapi import HTTPException
from starlette.responses import JSONResponse


class RequestLimits:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        limit = 2_000_000
        path = scope["path"].rstrip("/")
        if path.endswith("/audio"):
            limit = 50_000_000 + 65536
        elif path.endswith(("/photo", "/evidence", "/autorreportes")):
            limit = 10_000_000 + 65536
        headers = dict(scope["headers"])
        length = headers.get(b"content-length", b"0")
        if not length.isdigit() or len(length) > 12 or int(length) > limit:
            return await JSONResponse({"detail": "Solicitud demasiado grande"}, status_code=413)(
                scope, receive, send
            )
        total = 0

        async def limited_receive():
            nonlocal total
            message = await receive()
            total += len(message.get("body", b""))
            if total > limit:
                raise HTTPException(413, "Solicitud demasiado grande")
            return message

        async def private_send(message):
            if message["type"] == "http.response.start":
                from starlette.datastructures import MutableHeaders

                response = MutableHeaders(scope=message)
                response["Cache-Control"] = "private, no-store"
                response["X-Content-Type-Options"] = "nosniff"
            await send(message)

        return await self.app(scope, limited_receive, private_send)
