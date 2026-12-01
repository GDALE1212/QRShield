from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping


DEFAULT_RISK_WEIGHTS: dict[str, int] = {
    "excessive_url_length": 10,
    "ip_based_url": 45,
    "suspicious_keywords": 25,
    "excessive_subdomains": 25,
    "embedded_credentials": 45,
    "excessive_encoding": 15,
    "unencrypted_connection": 5,
    "known_url_shortener": 25,
    "suspicious_tld": 25,
    "suspicious_domain_structure": 25,
    "misleading_url_structure": 25,
    "double_encoding": 20,
}

KNOWN_SHORTENER_DOMAINS = frozenset(
    {
        "bit.ly",
        "tinyurl.com",
        "t.co",
        "goo.gl",
        "is.gd",
        "ow.ly",
        "buff.ly",
        "rebrand.ly",
        "cutt.ly",
        "shorturl.at",
        "lnkd.in",
        "tiny.cc",
        "rb.gy",
        "s.id",
        "clck.ru",
        "shorte.st",
        "adf.ly",
    }
)

SUSPICIOUS_TLDS = frozenset(
    {
        "tk",
        "ml",
        "ga",
        "cf",
        "gq",
        "top",
        "xyz",
        "click",
        "country",
        "stream",
        "download",
        "loan",
        "work",
        "party",
        "gdn",
        "win",
        "review",
        "trade",
        "racing",
    }
)

DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://[::1]:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://[::1]:4173",
)


def _env_origins(name: str, defaults: tuple[str, ...]) -> list[str]:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return list(defaults)

    return [origin.strip() for origin in raw.split(",") if origin.strip()]


CORS_ORIGINS = _env_origins("QRSHIELD_CORS_ORIGINS", DEFAULT_CORS_ORIGINS)


def _env_int(name: str, default: int, minimum: int, maximum: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default

    try:
        value = int(raw)
    except ValueError:
        return default

    return min(max(value, minimum), maximum)


def _env_float(name: str, default: float, minimum: float, maximum: float) -> float:
    raw = os.getenv(name)
    if raw is None:
        return default

    try:
        value = float(raw)
    except ValueError:
        return default

    return min(max(value, minimum), maximum)


@dataclass(frozen=True)
class RiskConfig:
    weights: Mapping[str, int]
    low_risk_max: int
    medium_risk_max: int

    @classmethod
    def from_env(cls) -> RiskConfig:
        weights = dict(DEFAULT_RISK_WEIGHTS)

        for rule, default in DEFAULT_RISK_WEIGHTS.items():
            env_name = f"QRSHIELD_WEIGHT_{rule.upper()}"
            weights[rule] = _env_int(env_name, default, 0, 100)

        low_risk_max = _env_int("QRSHIELD_LOW_RISK_MAX", 24, 0, 100)
        medium_risk_max = _env_int("QRSHIELD_MEDIUM_RISK_MAX", 49, 0, 100)

        if medium_risk_max <= low_risk_max:
            medium_risk_max = min(100, low_risk_max + 1)

        return cls(
            weights=weights,
            low_risk_max=low_risk_max,
            medium_risk_max=medium_risk_max,
        )


@dataclass(frozen=True)
class CvConfig:
    clahe_clip_limit: float
    clahe_tile_grid: tuple[int, int]
    gaussian_kernel: tuple[int, int]
    max_image_size: int

    @classmethod
    def from_env(cls) -> CvConfig:
        kernel = _env_int("QRSHIELD_GAUSSIAN_KERNEL", 3, 3, 31)
        if kernel % 2 == 0:
            kernel += 1

        return cls(
            clahe_clip_limit=_env_float("QRSHIELD_CLAHE_CLIP_LIMIT", 2.0, 0.5, 10.0),
            clahe_tile_grid=(
                _env_int("QRSHIELD_CLAHE_TILE_ROWS", 8, 1, 64),
                _env_int("QRSHIELD_CLAHE_TILE_COLS", 8, 1, 64),
            ),
            gaussian_kernel=(kernel, kernel),
            max_image_size=_env_int(
                "QRSHIELD_MAX_IMAGE_SIZE_BYTES",
                5 * 1024 * 1024,
                1024,
                100 * 1024 * 1024,
            ),
        )


CV_CONFIG = CvConfig.from_env()
RISK_CONFIG = RiskConfig.from_env()
MAX_IMAGE_SIZE = CV_CONFIG.max_image_size
