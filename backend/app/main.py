from fastapi import FastAPI

app = FastAPI(
    title="QRShield API",
    description="QR Code Security Assesment System",
    version="1.0.0" 
)

@app.get("/")
def root():
    return{
        "message":"Welcome to QRShield API",
        "status": "online"
    }

@app.get("/health")
def health_check():
    return{
        "status": "healthy"
    }