"""
SNI Finder — Local Backend Server
Serves the HTML tools and runs deep-scan checks (TLS cert + traceroute/mtr).
Run this first, then open http://localhost:7474 in your browser.
"""

import sys
import os
import json
import subprocess
import threading
import socket
import ssl
import time
import platform
from flask import Flask, send_from_directory, jsonify, request, Response, stream_with_context

# ── Config ─────────────────────────────────────────────────────────────────────
PORT      = 7474
WEB_DIR   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
IS_WIN    = platform.system() == "Windows"
IS_MAC    = platform.system() == "Darwin"

# Iranian governmental ASNs — if these appear in a traceroute, it's a red flag
IRAN_ASNS = {
    "AS48159": "TCI (Telecommunication Infrastructure Co.)",
    "AS44244": "ITC (Iran Telecom)",
    "AS12880": "IPM (Institute for Research in Fundamental Sciences)",
    "AS16322": "Pars Online",
    "AS49100": "Pishgaman",
    "AS24631": "Fanava Group",
    "AS58224": "TCI",
    "AS43754": "Asiatech",
    "AS25184": "Afranet",
    "AS39501": "DATAK ISP",
    "AS29049": "Delta Telecom",
    "AS41689": "Respina Networks",
    "AS57218": "RighTel",
}

# Expected CDN TLS issuer hints per CDN
CDN_CERT_HINTS = {
    "cloudflare": ["cloudflare", "digicert", "Baltimore CyberTrust"],
    "vercel":     ["vercel", "Let's Encrypt", "ZeroSSL"],
    "netlify":    ["netlify", "Let's Encrypt", "ZeroSSL"],
    "fastly":     ["fastly", "GlobalSign", "DigiCert"],
    "cloudfront": ["amazon", "cloudfront", "DigiCert"],
    "bunny":      ["bunny", "Let's Encrypt", "sectigo"],
    "akamai":     ["akamai", "DigiCert", "Symantec"],
}

app = Flask(__name__, static_folder=WEB_DIR)


# ── Static file serving ────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory(WEB_DIR, "cdn_finder.html")

@app.route("/<path:filename>")
def serve_static(filename):
    return send_from_directory(WEB_DIR, filename)


# ── Health check ───────────────────────────────────────────────────────────────
@app.route("/api/ping")
def ping():
    return jsonify({"status": "ok", "version": "1.0.0"})


# ── TLS Certificate Check ──────────────────────────────────────────────────────
@app.route("/api/tls", methods=["POST"])
def tls_check():
    """
    Check TLS certificate for a domain.
    Returns issuer, subject, expiry, and whether it looks like the expected CDN.
    """
    data   = request.get_json(silent=True) or {}
    domain = data.get("domain", "").strip().lstrip("https://").lstrip("http://").split("/")[0]
    cdn    = data.get("cdn", "").lower()

    if not domain:
        return jsonify({"error": "No domain provided"}), 400

    result = _check_tls(domain, cdn)
    return jsonify(result)


def _check_tls(domain, cdn_hint=""):
    """Grab TLS cert info via Python ssl module (no openssl binary needed)."""
    result = {
        "domain":   domain,
        "ok":       False,
        "issuer":   None,
        "subject":  None,
        "expires":  None,
        "cdn_match": None,
        "error":    None,
        "warning":  None,
    }
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((domain, 443), timeout=8) as sock:
            with ctx.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()

        issuer_parts  = dict(x[0] for x in cert.get("issuer", []))
        subject_parts = dict(x[0] for x in cert.get("subject", []))
        not_after     = cert.get("notAfter", "")

        result["ok"]      = True
        result["issuer"]  = issuer_parts.get("organizationName", "Unknown")
        result["subject"] = subject_parts.get("commonName", domain)
        result["expires"] = not_after

        # CDN match heuristic
        if cdn_hint and cdn_hint in CDN_CERT_HINTS:
            hints       = [h.lower() for h in CDN_CERT_HINTS[cdn_hint]]
            issuer_low  = result["issuer"].lower()
            subject_low = result["subject"].lower()
            matched     = any(h in issuer_low or h in subject_low for h in hints)
            result["cdn_match"] = matched
            if not matched:
                result["warning"] = (
                    f"Cert issuer '{result['issuer']}' doesn't match expected {cdn_hint} CAs. "
                    "Possible MITM / filtering NAT."
                )

    except ssl.SSLCertVerificationError as e:
        result["error"]   = f"TLS verify failed: {e}"
        result["warning"] = "Certificate verification failed — strong NAT/MITM signal."
    except socket.timeout:
        result["error"] = "Connection timed out"
    except ConnectionRefusedError:
        result["error"] = "Connection refused (port 443)"
    except Exception as e:
        result["error"] = str(e)

    return result


# ── Traceroute / MTR ───────────────────────────────────────────────────────────
@app.route("/api/trace", methods=["POST"])
def trace():
    """
    Run traceroute (or mtr) against a domain.
    Streams output lines as newline-delimited JSON (ndjson).
    Flags hops that contain Iranian governmental ASNs.
    """
    data   = request.get_json(silent=True) or {}
    domain = data.get("domain", "").strip().lstrip("https://").lstrip("http://").split("/")[0]

    if not domain:
        return jsonify({"error": "No domain provided"}), 400

    def generate():
        yield json.dumps({"type": "start", "domain": domain}) + "\n"

        cmd = _build_trace_cmd(domain)
        if cmd is None:
            yield json.dumps({"type": "error", "msg": "No traceroute/mtr tool found on this system."}) + "\n"
            return

        yield json.dumps({"type": "cmd", "cmd": " ".join(cmd)}) + "\n"

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            for line in proc.stdout:
                line = line.rstrip()
                if not line:
                    continue
                flagged = _check_line_for_asn(line)
                yield json.dumps({
                    "type":    "hop",
                    "line":    line,
                    "flagged": flagged,
                    "reason":  IRAN_ASNS.get(flagged, None) if flagged else None,
                }) + "\n"

            proc.wait()
            yield json.dumps({"type": "done", "returncode": proc.returncode}) + "\n"

        except FileNotFoundError:
            yield json.dumps({"type": "error", "msg": "traceroute/mtr binary not found."}) + "\n"
        except Exception as e:
            yield json.dumps({"type": "error", "msg": str(e)}) + "\n"

    return Response(
        stream_with_context(generate()),
        mimetype="application/x-ndjson",
        headers={"X-Accel-Buffering": "no"},
    )


def _build_trace_cmd(domain):
    """Pick the best available traceroute tool."""
    # Try mtr first (richer output, works on Linux/Mac; Windows needs winmtr)
    if IS_WIN:
        # Windows: tracert (built-in)
        return ["tracert", "-d", "-w", "2000", "-h", "20", domain]
    else:
        # Linux/Mac: prefer mtr, fall back to traceroute
        try:
            subprocess.run(["mtr", "--version"], capture_output=True, check=True)
            return ["mtr", "--report", "--report-cycles", "3", "--no-dns", domain]
        except (FileNotFoundError, subprocess.CalledProcessError):
            pass
        try:
            subprocess.run(["traceroute", "--version"], capture_output=True)
            return ["traceroute", "-n", "-m", "20", "-w", "2", domain]
        except FileNotFoundError:
            pass
    return None


def _check_line_for_asn(line):
    """Return matching Iranian ASN if found in traceroute output line."""
    for asn in IRAN_ASNS:
        if asn.lower() in line.lower():
            return asn
    return None


# ── Batch deep scan ────────────────────────────────────────────────────────────
@app.route("/api/deepscan", methods=["POST"])
def deep_scan():
    """
    Run TLS check on a list of domains concurrently.
    Returns results as streaming ndjson.
    """
    data    = request.get_json(silent=True) or {}
    domains = data.get("domains", [])
    cdn     = data.get("cdn", "")

    if not domains:
        return jsonify({"error": "No domains provided"}), 400

    def generate():
        yield json.dumps({"type": "start", "total": len(domains)}) + "\n"

        results  = [None] * len(domains)
        lock     = threading.Lock()
        done_ref = [0]

        def check_one(i, domain):
            res = _check_tls(domain, cdn)
            with lock:
                done_ref[0] += 1
                results[i]   = res
            return res

        threads = []
        for i, domain in enumerate(domains):
            d = domain.strip().lstrip("https://").lstrip("http://").split("/")[0]
            t = threading.Thread(target=check_one, args=(i, d), daemon=True)
            threads.append(t)
            t.start()

        # Stream progress while threads run
        while any(t.is_alive() for t in threads):
            time.sleep(0.15)
            with lock:
                done = done_ref[0]
            yield json.dumps({"type": "progress", "done": done, "total": len(domains)}) + "\n"

        for t in threads:
            t.join()

        for r in results:
            if r:
                yield json.dumps({"type": "result", "data": r}) + "\n"

        yield json.dumps({"type": "done"}) + "\n"

    return Response(
        stream_with_context(generate()),
        mimetype="application/x-ndjson",
        headers={"X-Accel-Buffering": "no"},
    )


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"""
╔══════════════════════════════════════════════╗
║         SNI Finder — Local Server            ║
╠══════════════════════════════════════════════╣
║  http://localhost:{PORT}                        ║
║  Press Ctrl+C to stop                        ║
╚══════════════════════════════════════════════╝
""")
    app.run(host="127.0.0.1", port=PORT, debug=False, threaded=True)
