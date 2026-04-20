# system-monitor

A lightweight self-hosted monitoring dashboard I put together for keeping track of things on my local machine. Dark theme, no JavaScript frameworks, no bloated dependencies — just a Python server and some HTML.

## features

- Live system stats (sessions, messages, resource usage)
- Recent activity log
- Config viewer with search
- Installed tools/skills browser
- Windows desktop screenshot capture (WSL + PowerShell)
- Dark theme with Tokyo Night color palette

## stack

Pure Python stdlib on the backend — zero dependencies. Frontend is vanilla HTML/CSS/JS, one file. Runs perfectly fine on a Raspberry Pi or an old laptop.

## setup

```bash
python3 server.py
# opens on http://localhost:5000
```

Port can be changed with `DASHBOARD_PORT` env var.

## why

I was tired of bouncing between different tools to check what's running on my machine. This is my unified viewport. Started as a weekend project, kept adding stuff I needed.
