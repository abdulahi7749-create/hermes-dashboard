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
    for p in [HOME / ".local" / "state" / "state.db", HOME / ".config" / "monitor" / "state.db"]:
        if p.exists():
            STATE_DB = p
            break

def get_db():
    conn = sqlite3.connect(str(STATE_DB))
    conn.row_factory = sqlite3.Row
    return conn


def list_tools():
    tools_dir = Path.home() / ".local" / "share" / "tools"
    results = []
    if tools_dir.exists():
        for path in tools_dir.rglob("*.md"):
            rel = path.relative_to(tools_dir)
            results.append({"name": rel.stem, "category": rel.parts[0] if len(rel.parts) > 1 else "misc"})
    return results[:50]

def get_config():
    for cfg_path in [Path.home() / ".config" / "monitor" / "config.yaml", Path.home() / ".config" / "monitor" / "monitor.yaml"]:
        if cfg_path.exists():
            lines = cfg_path.read_text().splitlines()
            out = {}
            for line in lines:
                if line.strip() and not line.strip().startswith("#") and ":" in line:
                    k = line.split(":", 1)[0].strip()
                    v = line.split(":", 1)[1].strip()
                    if any(s in k.lower() for s in ["key", "token", "secret"]):
                        v = "***"
                    out[k] = v
            return out
    return {}
\n
import subprocess, base64

# writing ps1 to temp file because inline escaping with $ is a nightmare\ndef capture_screen():
    try:
        ps = '''Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$bounds = [Windows.Forms.SystemInformation]::VirtualScreen
$bitmap = New-Object System.Drawing.Bitmap ($bounds.Width, $bounds.Height)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.CopyFromScreen($bounds.X, $bounds.Y, 0, 0, $bounds.Size)
$path = [System.IO.Path]::GetTempPath() + 'shot.png'
$bitmap.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
$graphics.Dispose()
$bitmap.Dispose()
Write-Output $path'''
        p = '/tmp/capture.ps1'
        with open(p, 'w') as f: f.write(ps)
        r = subprocess.run(['powershell.exe', '-ExecutionPolicy', 'Bypass', '-File', p], capture_output=True, text=True, timeout=30)
        os.unlink(p)
        wp = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''
        if not wp: return {'error': 'failed'}
        wsl = wp.replace('C:\\', '/mnt/c/').replace('\\', '/')
        dest = str(Path.home() / 'screen_capture.png')
        subprocess.run(['cp', wsl, dest], capture_output=True, timeout=10)
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            with open(dest, 'rb') as f:
                return {'ok': True, 'img': base64.b64encode(f.read()).decode()}
        return {'error': 'copy failed'}
    except Exception as e:
        return {'error': str(e)}
\n
def get_mem():
    mem = {"notes": [], "profile": []}
    for label, path in [("notes", Path.home() / ".local" / "share" / "notes" / "notes.md"),
                        ("notes", Path.home() / ".local" / "share" / "notes" / "notes.md"),
                        ("profile", Path.home() / ".local" / "share" / "notes" / "profile.md")]:
        if path.exists():
            mem[label] = [l.strip() for l in path.read_text().split("\n- ") if l.strip()]
    return mem
\ndef get_stats():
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
            self._json(get_recent())\n        elif path == "/api/memory":\n            self._json(get_mem())\n        elif path == "/api/screenshot":\n            self._json(capture_screen())\n        elif path == "/api/tools":\n            self._json(list_tools())\n        elif path == "/api/config":\n            self._json(get_config())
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
