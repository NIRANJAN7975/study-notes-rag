import io
import json
import unittest
from unittest.mock import patch

from rag import MODEL, NO_ANSWER, answer, extract, local_generate, retrieve


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.notes = extract("biology.txt", b"Photosynthesis uses light to convert carbon dioxide and water into sugars.")
        self.notes += extract("history.md", b"Printing presses spread books and newspapers.")

    def test_find_relevant_evidence(self):
        self.assertEqual(retrieve("How does photosynthesis use light?", self.notes)[0].filename, "biology.txt")

    def test_missing_evidence_skips_generator(self):
        text, sources, mode = answer("Quasars?", self.notes, lambda *_: self.fail("Model called"))
        self.assertEqual((text, sources, mode), (NO_ANSWER, [], "insufficient"))

    def test_valid_citations(self):
        reply, sources, mode = answer("Photosynthesis?", self.notes, lambda *_: {"answer": "It uses light.", "citations": [1]})
        self.assertEqual((reply, mode), ("It uses light.", "generated"))
        self.assertEqual(sources[0][1].filename, "biology.txt")

    def test_invalid_citations_fall_back(self):
        reply, _, mode = answer("Photosynthesis?", self.notes, lambda *_: {"answer": "Made up", "citations": [99]})
        self.assertEqual(mode, "excerpts")
        self.assertNotIn("Made up", reply)

    def test_unavailable_model_shows_excerpts(self):
        def unavailable(*_):
            raise ConnectionRefusedError()
        self.assertEqual(answer("Photosynthesis?", self.notes, unavailable)[2], "excerpts")

    def test_ollama_http_contract(self):
        payload_reply = {"answer": "Light is used.", "citations": [1]}
        with patch("rag.http.client.HTTPConnection") as factory:
            conn = factory.return_value
            response = conn.getresponse.return_value
            response.status = 200
            response.read.return_value = json.dumps({"message": {"content": json.dumps(payload_reply)}}).encode()
            self.assertEqual(local_generate("Photosynthesis?", self.notes[:1]), payload_reply)
            factory.assert_called_once_with("127.0.0.1", 11434, timeout=90)
            method, route, body, _ = conn.request.call_args.args
            self.assertEqual((method, route), ("POST", "/api/chat"))
            payload = json.loads(body)
            self.assertEqual(payload["model"], MODEL)
            self.assertFalse(payload["think"])
            self.assertIn(self.notes[0].text, payload["messages"][1]["content"])
            conn.close.assert_called_once()

    def test_pdf_extracts_real_text_with_page_reference(self):
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
        writer = PdfWriter()
        page = writer.add_blank_page(width=200, height=200)
        names = lambda **kwargs: DictionaryObject({NameObject("/" + k): v for k, v in kwargs.items()})
        font = names(Type=NameObject("/Font"), Subtype=NameObject("/Type1"), BaseFont=NameObject("/Helvetica"))
        page[NameObject("/Resources")] = names(Font=names(F1=font))
        stream = DecodedStreamObject()
        stream.set_data(b"BT /F1 12 Tf 10 150 Td (Photosynthesis uses light.) Tj ET")
        page[NameObject("/Contents")] = stream
        output = io.BytesIO()
        writer.write(output)
        passage = extract("lecture.pdf", output.getvalue())[0]
        self.assertIn("Photosynthesis uses light.", passage.text)
        self.assertTrue(passage.location.startswith("Page 1"))

    def test_pdf_rejects_blank_page(self):
        from pypdf import PdfWriter
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        stream = io.BytesIO()
        writer.write(stream)
        with self.assertRaisesRegex(ValueError, "OCR"):
            extract("empty.pdf", stream.getvalue())

    def test_docx_and_csv(self):
        from docx import Document
        doc = Document()
        doc.add_paragraph("Gravity attracts objects with mass.")
        doc.add_table(rows=1, cols=1).cell(0, 0).text = "mass"
        stream = io.BytesIO()
        doc.save(stream)
        self.assertEqual(len(extract("physics.docx", stream.getvalue())), 2)
        self.assertIn("score", extract("results.csv", b"name,score\nAda,95")[0].text)

    def test_doc_converter_missing(self):
        with patch("rag.shutil.which", return_value=None):
            with self.assertRaisesRegex(ValueError, "Antiword"):
                extract("old.doc", b"placeholder")

    def test_model_configuration(self):
        self.assertEqual(MODEL, "qwen3:1.7b")


if __name__ == "__main__":
    unittest.main()
