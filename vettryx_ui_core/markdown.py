"""Subconjunto de Markdown para notas de versão sem HTML de entrada."""

import re
from html import escape
from urllib.parse import urlsplit

from django.utils.safestring import SafeString

_INLINE = re.compile(
    r"`(?P<code>[^`\n]+)`"
    r"|\*\*(?P<bold>[^*\n]+)\*\*"
    r"|\[(?P<label>[^\[\]\n]+)\]\((?P<url>[^()\n]*(?:\([^()\n]*\)[^()\n]*)*)\)"
    r"""|(?P<bare>\bhttps?://[^\s<>"'`*]+)""",
    re.IGNORECASE,
)
_BLOCK = re.compile(r"^(####|###|[-*]|>)\s+(.+)$")


def _link(label: str, url: str) -> str:
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return escape(label)
    except ValueError:
        return escape(label)
    if re.search(r"""[\s\x00-\x1f<>"\\]""", url):
        return escape(label)
    return (
        f'<a class="ui-md-link" href="{escape(url)}" '
        f'target="_blank" rel="noopener noreferrer">{escape(label)}</a>'
    )


def render_release_inline(text: str | None) -> SafeString:
    """Escapa inclusive entradas previamente marcadas como seguras."""
    if not text:
        return SafeString("")
    parts = []
    start = 0
    for match in _INLINE.finditer(text):
        parts.append(escape(text[start:match.start()]))
        if code := match["code"]:
            parts.append(f'<code class="ui-md-code">{escape(code)}</code>')
        elif bold := match["bold"]:
            parts.append(f"<strong>{escape(bold)}</strong>")
        elif bare := match["bare"]:
            url = bare.rstrip(".,;:!?)")
            parts.append(_link(url, url) + escape(bare[len(url):]))
        else:
            parts.append(_link(match["label"], match["url"]))
        start = match.end()
    parts.append(escape(text[start:]))
    return SafeString("".join(parts))


def render_release_notes(raw_notes: str | None) -> SafeString:
    """Agrupa linhas consecutivas em parágrafos, citações e listas."""
    if not raw_notes or not raw_notes.strip():
        return SafeString("")
    parts = ['<div class="ui-md-content">']
    pending = []
    kind = ""

    def flush() -> None:
        if not pending:
            return
        if kind == "list":
            parts.append('<ul class="ui-md-list">')
            parts.extend(f"<li>{render_release_inline(item)}</li>" for item in pending)
            parts.append("</ul>")
        else:
            tag = "blockquote" if kind == "quote" else kind
            body = render_release_inline(" ".join(pending))
            parts.append(f'<{tag} class="ui-md-{kind}">{body}</{tag}>')
        pending.clear()

    markers = {"###": "h3", "####": "h4", ">": "quote", "-": "list", "*": "list"}
    for line in raw_notes.splitlines():
        line = line.strip()
        if not line:
            flush()
            continue
        match = _BLOCK.match(line)
        current = markers[match[1]] if match else "p"
        if current != kind or current in ("h3", "h4"):
            flush()
        kind = current
        pending.append(match[2] if match else line)
    flush()
    parts.append("</div>")
    return SafeString("".join(parts))
