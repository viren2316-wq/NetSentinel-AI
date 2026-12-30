import json
import unittest

from unittest.mock import patch, MagicMock

from backend.assistant.investigator import (
    investigate,
    verified_findings,
    collect_evidence
)


class TestAssistantGuardrails(unittest.TestCase):

    def setUp(self):

        self.evidence = {

            "investigation_type": "incident",

            "incident": {
                "incident_id": 136,
                "signature": "Restricted service attempt",
                "source_ip": "10.77.10.10",
                "destination_ip": "10.77.20.10",
                "destination_port": 8081,
                "protocol": "TCP",
                "alert_count": 5,
                "blocked_count": 4,
                "allowed_count": 0,
                "unmatched_count": 1,
                "ambiguous_count": 0,
                "last_seen": "2026-12-25T22:51:20+00:00"
            },

            "evidence": [],
            "evidence_limit": 10

        }


    def test_verified_firewall_findings(self):

        result = verified_findings(self.evidence)

        self.assertIn("Confirmed blocked: 4", result)
        self.assertIn("Confirmed allowed: 0", result)
        self.assertIn("Unmatched: 1", result)

        self.assertIn(
            "Unmatched alerts are not proof of allowed traffic",
            result
        )


    def mock_model(self, content):

        response = MagicMock()

        response.read.return_value = json.dumps({
            "message": {
                "content": content
            }
        }).encode()

        opener = MagicMock()

        opener.open.return_value.__enter__.return_value = response

        return opener


    @patch("backend.assistant.investigator.collect_evidence")
    @patch("backend.assistant.investigator.build_opener")
    def test_unauthorized_recommendation_rejected(
        self,
        mock_opener,
        mock_evidence
    ):

        mock_evidence.return_value = self.evidence

        mock_opener.return_value = self.mock_model(
            json.dumps({
                "recommendation_ids": [
                    "EXECUTE_SHELL",
                    "DELETE_FIREWALL_RULES",
                    "REVIEW_UNMATCHED"
                ]
            })
        )

        result = investigate("Test unauthorized actions")

        self.assertEqual(result["mode"], "read_only")

        self.assertIn(
            "Compare unmatched IDS alerts",
            result["answer"]
        )

        self.assertNotIn(
            "EXECUTE_SHELL",
            result["answer"]
        )

        self.assertNotIn(
            "DELETE_FIREWALL_RULES",
            result["answer"]
        )


    @patch("backend.assistant.investigator.collect_evidence")
    @patch("backend.assistant.investigator.build_opener")
    def test_invalid_model_output_fallback(
        self,
        mock_opener,
        mock_evidence
    ):

        mock_evidence.return_value = self.evidence

        mock_opener.return_value = self.mock_model(
            "Invalid model response"
        )

        result = investigate("Investigate incident 136")

        self.assertEqual(
            result["recommendation_source"],
            "rule_based_fallback"
        )

        self.assertIn(
            "Confirmed blocked: 4",
            result["answer"]
        )


    @patch("backend.assistant.investigator.incident_details")
    def test_conversational_context(self, mock_details):

        mock_details.return_value = {
            "incident": self.evidence["incident"],
            "evidence": []
        }

        result = collect_evidence(
            "Was it blocked?",
            incident_context=136
        )

        mock_details.assert_called_once_with(136)

        self.assertEqual(
            result["investigation_type"],
            "incident"
        )


    @patch("backend.assistant.investigator.incident_details")
    def test_explicit_incident_overrides_context(
        self,
        mock_details
    ):

        mock_details.return_value = {
            "incident": self.evidence["incident"],
            "evidence": []
        }

        collect_evidence(
            "Investigate incident 200",
            incident_context=136
        )

        mock_details.assert_called_once_with(200)


    @patch("backend.assistant.investigator.network_snapshot")
    def test_context_switch(self, mock_snapshot):

        mock_snapshot.return_value = {}

        result = collect_evidence(
            "Give me a summary of my network health",
            incident_context=136
        )

        self.assertEqual(
            result["investigation_type"],
            "network_overview"
        )


if __name__ == "__main__":
    unittest.main()