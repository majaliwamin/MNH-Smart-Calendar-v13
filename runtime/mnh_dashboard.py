"""Lightweight MNH home dashboard served by the authenticated Jupyter Server."""
from __future__ import annotations

import inspect
import json
import platform
from datetime import datetime, timezone
from pathlib import PurePosixPath

from jupyter_server.base.handlers import JupyterHandler
from jupyter_server.utils import url_path_join
from tornado import web

DATA_EXTENSIONS = {".csv", ".xlsx", ".xls", ".parquet", ".feather", ".tsv"}


async def _overview(contents_manager, max_items: int = 600) -> dict:
    """Return a bounded, read-only summary of workspace files."""
    files = []
    counts = {"notebooks": 0, "datasets": 0, "scripts": 0, "figures": 0}
    stack = [("", 0)]
    visited = 0
    while stack and visited < max_items:
        parent, depth = stack.pop()
        try:
            model = contents_manager.get(parent, content=True)
            if inspect.isawaitable(model):
                model = await model
        except Exception:
            continue
        for item in model.get("content") or []:
            visited += 1
            if visited > max_items:
                break
            path = item.get("path", "")
            name = PurePosixPath(path).name
            if not name or name.startswith("."):
                continue
            kind = item.get("type")
            if kind == "directory" and depth < 3:
                stack.append((path, depth + 1))
                continue
            if kind not in {"file", "notebook"}:
                continue
            suffix = PurePosixPath(name).suffix.lower()
            if suffix == ".ipynb":
                counts["notebooks"] += 1
                category = "notebook"
            elif suffix in DATA_EXTENSIONS:
                counts["datasets"] += 1
                category = "dataset"
            elif suffix in {".py", ".r", ".sql"}:
                counts["scripts"] += 1
                category = "script"
            elif suffix in {".png", ".jpg", ".jpeg", ".svg", ".pdf"}:
                counts["figures"] += 1
                category = "figure"
            else:
                category = "file"
            files.append({
                "name": name,
                "path": path,
                "type": category,
                "last_modified": (
                    item.get("last_modified").isoformat()
                    if hasattr(item.get("last_modified"), "isoformat")
                    else item.get("last_modified")
                ),
                "size": item.get("size"),
            })
    files.sort(key=lambda x: x.get("last_modified") or "", reverse=True)
    return {
        "counts": counts,
        "recent": files[:10],
        "workspace": str(getattr(contents_manager, "root_dir", "")),
        "python_version": platform.python_version(),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "truncated": visited >= max_items,
    }


class DashboardHandler(JupyterHandler):
    @web.authenticated
    def get(self):
        self.set_header("Content-Type", "text/html; charset=utf-8")
        self.finish(DASHBOARD_HTML)


class OverviewHandler(JupyterHandler):
    @web.authenticated
    async def get(self):
        self.set_header("Content-Type", "application/json")
        self.finish(json.dumps(await _overview(self.contents_manager)))


DASHBOARD_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MNH Statistical Computing Studio</title>
<style>
:root{color-scheme:light;--bg:#f4f6fb;--panel:#fff;--ink:#18243a;--muted:#66748b;--line:#e4e9f2;--blue:#294b91;--blue2:#eaf0ff;--green:#16845b;--shadow:0 8px 28px rgba(28,45,80,.07)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 "Segoe UI",Arial,sans-serif}
.shell{max-width:1440px;margin:auto;padding:26px 30px 42px}.top{display:flex;justify-content:space-between;align-items:center;gap:18px;margin-bottom:30px}
.brand{display:flex;gap:13px;align-items:center}.logo{width:46px;height:46px;border-radius:13px;background:var(--blue);color:#fff;display:grid;place-items:center;font-size:23px;font-weight:700}
h1{font-size:21px;line-height:1.2;margin:0 0 4px}.sub,.muted{color:var(--muted)}.sub{font-size:12px}
.status{display:flex;align-items:center;gap:8px;padding:8px 12px;border:1px solid var(--line);border-radius:30px;background:var(--panel);font-size:12px}
.dot{width:8px;height:8px;border-radius:50%;background:#d69a2d}.dot.ok{background:var(--green)}
.welcome{margin:0 0 20px}.welcome h2{font-size:25px;margin:0 0 4px}.welcome p{margin:0;color:var(--muted)}
.metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:20px 0 26px}
.metric,.panel,.action{background:var(--panel);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow)}
.metric{padding:17px 18px}.metric .label{color:var(--muted);font-size:12px}.metric .value{font-size:25px;font-weight:700;margin-top:5px}
.section-title{font-size:15px;font-weight:700;margin:0 0 12px}
.actions{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin-bottom:25px}
.action{display:block;padding:18px;text-decoration:none;color:inherit;transition:transform .15s,border-color .15s}.action:hover{transform:translateY(-2px);border-color:#9aadd6}
.ico{width:38px;height:38px;border-radius:11px;background:var(--blue2);color:var(--blue);display:grid;place-items:center;font-size:19px;margin-bottom:12px}
.action strong{display:block;font-size:14px;margin-bottom:3px}.action span{color:var(--muted);font-size:12px}
.lower{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(260px,.8fr);gap:16px}
.panel{padding:19px}.panel-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px}
.link{color:var(--blue);text-decoration:none;font-size:12px;font-weight:600}
.file{display:flex;align-items:center;gap:11px;padding:11px 0;border-top:1px solid var(--line);min-width:0}
.file:first-child{border-top:0}.file-ico{width:34px;height:34px;display:grid;place-items:center;background:#f1f4fa;border-radius:9px;flex:none}
.file-info{min-width:0;flex:1}.file-name{display:block;color:var(--ink);text-decoration:none;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-weight:600}
.file-meta{font-size:11px;color:var(--muted)}.empty{padding:25px 5px;color:var(--muted);text-align:center}
.tools{display:grid;gap:9px}.tool{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-bottom:1px solid var(--line)}.tool:last-child{border:0}
.pill{font-size:11px;border-radius:20px;padding:3px 8px;background:#eef2f8;color:#53627a;white-space:nowrap}.pill.ok{background:#e7f6ef;color:#14764f}
.foot{margin-top:20px;color:var(--muted);font-size:11px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
@media(max-width:900px){.metrics{grid-template-columns:repeat(2,1fr)}.actions{grid-template-columns:repeat(2,1fr)}.lower{grid-template-columns:1fr}}
@media(max-width:560px){.shell{padding:18px 14px}.top{align-items:flex-start}.status{font-size:11px}.welcome h2{font-size:21px}.actions{gap:9px}.action{padding:14px}.metrics{gap:9px}.metric{padding:13px}}
</style></head>
<body><main class="shell">
<header class="top"><div class="brand"><div class="logo">M</div><div><h1>MNH Statistical Computing Studio</h1><div class="sub">A local research computing workspace</div></div></div><div class="status"><i class="dot" id="serverDot"></i><span id="serverStatus">Checking local server…</span></div></header>
<section class="welcome"><h2>Research workspace</h2><p>Analyse data, run reproducible Python notebooks and prepare research outputs.</p></section>
<section class="metrics">
<div class="metric"><div class="label">Notebooks</div><div class="value" id="notebooks">—</div></div>
<div class="metric"><div class="label">Datasets</div><div class="value" id="datasets">—</div></div>
<div class="metric"><div class="label">Active kernels</div><div class="value" id="kernels">—</div></div>
<div class="metric"><div class="label">Python environment</div><div class="value" style="font-size:17px;padding-top:7px" id="python">Local</div></div>
</section>
<h3 class="section-title">Workspace</h3>
<section class="actions">
<a class="action" href="/lab"><div class="ico">▤</div><strong>Open JupyterLab</strong><span>Open the full notebook environment</span></a>
<a class="action" href="/lab/tree/"><div class="ico">▣</div><strong>Browse files</strong><span>Notebooks, scripts and research data</span></a>
<a class="action" href="/lab/tree/"><div class="ico">⇧</div><strong>Manage datasets</strong><span>Upload and inspect CSV, Excel and Parquet</span></a>
<a class="action" href="/lab"><div class="ico">＋</div><strong>New notebook</strong><span>Create a notebook using the JupyterLab Launcher</span></a>
</section>
<section class="lower">
<div class="panel"><div class="panel-head"><h3 class="section-title" style="margin:0">Recent workspace files</h3><a class="link" href="/lab/tree/">Open file browser →</a></div><div id="recent"><div class="empty">Loading workspace files…</div></div></div>
<div class="panel"><h3 class="section-title">Environment health</h3><div class="tools">
<div class="tool"><span>Jupyter Server</span><span class="pill" id="jupyterState">Checking</span></div>
<div class="tool"><span>Python kernel</span><span class="pill" id="kernelState">Checking</span></div>
<div class="tool"><span>Workspace storage</span><span class="pill ok">Local files</span></div>
<div class="tool"><span>Execution mode</span><span class="pill ok">On this computer</span></div>
</div><p class="muted" style="font-size:12px;margin:17px 0 0">Your notebooks and datasets remain in your local MNH statistical workspace.</p></div>
</section>
<footer class="foot"><span id="workspacePath">Local workspace · Protected by Jupyter authentication</span><span id="updated">Live status</span></footer>
</main>
<script>
const $=id=>document.getElementById(id);
async function json(url){const r=await fetch(url,{credentials:"same-origin",headers:{"Accept":"application/json"}});if(!r.ok)throw new Error("HTTP "+r.status);return r.json()}
function niceDate(v){if(!v)return "Date unavailable";const d=new Date(v);return isNaN(d)?"Date unavailable":d.toLocaleString()}
function iconFor(t){return ({notebook:"▤",dataset:"▦",script:"</>",figure:"▧"})[t]||"▧"}
async function refresh(){
 try{
  const [overview,status,kernels,sessions]=await Promise.all([json("/mnh-dashboard/api/overview"),json("./api/status"),json("./api/kernels"),json("./api/sessions")]);
  $("notebooks").textContent=overview.counts.notebooks;$("datasets").textContent=overview.counts.datasets;
  $("kernels").textContent=kernels.length;$("python").textContent="Python "+overview.python_version;
  $("serverDot").classList.add("ok");$("serverStatus").textContent="Local server connected";
  $("jupyterState").textContent="Running";$("jupyterState").className="pill ok";
  $("kernelState").textContent=kernels.length?kernels.length+" available":"No active kernels";$("kernelState").className="pill "+(kernels.length?"ok":"");
  $("workspacePath").textContent=overview.workspace||"Local workspace";
  const items=overview.recent||[];
  $("recent").innerHTML=items.length?items.map(f=>'<div class="file"><div class="file-ico">'+iconFor(f.type)+'</div><div class="file-info"><a class="file-name" href="/lab/tree/'+f.path.split("/").map(encodeURIComponent).join("/")+'">'+f.name.replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))+'</a><div class="file-meta">'+f.type+' · '+niceDate(f.last_modified)+'</div></div></div>').join(""):'<div class="empty">No workspace files yet. Open JupyterLab to create your first notebook or upload data.</div>';
  $("updated").textContent="Updated "+new Date().toLocaleTimeString();
 }catch(e){$("serverStatus").textContent="Server status unavailable";$("jupyterState").textContent="Unavailable";$("kernelState").textContent="Unavailable";$("recent").innerHTML='<div class="empty">Could not retrieve workspace information. Open JupyterLab directly and check the server log if this persists.</div>';}
}
refresh();setInterval(refresh,15000);
</script></body></html>"""


def _jupyter_server_extension_points():
    return [{"module": "mnh_dashboard"}]


def load_jupyter_server_extension(serverapp):
    base = serverapp.web_app.settings["base_url"]
    serverapp.web_app.add_handlers(
        ".*",
        [
            (url_path_join(base, "mnh-dashboard"), DashboardHandler),
            (url_path_join(base, "mnh-dashboard/"), DashboardHandler),
            (url_path_join(base, "mnh-dashboard/api/overview"), OverviewHandler),
        ],
    )
    serverapp.log.info("MNH Statistical Computing Studio dashboard extension loaded.")
