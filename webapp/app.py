#!/usr/bin/env python3
"""Small local web UI for converting PDFs to Markdown with MarkItDown."""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import socket
import sys
import tempfile
import time
import webbrowser
from email import policy
from email.parser import BytesParser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse


REPO_ROOT = Path(__file__).resolve().parents[1]
WEB_ROOT = Path(__file__).resolve().parent
STATIC_ROOT = WEB_ROOT / "static"
OUTPUT_ROOT = REPO_ROOT / "outputs"
UPLOAD_ROOT = WEB_ROOT / ".uploads"
PACKAGE_SRC = REPO_ROOT / "packages" / "markitdown" / "src"
MAX_UPLOAD_BYTES = 100 * 1024 * 1024

if str(PACKAGE_SRC) not in sys.path:
    sys.path.insert(0, str(PACKAGE_SRC))

try:
    from markitdown import MarkItDown
except Exception as exc:  # pragma: no cover - startup safety
    raise RuntimeError(
        "Could not import the local MarkItDown package. "
        "Run this from the project folder with the existing virtualenv."
    ) from exc


MARKITDOWN = MarkItDown()


def sanitize_filename(filename: str) -> str:
    name = Path(filename or "document.pdf").name
    stem = Path(name).stem or "document"
    suffix = Path(name).suffix.lower() or ".pdf"
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip(".-") or "document"
    return f"{safe_stem}{suffix}"


def unique_output_path(filename: str) -> Path:
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    stem = Path(filename).stem
    candidate = OUTPUT_ROOT / f"{stem}.md"

    if not candidate.exists():
        return candidate

    timestamp = time.strftime("%Y%m%d-%H%M%S")
    candidate = OUTPUT_ROOT / f"{stem}-{timestamp}.md"
    counter = 2
    while candidate.exists():
        candidate = OUTPUT_ROOT / f"{stem}-{timestamp}-{counter}.md"
        counter += 1
    return candidate


def parse_multipart_upload(headers: Any, body: bytes) -> tuple[str, bytes]:
    content_type = headers.get("Content-Type", "")
    if "multipart/form-data" not in content_type:
        raise ValueError("Expected a multipart form upload.")

    message_bytes = (
        f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8")
        + body
    )
    message = BytesParser(policy=policy.default).parsebytes(message_bytes)

    for part in message.iter_parts():
        disposition = part.get("Content-Disposition", "")
        if "form-data" not in disposition:
            continue

        field_name = part.get_param("name", header="content-disposition")
        if field_name != "pdf":
            continue

        filename = part.get_filename() or "document.pdf"
        payload = part.get_payload(decode=True) or b""
        return filename, payload

    raise ValueError("No PDF file was included in the upload.")


def convert_pdf(filename: str, payload: bytes) -> dict[str, Any]:
    if not payload:
        raise ValueError("The uploaded file was empty.")

    safe_name = sanitize_filename(filename)
    if Path(safe_name).suffix.lower() != ".pdf":
        raise ValueError("Please upload a PDF file.")

    if not payload.startswith(b"%PDF-"):
        raise ValueError("That file does not look like a PDF.")

    UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    out_path = unique_output_path(safe_name)

    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            suffix=".pdf", prefix="markitdown-", dir=UPLOAD_ROOT, delete=False
        ) as temp_file:
            temp_file.write(payload)
            temp_path = Path(temp_file.name)

        result = MARKITDOWN.convert(temp_path, keep_data_uris=False)
        markdown = result.markdown
        out_path.write_text(markdown, encoding="utf-8")

        return {
            "inputFilename": safe_name,
            "outputFilename": out_path.name,
            "savedPath": str(out_path),
            "title": result.title,
            "markdown": markdown,
            "bytes": len(markdown.encode("utf-8")),
        }
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


class MarkItDownWebHandler(BaseHTTPRequestHandler):
    server_version = "MarkItDownWeb/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        print(f"{self.address_string()} - {format % args}")

    def do_GET(self) -> None:
        route = urlparse(self.path).path
        if route == "/":
            self.serve_file(WEB_ROOT / "index.html", "text/html; charset=utf-8")
            return

        if route == "/health":
            self.send_json({"ok": True})
            return

        if route.startswith("/static/"):
            relative = unquote(route.removeprefix("/static/"))
            target = (STATIC_ROOT / relative).resolve()
            if STATIC_ROOT.resolve() not in target.parents:
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            self.serve_file(target)
            return

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        route = urlparse(self.path).path
        if route != "/convert":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_error(HTTPStatus.LENGTH_REQUIRED)
            return

        if length <= 0:
            self.send_json({"error": "Upload a PDF first."}, HTTPStatus.BAD_REQUEST)
            return

        if length > MAX_UPLOAD_BYTES:
            self.send_json(
                {"error": "The PDF is larger than the 100 MB local upload limit."},
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
            )
            return

        try:
            body = self.rfile.read(length)
            filename, payload = parse_multipart_upload(self.headers, body)
            result = convert_pdf(filename, payload)
        except Exception as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
            return

        self.send_json(result)

    def serve_file(self, path: Path, content_type: str | None = None) -> None:
        if not path.exists() or not path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        guessed_type = content_type or mimetypes.guess_type(path.name)[0] or "text/plain"
        payload = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", guessed_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def send_json(
        self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK
    ) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)


def port_is_available(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
        except OSError:
            return False
    return True


def choose_port(host: str, preferred_port: int) -> int:
    for port in range(preferred_port, preferred_port + 50):
        if port_is_available(host, port):
            return port
    raise RuntimeError(f"No available local port found near {preferred_port}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the local MarkItDown PDF web UI.")
    parser.add_argument("--host", default=os.environ.get("MARKITDOWN_WEB_HOST", "127.0.0.1"))
    parser.add_argument(
        "--port",
        default=int(os.environ.get("MARKITDOWN_WEB_PORT", "8000")),
        type=int,
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="Open the web app in the default browser after startup.",
    )
    args = parser.parse_args()

    port = choose_port(args.host, args.port)
    server = ThreadingHTTPServer((args.host, port), MarkItDownWebHandler)
    url = f"http://{args.host}:{port}"

    print(f"MarkItDown web app running at {url}")
    print("Press Ctrl+C to stop.")

    if args.open:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping MarkItDown web app.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
