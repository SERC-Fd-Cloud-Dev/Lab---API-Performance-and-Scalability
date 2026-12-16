"""HTTP routes for the inventory and report lab."""
from contextlib import asynccontextmanager
import os
import socket

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse

from app import broker
from app.cache import SharedCache, store
from app.database import pool, read_stock, StockUnavailable
from app.inventory import lookup

mode = os.getenv("CACHE_MODE", "off")
cache = SharedCache() if mode == "on" else None


@asynccontextmanager
async def lifespan(app):
    pool.open()
    try:
        yield
    finally:
        pool.close()
        store.close()


app = FastAPI(lifespan=lifespan)


@app.exception_handler(StockUnavailable)
async def database_error(request, exception):
    return JSONResponse(status_code=503, content={"detail": "Stock database unavailable"})


@app.get("/health")
def health():
    # A useful read needs the seed. Cache and messaging are optional.
    if read_stock(7) != {"id": 7, "name": "Kit 007", "stock": 17}:
        raise HTTPException(503, "Seed check failed")
    return {"ready": True, "cache": mode}


@app.get("/instance")
def instance():
    return {"instance": socket.gethostname()}


@app.get("/equipment/{id}")
def equipment(id: int, response: Response):
    if not 1 <= id <= 100:
        raise HTTPException(404, "Unknown item")
    item, path = lookup(id, read_stock, cache)
    if item is None:
        raise HTTPException(404, "Unknown item")
    response.headers["X-Lab-Path"] = path
    response.headers["X-Lab-Instance"] = socket.gethostname()
    return item


@app.post("/reports", status_code=202)
def reports():
    try:
        job_id = broker.publish("report")
    except broker.DELIVERY_ERRORS as exc:
        raise HTTPException(503, "No broker confirmation. Check before repeating.") from exc
    return {"job_id": job_id, "status": "accepted"}
