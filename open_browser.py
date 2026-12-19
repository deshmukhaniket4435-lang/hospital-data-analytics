"""
Waits for the Flask server /health endpoint to become ready, then opens
the Hospital Data Analytics Dashboard in Google Chrome or the default browser.
"""

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser


CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
]


def wait_for_server(base_url: str, timeout_seconds: float = 45.0) -> bool:
    health_url = base_url.rstrip("/") + "/health"
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(health_url, timeout=1.5) as resp:
                if resp.status == 200:
                    payload = json.loads(resp.read().decode("utf-8"))
                    if payload.get("app") == "hospital-data-analytics":
                        return True
        except Exception:
            time.sleep(0.4)
    return False


def open_in_browser(url: str) -> None:
    chrome_exe = shutil.which("chrome")
    if not chrome_exe:
        for candidate in CHROME_PATHS:
            if os.path.exists(candidate):
                chrome_exe = candidate
                break

    if chrome_exe:
        try:
            subprocess.Popen([chrome_exe, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except Exception:
            pass

    webbrowser.open(url, new=2)


if __name__ == "__main__":
    target_url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000"
    if wait_for_server(target_url):
        open_in_browser(target_url)
        print(f"[SUCCESS] Website is ready and opened at {target_url}")
    else:
        print(f"[WARN] Server did not respond at {target_url}/health within timeout.")
