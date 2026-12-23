# BlackProxy

A lightweight Python-based web traffic inspection tool built with **mitmproxy**, **Textual**, and **httpx**.

BlackProxy provides a terminal interface for monitoring HTTP/HTTPS traffic, inspecting requests and responses, intercepting requests, and manually modifying and resending HTTP requests through a simple Repeater.

## Features

- **Traffic Monitor:** Displays captured HTTP requests in a terminal table.
- **Request Inspector:** Inspect request methods, URLs, headers, and bodies.
- **Response Inspector:** View response status codes, headers, and bodies.
- **Intercept Mode:** Pause intercepted requests and manually forward them.
- **Repeater:** Edit captured HTTP requests and send them again.
- **Terminal Interface:** Lightweight TUI built with Textual.
- **Local Proxy:** Runs on `127.0.0.1:8080` by default.

## Project Structure

```text
BlackProxy/
│
├── main.py
│
└── blackproxy/
    ├── __init__.py
    ├── config.py
    ├── utils.py
    ├── proxy.py
    ├── repeater.py
    └── app.py
```

### File Description

| File | Description |
|---|---|
| `main.py` | Application entry point. |
| `config.py` | Central configuration settings. |
| `utils.py` | Helper functions for processing HTTP data. |
| `proxy.py` | Proxy engine and traffic interception logic. |
| `repeater.py` | Repeater interface and request handling. |
| `app.py` | Main terminal interface and application logic. |

## Requirements

- Python 3.11 or newer
- mitmproxy
- Textual
- httpx

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/BlackProxy.git
cd BlackProxy
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it:

**Linux:**

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install mitmproxy textual httpx
```

## Usage

Start BlackProxy:

```bash
python main.py
```

Configure your browser or application to use the local proxy:

```text
Host: 127.0.0.1
Port: 8080
```

For HTTPS inspection, configure the mitmproxy certificate in your test environment.

## Keyboard Shortcuts

| Key | Action |
|---|---|
| `Q` | Quit the application. |
| `I` | Toggle intercept mode. |
| `F` | Forward an intercepted request. |
| `R` | Open the Repeater. |
| `Left / Right` | Switch between request and response inspection. |

## Configuration

The main settings are located in `blackproxy/config.py`:

```python
PROXY_HOST = "127.0.0.1"
PROXY_PORT = 8080
MAX_BODY_DISPLAY = 12000
REQUEST_TIMEOUT = 20
```

You can modify these values to adjust the proxy address, port, displayed body size, and request timeout.

## Security Notice

BlackProxy is intended for educational purposes, security testing, and authorized web application analysis.

Only intercept, inspect, or modify traffic on systems you own or have explicit permission to test.

Be careful when handling authentication cookies, session tokens, passwords, and other sensitive information.

## Technologies

- **Python** — Core programming language.
- **mitmproxy** — HTTP/HTTPS traffic interception.
- **Textual** — Terminal user interface.
- **httpx** — HTTP client used by the Repeater.

## Project Goal

BlackProxy is a learning-oriented project focused on understanding HTTP communication, proxy architecture, request interception, and manual web traffic analysis.

The goal is to build a simple, modular, and understandable alternative to more complex web testing tools.
