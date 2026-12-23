"""Funções auxiliares utilizadas pelo proxy e pela interface."""

from .config import MAX_BODY_DISPLAY


def decode_body(content):
    """Converte bytes em texto e limita o tamanho exibido."""
    if not content:
        return "(empty)"

    text = content.decode("utf-8", errors="replace")

    if len(text) > MAX_BODY_DISPLAY:
        text = text[:MAX_BODY_DISPLAY] + "\n\n[ BODY TRUNCATED ]"

    return text


def format_headers(headers):
    """Transforma um dicionário de headers em texto."""
    return "\n".join(
        f"{name}: {value}"
        for name, value in headers.items()
    )
