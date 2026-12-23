"""Conversão de templates Django em PDF A4 pelo Gotenberg."""

from base64 import b64encode
from importlib.resources import files
from io import BytesIO
from mimetypes import guess_type
from urllib.request import Request, urlopen
from uuid import uuid4

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.template.loader import render_to_string
from django.utils.http import content_disposition_header
from PIL import Image, UnidentifiedImageError

from .models import BrandTheme, resolve_brand_theme

_CSS = files("vettryx_ui_core").joinpath("static", "vettryx_ui", "css")


def _logo(theme: BrandTheme) -> str:
    logo = theme.logo_light or theme.logo_dark
    if not logo:
        return ""
    mime = guess_type(logo.name)[0] or "image/png"
    with logo.storage.open(logo.name, "rb") as image:
        content = image.read()
    try:
        with Image.open(BytesIO(content)) as source:
            if source.width > 400:
                height = max(1, round(source.height * 400 / source.width))
                resized = source.convert("RGBA").resize((400, height), Image.Resampling.LANCZOS)
                output = BytesIO()
                resized.save(output, format="PNG")
                content, mime = output.getvalue(), "image/png"
    except UnidentifiedImageError:
        # Preserva formatos vetoriais como SVG.
        pass
    return f"data:{mime};base64,{b64encode(content).decode('ascii')}"


def _convert(assets: dict[str, str]) -> bytes:
    boundary = uuid4().hex
    fields = {
        "preferCssPageSize": "true",
        "printBackground": "true",
        "paperWidth": "8.27",
        "paperHeight": "11.69",
        "marginTop": "1.18",
        "marginBottom": "0.87",
        "marginLeft": "0.59",
        "marginRight": "0.59",
    }
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'
        for key, value in fields.items()
    ]
    for name, content in assets.items():
        mime = "text/css" if name.endswith(".css") else "text/html"
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="{name}"\r\n'
            f"Content-Type: {mime}; charset=utf-8\r\n\r\n{content}\r\n"
        )
    parts.append(f"--{boundary}--\r\n")
    request = Request(
        settings.GOTENBERG_URL.rstrip("/") + "/forms/chromium/convert/html",
        data="".join(parts).encode(),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urlopen(request, timeout=60) as response:
        pdf = response.read()
    if not pdf.startswith(b"%PDF-"):
        raise ValueError("O Gotenberg não retornou um PDF.")
    return pdf


class GotenbergPDFService:
    """Use document_title, brand_contacts e brand_socials (texto) no contexto.

    Imagens do corpo aceitam URLs absolutas ou data URIs. Para documentos
    multi-tenant, informe request ou o brand_theme já resolvido.
    """

    @staticmethod
    def render(
        body_template: str,
        header_template: str = "vettryx_ui/pdf/header.html",
        footer_template: str = "vettryx_ui/pdf/footer.html",
        context: dict | None = None,
        filename: str = "documento.pdf",
        *,
        download: bool = False,
        request: HttpRequest | None = None,
    ) -> HttpResponse:
        data = dict(context or {})
        theme = data.get("brand_theme") or resolve_brand_theme(request)
        data["brand_theme"] = theme
        if "pdf_logo" not in data:
            data["pdf_logo"] = _logo(theme)

        # Arquivos irmãos de index.html no diretório temporário do Gotenberg.
        assets = {
            "tokens.css": _CSS.joinpath("tokens.css").read_text(encoding="utf-8"),
            "theme.css": theme.to_css(),
            "pdf.css": _CSS.joinpath("pdf.css").read_text(encoding="utf-8"),
        }
        # O Chromium isola as margens e não carrega links CSS nelas.
        # Empacota as folhas apenas no transporte, sem alterar os templates.
        margins = "html, body { background: transparent !important; }"
        styles = "<style>" + "\n".join([*assets.values(), margins]) + "</style>"
        assets["index.html"] = render_to_string(body_template, data, request=request)
        assets["header.html"] = styles + render_to_string(header_template, data, request=request)
        assets["footer.html"] = styles + render_to_string(footer_template, data, request=request)

        response = HttpResponse(_convert(assets), content_type="application/pdf")
        response["Content-Disposition"] = content_disposition_header(download, filename)
        return response
