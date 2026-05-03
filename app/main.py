"""
SNI Finder — Desktop App Entry Point
Wraps the Flask server + HTML tools in a native window using pywebview.
"""

import sys
import os
import threading
import time
import webbrowser

# Add parent dir to path so we can import server
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PORT = 7474

def start_flask():
    """Start Flask in a background thread."""
    import server
    server.app.run(host="127.0.0.1", port=PORT, debug=False, threaded=True, use_reloader=False)


def wait_for_server(timeout=10):
    """Poll until Flask is ready."""
    import urllib.request
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/ping", timeout=1)
            return True
        except Exception:
            time.sleep(0.15)
    return False


def main():
    # Start Flask in background
    t = threading.Thread(target=start_flask, daemon=True)
    t.start()

    try:
        import webview  # pywebview
        if not wait_for_server():
            print("Server didn't start in time — opening browser instead.")
            webbrowser.open(f"http://127.0.0.1:{PORT}")
            t.join()
            return

        window = webview.create_window(
            title   = "SNI Finder",
            url     = f"http://127.0.0.1:{PORT}",
            width   = 960,
            height  = 800,
            min_size= (720, 600),
            background_color="#080b0f",
        )
        webview.start()

    except ImportError:
        # pywebview not available — fall back to browser
        print("pywebview not found — opening in default browser.")
        if not wait_for_server():
            print("Server failed to start.")
            return
        webbrowser.open(f"http://127.0.0.1:{PORT}")
        # Keep alive
        try:
            t.join()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
