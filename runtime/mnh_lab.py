"""Launch a genuine, loopback-only JupyterLab instance for MNH Calendar.

This launcher never exposes the Python kernel on the network. It uses the
Python interpreter running this script, creates a private token, chooses an
available local port, waits for the server health endpoint, then opens it.
"""
from __future__ import annotations

import argparse
import os
import secrets
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path


def default_workspace() -> Path:
    documents = Path.home() / "Documents"
    return documents / "MNH-Statistical-Workspace"


def available_port(preferred: int = 8888) -> int:
    for port in range(preferred, preferred + 21):
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("No free local port found between 8888 and 8908.")


def wait_until_ready(url: str, token: str, process: subprocess.Popen,
                     timeout: float = 45.0) -> bool:
    endpoint = url.split("?", 1)[0].rsplit("/", 1)[0] + "/api/status"
    request = urllib.request.Request(
        endpoint, headers={"Authorization": "token " + token}
    )
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(request, timeout=2) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.4)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Start the local MNH JupyterLab workspace.")
    parser.add_argument("--workspace", type=Path, default=default_workspace())
    parser.add_argument("--port", type=int, default=8888)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--startup-timeout", type=int, default=45)
    args = parser.parse_args()

    try:
        import jupyterlab  # noqa: F401
        import jupyter_server  # noqa: F401
    except ImportError:
        print(
            "JupyterLab is not installed in this Python environment. "
            "Run runtime\\setup-windows.ps1, then try again.",
            file=sys.stderr,
        )
        return 2

    workspace = args.workspace.expanduser().resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    port = available_port(args.port)
    token = secrets.token_urlsafe(32)
    url = f"http://127.0.0.1:{port}/mnh-dashboard?token={token}"

    command = [
        sys.executable, "-m", "jupyterlab",
        "--no-browser",
        "--ip=127.0.0.1",
        f"--port={port}",
        "--port-retries=0",
        "--ServerApp.allow_remote_access=False",
        "--ServerApp.open_browser=False",
        "--ServerApp.disable_check_xsrf=False",
        f"--ServerApp.root_dir={workspace}",
        f"--ServerApp.token={token}",
    ]
    log_path = workspace / "jupyter-server.log"
    print("MNH Statistical Computing Studio")
    print(f"Python:    {sys.executable}")
    print(f"Workspace: {workspace}")
    print(f"Local URL: {url}")
    print(f"Log file:  {log_path}")
    print("Security:  localhost only; token authentication enabled.")
    print("Keep this terminal open while using JupyterLab. Press Ctrl+C to stop.")

    server_env = {
        **os.environ,
        "JUPYTER_PLATFORM_DIRS": "1",
        "IPYTHONDIR": str(Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "MNHCalendar" / "ipython"),
        "JUPYTER_CONFIG_DIR": str(Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "MNHCalendar" / "jupyter-config"),
        "PYTHONPATH": str(Path(__file__).resolve().parent),
    }
    # OpenBLAS aborts with "Memory allocation still failed" on low-memory
    # Windows sessions when it sizes thread buffers for every core. One thread
    # per library keeps the kernel inside the available memory.
    for key in (
        "OPENBLAS_NUM_THREADS",
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        server_env.setdefault(key, "1")

    with log_path.open("a", encoding="utf-8") as log:
        log.write("\n--- MNH JupyterLab session started ---\n")
        process = subprocess.Popen(
            command,
            cwd=str(workspace),
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            env=server_env,
        )
        if not wait_until_ready(url, token, process, args.startup_timeout):
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
            print(
                f"JupyterLab did not become ready. Inspect: {log_path}",
                file=sys.stderr,
            )
            return 3

        print("Status:    READY")
        if not args.no_browser:
            webbrowser.open(url, new=2)
        try:
            return process.wait()
        except KeyboardInterrupt:
            print("\nStopping the local JupyterLab server...")
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
