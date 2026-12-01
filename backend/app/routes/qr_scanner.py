from __future__ import annotations

import time

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import MAX_IMAGE_SIZE
from app.services.content_classifier import classify_content
from app.services.qr_decoder import QrDecodeResult, decode_qr_image
from app.services.url_analyzer import analyze_url

router = APIRouter()


def process_scan_result(
    decode_result: QrDecodeResult,
    filename: str | None,
    started_at: float,
) -> dict:
    content = decode_result.content.strip() if decode_result.content else None
    classification = classify_content(content)
    analysis = analyze_url(content) if classification.is_url and content else None

    if not decode_result.detected:
        message = "No QR code was detected in the image."
    elif not decode_result.decoded:
        message = decode_result.message or (
            "QR code was detected but its content could not be decoded."
        )
    elif classification.is_url:
        message = "QR code decoded and URL analyzed."
    else:
        message = "QR code decoded. The content is not an HTTP or HTTPS URL."

    return {
        "success": decode_result.decoded,
        "succes": decode_result.decoded,
        "detected": decode_result.detected,
        "decoded": decode_result.decoded,
        "decoded_data": content,
        "content": content,
        "content_type": classification.content_type,
        "is_url": classification.is_url,
        "analysis": analysis,
        "analyis": analysis,
        "engine": decode_result.engine,
        "preprocessing": decode_result.preprocessing,
        "detected_by": decode_result.detected_by,
        "corner_points": decode_result.corner_points,
        "codes_detected": decode_result.detected_count,
        "decoded_values": decode_result.decoded_values,
        "attempts": decode_result.attempts,
        "filename": filename,
        "processing_time_ms": round((time.perf_counter() - started_at) * 1000, 2),
        "message": message,
    }


async def read_image(file: UploadFile) -> bytes:
    image_bytes = await file.read(MAX_IMAGE_SIZE + 1)

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="The uploaded image is empty.",
        )

    if len(image_bytes) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image size exceeds 5 MB limit.",
        )

    return image_bytes


async def scan_uploaded_image(file: UploadFile) -> dict:
    started_at = time.perf_counter()
    image_bytes = await read_image(file)

    try:
        decode_result = decode_qr_image(image_bytes)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    return process_scan_result(decode_result, file.filename, started_at)


@router.post("/scan-qr")
async def scan_qr_image(file: UploadFile = File(...)):
    return await scan_uploaded_image(file)


@router.post("/scan-frame")
async def scan_camera_frame(file: UploadFile = File(...)):
    return await scan_uploaded_image(file)
