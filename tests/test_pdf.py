"""Contrato de transporte do PDF, sem dependência de um container na CI."""

from email import policy
from email.parser import BytesParser
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from vettryx_ui_core.models import BrandTheme
from vettryx_ui_core.pdf import GotenbergPDFService


@override_settings(GOTENBERG_URL="http://gotenberg:3000/")
class PDFTests(SimpleTestCase):
    @patch("vettryx_ui_core.pdf.urlopen")
    def test_pdf_multipart(self, send):
        send.return_value.__enter__.return_value.read.return_value = b"%PDF-1.7"
        theme = BrandTheme(name="Loja & Cia")
        context = {
            "brand_theme": theme,
            "document_title": "Pedido 123",
            "brand_contacts": "vendas@example.org",
            "brand_socials": "@loja",
        }
        for download, disposition in ((False, "inline"), (True, "attachment")):
            response = GotenbergPDFService.render(
                "vettryx_ui/pdf/base.html",
                context=context,
                filename="pedido.pdf",
                download=download,
            )
            self.assertEqual(response["Content-Type"], "application/pdf")
            self.assertEqual(
                response["Content-Disposition"], f'{disposition}; filename="pedido.pdf"'
            )
            self.assertEqual(response.content, b"%PDF-1.7")

        request = send.call_args.args[0]
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.full_url, "http://gotenberg:3000/forms/chromium/convert/html")
        header = f"Content-Type: {request.get_header('Content-type')}\r\n\r\n"
        message = BytesParser(policy=policy.default).parsebytes(header.encode() + request.data)
        assets = {
            part.get_filename(): part.get_content()
            for part in message.iter_parts()
            if part.get_filename()
        }
        for name in ("tokens.css", "theme.css", "pdf.css"):
            self.assertIn(f'href="{name}"', assets["index.html"])
            self.assertTrue(assets[name])
        self.assertEqual(assets["theme.css"], theme.to_css())
        self.assertIn("Loja &amp; Cia", assets["header.html"])
        self.assertIn("Pedido 123", assets["header.html"])
        for text in ("vendas@example.org", "@loja", "pageNumber", "totalPages"):
            self.assertIn(text, assets["footer.html"])

    @patch("vettryx_ui_core.pdf.urlopen")
    def test_invalid_pdf(self, send):
        send.return_value.__enter__.return_value.read.return_value = b"error"
        with self.assertRaisesMessage(ValueError, "Gotenberg"):
            GotenbergPDFService.render(
                "vettryx_ui/pdf/base.html", context={"brand_theme": BrandTheme()}
            )
