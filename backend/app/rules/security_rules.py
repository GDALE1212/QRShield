from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit

from app.config import (
    KNOWN_SHORTENER_DOMAINS,
    RISK_CONFIG,
    SUSPICIOUS_TLDS,
    RiskConfig,
)
from app.services.content_classifier import classify_content


SUSPICIOUS_KEYWORDS = (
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
    "confirm",
    "invoice",
    "auth",
    "claim",
    "bonus",
)


def _add_finding(
    findings: list[dict],
    rule: str,
    severity: str,
    description: str,
    config: RiskConfig,
    **extra: object,
) -> None:
    if any(item["rule"] == rule for item in findings):
        return

    finding = {
        "rule": rule,
        "severity": severity,
        "description": description,
        "score": config.weights.get(rule, 0),
    }
    finding.update(extra)
    findings.append(finding)


def _is_shortener(hostname: str) -> bool:
    return any(
        hostname == domain or hostname.endswith(f".{domain}")
        for domain in KNOWN_SHORTENER_DOMAINS
    )


def _has_suspicious_domain_structure(labels: list[str]) -> bool:
    return any(
        label.startswith("xn--") or label.count("-") >= 3 or label[0] == "-"
        for label in labels
        if label
    )


def _has_misleading_structure(parsed: object) -> bool:
    path = getattr(parsed, "path", "") or ""
    query = getattr(parsed, "query", "") or ""
    combined = f"{path}?{query}".lower()

    return (
        "http://" in combined
        or "https://" in combined
        or "www." in combined
        or "%2f%2f" in combined
        or "@" in path
    )


def analyze_url_rules(url: str, config: RiskConfig = RISK_CONFIG) -> list[dict]:
    findings: list[dict] = []
    classification = classify_content(url)

    if not classification.is_url or not classification.normalized_url:
        return findings

    parsed = urlsplit(classification.normalized_url)
    hostname = (parsed.hostname or "").lower().rstrip(".")
    full_url = classification.normalized_url.lower()
    labels = [label for label in hostname.split(".") if label]

    if len(classification.normalized_url) > 120:
        _add_finding(
            findings,
            "excessive_url_length",
            "low",
            "The URL is unusually long.",
            config,
        )

    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        _add_finding(
            findings,
            "ip_based_url",
            "high",
            "The URL uses an IP address instead of a domain.",
            config,
        )

    matched_keywords = [
        word
        for word in SUSPICIOUS_KEYWORDS
        if re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", full_url)
    ]
    if matched_keywords:
        _add_finding(
            findings,
            "suspicious_keywords",
            "medium",
            "The URL contains potentially suspicious keywords.",
            config,
            matched_keywords=matched_keywords,
        )

    if len(labels) > 4:
        _add_finding(
            findings,
            "excessive_subdomains",
            "medium",
            "The hostname contains an unusually large number of labels.",
            config,
        )

    if parsed.username is not None or parsed.password is not None:
        _add_finding(
            findings,
            "embedded_credentials",
            "high",
            "The URL contains embedded user credentials.",
            config,
        )

    if len(re.findall(r"%[0-9a-fA-F]{2}", url)) > 3:
        _add_finding(
            findings,
            "excessive_encoding",
            "medium",
            "The URL contains unusually extensive percent encoding.",
            config,
        )

    if parsed.scheme.lower() == "http":
        _add_finding(
            findings,
            "unencrypted_connection",
            "low",
            "The URL uses HTTP; transport is not encrypted.",
            config,
        )

    if _is_shortener(hostname):
        _add_finding(
            findings,
            "known_url_shortener",
            "medium",
            "The URL uses a known link-shortening service, which hides the final destination.",
            config,
        )

    if labels and labels[-1] in SUSPICIOUS_TLDS:
        _add_finding(
            findings,
            "suspicious_tld",
            "medium",
            "The URL uses a top-level domain that is common in abusive URLs.",
            config,
        )

    if _has_suspicious_domain_structure(labels):
        _add_finding(
            findings,
            "suspicious_domain_structure",
            "medium",
            "The hostname contains unusual hyphenation or encoded labels.",
            config,
        )

    if _has_misleading_structure(parsed):
        _add_finding(
            findings,
            "misleading_url_structure",
            "medium",
            "The URL path or query contains another URL-like destination.",
            config,
        )

    if re.search(r"%25[0-9a-fA-F]{2}", url):
        _add_finding(
            findings,
            "double_encoding",
            "medium",
            "The URL contains double-encoded characters.",
            config,
        )

    return findings
