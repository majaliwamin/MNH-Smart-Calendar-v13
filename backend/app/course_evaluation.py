"""Anonymous student course and lecturer evaluation endpoints.

Responses are stored in the shared docs table. No student name, email or registration
number is collected. Duplicate prevention is device-token based until institutional
student authentication is introduced; it is not a substitute for verified identity.
"""
import hashlib
import json
import re
import time
from collections import defaultdict
from datetime import date

from fastapi import APIRouter, Body, HTTPException
from app.database.connection import database

router = APIRouter(prefix="/api/course-evaluation", tags=["course-evaluation"])
CODE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._–-]{0,79}$")
QUESTION_DOMAINS = {
    "course_organisation": ["Objectives were clearly communicated.", "Course content was relevant to the module.", "The course was well organised.", "The teaching schedule was followed."],
    "lecturer_effectiveness": ["The lecturer demonstrated strong subject knowledge.", "Explanations were clear and understandable.", "The lecturer encouraged questions and participation.", "The lecturer treated students respectfully."],
    "teaching_methods": ["Teaching methods supported my understanding.", "Practical examples connected theory to practice.", "Learning activities encouraged critical thinking."],
    "learning_resources": ["Learning materials were accessible.", "Recommended readings and resources were useful."],
    "assessment_feedback": ["Assessment tasks reflected the learning objectives.", "Assessment criteria were clear.", "Feedback was constructive and timely."],
    "overall_experience": ["Overall, this module supported my learning effectively."],
}
QUESTION_IDS = {domain: [f"{domain}_{i+1}" for i in range(len(items))] for domain, items in QUESTION_DOMAINS.items()}


def _json_object(value):
    try:
        data = json.loads(value)
        return data if isinstance(data, dict) else {}
    except (TypeError, json.JSONDecodeError):
        return {}


@router.get("/catalogue")
def evaluation_catalogue():
    with database() as connection:
        rows = connection.execute(
            "SELECT col,id,data FROM docs WHERE col IN ('modules','facilitators') ORDER BY col,id"
        ).fetchall()
    facilitators = {}
    modules = []
    for row in rows:
        data = _json_object(row["data"])
        if row["col"] == "facilitators":
            facilitators[str(row["id"])] = data
        else:
            code = str(row["id"])
            modules.append({
                "code": code,
                "title": str(data.get("title") or code),
                "lecturer": str(data.get("facilitator") or data.get("lecturer") or ""),
                "lecturers": [name.strip() for name in re.split(r"\s*(?:&|;|\band\b)\s*", str(data.get("facilitator") or data.get("lecturer") or "")) if name.strip()],
            })
    for item in modules:
        if not item["lecturer"]:
            item["lecturer"] = str(facilitators.get(item["code"], {}).get("name") or "")
        if not item["lecturers"] and item["lecturer"]:
            item["lecturers"] = [name.strip() for name in re.split(r"\s*(?:&|;|\band\b)\s*", item["lecturer"]) if name.strip()]
    return {
        "modules": modules,
        "academic_year": date.today().year,
        "domains": [{"id": key, "title": key.replace("_", " ").title(),
                     "questions": [{"id": QUESTION_IDS[key][i], "text": q} for i, q in enumerate(items)]}
                    for key, items in QUESTION_DOMAINS.items()],
        "scale": [{"value": 1, "label": "Strongly disagree"},
                  {"value": 2, "label": "Disagree"},
                  {"value": 3, "label": "Neutral"},
                  {"value": 4, "label": "Agree"},
                  {"value": 5, "label": "Strongly agree"}],
    }


@router.post("/submit")
def submit_course_evaluation(payload: dict = Body(...)):
    code = str(payload.get("module_code") or "").strip()
    lecturer = str(payload.get("lecturer") or "Module-level evaluation").strip()[:120]
    token = str(payload.get("device_token") or "").strip()
    year_raw = str(payload.get("academic_year") or date.today().year)
    ratings = payload.get("ratings")
    comments = payload.get("comments") if isinstance(payload.get("comments"), dict) else {}
    if not CODE_RE.fullmatch(code):
        raise HTTPException(400, "Select a valid course.")
    if not lecturer:
        raise HTTPException(400, "Select a valid course.")
    if not re.fullmatch(r"[A-Fa-f0-9-]{32,80}", token):
        raise HTTPException(400, "The anonymous submission token is invalid. Reload the form and try again.")
    if not re.fullmatch(r"20\d{2}", year_raw):
        raise HTTPException(400, "Select a valid academic year.")
    if not isinstance(ratings, dict):
        raise HTTPException(400, "Complete the course ratings before submitting.")
    clean_ratings = {}
    for domain, ids in QUESTION_IDS.items():
        for question_id in ids:
            value = ratings.get(question_id)
            if value != "na" and (type(value) is not int or value < 1 or value > 5):
                raise HTTPException(400, "Please rate every statement or choose Not applicable.")
            clean_ratings[question_id] = value
    clean_comments = {
        "worked_well": str(comments.get("worked_well") or "").strip()[:2000],
        "improvements": str(comments.get("improvements") or "").strip()[:2000],
        "additional": str(comments.get("additional") or "").strip()[:2000],
    }
    device_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    module_hash = hashlib.sha256(code.casefold().encode("utf-8")).hexdigest()[:12]
    lecturer_hash = hashlib.sha256(lecturer.casefold().encode("utf-8")).hexdigest()[:10]
    response_id = f"{year_raw}-{module_hash}-{lecturer_hash}-{device_hash[:32]}"
    domain_scores = {
        domain: round(sum(clean_ratings[q] for q in ids if type(clean_ratings[q]) is int) / max(1, sum(type(clean_ratings[q]) is int for q in ids)), 2)
        if any(type(clean_ratings[q]) is int for q in ids) else None
        for domain, ids in QUESTION_IDS.items()
    }
    numeric_ratings = [value for value in clean_ratings.values() if type(value) is int]
    if not numeric_ratings:
        raise HTTPException(400, "At least one statement must have a numeric rating.")
    overall = round(sum(numeric_ratings) / len(numeric_ratings), 2)
    record = {
        "module_code": code, "lecturer": lecturer, "academic_year": int(year_raw),
        "ratings": clean_ratings, "domain_scores": domain_scores, "overall_score": overall,
        "comments": clean_comments, "submitted_at": int(time.time() * 1000),
    }
    with database() as connection:
        result = connection.execute(
            "INSERT INTO docs(col,id,data,updated_at) VALUES(?,?,?,?) ON CONFLICT(col,id) DO NOTHING",
            ("course_evaluations", response_id, json.dumps(record, ensure_ascii=False), int(time.time() * 1000)),
        )
        if result.rowcount == 0:
            raise HTTPException(409, "This device has already submitted an evaluation for this course and academic year.")
    return {"ok": True, "message": "Thank you. Your confidential evaluation has been submitted."}


@router.get("/summary")
def course_evaluation_summary(academic_year: int | None = None):
    year = academic_year or date.today().year
    with database() as connection:
        rows = connection.execute(
            "SELECT data FROM docs WHERE col='course_evaluations'"
        ).fetchall()
    groups = defaultdict(list)
    for row in rows:
        item = _json_object(row["data"])
        if item.get("academic_year") == year:
            groups[(str(item.get("module_code") or ""), str(item.get("lecturer") or ""))].append(item)
    results = []
    for (code, lecturer), items in sorted(groups.items()):
        # Do not reveal course/lecturer scores until at least five responses exist.
        if len(items) < 5:
            continue
        domains = {}
        for domain in QUESTION_DOMAINS:
            values = [float(x["domain_scores"][domain]) for x in items
                      if isinstance(x.get("domain_scores", {}).get(domain), (int, float))]
            domains[domain] = round(sum(values) / len(values), 2) if values else None
        results.append({
            "module_code": code, "lecturer": lecturer, "responses": len(items),
            "average_score": round(sum(float(x.get("overall_score", 0)) for x in items) / len(items), 2),
            "domain_scores": domains,
        })
    return {
        "academic_year": year,
        "total_responses": sum(len(items) for items in groups.values()),
        "reportable_courses": len(results),
        "minimum_group_size": 5,
        "courses": results,
        "note": "Course results are shown only when at least five evaluations have been submitted. Written comments are not exposed in this aggregate endpoint.",
    }
