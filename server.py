#!/usr/bin/env python3
import json, os, sqlite3, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

HOME = Path.home()
STATE_DB = HOME / ".local" / "state" / "monitor.db"
PORT = int(os.environ.get("MONITOR_PORT", 5000))

if not STATE_DB.exists():
    # fallback check common locations
    for p in [HOME / ".hermes" / "state.db", HOME / ".config" / "monitor" / "state.db"]:
        if p.exists():
            STATE_DB = p
            break

def get_db():
    conn = sqlite3.connect(str(STATE_DB))
    conn.row_factory = sqlite3.Row
    return conn

def get_stats():
    conn = get_db()
    sessions = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    messages = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    tokens = conn.execute("SELECT COALESCE(SUM(input_tokens + output_tokens), 0) FROM sessions").fetchone()[0]
    conn.close()
    return {"sessions": sessions, "messages": messages, "tokens": tokens}

def get_recent(limit=10):
    conn = get_db()
    rows = conn.execute(
        "SELECT id, title, source, message_count, started_at FROM sessions ORDER BY started_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

class Handler(BaseHTTPRequestHandler):
    def _json(self, data):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/stats":
            self._json(get_stats())
        elif path == "/api/recent":
            self._json(get_recent())
        elif path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            with open("index.html", "rb") as f:
                self.wfile.write(f.read())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))

if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"listening on http://localhost:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
