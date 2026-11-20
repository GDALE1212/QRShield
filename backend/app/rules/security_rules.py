
import ipaddress
import re
from urllib.parse import urlsplit


SUSPICIOUS_KEYWORDS = [
    "login",
    "verify",
    "account",
    "password",
    "banking",
    "secure",
    "update",
    "signin",
    "wallet",
    "payment",
]


def analyze_url_rules(url: str) -> list[dict]:
    findings = []

    parsed = urlsplit(url)
    hostname = parsed.hostname or ""
    full_url = url.lower()

    # Rule 1: Excessive URL length
    if len(url) > 120:
        findings.append({
            "rule": "excessive_url_length",
            "severity": "low",
            "description": "The URL is unusually long.",
            "score": 1,
        })

    # Rule 2: IP address instead of domain
    try:
        ipaddress.ip_address(hostname)
        findings.append({
            "rule": "ip_based_url",
            "severity": "high",
            "description": "The URL uses an IP address instead of a domain.",
            "score": 3,
        })
    except ValueError:
        pass

    # Rule 3: Suspicious keywords
    matched_keywords = [
        word for word in SUSPICIOUS_KEYWORDS
        if re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", full_url)
    ]

    if matched_keywords:
        findings.append({
            "rule": "suspicious_keywords",
            "severity": "medium",
            "description": "The URL contains potentially suspicious keywords.",
            "matched_keywords": matched_keywords,
            "score": 2,
        })

    # Rule 4: Excessive subdomains
    hostname_parts = hostname.split(".")

    if len(hostname_parts) > 4:
        findings.append({
            "rule": "excessive_subdomains",
            "severity": "medium",
            "description": "The hostname contains an unusually large number of labels.",
            "score": 1,
        })

    # Rule 5: URL credentials
    if parsed.username is not None or parsed.password is not None:
        findings.append({
            "rule": "embedded_credentials",
            "severity": "high",
            "description": "The URL contains embedded user credentials.",
            "score": 3,
        })

    # Rule 6: Unusual percent encoding
    encoded_parts = re.findall(r"%[0-9a-fA-F]{2}", url)

    if len(encoded_parts) > 3:
        findings.append({
            "rule": "excessive_encoding",
            "severity": "medium",
            "description": "The URL contains unusually extensive percent encoding.",
            "score": 1,
        })

    # Rule 7: Non-HTTPS connection
    if parsed.scheme == "http":
        findings.append({
            "rule": "unencrypted_connection",
            "severity": "low",
            "description": "The URL uses HTTP instead of HTTPS.",
            "score": 1,
        })

    return findings
