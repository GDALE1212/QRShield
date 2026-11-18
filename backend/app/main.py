from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="QRShield API",
    description="QR Code Security Assesment System",
    version="1.0.0" ,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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