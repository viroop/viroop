import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import generate_readme_art as art


class ToolbeltLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = ET.fromstring(art.toolbelt())
        cls.labels = {
            node.text: node
            for node in root.findall("{http://www.w3.org/2000/svg}text")
            if node.get("text-anchor") == "middle"
        }

    def test_short_chips_share_rows(self):
        for labels in (("GenAI", "RAG", "MCP"), ("SAP", "OCR"), ("Python", "Jenkins")):
            with self.subTest(labels=labels):
                self.assertEqual(len({self.labels[label].get("y") for label in labels}), 1)

    def test_cloud_services_have_separate_chips(self):
        for label in ("AWS", "Lambda", "S3", "ECR", "SQS", "SNS", "EC2", "VPC"):
            self.assertIn(label, self.labels)
        self.assertNotIn("Gemini", self.labels)
        self.assertNotIn("CloudWatch", self.labels)

    def test_cloud_platforms_are_grouped_before_services(self):
        labels = list(self.labels)
        start = labels.index("AWS")
        self.assertEqual(labels[start:start + 3], ["AWS", "Azure", "Google Cloud"])
        self.assertEqual(self.labels["AWS"].get("y"), self.labels["Azure"].get("y"))
        self.assertGreater(float(self.labels["Docker"].get("x")), float(self.labels["Google Cloud"].get("x")))


if __name__ == "__main__":
    unittest.main()
