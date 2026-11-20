
from urllib.parse import urlsplit

from app.rules.security_rules import analyze_url_rules


def analyze_url(url: str) -> dict:
    url = url.strip()

    # Basic URL validation
    try:
        parsed = urlsplit(url)

        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or any(char.isspace() for char in url)
        ):
            raise ValueError("Invalid URL")

        hostname = parsed.hostname

        # Accessing port also validates malformed port values.
        _ = parsed.port

        if (
            hostname.startswith(".")
            or hostname.endswith(".")
            or ".." in hostname
        ):
            raise ValueError("Invalid hostname")

    except ValueError:
        return {
            "status": "inconclusive",
            "risk_score": 0,
            "findings": [],
            "message": "The submitted URL is invalid or could not be analyzed.",
        }

    findings = analyze_url_rules(url)

    score = sum(item["score"] for item in findings)

    if score >= 5:
        status = "potentially_malicious"
        message = "Multiple high-risk indicators were detected."

    elif score >= 2:
        status = "suspicious"
        message = "Potentially suspicious URL characteristics were detected."

    else:
        status = "no_known_threat_detected"
        message = "No significant suspicious indicators were detected by the current rules."

    return {
        "status": status,
        "risk_score": score,
        "findings": findings,
        "message": message,
    }
