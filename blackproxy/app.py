"""Interface principal do BlackProxy."""

import queue

from textual.app import App
from textual.containers import Horizontal, Vertical
from textual.widgets import DataTable, Static

from .proxy import ProxyEngine
from .repeater import RepeaterScreen
from .utils import format_headers


class BlackProxy(App):
    """Monitor de tráfego, Inspector e atalhos do programa."""

    CSS = """
    Screen {
        background: black;
        color: white;
    }

    #title {
        height: 3;
        border: dashed green;
        color: green;
        text-style: bold;
        content-align: center middle;
        margin-bottom: 1;
    }

    #workspace {
        height: 1fr;
    }

    #monitor {
        width: 2fr;
        height: 1fr;
        border: double white;
        background: black;
    }

    #inspector {
        width: 2fr;
        height: 1fr;
        border: double white;
        background: black;
        color: white;
        padding: 1;
        overflow-y: auto;
    }

    #footer {
        height: 4;
        border: solid #666666;
        color: green;
        text-style: bold;
        align: center middle;
    }

    #status {
        height: 1;
        color: white;
        content-align: center middle;
    }

    #commands {
        height: 1;
        color: green;
        content-align: center middle;
    }
    """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("i", "toggle_intercept", "Intercept"),
        ("f", "forward", "Forward"),
        ("left", "show_request", "Request"),
        ("right", "show_response", "Response"),
        ("r", "open_repeater", "Repeater"),
    ]

    def __init__(self):
        super().__init__()
        self.proxy = ProxyEngine()
        self.requests = {}
        self.row_keys = {}
        self.status_column = None
        self.selected_flow = None
        self.intercept_enabled = False
        self.inspector_view = "request"

    def compose(self):
        with Vertical():
            yield Static("BLACK PROXY", id="title")

            with Horizontal(id="workspace"):
                yield DataTable(id="monitor")
                yield Static("SELECT A REQUEST", id="inspector", markup=False)

            with Vertical(id="footer"):
                yield Static("PROXY STARTING...", id="status", markup=False)
                yield Static(
                    "[I] INTERCEPT: OFF  [F] FORWARD  [R] REPEATER",
                    id="commands",
                    markup=False,
                )

    def on_mount(self):
        table = self.query_one("#monitor", DataTable)
        table.add_column("TIME", width=10)
        table.add_column("METHOD", width=9)
        table.add_column("URL", width=45)
        self.status_column = table.add_column("STATUS", width=9)
        table.cursor_type = "row"
        table.zebra_stripes = True

        self.update_commands()
        self.proxy.start()
        self.set_interval(0.1, self.process_events)

    def process_events(self):
        """Lê os eventos da fila e atualiza os componentes da TUI."""
        while True:
            try:
                event_type, flow_id, data = self.proxy.event_queue.get_nowait()
            except queue.Empty:
                break

            if event_type == "started":
                self.update_footer("PROXY RUNNING")
            elif event_type == "error":
                self.update_footer(f"PROXY ERROR: {data}")
            elif event_type == "request":
                self.add_request(flow_id, data)
            elif event_type == "response":
                self.update_request(flow_id, data)
            elif event_type == "intercepted":
                self.update_footer("REQUEST INTERCEPTED - PRESS F TO FORWARD")

    def add_request(self, flow_id, data):
        self.requests[flow_id] = data
        table = self.query_one("#monitor", DataTable)
        row_key = table.add_row(
            data["timestamp"],
            data["method"],
            data["url"],
            str(data["status"]),
            key=flow_id,
        )
        self.row_keys[flow_id] = row_key

        if len(self.requests) == 1:
            self.selected_flow = flow_id
            self.update_inspector(data)

    def update_request(self, flow_id, data):
        self.requests[flow_id] = data
        table = self.query_one("#monitor", DataTable)
        row_key = self.row_keys.get(flow_id)

        if row_key:
            table.update_cell(row_key, self.status_column, str(data["status"]))

        if self.selected_flow == flow_id:
            self.update_inspector(data)

    def on_data_table_row_highlighted(self, event):
        if event.row_key is None or event.row_key.value is None:
            return

        flow_id = event.row_key.value
        data = self.requests.get(flow_id)
        if data:
            self.selected_flow = flow_id
            self.update_inspector(data)

    def update_inspector(self, data):
        inspector = self.query_one("#inspector", Static)

        if self.inspector_view == "request":
            header_text = format_headers(data["request_headers"])
            inspector_text = (
                "========== REQUEST ==========\n\n"
                f"{data['method']} {data['url']}\n"
                f"HOST: {data['host']}\n"
                f"TIME: {data['timestamp']}\n\n"
                "========== HEADERS ==========\n"
                f"{header_text or '(empty)'}\n\n"
                "========== BODY ==========\n"
                f"{data['request_body']}\n\n"
                "=============================\n"
                "[LEFT] REQUEST    [RIGHT] RESPONSE"
            )
        else:
            header_text = format_headers(data["response_headers"])
            inspector_text = (
                "========== RESPONSE ==========\n\n"
                f"HTTP STATUS: {data['status']}\n"
                f"HOST: {data['host']}\n"
                f"SIZE: {data['size']} bytes\n\n"
                "========== HEADERS ==========\n"
                f"{header_text or '(waiting for response)'}\n\n"
                "========== BODY ==========\n"
                f"{data['response_body'] or '(waiting for response)'}\n\n"
                "=============================\n"
                "[LEFT] REQUEST    [RIGHT] RESPONSE"
            )

        inspector.update(inspector_text)

    def action_show_request(self):
        self.inspector_view = "request"
        self.refresh_inspector()
        self.update_footer("INSPECTOR: REQUEST")

    def action_show_response(self):
        self.inspector_view = "response"
        self.refresh_inspector()
        self.update_footer("INSPECTOR: RESPONSE")

    def refresh_inspector(self):
        if not self.selected_flow:
            return
        data = self.requests.get(self.selected_flow)
        if data:
            self.update_inspector(data)

    def action_open_repeater(self):
        if not self.selected_flow:
            self.update_footer("SELECT A REQUEST FIRST")
            return

        data = self.requests.get(self.selected_flow)
        if data:
            self.push_screen(RepeaterScreen(data))

    def action_toggle_intercept(self):
        self.intercept_enabled = self.proxy.toggle_intercept()
        state = "ON" if self.intercept_enabled else "OFF"
        self.update_commands()
        self.update_footer(f"INTERCEPT {state}")

    def action_forward(self):
        if not self.selected_flow:
            self.update_footer("NO REQUEST SELECTED")
            return

        self.proxy.resume_flow(self.selected_flow)
        self.update_footer("FORWARD REQUEST SENT")

    def update_footer(self, message):
        self.query_one("#status", Static).update(message)

    def update_commands(self):
        state = "ON" if self.intercept_enabled else "OFF"
        commands = self.query_one("#commands", Static)
        commands.update(
            f"[I] INTERCEPT: {state}  "
            "[F] FORWARD  "
            "[R] REPEATER  "
            "[←] REQUEST  "
            "[→] RESPONSE  "
            "[Q] QUIT"
        )

    def action_quit(self):
        self.proxy.stop()
        self.exit()
