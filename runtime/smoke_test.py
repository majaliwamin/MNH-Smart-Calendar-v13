"""End-to-end smoke test: launch the real local Jupyter server and execute a kernel cell."""
from __future__ import annotations

import json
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

# Keep numerical libraries within the memory available on low-memory Windows
# hosts; OpenBLAS otherwise aborts the kernel while importing NumPy.
for _blas_name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_blas_name, "1")


def wait_for_server(process: subprocess.Popen, timeout: int = 60):
    deadline = time.monotonic() + timeout
    url_pattern = re.compile(r"(http://127\.0\.0\.1:\d+/mnh-dashboard\?token=([^\s]+))")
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
    from queue import Empty

    from jupyter_client import KernelManager

    manager = KernelManager(kernel_name="mnh-stat8100")
    kernel_log = WORKSPACE / "kernel-startup.log"
    log_handle = kernel_log.open("wb")
    # Never let another interpreter's site-packages leak into this kernel.
    kernel_env = {
        key: value for key, value in os.environ.items() if key != "PYTHONPATH"
    }
    try:
        manager.start_kernel(
            stdout=log_handle, stderr=subprocess.STDOUT, env=kernel_env
        )
    except Exception as error:
        log_handle.close()
        raise RuntimeError(f"Could not start kernel mnh-stat8100: {error}") from error
    client = manager.blocking_client()
    try:
        client.start_channels()
        try:
            client.wait_for_ready(timeout=30)
        except RuntimeError as error:
            details = kernel_log.read_text(encoding="utf-8", errors="replace")[-2000:]
            raise RuntimeError(
                f"Kernel mnh-stat8100 did not become ready: {error}. "
                f"alive={manager.is_alive()} startup_log={details!r}"
            ) from error
        code = (
            "import numpy, pandas, scipy, statsmodels, matplotlib, seaborn, openpyxl, pyarrow\n"
            "import pandas as pd\n"
            "sample = pd.DataFrame({'mother_id':[1,2,3], 'birthweight_g':[2800,3100,3500]})\n"
            "mean = sample['birthweight_g'].mean()\n"
            "median = sample['birthweight_g'].median()\n"
            "assert round(mean) == 3133 and median == 3100\n"
            "print('MNH_KERNEL_EXECUTION_OK', sample.shape, round(mean), median)\n"
        )
        msg_id = client.execute(code)
        output = []
        errors = []
        diagnostics = []
        idle_seen = False
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            try:
                msg = client.get_iopub_msg(timeout=0.5)
            except Empty:
                if not manager.is_alive():
                    diagnostics.append("kernel exited while waiting for iopub output")
                    break
                continue
            if msg.get("parent_header", {}).get("msg_id") != msg_id:
                continue
            msg_type = msg.get("msg_type")
            if msg_type == "stream":
                output.append(msg["content"].get("text", ""))
            elif msg_type == "error":
                errors.append("\n".join(msg["content"].get("traceback", [])))
            elif msg_type == "status" and msg["content"].get("execution_state") == "idle":
                idle_seen = True
                break

        reply = None
        while time.monotonic() < deadline:
            try:
                candidate = client.get_shell_msg(timeout=0.5)
            except Empty:
                if not manager.is_alive():
                    diagnostics.append("kernel exited while waiting for the execute reply")
                    break
                continue
            if candidate.get("parent_header", {}).get("msg_id") != msg_id:
                continue
            if candidate.get("msg_type") == "execute_reply":
                reply = candidate
                break

        rendered = "".join(output)
        if errors:
            raise AssertionError("Kernel raised:\n" + "\n".join(errors))
        if not idle_seen:
            raise AssertionError(
                "Kernel never reported idle before the deadline. "
                f"alive={manager.is_alive()} output={rendered!r} diagnostics={diagnostics}"
            )
        if reply is None:
            raise AssertionError(
                "Kernel never returned an execute_reply before the deadline. "
                f"alive={manager.is_alive()} output={rendered!r} diagnostics={diagnostics}"
            )
        status = reply.get("content", {}).get("status")
        assert status == "ok", f"Kernel returned status={status!r}; output={rendered}"
        assert "MNH_KERNEL_EXECUTION_OK" in rendered, rendered
        return rendered.strip()
    finally:
        try:
            client.stop_channels()
        finally:
            manager.shutdown_kernel(now=True)
            log_handle.close()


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
            match = re.search(r"http://127\.0\.0\.1:(\d+)/mnh-dashboard", content)
            assert match, "Dashboard URL was not written to the startup log."
            base = match.group(0).rsplit("/mnh-dashboard", 1)[0]
            for endpoint in ("/api/status", "/api/kernels", "/api/sessions"):
                request = urllib.request.Request(
                    base + endpoint, headers={"Authorization": "token " + token}
                )
                with urllib.request.urlopen(request, timeout=5) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                    assert response.status == 200, (endpoint, response.status)
                    assert payload is not None, endpoint
            print("PASS: /api/status, /api/kernels and /api/sessions respond.")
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
