"""Password gate for MNH reading resources."""
import hashlib
import hmac
import os
import time
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse

from app.config import PROJECT_ROOT

router = APIRouter()
RESOURCE_ROOT = (PROJECT_ROOT / "frontend" / "resources").resolve()
COOKIE_NAME = "mnh_reading_access"
COOKIE_TTL = 8 *  60 * 60


def _password():
    return os.getenv("MNH_READING_PASSWORD", "")


def _signature(expires):
    return hmac.new(_password().encode(), str(expires).encode("ascii"), hashlib.sha256).hexdigest()


def _valid_cookie(request):
    if not _password():
        return False
    try:
        expires_text, supplied = request.cookies.get(COOKIE_NAME, "").split(".", 1)
        expires = int(expires_text)
    except (ValueError, TypeError):
        return False
    return expires >= int(time.time()) and hmac.compare_digest(supplied, _signature(expires))


def _login_page(next_path):
    safe_next = next_path if next_path.startswith("/resources/") and not next_path.startswith("//") else "/resources/"
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>MNH Reading Access</title>
<style>*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;padding:20px;background:#f3f1f8;color:#29243a;font:16px system-ui}main{width:min(100%,390px);background:#fff;padding:28px;border:1px solid #ded8eb;border-radius:16px;box-shadow:0 12px 36px #24183b18}h1{font-size:1.45rem}label{display:block;font-weight:600;margin:20px 0 7px}input,button{width:100%;padding:13px;border-radius:9px;font:inherit}input{border:1px solid #b9b1c8}button{margin-top:16px;border:0;background:#4c3478;color:white;font-weight:700}.error{color:#b42318}</style></head>
<body><main><h1>Protected reading</h1><p>Enter the reading password to continue.</p><p id="error" class="error" hidden>Incorrect password. Please try again.</p>
<form id="unlock"><label for="password">Password</label><input id="password" type="password" autocomplete="current-password" required autofocus>
<button type="submit">Unlock reading</button></form></main>
<script>const form=document.getElementById('unlock');form.addEventListener('submit',async e=>{e.preventDefault();const b=form.querySelector('button');b.disabled=true;try{const r=await fetch('/api/reading/unlock',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({password:document.getElementById('password').value})});if(!r.ok){document.getElementById('error').hidden=false;return;}location.replace(NEXT_PATH);}catch(_){alert('Unable to verify the password. Check your connection.');}finally{b.disabled=false;}});</script>
</main></body></html>""".replace("NEXT_PATH", __import__("json").dumps(safe_next))


@router.get("/reading", include_in_schema=False)
async def reading_login(request: Request, next: str = "/resources/"):
    if _valid_cookie(request):
        target = next if next.startswith("/resources/") and not next.startswith("//") else "/resources/"
        return RedirectResponse(target, status_code=303)
    return HTMLResponse(_login_page(next), headers={"Cache-Control": "no-store"})


@router.post("/api/reading/unlock", include_in_schema=False)
async def unlock_reading(request: Request):
    configured = _password()
    if not configured:
        return JSONResponse(status_code=503, content={"ok": False, "error": "Reading access is not configured."})
    try:
        payload = await request.json()
    except Exception:
        payload = {}
    supplied = str((payload or {}).get("password") or "")
    if not hmac.compare_digest(supplied.encode(), configured.encode()):
        return JSONResponse(status_code=401, content={"ok": False, "error": "Incorrect password."})
    expires = int(time.time()) + COOKIE_TTL
    response = JSONResponse({"ok": True})
    secure = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(COOKIE_NAME, f"{expires}.{_signature(expires)}", max_age=COOKIE_TTL,
                        expires=expires, path="/resources", secure=secure, httponly=True, samesite="lax")
    return response


@router.get("/resources/{resource_path:path}", include_in_schema=False)
async def protected_resource(resource_path: str, request: Request):
    if not _valid_cookie(request):
        target = "/resources/" + quote(resource_path, safe="/")
        return RedirectResponse("/reading?next=" + quote(target, safe=""), status_code=303)
    candidate = (RESOURCE_ROOT / resource_path).resolve()
    try:
        candidate.relative_to(RESOURCE_ROOT)
    except ValueError:
        return JSONResponse(status_code=404, content={"error": "Resource not found."})
    if not candidate.is_file():
        return JSONResponse(status_code=404, content={"error": "Resource not found."})
    return FileResponse(candidate, headers={"Cache-Control": "private, no-store"})
