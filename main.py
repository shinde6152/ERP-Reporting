import uvicorn
from fastapi import FastAPI
from routes.fees_report import router as fees_router
from routes.attendance_report import router as attendance_router
from routes.hostel_report import router as hostel_router
from routes.admission_report import router as admission_router
from routes.download_data import router as download_router
# from routes.crm_agents import router as crm_agents_trip_router
from routes.crm_agents import router as crm_agents_router
from routes.crm_leads import router as crm_leads_router
from fastapi.middleware.cors import CORSMiddleware
from db.connection import get_connection
from config.logging_config import logger

logger=logger(__name__)

app = FastAPI(title="Chart API for PostgreSQL Views")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(fees_router, prefix="/api")
app.include_router(admission_router, prefix="/api")
app.include_router(attendance_router, prefix="/api")
app.include_router(hostel_router, prefix="/api")
app.include_router(download_router, prefix="/api")
# app.include_router(crm_agents_trip_router, prefix="/api")
app.include_router(crm_agents_router, prefix="/api")
app.include_router(crm_leads_router, prefix="/api")

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.on_event("startup")
async def startup_event():
    try:
        conn = get_connection()
        conn.close()
        logger.info("Database connection successful.")
    except Exception as e:
        logger.error(f"Database connection failed: {e}")

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=7000, reload=True)