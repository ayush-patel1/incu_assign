"""Vercel adapter for the small assessment dataset."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import httpx
from fastapi.responses import JSONResponse
from app import create_app
from storage import request_db, database
from seed import seed


class PrivateBlob:
    def __init__(self):
        token = os.environ["BLOB_READ_WRITE_TOKEN"]
        store = token.split("_")[3].lower()
        self.url = f"https://{store}.private.blob.vercel-storage.com/eventra.db?cache=0"
        self.auth = {"Authorization": f"Bearer {token}"}

    async def read(self):
        async with httpx.AsyncClient(timeout=12) as client:
            # Capture the storage version before downloading. A concurrent
            # change after this point must invalidate our conditional write.
            metadata = await client.get(
                "https://vercel.com/api/blob?url=eventra.db",
                headers={**self.auth, "x-api-version": "13"},
            )
            if metadata.status_code == 404:
                return None, None
            metadata.raise_for_status()
            tag = metadata.json()["etag"]
            response = await client.get(self.url, headers={**self.auth, "Accept-Encoding": "identity"})
            response.raise_for_status()
            return response.content, tag

    async def save(self, data, tag):
        headers = {
            **self.auth,
            "x-api-version": "13",
            "x-vercel-blob-access": "private",
            "x-add-random-suffix": "0",
            "x-allow-overwrite": "0",
            "x-content-type": "application/octet-stream",
        }
        if tag:
            headers.update({"x-if-match": tag, "x-allow-overwrite": "1"})
        async with httpx.AsyncClient(timeout=12) as client:
            response = await client.put(
                "https://vercel.com/api/blob/?pathname=eventra.db",
                content=data,
                headers=headers,
            )
        if response.status_code in (409, 412):
            return False
        response.raise_for_status()
        return True


def hosted_app(store):
    with TemporaryDirectory() as folder:
        template = Path(folder) / "seed.db"
        app = create_app(str(template))
        with database(template, True) as db:
            seed(db)
        initial = template.read_bytes()

    @app.middleware("http")
    async def snapshot(request, call_next):
        if not request.url.path.startswith("/api/"):
            return await call_next(request)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "request.db"
            token = request_db.set(str(path))
            try:
                content, tag = await store.read()
                original = initial if content is None else content
                path.write_bytes(original)
                response = await call_next(request)
                if response.status_code < 300 and request.method in (
                    "POST",
                    "PUT",
                    "DELETE",
                ):
                    current = path.read_bytes()
                    # Publish only if another function has not changed this snapshot.
                    if current != original and not await store.save(current, tag):
                        return JSONResponse(
                            {"detail": "Inventory changed. Please retry."}, 409
                        )
                return response
            except httpx.HTTPError as exc:
                print(
                    "Storage error",
                    type(exc).__name__,
                    getattr(getattr(exc, "response", None), "status_code", None),
                )
                return JSONResponse(
                    {"detail": "Storage unavailable. Try again shortly."}, 503
                )
            finally:
                request_db.reset(token)

    return app
