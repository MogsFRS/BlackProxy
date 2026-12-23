"""Tela Repeater: edição e reenvio manual de requisições HTTP."""

import httpx

from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Input, Static, TextArea

from .config import MAX_BODY_DISPLAY, REQUEST_TIMEOUT
from .utils import format_headers


class RepeaterScreen(Screen):
    """Tela com Request editável à esquerda e Response à direita."""

    CSS = """
    Screen {
        background: black;
        color: white;
    }

    #rep_title {
        height: 3;
        border: dashed green;
        color: green;
        text-style: bold;
        content-align: center middle;
        margin-bottom: 1;
    }

    #rep_panels {
        height: 1fr;
    }

    #request_panel {
        width: 1fr;
        height: 1fr;
        border: double white;
        padding: 1;
    }

    #response_panel {
        width: 1fr;
        height: 1fr;
        border: double green;
        padding: 1;
    }

    #rep_method {
        width: 16;
        margin-right: 1;
    }

    #rep_address {
        width: 1fr;
    }

    #rep_headers, #rep_body {
        height: 1fr;
        border: solid white;
    }

    #rep_response {
        height: 1fr;
        border: solid green;
        padding: 1;
        overflow-y: auto;
    }

    #rep_footer {
        height: 3;
        border: solid #666666;
        color: green;
        text-style: bold;
        content-align: center middle;
        margin-top: 1;
    }
    """

    BINDINGS = [
        ("ctrl+s", "send", "Send"),
        ("escape", "back", "Back"),
    ]

    def __init__(self, request_data):
        super().__init__()
        self.request_data = request_data

    def compose(self):
        data = self.request_data
        headers_text = format_headers(data["request_headers"])

        yield Static("BLACK PROXY - REPEATER", id="rep_title")

        with Horizontal(id="rep_panels"):
            with Vertical(id="request_panel"):
                yield Static("========== REQUEST ==========")
                with Horizontal():
                    yield Input(value=data["method"], placeholder="METHOD", id="rep_method")
                    yield Input(value=data["url"], placeholder="URL", id="rep_address")

                yield Static("HEADERS")
                yield TextArea(text=headers_text, id="rep_headers")
                yield Static("BODY")
                yield TextArea(
                    text=data["request_body"] if data["request_body"] != "(empty)" else "",
                    id="rep_body",
                )

            with Vertical(id="response_panel"):
                yield Static("========== RESPONSE ==========")
                yield Static(
                    "WAITING FOR REQUEST...",
                    id="rep_response",
                    markup=False,
                )

        yield Static("[CTRL+S] SEND REQUEST     [ESC] BACK", id="rep_footer")

    async def action_send(self):
        method = self.query_one("#rep_method", Input).value.strip().upper()
        url = self.query_one("#rep_address", Input).value.strip()
        headers_text = self.query_one("#rep_headers", TextArea).text
        body = self.query_one("#rep_body", TextArea).text
        response_panel = self.query_one("#rep_response", Static)
        footer = self.query_one("#rep_footer", Static)

        if not method or not url:
            response_panel.update("METHOD AND URL ARE REQUIRED")
            footer.update("INVALID REQUEST")
            return

        if not url.startswith(("http://", "https://")):
            response_panel.update("INVALID URL: USE HTTP:// OR HTTPS://")
            footer.update("INVALID URL")
            return

        headers = {}
        try:
            for line in headers_text.splitlines():
                if not line.strip():
                    continue
                if ":" not in line:
                    raise ValueError(f"INVALID HEADER: {line}")
                name, value = line.split(":", 1)
                headers[name.strip()] = value.strip()
        except ValueError as error:
            response_panel.update(str(error))
            footer.update("INVALID HEADER")
            return

        for name in list(headers):
            if name.lower() in (
                "host",
                "content-length",
                "transfer-encoding",
                "connection",
                "proxy-connection",
            ):
                del headers[name]

        response_panel.update("SENDING REQUEST...")
        footer.update("SENDING...")

        try:
            async with httpx.AsyncClient(
                verify=True,
                follow_redirects=False,
                timeout=REQUEST_TIMEOUT,
                trust_env=False,
            ) as client:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    content=body.encode("utf-8"),
                )

            response_headers = format_headers(dict(response.headers))
            response_body = response.text

            if len(response_body) > MAX_BODY_DISPLAY:
                response_body = response_body[:MAX_BODY_DISPLAY] + "\n\n[ BODY TRUNCATED ]"

            result = (
                f"HTTP STATUS: {response.status_code}\n"
                f"URL: {response.url}\n"
                f"SIZE: {len(response.content)} bytes\n\n"
                "========== HEADERS ==========\n"
                f"{response_headers or '(empty)'}\n\n"
                "========== BODY ==========\n"
                f"{response_body or '(empty)'}"
            )

            response_panel.update(result)
            footer.update(f"COMPLETED - HTTP {response.status_code}")

        except httpx.TimeoutException:
            response_panel.update("ERROR: REQUEST TIMEOUT")
            footer.update("REQUEST TIMEOUT")
        except httpx.RequestError as error:
            response_panel.update(f"CONNECTION ERROR:\n{error}")
            footer.update("CONNECTION ERROR")
        except Exception as error:
            response_panel.update(f"ERROR:\n{error}")
            footer.update("REQUEST FAILED")

    def action_back(self):
        self.app.pop_screen()
