from __future__ import annotations

import unittest

from app.config import RiskConfig
from app.services.content_classifier import classify_content
from app.services.url_analyzer import analyze_url


class TestUrlAnalyzer(unittest.TestCase):
    def test_plain_https_url_is_low_risk(self) -> None:
        analysis = analyze_url("https://example.com")

        self.assertEqual(analysis["status"], "no_known_threat_detected")
        self.assertEqual(analysis["risk_level"], "low")
        self.assertEqual(analysis["risk_score"], 0)
        self.assertEqual(analysis["findings"], [])

    def test_http_is_not_automatically_malicious(self) -> None:
        analysis = analyze_url("http://example.com")

        self.assertEqual(analysis["status"], "no_known_threat_detected")
        self.assertEqual(analysis["risk_score"], 5)
        self.assertEqual(analysis["risk_level"], "low")
        self.assertIn(
            "unencrypted_connection",
            [finding["rule"] for finding in analysis["findings"]],
        )

    def test_ip_url_with_keywords_is_high_risk(self) -> None:
        analysis = analyze_url("http://192.168.1.10/verify")

        self.assertEqual(analysis["status"], "potentially_malicious")
        self.assertEqual(analysis["risk_level"], "high")
        self.assertGreaterEqual(analysis["risk_score"], 50)
        rules = [finding["rule"] for finding in analysis["findings"]]
        self.assertIn("ip_based_url", rules)
        self.assertIn("suspicious_keywords", rules)

    def test_shortener_is_medium_risk(self) -> None:
        analysis = analyze_url("https://bit.ly/abc123")

        self.assertEqual(analysis["status"], "suspicious")
        self.assertEqual(analysis["risk_level"], "medium")
        self.assertIn(
            "known_url_shortener",
            [finding["rule"] for finding in analysis["findings"]],
        )

    def test_repeated_keywords_produce_one_finding(self) -> None:
        analysis = analyze_url("https://example.com/login?next=verify")

        keyword_findings = [
            finding
            for finding in analysis["findings"]
            if finding["rule"] == "suspicious_keywords"
        ]
        self.assertEqual(len(keyword_findings), 1)
        self.assertEqual(
            set(keyword_findings[0]["matched_keywords"]),
            {"login", "verify"},
        )

    def test_invalid_url_is_inconclusive(self) -> None:
        analysis = analyze_url("not a url")

        self.assertEqual(analysis["status"], "inconclusive")
        self.assertEqual(analysis["risk_score"], 0)
        self.assertEqual(analysis["findings"], [])

    def test_non_url_content_is_classified_without_url_analysis(self) -> None:
        classification = classify_content("QRShield offline payload")

        self.assertEqual(classification.content_type, "text")
        self.assertFalse(classification.is_url)
        self.assertIsNone(classification.normalized_url)

    def test_config_override_changes_weights(self) -> None:
        config = RiskConfig(weights={}, low_risk_max=24, medium_risk_max=49)

        analysis = analyze_url("http://192.168.1.10/verify", config)

        self.assertEqual(analysis["risk_score"], 0)
        self.assertEqual(analysis["status"], "no_known_threat_detected")


if __name__ == "__main__":
    unittest.main()
