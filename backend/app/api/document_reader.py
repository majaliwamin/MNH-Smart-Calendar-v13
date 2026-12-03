"""In-browser document reader conversion endpoint for Word and PowerPoint files.

Uploaded bytes are parsed in memory only; this endpoint does not save source documents.
"""
from io import BytesIO
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from docx import Document
from pptx import Presentation

router = APIRouter(prefix="/api/document-reader", tags=["Document Reader"])
MAX_DOCUMENT_BYTES = 15 * 1024 * 1024


def _word_document(data: bytes) -> dict:
    doc = Document(BytesIO(data))
    blocks = []
    for paragraph in doc.paragraphs:
        value = paragraph.text.strip()
        if value:
            style = paragraph.style.name if paragraph.style else "Normal"
            blocks.append({"type": "text", "text": value, "style": style})
    for table in doc.tables:
        rows = []
        for row in table.rows:
            rows.append([cell.text.strip() for cell in row.cells])
        if rows:
            blocks.append({"type": "table", "rows": rows})
    if not blocks:
        blocks.append({"type": "text", "text": "This document contains no readable text.", "style": "Normal"})
    return {"kind": "docx", "pages": [{"label": "Document", "blocks": blocks}]}


def _pptx_document(data: bytes) -> dict:
    presentation = Presentation(BytesIO(data))
    pages = []
    for index, slide in enumerate(presentation.slides, start=1):
        blocks = []
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                for paragraph in shape.text_frame.paragraphs:
                    value = "".join(run.text for run in paragraph.runs).strip()
                    if not value:
                        value = paragraph.text.strip()
                    if value:
                        blocks.append({"type": "text", "text": value, "style": "Normal"})
            if getattr(shape, "has_table", False):
                rows = []
                for row in shape.table.rows:
                    rows.append([cell.text.strip() for cell in row.cells])
                if rows:
                    blocks.append({"type": "table", "rows": rows})
        if not blocks:
            blocks.append({"type": "text", "text": "No extractable text on this slide.", "style": "Normal"})
        pages.append({"label": f"Slide {index}", "blocks": blocks})
    if not pages:
        raise ValueError("No slides found")
    return {"kind": "pptx", "pages": pages}


@router.post("/read")
async def read_document(file: UploadFile = File(...)):
    """Convert a .docx or .pptx upload into safe, structured text for the reader UI."""
    filename = Path(file.filename or "document").name
    extension = Path(filename).suffix.lower()
    if extension not in {".docx", ".pptx"}:
        raise HTTPException(status_code=415, detail="Please select a .docx Word file or .pptx PowerPoint file.")
    data = await file.read(MAX_DOCUMENT_BYTES + 1)
    if len(data) > MAX_DOCUMENT_BYTES:
        raise HTTPException(status_code=413, detail="The document is larger than the 15 MB reader limit.")
    if not data:
        raise HTTPException(status_code=400, detail="The selected document is empty.")
    try:
        result = _word_document(data) if extension == ".docx" else _pptx_document(data)
    except Exception:
        raise HTTPException(status_code=422, detail="The file could not be read. Check that it is a valid, unencrypted .docx or .pptx document.")
    return {"filename": filename, **result}
