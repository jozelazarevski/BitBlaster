# -*- coding: utf-8 -*-
"""
Sprite Editor Server for Bit Blaster 2.0

Serves the HTML editor and provides API endpoints for:
  - GET  /api/assignments       -> read sprite_assignments.json
  - POST /api/assignments       -> write sprite_assignments.json
  - POST /api/export-png        -> save a PNG to images/sprites/enemies|bosses/
  - GET  /api/sheets            -> list available sprite sheets
  - GET  /*                     -> serve static files

Run:  python sprite_editor_server.py
Opens: http://localhost:8765/sprite_editor.html
"""
import http.server
import json
import os
import sys
import base64
import webbrowser
from urllib.parse import urlparse, parse_qs

PORT = 8765
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSIGNMENTS_FILE = os.path.join(BASE_DIR, "sprite_assignments.json")


class SpriteEditorHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP handler with API endpoints for the sprite editor."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/assignments":
            self._serve_assignments()
        elif parsed.path == "/api/sheets":
            self._serve_sheet_list()
        else:
            super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/assignments":
            self._save_assignments()
        elif parsed.path == "/api/export-png":
            self._export_png()
        else:
            self._respond(404, {"error": "Not found"})

    # --- API: Read assignments ---
    def _serve_assignments(self):
        if os.path.isfile(ASSIGNMENTS_FILE):
            try:
                with open(ASSIGNMENTS_FILE, "r") as f:
                    data = json.load(f)
                self._respond(200, data)
            except Exception as e:
                self._respond(500, {"error": str(e)})
        else:
            self._respond(200, {"version": 1, "assignments": {}, "boss_assignments": {}})

    # --- API: Write assignments ---
    def _save_assignments(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            data = json.loads(body)

            with open(ASSIGNMENTS_FILE, "w") as f:
                json.dump(data, f, indent=4)

            total = len(data.get("assignments", {})) + len(data.get("boss_assignments", {}))
            self._respond(200, {"ok": True, "saved": total})
            print(f"[server] Saved {total} assignments to {ASSIGNMENTS_FILE}")
        except Exception as e:
            self._respond(500, {"error": str(e)})

    # --- API: Export a single PNG ---
    def _export_png(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            data = json.loads(body)

            rel_path = data["path"]  # e.g. "images/sprites/enemies/scout.png"
            png_b64 = data["data"]   # base64-encoded PNG

            full_path = os.path.join(BASE_DIR, rel_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)

            png_bytes = base64.b64decode(png_b64)
            with open(full_path, "wb") as f:
                f.write(png_bytes)

            self._respond(200, {"ok": True, "path": rel_path, "size": len(png_bytes)})
        except Exception as e:
            self._respond(500, {"error": str(e)})

    # --- API: List sprite sheet files ---
    def _serve_sheet_list(self):
        sheets = []
        img_dir = os.path.join(BASE_DIR, "images")
        if os.path.isdir(img_dir):
            for root, dirs, files in os.walk(img_dir):
                for f in files:
                    if f.lower().endswith(".png"):
                        rel = os.path.relpath(os.path.join(root, f), BASE_DIR).replace("\\", "/")
                        sheets.append(rel)
        sheets.sort()
        self._respond(200, {"sheets": sheets})

    # --- Helpers ---
    def _respond(self, code, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        """Handle CORS preflight."""
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def log_message(self, format, *args):
        if "/api/" in str(args[0]):
            print(f"[server] {args[0]}")


def main():
    print(f"[Sprite Editor Server]")
    print(f"  Base dir: {BASE_DIR}")
    print(f"  Assignments: {ASSIGNMENTS_FILE}")
    print(f"  Starting on http://localhost:{PORT}")
    print(f"  Opening http://localhost:{PORT}/sprite_editor.html")
    print(f"  Press Ctrl+C to stop\n")

    server = http.server.HTTPServer(("", PORT), SpriteEditorHandler)
    webbrowser.open(f"http://localhost:{PORT}/sprite_editor.html")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[server] Stopped.")
        server.server_close()


if __name__ == "__main__":
    main()
