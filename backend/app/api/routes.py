"""Versioned-compatible REST endpoints used by the web and Flutter clients."""
import json
import hmac
import logging
import os
import re
import time
from contextlib import contextmanager
from functools import wraps
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, Body, Cookie, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse, FileResponse
from app.config import DATA_DIR
from app.database.connection import database, DB_LOCK
from app.services.audit_service import write_activity, VISIBLE_ROLES
from app.services.backup_service import list_backups, make_backup
from app.class_rep.documents import ingest as ingest_crara_resource, delete_source_documents as delete_crara_resource_index
from app.class_rep.documents import DocumentError as CRARADocumentError
from app.class_rep.documents import ensure_resource_indexed as ensure_crara_resource_indexed

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")
ALLOWED_COLLECTIONS = {"cells", "resources", "settings", "modules", "facilitators", "examinations", "recurring", "communications"}
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_. –-]{0,99}$")


def _safe_documents(rows):
    """Skip malformed or non-object stored documents so one bad row cannot break downloads."""
    documents = []
    for row in rows:
        try:
            data = json.loads(row["data"])
        except (TypeError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        documents.append({"col": row["col"], "id": row["id"], "data": data})
    return documents


def _collections_from_documents(documents):
    collections = {}
    for item in documents:
        collections.setdefault(item["col"], {})[item["id"]] = item["data"]
    return collections


def _export_rows():
    try:
        with database() as connection:
            return connection.execute(
                "SELECT col,id,data FROM docs "
                "WHERE substr(col,1,5) <> 'cara_' AND substr(col,1,12) <> 'public_chat_' AND substr(col,1,6) <> 'exams_' "
                "ORDER BY col,id"
            ).fetchall()
    except Exception as exc:
        logger.exception("Export document query failed")
        raise HTTPException(500, f"Export document query failed: {type(exc).__name__}: {exc}") from exc


CANONICAL_RECURRING = {
    "journal-club": ("Journal Club", "Tuesday", "13:00–14:00"),
    "seminar-mnh": ("Seminar in MNH", "Thursday", "10:00–12:00"),
}

from app.services.schedule import (DEFAULT_SESSION_RANGES, WEEKDAY_NAMES, WEEK_START,
                                    minutes as _minutes_checked, cell_interval as _cell_interval)  # noqa: E402


def _minutes(value: str) -> int | None:
    return _minutes_checked(value)


def _validate_restore_intervals(cleaned):
    intervals = []
    recurring = []
    for collection, item_id, raw_data, _ in cleaned:
        data = json.loads(raw_data)
        if collection == "cells":
            interval = _cell_interval(item_id, data)
            if interval:
                intervals.append((str(data.get("weekStart") or "2026-11-16"), *interval))
        elif collection == "recurring":
            recurring.append(data)
    by_day = {}
    for week_key, day, start, end, label in intervals:
        key = (week_key, day)
        for other_start, other_end, other_label in by_day.setdefault(key, []):
            if start < other_end and end > other_start:
                raise HTTPException(400, f"Backup contains overlapping sessions: {label} and {other_label}.")
        by_day[key].append((start, end, label))
    weekday_index = {name.lower(): index for index, name in enumerate(WEEKDAY_NAMES)}
    for recurring_item in recurring:
        recurring_day = weekday_index.get(str(recurring_item.get("day", "")).strip().lower())
        if recurring_day is None:
            continue
        match = re.fullmatch(r"\s*(\d{1,2}:\d{2})\s*[–-]\s*(\d{1,2}:\d{2})\s*", str(recurring_item.get("time", "")))
        if not match:
            continue
        start, end = _minutes(match.group(1)), _minutes(match.group(2))
        if start is None or end is None or end <= start:
            continue
        recurring_title = str(recurring_item.get("title", "")).strip().lower()
        recurring_sessions = [entry for (week_key, day_key), entries in by_day.items() if day_key == recurring_day for entry in entries]
        for other_start, other_end, other_title in recurring_sessions:
            if other_title.strip().lower() == recurring_title:
                continue
            if other_start < end and other_end > start:
                raise HTTPException(400, f"Backup contains a {recurring_item.get('day')} session overlapping a recurring activity.")


@contextmanager
def _shared_write_lock():
    """Serialize timetable mutations so concurrent devices cannot pass the same clash check."""
    if os.getenv("DATABASE_URL", "").strip():
        # Transaction-scoped PostgreSQL advisory lock coordinates all app workers/instances.
        with database() as connection:
            connection.execute("SELECT pg_advisory_xact_lock(20261116, 1500)")
            yield
    else:
        # SQLite's process lock is re-entrant because database() acquires it too.
        with DB_LOCK:
            yield


def serialised_shared_write(handler):
    @wraps(handler)
    def wrapped(*args, **kwargs):
        with _shared_write_lock():
            return handler(*args, **kwargs)
    return wrapped


def current_session(mnh_session: str | None = None):
    """Compatibility helper for the password-free shared workspace."""
    return {"role": "public"}


def require_editor(mnh_session: str | None = None):
    """Legacy write guard; shared workspace writes are open."""
    return {"role": "public"}


RESOURCE_UPLOAD_DIR = DATA_DIR / "resource_uploads"
RESOURCE_FILE_TYPES = {
    ".pdf": "application/pdf", ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".csv": "text/csv", ".xls": "application/vnd.ms-excel",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
    ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".aac": "audio/aac",
    ".ogg": "audio/ogg", ".opus": "audio/ogg", ".flac": "audio/flac", ".webm": "audio/webm",
}
MAX_RESOURCE_FILE_BYTES = 25 * 1024 * 1024


@router.post("/resources/upload")
async def upload_resource_file(file: UploadFile = File(...)):
    require_editor()
    original_name = Path(file.filename or "resource").name
    extension = Path(original_name).suffix.lower()
    if extension not in RESOURCE_FILE_TYPES:
        raise HTTPException(415, "Choose a PDF, DOC/DOCX, CSV, XLS/XLSX, JPG, PNG, WEBP or audio file.")
    RESOURCE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    file_id = uuid4().hex
    destination = RESOURCE_UPLOAD_DIR / (file_id + extension)
    size = 0
    try:
        with destination.open("wb") as output:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk: break
                size += len(chunk)
                if size > MAX_RESOURCE_FILE_BYTES: raise HTTPException(413, "The maximum file size is 25 MB.")
                output.write(chunk)
        if size == 0: raise HTTPException(400, "The selected file is empty.")
    except HTTPException:
        destination.unlink(missing_ok=True); raise
    except OSError as exc:
        destination.unlink(missing_ok=True)
        logger.exception("Resource file upload failed")
        raise HTTPException(500, "The file could not be saved.") from exc
    finally:
        await file.close()
    crara_index = None
    try:
        crara_index = ingest_crara_resource(original_name, destination.read_bytes(), owner_id="shared", source_id=file_id)
        index_status = "indexed"
    except CRARADocumentError as exc:
        index_status = "unavailable"
        logger.warning("CRARA resource indexing skipped file_id=%s filename=%s reason=%s", file_id, original_name, str(exc))
    except Exception:
        index_status = "failed"
        logger.exception("CRARA resource indexing failed file_id=%s filename=%s", file_id, original_name)
    return {"id": file_id, "url": "/api/resources/files/" + file_id,
            "filename": original_name, "size": size, "contentType": RESOURCE_FILE_TYPES[extension],
            "crara_indexing": index_status, "crara_document_id": crara_index.get("id") if crara_index else None}




@router.post("/resources/sync")
def sync_resources_for_crara(payload: dict = Body(...)):
    """Mirror the complete Firestore Resources snapshot into the shared SQL read model.

    This endpoint only upserts supplied records; an empty/offline Firestore snapshot
    never deletes the existing shared inventory.
    """
    try:
        items = payload.get("resources")
        if not isinstance(items, list) or len(items) > 500:
            raise HTTPException(400, "Provide a resources array containing no more than 500 records.")
        synced = 0
        indexed = 0
        indexing_unavailable = 0
        now = int(time.time() * 1000)

        def safe_int(value):
            try:
                return int(value or 0)
            except (TypeError, ValueError, OverflowError):
                return 0
        for item in items:
            if not isinstance(item, dict):
                continue
            item_id = str(item.get("id") or "").strip()
            data = item.get("data")
            if not NAME.fullmatch(item_id) or not isinstance(data, dict):
                continue
            clean = {
                "title": str(data.get("title") or "")[:180],
                "url": str(data.get("url") or "")[:1200],
                "note": str(data.get("note") or "")[:3000],
                "category": str(data.get("category") or "Others")[:80],
                "createdAt": safe_int(data.get("createdAt")),
                "fileId": str(data.get("fileId") or "")[:64],
                "fileName": str(data.get("fileName") or "")[:255],
                "fileSize": max(0, safe_int(data.get("fileSize"))),
            }
            if not clean["title"] or not clean["url"]:
                continue
            with database() as connection:
                connection.execute(
                    "INSERT INTO docs(col,id,data,updated_at) VALUES(?,?,?,?) "
                    "ON CONFLICT(col,id) DO UPDATE SET data=excluded.data,updated_at=excluded.updated_at",
                    ("resources", item_id, json.dumps(clean, ensure_ascii=False), now),
                )
            synced += 1
            if clean["fileId"]:
                try:
                    ensure_crara_resource_indexed(clean["fileId"], clean["fileName"] or clean["title"])
                    indexed += 1
                except CRARADocumentError as exc:
                    indexing_unavailable += 1
                    logger.warning("CRARA resource backfill unavailable resource_id=%s reason=%s", item_id, str(exc))
                except Exception:
                    indexing_unavailable += 1
                    logger.exception("CRARA resource backfill failed resource_id=%s", item_id)
        return {"synced": synced, "indexed": indexed, "indexing_unavailable": indexing_unavailable}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("resources/sync failed")
        raise HTTPException(503, "Resources sync temporarily unavailable.") from exc


@router.delete("/resources/sync/{resource_id}")
def remove_synced_resource_for_crara(resource_id: str):
    """Remove a deleted Firestore resource from CRARA's shared inventory."""
    if not NAME.fullmatch(resource_id):
        raise HTTPException(404, "Resource not found.")
    with database() as connection:
        connection.execute("DELETE FROM docs WHERE col='resources' AND id=?", (resource_id,))
    return {"ok": True}


@router.get("/resources/files/{file_id}")
def get_resource_file(file_id: str, name: str | None = None):
    if not re.fullmatch(r"[a-f0-9]{32}", file_id): raise HTTPException(404, "Resource file not found.")
    for extension, content_type in RESOURCE_FILE_TYPES.items():
        candidate = RESOURCE_UPLOAD_DIR / (file_id + extension)
        if candidate.is_file():
            download_name = Path(name or candidate.name).name
            if Path(download_name).suffix.lower() != extension: download_name = candidate.name
            return FileResponse(candidate, media_type=content_type, filename=download_name, content_disposition_type="inline")
    raise HTTPException(404, "Resource file not found.")


@router.delete("/resources/files/{file_id}")
def delete_resource_file(file_id: str):
    require_editor()
    if not re.fullmatch(r"[a-f0-9]{32}", file_id): raise HTTPException(404, "Resource file not found.")
    for extension in RESOURCE_FILE_TYPES:
        candidate = RESOURCE_UPLOAD_DIR / (file_id + extension)
        if candidate.is_file():
            candidate.unlink()
            delete_crara_resource_index(file_id)
            return {"ok": True}
    raise HTTPException(404, "Resource file not found.")


@router.get("/ping")
def ping():
    return {"ok": True, "storage": "shared"}


@router.get("/health")
def health():
    with database() as c:
        count = c.execute("SELECT COUNT(*) FROM docs").fetchone()[0]
        last = c.execute("SELECT MAX(at) FROM audit").fetchone()[0]
    backups = list_backups()
    return {"ok": True, "storage": "shared",
            "storage_backend": "postgresql" if os.getenv("DATABASE_URL", "").strip() else "sqlite",
            "documents": count, "last_change": last, "backup_count": len(backups),
            "last_backup": backups[0].stat().st_mtime if backups else None}


@router.get("/export/timetable.xlsx")
def export_timetable_xlsx(modules: str | None = None, week_start: date | None = None):
    """Download an independent, editable Excel copy of the Monday–Sunday timetable.

    `modules` is an optional comma-separated list of module codes to include
    (defaults to the three programme modules).
    """
    try:
        from app.services.excel_export import build_timetable_workbook
    except ImportError as exc:
        raise HTTPException(503, "Excel export is unavailable: install backend requirements (openpyxl).") from exc
    except Exception as exc:
        logger.exception("Excel export module import failed")
        raise HTTPException(500, f"Excel export is unavailable: {type(exc).__name__}: {exc}") from exc
    rows = _export_rows()
    collections = _collections_from_documents(_safe_documents(rows))
    selected = [code for code in (modules or "").split(",") if code.strip()]
    if week_start is not None and week_start.weekday() != 0:
        raise HTTPException(400, "The export week must start on a Monday.")
    try:
        payload = build_timetable_workbook(collections, selected or None, week_start)
    except Exception as exc:
        logger.exception("Excel timetable export failed during rendering")
        raise HTTPException(500, f"Excel export could not be rendered: {type(exc).__name__}: {exc}") from exc
    filename = "MNH-Smart-Calendar-Editable-Timetable.xlsx"
    return StreamingResponse(BytesIO(payload), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-store"})


@router.get("/export/timetable.pdf")
def export_timetable_pdf(modules: str | None = None, week_start: date | None = None, theme: str = "dark", font_scale: float = 1.0):
    """Render and download the MNH timetable PDF.

    `modules` is an optional comma-separated list of module codes to include.
    """
    try:
        from app.services.pdf_export import build_timetable_pdf
    except ImportError as exc:
        raise HTTPException(503, "PDF export is unavailable: install backend requirements (reportlab).") from exc
    except Exception as exc:
        logger.exception("PDF export module import failed")
        raise HTTPException(500, f"PDF export is unavailable: {type(exc).__name__}: {exc}") from exc
    rows = _export_rows()
    collections = _collections_from_documents(_safe_documents(rows))
    selected = [code for code in (modules or "").split(",") if code.strip()]
    if week_start is not None and week_start.weekday() != 0:
        raise HTTPException(400, "The export week must start on a Monday.")
    if not 0.85 <= font_scale <= 1.15:
        raise HTTPException(400, "PDF font scale must be between 0.85 and 1.15.")
    try:
        payload = build_timetable_pdf(collections, selected or None, week_start, theme, font_scale)
    except Exception as exc:
        logger.exception("PDF timetable export failed during rendering")
        raise HTTPException(500, f"PDF export could not be rendered: {type(exc).__name__}: {exc}") from exc
    if not payload or not payload.startswith(b"%PDF"):
        logger.error("PDF timetable renderer returned an empty or invalid document")
        raise HTTPException(500, "PDF export returned an invalid document. Please try again.")
    filename = "MNH-Smart-Calendar-Timetable.pdf"
    return StreamingResponse(BytesIO(payload), media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-store"})


@router.get("/export/modules")
def export_module_list():
    """The module catalogue for the export selection UI (defaults + stored modules)."""
    from app.services.excel_export import module_catalogue
    with database() as connection:
        rows = connection.execute("SELECT col,id,data FROM docs WHERE col IN ('modules','facilitators')").fetchall()
    collections = {"modules": {}, "facilitators": {}}
    for row in rows:
        try:
            collections[row["col"]][row["id"]] = json.loads(row["data"])
        except (TypeError, json.JSONDecodeError):
            continue
    return {"modules": module_catalogue(collections)}


@router.get("/analytics")
def analytics(year: int | None = None):
    with database() as connection:
        rows = connection.execute(
            "SELECT col,id,data FROM docs WHERE col IN ('cells','modules','facilitators','examinations')"
        ).fetchall()

    modules = {}
    facilitators = {}
    examinations = []
    sessions = []
    for row in rows:
        data = json.loads(row["data"])
        if row["col"] == "modules":
            modules[row["id"]] = data
        elif row["col"] == "facilitators":
            facilitators[row["id"]] = data
        elif row["col"] == "examinations":
            examinations.append(data)
        elif row["col"] == "cells":
            item_id = row["id"]
            legacy = re.fullmatch(r"(\d+)_(\d+)", item_id)
            if legacy:
                slot, day = int(legacy.group(1)), int(legacy.group(2))
                if day >= len(WEEKDAY_NAMES):
                    continue
                fallback = DEFAULT_SESSION_RANGES[slot] if slot < len(DEFAULT_SESSION_RANGES) else ""
                match = re.fullmatch(r"(\d{1,2}:\d{2})\s*[–-]\s*(\d{1,2}:\d{2})", str(data.get("timeLabel", "")))
                start_text, end_text = (match.group(1), match.group(2)) if match else tuple(fallback.split("-")) if fallback else ("", "")
            else:
                day = data.get("dayIndex")
                start_text, end_text = str(data.get("startTime", "")), str(data.get("endTime", ""))
                if type(day) is not int or day < 0 or day >= len(WEEKDAY_NAMES):
                    continue
            start, end = _minutes(start_text), _minutes(end_text)
            if start is None or end is None or end <= start:
                continue
            code = str(data.get("moduleCode") or data.get("code") or data.get("title") or item_id)
            if code.lower() == "journal club":
                continue
            status = str(data.get("status", "scheduled")).lower()
            mode = str(data.get("mode", data.get("delivery", "unspecified"))).lower().replace("-", "_").replace(" ", "_")
            sessions.append({"code": code, "day": day, "minutes": end - start, "status": status, "mode": mode})

    def code_key(value):
        text = str(value or "").replace("\ufffd", "–").replace("â€“", "–").replace("â€”", "—")
        text = re.sub(r"\s*[-\u2013\u2014]\s*", "-", text)
        return re.sub(r"\s+", " ", text).strip().casefold()

    module_records = {}
    for code, data in modules.items():
        display = str(code).replace("\ufffd", "–").replace("â€“", "–").replace("â€”", "—")
        module_records.setdefault(code_key(code), {"code": display, "data": data})

    def module_for(code):
        record = module_records.get(code_key(code))
        return record["data"] if record else {}

    grouped = {}
    for code in modules:
        key = code_key(code)
        grouped.setdefault(key, {"code": module_records[key]["code"], "sessions": []})
    for item in sessions:
        key = code_key(item["code"])
        record = module_records.get(key)
        display = record["code"] if record else str(item["code"]).replace("\ufffd", "–")
        grouped.setdefault(key, {"code": display, "sessions": []})
        grouped[key]["sessions"].append(item)
    module_results = []
    for key in sorted(grouped, key=lambda value: grouped[value]["code"]):
        code = grouped[key]["code"]
        module = module_for(code)
        matching = grouped[key]["sessions"]
        weekly = [item for item in matching if 0 <= item["day"] < len(WEEKDAY_NAMES)]
        total_minutes = sum(item["minutes"] for item in matching)
        weekly_minutes = sum(item["minutes"] for item in weekly)
        module_results.append({
            "code": code,
            "title": str(module.get("title") or code),
            "weeklySessions": len(weekly),
            "weeklyHours": round(weekly_minutes / 60, 2),
            "semesterSessions": len(matching),
            "semesterHours": round(total_minutes / 60, 2),
            "semesterTracked": False,
            "targetSessions": module.get("semesterTargetSessions"),
            "targetHours": module.get("semesterTargetHours"),
            "missedSessions": sum(1 for item in matching if item["status"] == "missed"),
            "completedSessions": sum(1 for item in matching if item["status"] == "completed"),
            "onlineSessions": sum(1 for item in matching if item["mode"] in ("online", "virtual", "remote")),
            "faceToFaceSessions": sum(1 for item in matching if item["mode"] in ("face_to_face", "physical", "in_person", "inperson")),
        })

    total = len(sessions)
    missed = sum(1 for item in sessions if item["status"] == "missed")
    online = sum(1 for item in sessions if item["mode"] in ("online", "virtual", "remote"))
    face = sum(1 for item in sessions if item["mode"] in ("face_to_face", "physical", "in_person", "inperson"))
    unspecified = total - online - face

    # ---- Management dashboard -------------------------------------------------
    academic_years = {str(WEEK_START.year)}
    for examination in examinations:
        exam_year = str(examination.get("date", ""))[:4]
        if exam_year.isdigit():
            academic_years.add(exam_year)
    academic_years = sorted(academic_years)
    selected_year = str(year) if year is not None else academic_years[-1]
    if selected_year not in academic_years:
        raise HTTPException(400, f"Academic year {selected_year} has no recorded data.")

    module_status = []
    on_track = at_risk = no_sessions = 0
    dashboard_modules = [item for item in module_results if code_key(item["code"]) in module_records]
    if not dashboard_modules:
        dashboard_modules = module_results
    for item in dashboard_modules:
        if item["missedSessions"]:
            status, status_label = "at_risk", "At Risk"
            at_risk += 1
        elif item["weeklySessions"] or item["semesterSessions"]:
            status, status_label = "on_track", "On Track"
            on_track += 1
        else:
            status, status_label = "no_sessions", "No Sessions"
            no_sessions += 1
        module_status.append({
            "code": item["code"],
            "title": item["title"],
            "status": status,
            "statusLabel": status_label,
            "missedSessions": item["missedSessions"],
            "weeklySessions": item["weeklySessions"],
        })

    # Attendance and completion need dated session-occurrence/attendance records, which
    # are not stored yet. Report them as unavailable instead of inferring values from the
    # Monday-Sunday timetable template (which is a plan, not delivered sessions).
    attendance_available = False
    overall_attendance = None
    attendance_target = 70
    completion_available = False

    known_modes = online + face
    mode_available = known_modes > 0
    face_percent = round(face / known_modes * 100) if known_modes else None
    online_percent = (100 - face_percent) if face_percent is not None else None

    missed_modules = [item for item in module_status if item["status"] == "at_risk"]
    actions = []
    if missed_modules:
        first = missed_modules[0]
        noun = "module" if at_risk == 1 else "modules"
        verb = "needs" if at_risk == 1 else "need"
        detail = f"{first['code']} – {first['missedSessions']} timetable session"
        detail += " marked missed" if first["missedSessions"] == 1 else "s marked missed"
        if len(missed_modules) > 1:
            detail += f" (+{len(missed_modules) - 1} more)"
        actions.append({"tone": "danger", "title": f"{at_risk} {noun} {verb} attention", "detail": detail})
    if not mode_available and total:
        actions.append({
            "tone": "info",
            "title": "Record delivery modes",
            "detail": f"Delivery mode is unspecified for all {total} timetable entries.",
        })
    if not attendance_available:
        actions.append({
            "tone": "info",
            "title": "Start attendance tracking",
            "detail": "Dated attendance records are required for the attendance charts.",
        })
    today_iso = date.today().isoformat()
    upcoming_exams = sorted(
        (item for item in examinations
         if str(item.get("date", ""))[:4] == selected_year and str(item.get("date", "")) >= today_iso),
        key=lambda item: str(item.get("date", "")),
    )
    if upcoming_exams:
        first_exam = upcoming_exams[0]
        actions.append({
            "tone": "info",
            "title": "Confirm next assessments",
            "detail": f"{first_exam.get('title') or 'Examination'} on {first_exam.get('date')}.",
        })
    actions = actions[:3]

    insights = []
    if not attendance_available:
        insights.append("Attendance is not yet tracked. Record dated attendance to calculate the overall rate and weekly trend.")
    elif overall_attendance is not None:
        verdict = "meeting" if overall_attendance >= attendance_target else "below"
        insights.append(f"Overall attendance is {overall_attendance}%, {verdict} the minimum target (≥{attendance_target}%).")
    if missed_modules:
        first = missed_modules[0]
        insights.append(f"{first['code']} requires attention: {first['missedSessions']} timetable session"
                        + (" is" if first["missedSessions"] == 1 else "s are") + " marked missed.")
    if not mode_available:
        insights.append(f"Delivery mode is unrecorded for all {total} timetable entries; set modes to unlock the session-mode distribution.")
    elif face_percent is not None and face_percent >= online_percent:
        insights.append(f"Face-to-face sessions remain dominant ({face_percent}%). Maintain quality delivery.")
    elif online_percent is not None:
        insights.append(f"Online sessions are the larger share ({online_percent}%). Consider increasing engagement.")
    if no_sessions:
        insights.append(f"{no_sessions} module" + (" has" if no_sessions == 1 else "s have")
                        + " no sessions in the current timetable template.")
    elif on_track:
        insights.append(f"{on_track} module" + (" has" if on_track == 1 else "s have")
                        + " scheduled sessions with no missed markers.")
    if not completion_available:
        insights.append("Completion is not yet tracked; record dated session outcomes to calculate module completion.")
    insights = insights[:4]

    dashboard = {
        "reportingPeriod": f"Academic Year {selected_year}",
        "academicYears": academic_years,
        "selectedYear": selected_year,
        "kpis": {
            "modulesOffered": len(dashboard_modules),
            "onTrack": on_track,
            "atRisk": at_risk,
            "noSessions": no_sessions,
            "missedSessions": missed,
            "overallAttendance": overall_attendance,
            "attendanceTarget": attendance_target,
        },
        "attendance": {
            "available": attendance_available,
            "overall": overall_attendance,
            "target": attendance_target,
            "weeks": [],
            "note": "Dated attendance records are required before an overall rate or weekly trend can be calculated.",
        },
        "completion": {
            "available": completion_available,
            "note": "Dated session outcomes are required before module completion can be calculated.",
        },
        "mode": {
            "available": mode_available,
            "known": known_modes,
            "total": total,
            "faceToFace": face,
            "online": online,
            "unspecified": unspecified,
            "faceToFacePercent": face_percent,
            "onlinePercent": online_percent,
            "note": "Session-mode proportions are calculated only from timetable entries with a recorded delivery mode.",
        },
        "moduleStatus": module_status,
        "modulePerformance": [
            {"code": item["code"], "attendance": None, "completion": None}
            for item in dashboard_modules
        ],
        "actions": actions,
        "insights": insights,
    }

    return {
        "summary": {
            "sessions": total,
            "hours": round(sum(item["minutes"] for item in sessions) / 60, 2),
            "missed": missed,
            "missedPercent": round(missed / total * 100, 1) if total else 0,
            "online": online,
            "faceToFace": face,
            "unspecified": unspecified,
        },
        "modules": module_results,
        "counts": {"cells": total, "modules": len(modules), "facilitators": len(facilitators)},
        "delivery_modes": {"online": online, "face_to_face": face, "unspecified": unspecified},
        "recorded_additions": total,
        "missed_sessions": missed,
        "dashboard": dashboard,
        "note": "Weekly figures describe the configured Monday–Sunday timetable template, not a verified attendance register. Semester-to-date sessions and hours are intentionally not reported until dated session-occurrence and attendance records are recorded; timetable template rows must not be mistaken for sessions already delivered. Delivery-mode and missed markers currently describe the saved timetable entries. Set each module's semester targets in Modules; target progress will appear once dated semester records are available."
    }


@router.get("/history")
def history():
    with database() as c:
        rows = c.execute(
            "SELECT at,role,action,collection,item_id,summary FROM audit "
            "WHERE action IN ('added','updated','deleted','restored') "
            "AND collection IN ('cells','resources','settings','modules','facilitators','examinations','recurring','communications') "
            "ORDER BY seq DESC LIMIT 200"
        ).fetchall()
    return [{"at": r["at"], "role": VISIBLE_ROLES.get(r["role"], "Public user"),
             "action": r["action"], "collection": r["collection"], "id": r["item_id"], "summary": r["summary"]}
            for r in rows]


@router.get("/backup")
def backup_json():
    rows = _export_rows()
    return {"format": "mnh-calendar-backup", "version": 1, "created_at": int(time.time()*1000),
            "documents": _safe_documents(rows)}


@router.get("/session")
def session_status():
    return {"authenticated": True, "role": "public"}


@router.get("/reminders")
def reminders_status(mnh_session: str | None = Cookie(default=None)):
    """What reminder delivery can do right now (never credentials; numbers only to editors)."""
    from app.services import reminders, wa_bridge
    reminder_settings = reminders.settings()
    editor = bool(current_session(mnh_session))
    # Reminders send through the WhatsApp bridge, so report the bridge — not the
    # retired Meta Cloud API — as the delivery channel.
    bridge = wa_bridge.status()
    return {
        "ok": True,
        "whatsapp": {
            "provider": bridge["provider"],
            "configured": bridge["configured"],
            "style": bridge["style"],
            "session": bridge["session"],
            "sender": wa_bridge.profile_name(),      # name recipients see (never a number)
            "senderNumber": bridge["sender"],
            "profileName": bridge["profileName"],
            "missing": bridge["missing"],
        },
        "editor": editor,
        "settings": {"enabled": reminder_settings["enabled"],
                     "leadMinutes": reminder_settings["leadMinutes"],
                     "recipientCount": len(reminder_settings["recipients"]),
                     "recipients": reminder_settings["recipients"] if editor else []},
        "recent": reminders.recent(10) if editor else [],
    }


@router.post("/reminders/test")
def reminders_send_test(payload: dict = Body(default={}), mnh_session: str | None = Cookie(default=None)):
    """Send one sample reminder to a single number, using the real message format."""
    require_editor(mnh_session)
    from app.services import reminders, wa_bridge
    to = str(payload.get("to") or "").strip()
    if not to:
        raise HTTPException(400, "Enter the WhatsApp number that should receive the sample.")
    try:
        result = reminders.send_test(to)
    except wa_bridge.BridgeError as error:
        message = str(error)
        raise HTTPException(503 if "not configured" in message.lower() else 502, message) from error
    return {"ok": True, **result}


@router.post("/reminders/run")
def reminders_run_now(mnh_session: str | None = Cookie(default=None)):
    """Check the timetable immediately instead of waiting for the background worker."""
    require_editor(mnh_session)
    from app.services import reminders
    return reminders.run_once()


@router.get("/export")
def export_all():
    rows = _export_rows()
    return _safe_documents(rows)


@router.get("/col/{collection}")
def get_collection(collection: str):
    if collection not in ALLOWED_COLLECTIONS:
        raise HTTPException(404, "not found")
    try:
        with database() as c:
            rows = c.execute("SELECT id,data FROM docs WHERE col=? ORDER BY id", (collection,)).fetchall()
        out = []
        for r in rows:
            try:
                out.append({"id": r["id"], "data": json.loads(r["data"])})
            except (TypeError, json.JSONDecodeError):
                logger.warning("Skipping malformed doc col=%s id=%s", collection, r["id"])
        return out
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Collection read failed col=%s", collection)
        raise HTTPException(503, f"Collection temporarily unavailable: {collection}") from exc


@router.post("/auth")
def authenticate(payload: dict = Body(default={})):
    """Backward-compatible endpoint; no password session is created."""
    return {"ok": True, "role": "public"}


@router.post("/logout")
def logout():
    """Backward-compatible no-op; public access has no session to revoke."""
    return {"ok": True}


@router.post("/restore")
@serialised_shared_write
def restore(payload: dict = Body(...), mnh_session: str | None = Cookie(default=None)):
    require_editor(mnh_session)
    if payload.get("format") != "mnh-calendar-backup" or not isinstance(payload.get("documents"), list):
        raise HTTPException(400, "Unsupported backup format.")
    documents = payload["documents"]
    if not documents:
        raise HTTPException(400, "An empty backup cannot replace the shared calendar. No data was changed.")
    if len(documents) > 10000:
        raise HTTPException(400, "Backup contains too many records.")
    cleaned = []
    seen_documents = set()
    for item in documents:
        if not isinstance(item, dict):
            raise HTTPException(400, "Backup contains an invalid record.")
        col, item_id, data = item.get("col"), str(item.get("id", "")), item.get("data")
        if isinstance(col, str) and col.startswith("exams_"):
            # EXAMS data is sensitive and managed by /api/exams; generic timetable restore must not write it.
            continue
        if col not in ALLOWED_COLLECTIONS or not NAME.fullmatch(item_id) or not isinstance(data, dict):
            raise HTTPException(400, "Backup contains an invalid record.")
        if col == "recurring":
            expected = CANONICAL_RECURRING.get(item_id)
            actual = (str(data.get("title", "")).strip(), str(data.get("day", "")).strip(),
                      str(data.get("time", "")).strip())
            if expected is None or actual != expected or len(str(data.get("presenter", ""))) > 120:
                raise HTTPException(400, "Recurring activity details are invalid; only the presenter may be changed.")
        if col == "cells":
            legacy_day = re.fullmatch(r"\d+_(\d+)", item_id)
            day_index = data.get("dayIndex")
            if (legacy_day and int(legacy_day.group(1)) >= len(WEEKDAY_NAMES)) or ("dayIndex" in data and (type(day_index) is not int or day_index < 0 or day_index >= len(WEEKDAY_NAMES))):
                raise HTTPException(400, "Timetable sessions must be assigned Monday to Sunday.")
            if ("startTime" in data) != ("endTime" in data) or (("startTime" in data or "endTime" in data) and not isinstance(day_index, int)):
                raise HTTPException(400, "Custom sessions require a weekday, start time and end time.")
            if "startTime" in data:
                start, end = str(data.get("startTime", "")), str(data.get("endTime", ""))
                if _minutes(start) is None or _minutes(end) is None or start >= end:
                    raise HTTPException(400, "Backup contains an invalid session time interval.")
        identity = (col, item_id)
        if identity in seen_documents:
            raise HTTPException(400, "Backup contains duplicate records.")
        seen_documents.add(identity)
        cleaned.append((col, item_id, json.dumps(data, ensure_ascii=False), int(time.time()*1000)))
    _validate_restore_intervals(cleaned)
    # A restore replaces the shared document collection. Take a full database snapshot
    # first; if that safety copy cannot be written, refuse the destructive operation.
    try:
        make_backup()
    except Exception as exc:
        logger.exception("Pre-restore safety backup failed; restore was not applied")
        raise HTTPException(503, "A safety backup could not be created. No data was restored; please retry.") from exc
    allowed = sorted(ALLOWED_COLLECTIONS)
    placeholders = ",".join("?" for _ in allowed)
    with database() as c:
        # A calendar restore replaces only shared timetable collections. Chat,
        # private CRARA records, and other application data are never erased.
        c.execute(f"DELETE FROM docs WHERE col IN ({placeholders})", tuple(allowed))
        c.executemany("INSERT INTO docs(col,id,data,updated_at) VALUES(?,?,?,?)", cleaned)
        write_activity(c, "public", "restored", None, None,
                       f"Restored {len(cleaned)} shared timetable records from a validated backup.")
    return {"ok": True, "restored": len(cleaned), "safety_backup_created": True}


@router.put("/doc/{collection}/{item_id}")
@serialised_shared_write
def put_document(collection: str, item_id: str, data: dict = Body(...), mnh_session: str | None = Cookie(default=None)):
    try:
        session = require_editor(mnh_session)
        if collection not in ALLOWED_COLLECTIONS or not NAME.fullmatch(item_id):
            raise HTTPException(404, "not found")
        if collection == "modules" and (not str(data.get("title", "")).strip() or len(str(data.get("title", ""))) > 160):
            raise HTTPException(400, "A valid module title is required.")
        if collection == "modules" and len(str(data.get("facilitator", "") or "")) > 120:
            raise HTTPException(400, "Facilitator name must be 120 characters or fewer.")
        if collection == "recurring":
            expected = CANONICAL_RECURRING.get(item_id)
            actual = (str(data.get("title", "")).strip(), str(data.get("day", "")).strip(),
                      str(data.get("time", "")).strip())
            if expected is None or actual != expected:
                raise HTTPException(400, "Recurring activity titles and time slots are fixed; presenter names may be edited.")
            if len(str(data.get("presenter", ""))) > 120:
                raise HTTPException(400, "Presenter name must be 120 characters or fewer.")
        if collection == "cells":
            legacy_day = re.fullmatch(r"\d+_(\d+)", item_id)
            day_index = data.get("dayIndex")
            if (legacy_day and int(legacy_day.group(1)) >= len(WEEKDAY_NAMES)) or ("dayIndex" in data and (type(day_index) is not int or day_index < 0 or day_index >= len(WEEKDAY_NAMES))):
                raise HTTPException(400, "Timetable sessions must be assigned Monday to Sunday.")
            if ("startTime" in data) != ("endTime" in data) or (("startTime" in data or "endTime" in data) and not isinstance(day_index, int)):
                raise HTTPException(400, "Custom sessions require a weekday, start time and end time.")
            if "startTime" in data or "endTime" in data:
                start, end = str(data.get("startTime", "")), str(data.get("endTime", ""))
                if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", start) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", end):
                    raise HTTPException(400, "Session start and end times must use HH:MM format.")
                if start >= end:
                    raise HTTPException(400, "Session end time must be later than its start time.")
                day_index = data.get("dayIndex")
                if isinstance(day_index, int):
                    default_ranges = DEFAULT_SESSION_RANGES
                    with database() as c:
                        existing_rows = c.execute("SELECT id,data FROM docs WHERE col='cells' AND id<>?", (item_id,)).fetchall()
                        recurring_rows = c.execute("SELECT data FROM docs WHERE col='recurring'").fetchall()
                    new_start, new_end = int(start[:2]) * 60 + int(start[3:]), int(end[:2]) * 60 + int(end[3:])
                    for existing_row in existing_rows:
                        existing_id = existing_row["id"]
                        existing_data = json.loads(existing_row["data"])
                        legacy = re.fullmatch(r"(\d+)_(\d+)", existing_id)
                        existing_day = int(legacy.group(2)) if legacy else existing_data.get("dayIndex")
                        if existing_day != day_index:
                            continue
                        if str(existing_data.get("weekStart") or "2026-11-16") != str(data.get("weekStart") or "2026-11-16"):
                            continue
                        if legacy:
                            slot = int(legacy.group(1))
                            fallback = default_ranges[slot] if 0 <= slot < len(default_ranges) else ""
                        else:
                            fallback = ""
                        if existing_data.get("startTime") and existing_data.get("endTime"):
                            range_text = str(existing_data["startTime"]) + "-" + str(existing_data["endTime"])
                        elif legacy:
                            label = str(existing_data.get("timeLabel", ""))
                            match = re.fullmatch(r"\s*(\d{1,2}:\d{2})\s*[–-]\s*(\d{1,2}:\d{2})\s*", label)
                            range_text = (match.group(1) + "-" + match.group(2)) if match else fallback
                        else:
                            range_text = ""
                        parts = range_text.split("-")
                        if len(parts) != 2 or not re.fullmatch(r"\d{1,2}:\d{2}", parts[0]) or not re.fullmatch(r"\d{1,2}:\d{2}", parts[1]):
                            continue
                        old_start = int(parts[0][:2]) * 60 + int(parts[0][3:])
                        old_end = int(parts[1][:2]) * 60 + int(parts[1][3:])
                        if new_start < old_end and new_end > old_start:
                            raise HTTPException(409, f"Session overlaps existing timetable entry {existing_id}.")
                    recurring_weekday_index = {name.casefold(): index for index, name in enumerate(WEEKDAY_NAMES)}
                    for recurring_row in recurring_rows:
                        recurring_data = json.loads(recurring_row["data"])
                        recurring_day = str(recurring_data.get("day", "")).strip().lower()
                        recurring_index = recurring_weekday_index.get(recurring_day)
                        if recurring_index != day_index:
                            continue
                        recurring_title = str(recurring_data.get("title", "")).strip().lower()
                        if str(data.get("code", data.get("title", ""))).strip().lower() == recurring_title:
                            continue
                        recurring_range = re.fullmatch(r"\s*(\d{1,2}:\d{2})\s*[–-]\s*(\d{1,2}:\d{2})\s*", str(recurring_data.get("time", "")))
                        if recurring_range:
                            rs = int(recurring_range.group(1)[:2]) * 60 + int(recurring_range.group(1)[3:])
                            re_ = int(recurring_range.group(2)[:2]) * 60 + int(recurring_range.group(2)[3:])
                            if new_start < re_ and new_end > rs:
                                raise HTTPException(409, f"Session overlaps the recurring {recurring_data.get('title')}.")
        with database() as c:
            exists = c.execute("SELECT 1 FROM docs WHERE col=? AND id=?", (collection, item_id)).fetchone()
            c.execute("INSERT INTO docs(col,id,data,updated_at) VALUES(?,?,?,?) "
                      "ON CONFLICT(col,id) DO UPDATE SET data=excluded.data,updated_at=excluded.updated_at",
                      (collection, item_id, json.dumps(data, ensure_ascii=False), int(time.time()*1000)))
            if collection in ("cells", "resources", "settings", "modules", "facilitators", "examinations", "recurring", "communications"):
                description = next((str(data.get(k, "")).strip() for k in
                                    ("title", "activity", "message", "text", "name", "module", "code", "label") if data.get(k)), "")
                kind = "session" if collection == "cells" else "record"
                action = "updated" if exists else "added"
                verb = "Updated" if exists else "Added"
                summary = "%s %s%s" % (verb, kind, (": " + description[:170]) if description else "")
                write_activity(c, session["role"], action, collection, item_id, summary)
        return {"ok": True}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("put_document failed col=%s id=%s", collection, item_id)
        raise HTTPException(503, f"Collection temporarily unavailable: {collection}") from exc


@router.delete("/doc/{collection}/{item_id}")
@serialised_shared_write
def delete_document(collection: str, item_id: str, mnh_session: str | None = Cookie(default=None)):
    try:
        require_editor(mnh_session)
        if collection not in ALLOWED_COLLECTIONS or not NAME.fullmatch(item_id):
            raise HTTPException(404, "not found")
        if collection == "recurring":
            with database() as c:
                row=c.execute("SELECT data FROM docs WHERE col=? AND id=?",(collection,item_id)).fetchone()
                if row:
                    data=json.loads(row["data"]);data["enabled"]=False
                    c.execute("UPDATE docs SET data=?,updated_at=? WHERE col=? AND id=?",
                              (json.dumps(data,ensure_ascii=False),int(time.time()*1000),collection,item_id))
                    write_activity(c, "public", "updated", collection, item_id,
                                   "Disabled recurring activity: " + str(data.get("title") or item_id)[:170])
            return {"ok": True}
        with database() as c:
            row = c.execute("SELECT data FROM docs WHERE col=? AND id=?", (collection, item_id)).fetchone()
            if row:
                # Preserve a complete recovery point before physically deleting a record.
                # If the snapshot fails, abort the deletion and leave the live row untouched.
                try:
                    make_backup()
                except Exception as exc:
                    logger.exception("Pre-delete safety backup failed; deletion was not applied")
                    raise HTTPException(503, "A safety backup could not be created. No data was deleted; please retry.") from exc
                try:
                    deleted_data = json.loads(row["data"])
                except (TypeError, json.JSONDecodeError):
                    deleted_data = {}
                description = next((str(deleted_data.get(k, "")).strip() for k in
                                    ("title", "activity", "name", "code", "label") if deleted_data.get(k)), item_id)
                c.execute("DELETE FROM docs WHERE col=? AND id=?", (collection, item_id))
                write_activity(c, "public", "deleted", collection, item_id,
                               "Deleted record: " + description[:170])
        return {"ok": True}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("delete_document failed col=%s id=%s", collection, item_id)
        raise HTTPException(503, f"Collection temporarily unavailable: {collection}") from exc


# ---- Shared Resources code editing -----------------------------------------
# Code examples are shared application content. localStorage is used only by
# the browser as a recoverable migration backup, never as the source of truth.
RESOURCE_CODE_PAGES = {
    "python-command-library.html",
    "python-statistical-tests-glossary.html",
    "chi-square-test-lab.html",
    "hypothesis-testing-lab.html",
    "python-jupyter-windows-setup-simulation.html",
    "stat8100_practical_companion.html",
    "stat-8100-biostatistics-python-workbook.html",
    "alternative-python-guide-must-teaching-slides.html",
}
RESOURCE_BLOCK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,159}$")
RESOURCE_CODE_MAX_BYTES = 200_000


def _resource_code_identity(page: str, block_id: str):
    page = str(page or "").strip()
    block_id = str(block_id or "").strip()
    if page not in RESOURCE_CODE_PAGES or not RESOURCE_BLOCK_ID.fullmatch(block_id):
        raise HTTPException(404, "Resource code block not found.")
    return page, block_id


def _resource_code_table(connection):
    connection.execute("""CREATE TABLE IF NOT EXISTS resource_code (
        page TEXT NOT NULL,
        block_id TEXT NOT NULL,
        original_code TEXT NOT NULL,
        current_code TEXT NOT NULL,
        revision INTEGER NOT NULL DEFAULT 1,
        updated_at BIGINT NOT NULL,
        editor_identity TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (page, block_id)
    )""")
    connection.execute("""CREATE TABLE IF NOT EXISTS resource_code_revisions (
        page TEXT NOT NULL,
        block_id TEXT NOT NULL,
        revision INTEGER NOT NULL,
        code TEXT NOT NULL,
        updated_at BIGINT NOT NULL,
        editor_identity TEXT NOT NULL DEFAULT '',
        action TEXT NOT NULL DEFAULT 'save',
        PRIMARY KEY (page, block_id, revision)
    )""")


def _resource_code_password(candidate):
    expected = os.getenv("MNH_RESOURCE_EDIT_PASSWORD", "")
    if not expected:
        raise HTTPException(503, "Resource editing is not configured on the server. Ask the administrator to set MNH_RESOURCE_EDIT_PASSWORD.")
    supplied = str(candidate or "")
    if not hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
        raise HTTPException(401, "Incorrect editing password.")
    return True


def _resource_code_row(row):
    if not row:
        return {"exists": False, "revision": 0, "current_code": None,
                "original_code": None, "updated_at": None, "editor_identity": ""}
    return {"exists": True, "revision": int(row["revision"]),
            "current_code": row["current_code"], "original_code": row["original_code"],
            "updated_at": int(row["updated_at"]),
            "editor_identity": row["editor_identity"] or ""}


@router.post("/resource-code/authorize")
def authorize_resource_code_edit(payload: dict = Body(...)):
    """Check the shared editing password without exposing it to client scripts."""
    _resource_code_password(payload.get("password"))
    return {"ok": True}


@router.get("/resource-code/{page}")
def get_resource_code_page(page: str):
    page = str(page or "").strip()
    if page not in RESOURCE_CODE_PAGES:
        raise HTTPException(404, "Resource page not found.")
    try:
        with database() as connection:
            _resource_code_table(connection)
            rows = connection.execute(
                "SELECT block_id,original_code,current_code,revision,updated_at,editor_identity "
                "FROM resource_code WHERE page=? ORDER BY block_id", (page,)
            ).fetchall()
            return {"page": page, "blocks": {row["block_id"]: _resource_code_row(row) for row in rows}}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Resource code page read failed page=%s", page)
        raise HTTPException(503, "Shared resource code is temporarily unavailable.") from exc


@router.get("/resource-code/{page}/{block_id}/history")
def get_resource_code_history(page: str, block_id: str):
    page, block_id = _resource_code_identity(page, block_id)
    try:
        with database() as connection:
            _resource_code_table(connection)
            rows = connection.execute(
                "SELECT revision,code,updated_at,editor_identity,action "
                "FROM resource_code_revisions WHERE page=? AND block_id=? ORDER BY revision",
                (page, block_id)
            ).fetchall()
            return {"page": page, "block_id": block_id, "history": [
                {"revision": int(row["revision"]), "code": row["code"],
                 "updated_at": int(row["updated_at"]), "editor_identity": row["editor_identity"] or "",
                 "action": row["action"]} for row in rows
            ]}
    except Exception as exc:
        logger.exception("Resource code history read failed page=%s block=%s", page, block_id)
        raise HTTPException(503, "Resource code history is temporarily unavailable.") from exc


@router.get("/resource-code/{page}/{block_id}")
def get_resource_code(page: str, block_id: str):
    page, block_id = _resource_code_identity(page, block_id)
    try:
        with database() as connection:
            _resource_code_table(connection)
            row = connection.execute(
                "SELECT original_code,current_code,revision,updated_at,editor_identity "
                "FROM resource_code WHERE page=? AND block_id=?", (page, block_id)
            ).fetchone()
            return _resource_code_row(row)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Resource code read failed page=%s block=%s", page, block_id)
        raise HTTPException(503, "Shared resource code is temporarily unavailable.") from exc


@router.put("/resource-code/{page}/{block_id}")
def put_resource_code(page: str, block_id: str, payload: dict = Body(...)):
    page, block_id = _resource_code_identity(page, block_id)
    _resource_code_password(payload.get("password"))
    action = str(payload.get("action") or "save").lower()
    if action not in {"save", "restore"}:
        raise HTTPException(400, "Unsupported resource code action.")
    code = payload.get("code")
    original = payload.get("original_code")
    if not isinstance(code, str) or not isinstance(original, str):
        raise HTTPException(422, "Both code and original_code must be text.")
    if len(code.encode("utf-8")) > RESOURCE_CODE_MAX_BYTES or len(original.encode("utf-8")) > RESOURCE_CODE_MAX_BYTES:
        raise HTTPException(413, "Code block is too large (maximum 200 KB).")
    if action == "restore":
        code = original
    try:
        expected_revision = int(payload.get("revision", 0))
    except (TypeError, ValueError):
        raise HTTPException(422, "A valid revision number is required.")
    if expected_revision < 0:
        raise HTTPException(422, "Revision cannot be negative.")
    identity = str(payload.get("editor_identity") or "").strip()[:120]
    now = int(time.time() * 1000)
    try:
        with database() as connection:
            _resource_code_table(connection)
            row = connection.execute(
                "SELECT original_code,current_code,revision,updated_at,editor_identity "
                "FROM resource_code WHERE page=? AND block_id=?", (page, block_id)
            ).fetchone()
            if not row:
                if action == "restore":
                    return {"ok": True, "exists": False, "revision": 0, "updated_at": None,
                            "current_code": original, "original_code": original}
                if expected_revision != 0:
                    raise HTTPException(409, "The cloud version changed. Reload it before saving.")
                inserted = connection.execute(
                    "INSERT INTO resource_code(page,block_id,original_code,current_code,revision,updated_at,editor_identity) "
                    "VALUES(?,?,?,?,1,?,?) ON CONFLICT(page,block_id) DO NOTHING",
                    (page, block_id, original, code, now, identity)
                )
                if getattr(inserted, "rowcount", 0) == 1:
                    connection.execute(
                        "INSERT INTO resource_code_revisions(page,block_id,revision,code,updated_at,editor_identity,action) "
                        "VALUES(?,?,?,?,?,?,?)",
                        (page, block_id, 1, code, now, identity, action)
                    )
                else:
                    latest = connection.execute(
                        "SELECT original_code,current_code,revision,updated_at,editor_identity "
                        "FROM resource_code WHERE page=? AND block_id=?", (page, block_id)
                    ).fetchone()
                    raise HTTPException(409, "A newer cloud version was saved by another user.",
                                        headers={"X-MNH-Current-Revision": str(latest["revision"] if latest else 0)})
                return {"ok": True, "exists": True, "revision": 1, "updated_at": now,
                        "current_code": code, "original_code": original}
            latest_revision = int(row["revision"])
            if expected_revision != latest_revision:
                raise HTTPException(409, "A newer cloud version was saved by another user.",
                                    headers={"X-MNH-Current-Revision": str(latest_revision)})
            if action == "restore":
                # Restore from the server's immutable first-published canonical
                # source, not from whatever HTML a particular browser currently has.
                original = row["original_code"]
                code = original
            elif row["original_code"] != original:
                raise HTTPException(409, "The canonical original code differs from this page version. Reload the resource before saving.")
            next_revision = latest_revision + 1
            result = connection.execute(
                "UPDATE resource_code SET current_code=?,revision=?,updated_at=?,editor_identity=? "
                "WHERE page=? AND block_id=? AND revision=?",
                (code, next_revision, now, identity, page, block_id, latest_revision)
            )
            if getattr(result, "rowcount", 0) != 1:
                latest = connection.execute(
                    "SELECT original_code,current_code,revision,updated_at,editor_identity "
                    "FROM resource_code WHERE page=? AND block_id=?", (page, block_id)
                ).fetchone()
                raise HTTPException(409, "A newer cloud version was saved by another user.",
                                    headers={"X-MNH-Current-Revision": str(latest["revision"] if latest else 0)})
            connection.execute(
                "INSERT INTO resource_code_revisions(page,block_id,revision,code,updated_at,editor_identity,action) "
                "VALUES(?,?,?,?,?,?,?)",
                (page, block_id, next_revision, code, now, identity, action)
            )
            return {"ok": True, "exists": True, "revision": next_revision, "updated_at": now,
                    "current_code": code, "original_code": original}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Resource code save failed page=%s block=%s", page, block_id)
        raise HTTPException(503, "Shared resource code could not be saved. Your local recovery copy was retained.") from exc


# Shared, password-protected output publishing for the STAT 8100 ANC manual.
RESOURCE_OUTPUT_PAGE = "stat8100-anc-manual"
RESOURCE_OUTPUT_QUESTION = re.compile(r"^Q(?:10|[1-9])$")
RESOURCE_OUTPUT_MAX_BYTES = 8 * 1024 * 1024


def _resource_output_table(connection):
    connection.execute("""CREATE TABLE IF NOT EXISTS resource_output (
        page TEXT NOT NULL,
        question_id TEXT NOT NULL,
        items_json TEXT NOT NULL,
        revision INTEGER NOT NULL DEFAULT 1,
        updated_at BIGINT NOT NULL,
        editor_identity TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (page, question_id)
    )""")
    connection.execute("""CREATE TABLE IF NOT EXISTS resource_output_revisions (
        page TEXT NOT NULL,
        question_id TEXT NOT NULL,
        revision INTEGER NOT NULL,
        items_json TEXT NOT NULL,
        updated_at BIGINT NOT NULL,
        editor_identity TEXT NOT NULL DEFAULT '',
        action TEXT NOT NULL DEFAULT 'save',
        PRIMARY KEY (page, question_id, revision)
    )""")


def _resource_output_identity(page, question_id=None):
    if str(page or "").strip() != RESOURCE_OUTPUT_PAGE:
        raise HTTPException(404, "Resource output page not found.")
    question_id = str(question_id or "").strip()
    if question_id and not RESOURCE_OUTPUT_QUESTION.fullmatch(question_id):
        raise HTTPException(404, "Resource output question not found.")
    return RESOURCE_OUTPUT_PAGE, question_id


def _resource_output_items(value):
    if not isinstance(value, list) or len(value) > 60:
        raise HTTPException(422, "Items must be a list containing no more than 60 outputs.")
    items = []
    for item in value:
        if not isinstance(item, dict):
            raise HTTPException(422, "Each output must be an object.")
        kind = str(item.get("kind") or "").strip().lower()
        title = str(item.get("title") or "JupyterLab output").strip()[:160]
        execution_count = item.get("execution_count")
        if execution_count is not None and (not isinstance(execution_count, int) or execution_count < 0):
            raise HTTPException(422, "Invalid notebook execution count.")
        if kind == "text":
            text_value = item.get("text")
            if not isinstance(text_value, str):
                raise HTTPException(422, "Text outputs must contain text.")
            cleaned = {"kind": "text", "title": title, "text": text_value,
                       "execution_count": execution_count}
        elif kind == "image":
            data = item.get("data")
            if not isinstance(data, str) or not re.fullmatch(
                r"data:image/png;base64,[A-Za-z0-9+/]+={0,2}", data
            ):
                raise HTTPException(422, "Image outputs must be valid PNG data URLs.")
            cleaned = {"kind": "image", "title": title, "data": data,
                       "execution_count": execution_count}
        else:
            raise HTTPException(422, "Only plain-text and PNG outputs are supported.")
        items.append(cleaned)
    encoded = json.dumps(items, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    if len(encoded.encode("utf-8")) > RESOURCE_OUTPUT_MAX_BYTES:
        raise HTTPException(413, "The output collection exceeds the 8 MB limit.")
    return items, encoded


@router.get("/resource-output/{page}")
def get_resource_output_page(page: str):
    page, _ = _resource_output_identity(page)
    try:
        with database() as connection:
            _resource_output_table(connection)
            rows = connection.execute(
                "SELECT question_id,items_json,revision,updated_at,editor_identity "
                "FROM resource_output WHERE page=? ORDER BY question_id", (page,)
            ).fetchall()
            outputs = {}
            for row in rows:
                try:
                    items = json.loads(row["items_json"])
                except (TypeError, json.JSONDecodeError):
                    continue
                if not isinstance(items, list):
                    continue
                outputs[row["question_id"]] = {
                    "items": items,
                    "revision": int(row["revision"]),
                    "updated_at": int(row["updated_at"]),
                    "editor_identity": row["editor_identity"] or "",
                }
            return {"page": page, "outputs": outputs}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Resource output page read failed")
        raise HTTPException(503, "Shared STAT 8100 outputs are temporarily unavailable.") from exc


@router.get("/resource-output/{page}/{question_id}/history")
def get_resource_output_history(page: str, question_id: str):
    page, question_id = _resource_output_identity(page, question_id)
    try:
        with database() as connection:
            _resource_output_table(connection)
            rows = connection.execute(
                "SELECT revision,items_json,updated_at,editor_identity,action "
                "FROM resource_output_revisions WHERE page=? AND question_id=? ORDER BY revision",
                (page, question_id)
            ).fetchall()
            history = []
            for row in rows:
                try:
                    items = json.loads(row["items_json"])
                except (TypeError, json.JSONDecodeError):
                    continue
                history.append({
                    "revision": int(row["revision"]), "items": items,
                    "updated_at": int(row["updated_at"]),
                    "editor_identity": row["editor_identity"] or "",
                    "action": row["action"],
                })
            return {"page": page, "question_id": question_id, "history": history}
    except Exception as exc:
        logger.exception("Resource output history read failed question=%s", question_id)
        raise HTTPException(503, "Output revision history is temporarily unavailable.") from exc


@router.put("/resource-output/{page}/{question_id}")
def put_resource_output(page: str, question_id: str, payload: dict = Body(...)):
    page, question_id = _resource_output_identity(page, question_id)
    _resource_code_password(payload.get("password"))
    items, items_json = _resource_output_items(payload.get("items"))
    try:
        expected_revision = int(payload.get("revision", 0))
    except (TypeError, ValueError):
        raise HTTPException(422, "A valid output revision is required.")
    if expected_revision < 0:
        raise HTTPException(422, "Output revision cannot be negative.")
    identity = str(payload.get("editor_identity") or "").strip()[:120]
    now = int(time.time() * 1000)
    action = "remove" if not items else "save"
    try:
        with database() as connection:
            _resource_output_table(connection)
            row = connection.execute(
                "SELECT items_json,revision FROM resource_output "
                "WHERE page=? AND question_id=?", (page, question_id)
            ).fetchone()
            if not row:
                if expected_revision != 0:
                    raise HTTPException(409, "The output changed. Reload before saving.")
                inserted = connection.execute(
                    "INSERT INTO resource_output(page,question_id,items_json,revision,updated_at,editor_identity) "
                    "VALUES(?,?,?,1,?,?) ON CONFLICT(page,question_id) DO NOTHING",
                    (page, question_id, items_json, now, identity)
                )
                if getattr(inserted, "rowcount", 0) != 1:
                    raise HTTPException(409, "A newer output version was saved. Reload before saving.")
                revision = 1
            else:
                latest_revision = int(row["revision"])
                if expected_revision != latest_revision:
                    raise HTTPException(409, "A newer output version was saved. Reload before saving.",
                                        headers={"X-MNH-Current-Revision": str(latest_revision)})
                revision = latest_revision + 1
                updated = connection.execute(
                    "UPDATE resource_output SET items_json=?,revision=?,updated_at=?,editor_identity=? "
                    "WHERE page=? AND question_id=? AND revision=?",
                    (items_json, revision, now, identity, page, question_id, latest_revision)
                )
                if getattr(updated, "rowcount", 0) != 1:
                    raise HTTPException(409, "A newer output version was saved. Reload before saving.")
            connection.execute(
                "INSERT INTO resource_output_revisions(page,question_id,revision,items_json,updated_at,editor_identity,action) "
                "VALUES(?,?,?,?,?,?,?)",
                (page, question_id, revision, items_json, now, identity, action)
            )
            return {"ok": True, "page": page, "question_id": question_id,
                    "items": items, "revision": revision, "updated_at": now,
                    "editor_identity": identity, "action": action}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Resource output save failed question=%s", question_id)
        raise HTTPException(503, "STAT 8100 outputs could not be saved.") from exc
