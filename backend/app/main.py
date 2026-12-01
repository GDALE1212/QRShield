from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import CORS_ORIGINS
from app.routes.analysis import router as analysis_router
from app.routes.qr_scanner import router as qr_scanner_router

app = FastAPI(
    title="QRShield API",
    description="QR Code Security Assessment System",
    version="1.0.0" ,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    analysis_router,
    prefix="/api",
    tags=["URL Analysis"],
)

app.include_router(
    qr_scanner_router,
    prefix="/api",
    tags=["QR Scanning"],
)

@app.get("/")
def root():
    return{
        "message":"QRShield API is running",
        "status": "online"
    }

@app.get("/health")
def health_check():
    return{
        "status": "healthy"
    }