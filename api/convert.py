from __future__ import annotations

import json
import re
import sys
import tempfile
from email import policy
from email.parser import BytesParser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_SRC = PROJECT_ROOT / "packages" / "markitdown" / "src"
MAX_UPLOAD_BYTES = 4 * 1024 * 1024
MAX_RESPONSE_BYTES = 4 * 1024 * 1024

if str(PACKAGE_SRC) not in sys.path:
    sys.path.insert(0, str(PACKAGE_SRC))


_MARKITDOWN = None


def get_markitdown():
    global _MARKITDOWN
    if _MARKITDOWN is None:
        from markitdown import MarkItDown

        _MARKITDOWN = MarkItDown()
    return _MARKITDOWN


def sanitize_filename(filename: str) -> str:
    name = Path(filename or "document.pdf").name
    stem = Path(name).stem or "document"
    suffix = Path(name).suffix.lower() or ".pdf"
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip(".-") or "document"
    return f"{safe_stem}{suffix}"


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

    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf", prefix="markitdown-", delete=False) as temp_file:
            temp_file.write(payload)
            temp_path = Path(temp_file.name)

        result = get_markitdown().convert(temp_path, keep_data_uris=False)
        markdown = result.markdown
        markdown_bytes = len(markdown.encode("utf-8"))
        if markdown_bytes > MAX_RESPONSE_BYTES:
            raise ValueError(
                "The converted Markdown is too large to return from Vercel. "
                "Use the local desktop server for this PDF."
            )

        return {
            "inputFilename": safe_name,
            "outputFilename": f"{Path(safe_name).stem}.md",
            "savedPath": "Ready to download from this page.",
            "title": result.title,
            "markdown": markdown,
            "bytes": markdown_bytes,
        }
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Allow", "POST, OPTIONS")
        self.end_headers()

    def do_GET(self) -> None:
        self.send_json({"error": "Upload a PDF from the main page."}, HTTPStatus.METHOD_NOT_ALLOWED)

    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json({"error": "Missing upload size."}, HTTPStatus.LENGTH_REQUIRED)
            return

        if length <= 0:
            self.send_json({"error": "Upload a PDF first."}, HTTPStatus.BAD_REQUEST)
            return

        if length > MAX_UPLOAD_BYTES:
            self.send_json(
                {
                    "error": (
                        "This PDF is too large for Vercel's function upload limit. "
                        "Use the local desktop server for larger PDFs."
                    )
                },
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
