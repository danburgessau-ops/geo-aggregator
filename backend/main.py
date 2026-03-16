import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError

from database import Base, engine
from routers import layers


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Wait for PostGIS to be ready then create tables
    for attempt in range(10):
        try:
            Base.metadata.create_all(bind=engine)
            break
        except OperationalError:
            print(f"DB not ready, retrying ({attempt + 1}/10)...")
            time.sleep(2)
    yield


app = FastAPI(title="Geo Aggregator API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.include_router(layers.router)


@app.get("/health")
def health():
    return {"status": "ok"}
