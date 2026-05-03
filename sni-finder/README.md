# SNI Finder

A two-tool kit for discovering and validating CDN-hosted domains usable as SNI
addresses in VLESS/xray configurations for network circumvention.

```
CDN Finder → Export .txt → URL Checker → Deep Scan → Clean SNI list
```

---

## Quickstart

### Option 1 — Just open in browser (no install needed)

Open these files directly in any browser:

```
web/cdn_finder.html       ← step 1: find domains
web/url_checker.html      ← step 2: check reachability
```

No Python, no server, no install. The Deep Scan section (TLS + traceroute)
only becomes visible when the local server is also running.

---

### Option 2 — Run with local server (enables Deep Scan)

**Step 1:** Install Python (see below)
**Step 2:** Install dependencies (see below)
**Step 3:** Double-click `start_windows.bat`

---

## Dependencies

### Python

| What | Where to download |
|------|-------------------|
| Python 3.11 (Windows 64-bit) | https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe |
| Python 3.11 (Windows 32-bit) | https://www.python.org/ftp/python/3.11.9/python-3.11.9.exe |
| Python 3.11 (all platforms)  | https://www.python.org/downloads/release/python-3119/ |

> During install: **check the box "Add Python to PATH"** before clicking Install.

---

### Python packages

Two packages are needed: **Flask** and **pywebview**.

#### Method A — Offline install (recommended for filtered networks)

On any PC that has internet access:

1. Run `deps\DOWNLOAD_DEPS.bat` — this downloads all required `.whl` files into the `deps\` folder
2. Copy the entire `sni-finder` folder to the target PC (USB, local share, etc.)
3. Run `start_windows.bat` — it detects the local wheels and installs without internet

#### Method B — Manual download of wheel files

Download these files on any PC, copy them into the `deps\` folder, then run
`start_windows.bat`:

**Flask** and its dependencies:
| Package | Download |
|---------|----------|
| flask | https://pypi.org/project/flask/#files |
| werkzeug | https://pypi.org/project/werkzeug/#files |
| jinja2 | https://pypi.org/project/jinja2/#files |
| click | https://pypi.org/project/click/#files |
| itsdangerous | https://pypi.org/project/itsdangerous/#files |
| markupsafe | https://pypi.org/project/markupsafe/#files |
| blinker | https://pypi.org/project/blinker/#files |

**pywebview** and its dependencies:
| Package | Download |
|---------|----------|
| pywebview | https://pypi.org/project/pywebview/#files |
| pythonnet | https://pypi.org/project/pythonnet/#files |
| clr-loader | https://pypi.org/project/clr-loader/#files |
| proxy-tools | https://pypi.org/project/proxy-tools/#files |

> On the PyPI page for each package: click **"Download files"**, then download
> the `.whl` file matching your Python version and Windows architecture
> (e.g. `...cp311...win_amd64.whl` for Python 3.11 on 64-bit Windows).

Then install from the folder:

```bat
pip install --no-index --find-links=deps\ flask pywebview
```

#### Method C — pip with internet (simplest if pip works)

```bat
pip install flask pywebview
```

---

## Running

### Windows

```bat
start_windows.bat
```

The script automatically:
- Checks for Python
- Detects offline wheels in `deps\` and uses them if found
- Falls back to pip if no local wheels
- Opens the app at http://localhost:7474

### Linux / macOS

```bash
chmod +x start_linux.sh
./start_linux.sh
```

---

## Build — Standalone .exe (no Python needed on target PC)

If you want a single `.exe` file that end users can just double-click with
zero install, build it yourself on a Windows PC that has Python + internet:

```bat
cd build
build_windows.bat
```

Output: `dist\SNI-Finder.exe` — single file, ~30-50MB, works on any Windows
PC without Python installed. This is the best distribution method for users
who cannot install anything.

### Requirements for building

```bat
pip install pyinstaller flask pywebview
```

---

## Project structure

```
sni-finder/
├── README.md
├── requirements.txt
├── server.py              ← Flask backend (TLS check, traceroute, API)
├── start_windows.bat      ← Windows launcher (offline-aware)
├── start_linux.sh         ← Linux/macOS launcher
├── web/
│   ├── cdn_finder.html    ← CDN domain discovery tool
│   └── url_checker.html   ← Reachability + deep scan tool
├── app/
│   └── main.py            ← pywebview desktop wrapper
├── deps/
│   ├── DOWNLOAD_DEPS.bat  ← run this once to populate deps\ offline
│   └── (wheel files go here)
└── build/
    ├── build_windows.bat  ← PyInstaller Windows build
    ├── build_linux.sh     ← PyInstaller Linux build
    └── sni_finder.spec    ← PyInstaller spec (advanced)
```

---

## Tools overview

### CDN Domain Finder (`web/cdn_finder.html`)

Generates curated lists of domains hosted on major CDN providers.

- Providers: Cloudflare, Vercel, Netlify, Fastly, CloudFront, Bunny CDN, Akamai
- Categories: infra / tech / media / tools / education / finance
- Count slider (10–250), shuffle, www variants, deduplication
- Export to `.txt` → load directly into URL Checker

> The `infra` category contains the CDN's own domains (e.g. `workers.dev`,
> `pages.dev`) — these are the most reliably hosted on that CDN and best for SNI.

### URL Checker (`web/url_checker.html`)

Checks reachability of a domain list and measures latency.

- Parallel checks with configurable concurrency and timeout
- 3-sample median latency — more stable than a single ping
- Auto-retry once before marking a domain unreachable
- Color-coded speed: green < 400ms / yellow < 1200ms / red = slow
- Save reachable domains to `.txt`

### Deep Scan (requires local server)

Appears automatically in URL Checker when the server is running.

- **TLS cert check:** Verifies cert issuer against expected CDN certificate
  authorities. A mismatch means a possible filtering NAT / MITM is in the path.
- **Traceroute:** Streams hop-by-hop path and flags Iranian governmental ASNs
  in the route.

Flagged ASNs: AS48159 (TCI), AS44244 (ITC), AS12880 (IPM), AS16322,
AS49100, AS24631, AS58224, AS43754, AS25184, AS39501, AS29049, AS41689, AS57218.

---

## API endpoints (local server at port 7474)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/ping` | GET | Health check |
| `/api/tls` | POST | TLS cert check for one domain |
| `/api/deepscan` | POST | Batch TLS check (streaming) |
| `/api/trace` | POST | Traceroute with ASN flagging (streaming) |

---

## Notes

- The browser-based URL check uses `fetch()` with `no-cors` mode. HTTP status
  codes are hidden by CORS — only reachability (TCP/TLS handshake) is tested.
- Traceroute on Windows uses the built-in `tracert`. On Linux/macOS it prefers
  `mtr` (install with `sudo apt install mtr` or `brew install mtr`) and falls
  back to `traceroute`.
- This tool does not bypass censorship itself — it finds domains that are
  already whitelisted to use as SNI in your own VLESS/xray configs.

---

## License

MIT
