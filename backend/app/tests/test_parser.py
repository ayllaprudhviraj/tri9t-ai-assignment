import unittest
from unittest.mock import MagicMock, patch
from backend.app.parser.pdf_parser import PDFParser

class TestPDFParser(unittest.TestCase):
    def setUp(self):
        self.parser = PDFParser()

    def test_clean_text_line(self):
        self.assertEqual(self.parser.clean_text_line("  Hello \u2014 World  "), "Hello — World")

    def test_replace_tables_in_text(self):
        page_text = "Intro text here\nParameter Value\nMeasurement method Oscillometric\nAccuracy (pressure) \u00b13 mmHg\nOutro text here"
        tables = [
            [
                ["Parameter", "Value"],
                ["Measurement method", "Oscillometric"],
                ["Accuracy (pressure)", "\u00b13 mmHg"]
            ]
        ]
        replaced = self.parser.replace_tables_in_text(page_text, tables)
        
        self.assertIn("| Parameter | Value |", replaced)
        self.assertIn("| --- | --- |", replaced)
        self.assertIn("| Measurement method | Oscillometric |", replaced)
        self.assertNotIn("Parameter Value\nMeasurement method Oscillometric", replaced)

    def test_parse_headings_hierarchy(self):
        # We will mock the open call to return a mock pdfplumber object
        mock_page = MagicMock()
        mock_page.extract_text.return_value = (
            "CardioTrack Manual\n"
            "1. Device Overview\n"
            "Intro details here.\n"
            "1.1 Intended Use\n"
            "This is intended for home use.\n"
            "1.2 Indications\n"
            "Indications text.\n"
            "2. Physical Specifications\n"
            "2.1 General Specs\n"
            "Specs details.\n"
            "2.1.1.1 Battery Life Under Typical Use\n"
            "Battery details.\n"
            "1. Normal: systolic < 120 and diastolic < 80\n"  # This is a list item, not a section heading!
            "List text detail."
        )
        mock_page.extract_tables.return_value = []
        
        mock_pdf = MagicMock()
        mock_pdf.pages = [mock_page]
        
        with patch("pdfplumber.open") as mock_open:
            mock_open.return_value.__enter__.return_value = mock_pdf
            nodes = self.parser.parse("fake_path.pdf", "doc_123", "1.0", "ver_123")
            
            # We expect nodes for:
            # - Document Cover & Introduction (root)
            # - 1. Device Overview
            # - 1.1 Intended Use
            # - 1.2 Indications
            # - 2. Physical Specifications
            # - 2.1 General Specs
            # - 2.1.1.1 Battery Life Under Typical Use
            
            headings = [n["heading"] for n in nodes]
            self.assertIn("1. Device Overview", headings)
            self.assertIn("1.1 Intended Use", headings)
            self.assertIn("2.1.1.1 Battery Life Under Typical Use", headings)
            
            # The list item "1. Normal" should NOT be parsed as a heading, but should be part of the body of "2.1.1.1 Battery Life Under Typical Use"
            self.assertNotIn("1. Normal: systolic < 120 and diastolic < 80", headings)
            
            # Check hierarchy relations
            # Find the 1.1 node
            n_1_1 = next(n for n in nodes if n["heading"] == "1.1 Intended Use")
            n_1 = next(n for n in nodes if n["heading"] == "1. Device Overview")
            self.assertEqual(n_1_1["parent_id"], n_1["id"])
            self.assertEqual(n_1_1["path"], "/1. Device Overview/1.1 Intended Use")
            
            # Find the 2.1.1.1 node
            n_2_1_1_1 = next(n for n in nodes if n["heading"] == "2.1.1.1 Battery Life Under Typical Use")
            n_2_1 = next(n for n in nodes if n["heading"] == "2.1 General Specs")
            self.assertEqual(n_2_1_1_1["parent_id"], n_2_1["id"])
            self.assertEqual(n_2_1_1_1["path"], "/2. Physical Specifications/2.1 General Specs/2.1.1.1 Battery Life Under Typical Use")
            self.assertIn("1. Normal: systolic < 120 and diastolic < 80", n_2_1_1_1["body"])

if __name__ == "__main__":
    unittest.main()
