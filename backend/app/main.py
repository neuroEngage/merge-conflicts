from fastapi import FastAPI
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine

app = FastAPI(
    title= settings.APP_NAME,
    debug= settings.APP_DEBUG
    )

@app.get("/")
def root():
    return{
        "message": "Gith Hub Data Quality Workbench API is running successfully."
    }

@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

            return {
                "status": "healthy",
                "database": "connected"}

    except Exception as error:
        return {
                "status": "unhealthy",
                "database": "disconnected",
                "error": str(error)
            }
