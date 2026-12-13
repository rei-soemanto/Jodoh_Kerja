from fastapi import FastAPI

from app.routes import health

app = FastAPI(title="Jodoh Kerja API")
app.include_router(health.router)
