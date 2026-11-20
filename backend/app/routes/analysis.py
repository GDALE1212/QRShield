
from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.url_analyzer import analyze_url

router = APIRouter()


class URLRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


@router.post("/analyze-url")
async def analyze_submitted_url(request: URLRequest):
    return analyze_url(request.url)
