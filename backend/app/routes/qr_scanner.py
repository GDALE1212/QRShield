from urllib.parse import urlsplit

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.services.qr_decoder import decode_qr_image
from app.services.url_analyzer import analyze_url

router = APIRouter()

MAX_IMAGE_SIZE = 5 * 1024 * 1024 # 5MB

def process_qr_content(decoded_data: str | None) -> dict:
    """
    Process decoded QR content and analyze if it is
    an HTTP or HTTPS

    """

    if not decoded_data:
        return{
            "success" : False,
            "decoded_data" : None,
            "is_url" : False,
            "analyis" : None,
            "message" : "No QR code was detected in the image.",

        }

    parsed = urlsplit(decoded_data)

    is_url = parsed.scheme.lower() in ("http", "https")

    analysis = analyze_url(decoded_data) if is_url else None

    return{
        "succes" : True,
        "decoded_data" : decoded_data, 
        "is_url" : is_url,
        "analysis" : analysis,
        "message" : (
            "QR code decoded and URL analyzed."
            if is_url
            else "QR code decoded. The content is not an HTTP or HTTPS URL."
        ),
    }

async def read_image(file: UploadFile) -> bytes:
    image_bytes = await file.read(MAX_IMAGE_SIZE + 1)

    if not image_bytes:
        raise HTTPException(
            status_code=400, 
            detail="The uploaded image is empty."
        )

    if len(image_bytes) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=413,
            detai="Image size exceeds 5 MB limit.",
        )
    
    return  image_bytes

@router.post("/scan-qr")
async def scan_qr_image(file: UploadFile = File(...)):
    """
    Accept uploaded image, decode it, and analyze url if applicable
    
    """

    image_bytes = await read_image(file)

    try:
        decoded_data = decode_qr_image(image_bytes)

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            details=str(error),
        )

    result  = process_qr_content(decoded_data)

    return result

@router.post("/scan-frame")
async def scan_camera_frame(file: UploadFile = File(...)):

    """
    Receive a individual camera frame and process
    it using the same OpenCV QR decoder.

    """

    image_bytes = await read_image(file)

    try:
        decoded_data = decode_qr_image(image_bytes)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),

        )

    return process_qr_content(decoded_data)



