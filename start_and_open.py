"""Run the development server and open the browser after its health check."""
from pathlib import Path
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser

BASE_DIR = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8080"


def start_server():
    process = subprocess.Popen(
        [sys.executable, str(BASE_DIR / "manage.py"), "runserver", "127.0.0.1:8080", "--noreload"],
        cwd=BASE_DIR,
    )
    try:
        for _ in range(30):
            if process.poll() is not None:
                return process.returncode
            try:
                with urllib.request.urlopen(URL + "/health/", timeout=2) as response:
                    if response.status == 200:
                        webbrowser.open(URL)
                        return process.wait()
            except (urllib.error.URLError, TimeoutError):
                time.sleep(1)
        print("The local application did not become healthy. Check DATABASE_URL and run migrations.")
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait()


if __name__ == "__main__":
    sys.exit(start_server())
