"""End-to-end smoke test: launch the real local Jupyter server and execute a kernel cell."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "runtime" / "mnh_lab.py"
PYTHON = Path(sys.executable)
WORKSPACE = Path(tempfile.gettempdir()) / "mnh-jupyter-runtime-smoke"
LOG = WORKSPACE / "smoke-server.log"


def wait_for_server(process: subprocess.Popen, timeout: int = 60):
    deadline = time.monotonic() + timeout
    url_pattern = re.compile(r"(http://127\\.0\\.0\\.1:\\d+/mnh-dashboard\\?token=([^\\s]+))")
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Jupyter launcher exited early ({process.returncode}).")
        try:
            content = LOG.read_text(encoding="utf-8", errors="replace")
        except OSError:
            content = ""
        match = url_pattern.search(content)
        if match:
            url, token = match.groups()
            api = url.split("/mnh-dashboard?", 1)[0] + "/api/status"
            request = urllib.request.Request(api, headers={"Authorization": "token " + token})
            try:
                with urllib.request.urlopen(request, timeout=2) as response:
                    if response.status == 200:
                        return token
            except Exception:
                pass
        time.sleep(0.4)
    raise TimeoutError(f"Jupyter server did not become healthy. Log: {LOG}")


def execute_real_kernel_cell():
    from jupyter_client import KernelManager

    manager = KernelManager(kernel_name="mnh-stat8100")
    manager.start_kernel()
    client = manager.blocking_client()
    try:
        client.start_channels()
        client.wait_for_ready(timeout=30)
        code = (
            "import numpy, pandas, scipy, statsmodels, matplotlib, seaborn, openpyxl, pyarrow\n"
            "import pandas as pd\n"
            "sample = pd.DataFrame({'mother_id':[1,2,3], 'birthweight_g':[2800,3100,3500]})\n"
            "assert sample['birthweight_g'].mean() == 3100\n"
            "print('MNH_KERNEL_EXECUTION_OK', sample.shape, round(sample.birthweight_g.mean()))"
        )
        msg_id = client.execute(code)
        output = []
        status = None
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            msg = client.get_iopub_msg(timeout=5)
            if msg.get("parent_header", {}).get("msg_id") != msg_id:
                continue
            msg_type = msg.get("msg_type")
            if msg_type == "stream":
                output.append(msg["content"].get("text", ""))
            elif msg_type == "error":
                raise AssertionError("\n".join(msg["content"].get("traceback", [])))
            elif msg_type == "status" and msg["content"].get("execution_state") == "idle":
                break
        reply = client.get_shell_msg(timeout=15)
        status = reply.get("content", {}).get("status")
        rendered = "".join(output)
        assert status == "ok", f"Kernel returned status={status!r}; output={rendered}"
        assert "MNH_KERNEL_EXECUTION_OK" in rendered, rendered
        return rendered.strip()
    finally:
        client.stop_channels()
        manager.shutdown_kernel(now=True)


def main() -> int:
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    with LOG.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            [str(PYTHON), "-u", str(LAUNCHER), "--workspace", str(WORKSPACE), "--no-browser"],
            stdout=log, stderr=subprocess.STDOUT,
            env={**os.environ, "JUPYTER_PLATFORM_DIRS": "1"},
        )
        try:
            token = wait_for_server(process)
            print("PASS: authenticated Jupyter Server started on loopback.")
            content = LOG.read_text(encoding="utf-8")
            match = re.search(r"http://127\\.0\\.0\\.1:(\\d+)/mnh-dashboard", content)
            assert match, "Dashboard URL was not written to the startup log."
            base = match.group(0).rsplit("/mnh-dashboard", 1)[0]
            dashboard_request = urllib.request.Request(
                base + "/mnh-dashboard",
                headers={"Authorization": "token " + token},
            )
            with urllib.request.urlopen(dashboard_request, timeout=5) as response:
                dashboard_html = response.read().decode("utf-8")
                assert response.status == 200 and "MNH Statistical Computing Studio" in dashboard_html
            overview_request = urllib.request.Request(
                base + "/mnh-dashboard/api/overview",
                headers={"Authorization": "token " + token},
            )
            with urllib.request.urlopen(overview_request, timeout=5) as response:
                overview = response.read()
                assert response.status == 200 and b'"counts"' in overview
            print("PASS: authenticated MNH dashboard and live workspace API are available.")
            print("PASS: " + execute_real_kernel_cell())
            print("PASS: server and MNH STAT 8100 kernel smoke test completed.")
            return 0
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == "__main__":
    raise SystemExit(main())
