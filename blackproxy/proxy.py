"""Captura de tráfego e gerenciamento do servidor mitmproxy."""

import asyncio
import queue
import threading
from datetime import datetime

from mitmproxy import http
from mitmproxy.options import Options
from mitmproxy.tools.dump import DumpMaster

from .config import PROXY_HOST, PROXY_PORT
from .utils import decode_body


class ProxyAddon:
    """Recebe os eventos HTTP gerados pelo mitmproxy."""

    def __init__(self, event_queue, flow_store, flow_lock):
        self.event_queue = event_queue
        self.flow_store = flow_store
        self.flow_lock = flow_lock
        self.intercept_enabled = threading.Event()

    def request(self, flow: http.HTTPFlow):
        """Registra uma requisição e, se necessário, intercepta-a."""
        flow_id = flow.id
        request = flow.request

        record = {
            "id": flow_id,
            "method": request.method,
            "url": request.pretty_url,
            "host": request.pretty_host,
            "status": "-",
            "size": len(request.raw_content or b""),
            "request_headers": dict(request.headers.items(multi=True)),
            "request_body": decode_body(request.raw_content),
            "response_headers": {},
            "response_body": "",
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "flow": flow,
        }

        with self.flow_lock:
            self.flow_store[flow_id] = record

        self.event_queue.put(("request", flow_id, record.copy()))

        if self.intercept_enabled.is_set():
            flow.intercept()
            self.event_queue.put(("intercepted", flow_id, None))

    def response(self, flow: http.HTTPFlow):
        """Atualiza o registro quando a resposta HTTP chega."""
        response = flow.response
        if response is None:
            return

        flow_id = flow.id

        with self.flow_lock:
            record = self.flow_store.get(flow_id)
            if record is None:
                return

            record["status"] = response.status_code
            record["size"] = len(response.raw_content or b"")
            record["response_headers"] = dict(response.headers.items(multi=True))
            record["response_body"] = decode_body(response.raw_content)
            updated_record = record.copy()

        self.event_queue.put(("response", flow_id, updated_record))


class ProxyEngine:
    """Executa o servidor mitmproxy em uma thread separada."""

    def __init__(self):
        self.event_queue = queue.Queue()
        self.flow_store = {}
        self.flow_lock = threading.Lock()
        self.thread = None
        self.loop = None
        self.master = None
        self.running = False
        self.error = None
        self.addon = ProxyAddon(
            self.event_queue,
            self.flow_store,
            self.flow_lock,
        )

    def start(self):
        """Inicia o servidor caso ele ainda não esteja em execução."""
        if self.thread and self.thread.is_alive():
            return

        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        try:
            asyncio.run(self._start_proxy())
        except Exception as error:
            self.error = str(error)
            self.event_queue.put(("error", None, self.error))
        finally:
            self.running = False

    async def _start_proxy(self):
        self.loop = asyncio.get_running_loop()
        options = Options(listen_host=PROXY_HOST, listen_port=PROXY_PORT)
        self.master = DumpMaster(
            options,
            with_termlog=False,
            with_dumper=False,
        )
        self.master.addons.add(self.addon)
        self.running = True
        self.event_queue.put(("started", None, None))
        await self.master.run()

    def stop(self):
        """Solicita o encerramento do servidor no loop correto."""
        if (
            self.master
            and self.loop
            and self.thread
            and self.thread.is_alive()
        ):
            self.loop.call_soon_threadsafe(self.master.shutdown)

    def toggle_intercept(self):
        """Alterna o estado do Intercept e retorna o novo estado."""
        if self.addon.intercept_enabled.is_set():
            self.addon.intercept_enabled.clear()
            return False

        self.addon.intercept_enabled.set()
        return True

    def resume_flow(self, flow_id):
        """Libera uma requisição que esteja interceptada."""
        with self.flow_lock:
            record = self.flow_store.get(flow_id)

        if record and self.loop:
            flow = record["flow"]
            self.loop.call_soon_threadsafe(flow.resume)
