from __future__ import annotations

from urllib.parse import urlsplit

from app.config import RISK_CONFIG, RiskConfig
from app.rules.security_rules import analyze_url_rules


INVALID_ANALYSIS = {
    "status": "inconclusive",
    "risk_score": 0,
    "risk_level": "inconclusive",
    "findings": [],
    "message": "The submitted URL is invalid or could not be analyzed.",
    "recommended_action": "Verify the QR source before opening any link.",
    "normalized_url": None,
}


def _validate_url(url: str) -> str | None:
    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname

        if (
            parsed.scheme.lower() not in ("http", "https")
            or not hostname
            or any(char.isspace() for char in url)
        ):
            return None

        _ = parsed.port

        if (
            hostname.startswith(".")
            or hostname.endswith(".")
            or ".." in hostname
        ):
            return None

    except ValueError:
        return None

    return url


def _dedupe_findings(findings: list[dict]) -> list[dict]:
    seen: set[str] = set()
    unique: list[dict] = []

    for finding in findings:
        rule = finding.get("rule")
        if rule in seen:
            continue
        seen.add(rule)
        unique.append(finding)

    return unique


def analyze_url(url: str, config: RiskConfig = RISK_CONFIG) -> dict:
    normalized_url = _validate_url(url.strip())

    if normalized_url is None:
        return dict(INVALID_ANALYSIS)

    findings = _dedupe_findings(analyze_url_rules(normalized_url, config))
    score = min(100, sum(int(item["score"]) for item in findings))

    if score <= config.low_risk_max:
        status = "no_known_threat_detected"
        risk_level = "low"
        message = (
            "No significant suspicious indicators were detected by the current rules."
        )
        recommended_action = (
            "You may open the link, but verify the source before entering any "
            "sensitive information."
        )
    elif score <= config.medium_risk_max:
        status = "suspicious"
        risk_level = "medium"
        message = (
            "Some heuristic indicators were detected. This is not a confirmed "
            "maliciousness verdict."
        )
        recommended_action = (
            "Inspect the destination carefully. Do not enter credentials or payment "
            "details unless you trust the source."
        )
    else:
        status = "potentially_malicious"
        risk_level = "high"
        message = (
            "Multiple heuristic indicators were detected. This is not a confirmed "
            "maliciousness verdict."
        )
        recommended_action = (
            "Do not open the link or provide sensitive information. Verify it through "
            "a trusted channel first."
        )

    return {
        "status": status,
        "risk_score": score,
        "risk_level": risk_level,
        "findings": findings,
        "message": message,
        "recommended_action": recommended_action,
        "normalized_url": normalized_url,
    }
