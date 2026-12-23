"""Contrato de transporte do PDF, sem dependência de um container na CI."""

from base64 import b64decode
from email import policy
from email.parser import BytesParser
from io import BytesIO
from unittest.mock import patch

from django.core.files.base import ContentFile
from django.template.loader import render_to_string
from django.test import SimpleTestCase, override_settings
from PIL import Image

from vettryx_ui_core.models import BrandTheme
from vettryx_ui_core.pdf import GotenbergPDFService, _logo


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
        self.assertNotIn("fonts.googleapis.com", request.data.decode())
        self.assertIn("background: #ffffff !important", assets["pdf.css"])
        for name in ("header.html", "footer.html"):
            self.assertIn("background: transparent !important", assets[name])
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

    def test_logo(self):
        buffer = BytesIO()
        Image.new("RGBA", (800, 300), (0, 0, 0, 100)).save(buffer, "PNG")
        theme = BrandTheme(logo_light="logo.png")
        with patch.object(
            theme.logo_light.storage, "open", return_value=ContentFile(buffer.getvalue())
        ):
            data = _logo(theme)
        with Image.open(BytesIO(b64decode(data.split(",")[1]))) as logo:
            self.assertEqual(logo.size, (400, 150))
            self.assertEqual(logo.getpixel((0, 0))[3], 100)

    def test_viewer(self):
        html = render_to_string(
            "vettryx_ui/pdf/viewer.html",
            {
                "document_title": "Pedido 123",
                "back_url": "/pedidos/",
                "download_url": "/baixar/",
                "pdf_url": "/pdf/",
            },
        )
        self.assertIn('<a href="/pedidos/">← Voltar</a>', html)
        self.assertIn('<a href="/baixar/" download>Baixar PDF</a>', html)
        self.assertIn('<iframe src="/pdf/" title="Pedido 123">', html)
