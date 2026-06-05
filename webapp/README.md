# MarkItDown Web App

Local PDF-to-Markdown UI for this checkout.

## Run

```bash
.venv/bin/python webapp/app.py --open
```

The app opens on `http://127.0.0.1:8000` by default. If that port is busy, it picks the next available local port.

Converted Markdown files are saved to `outputs/` and are also available from the page's Download button.
