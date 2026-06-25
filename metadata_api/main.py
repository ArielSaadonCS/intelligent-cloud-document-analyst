from fastapi import FastAPI
from pydantic import BaseModel
from typing import Dict, Any, List
import uuid
import datetime
from fastapi import UploadFile, File, HTTPException
import fitz  # PyMuPDF
import docx
import tempfile
import os


app = FastAPI(
    title="Business Documents Metadata API",
    description="Metadata enrichment service for n8n + Gemini Business Document Analyst",
    version="1.0.0"
)


class GeminiResult(BaseModel):
    summary: str
    classification: str
    sentiment: str
    entities: Dict[str, Any]
    action_items: List[str]
    confidence_score: float


def map_department(classification: str) -> str:
    classification = classification.lower()

    department_map = {
        "invoice": "Finance",
        "contract": "Legal",
        "purchase_order": "Operations",
        "vendor_agreement": "Procurement",
        "business_report": "Management",
        "other": "General Business"
    }

    return department_map.get(classification, "General Business")


def detect_sensitivity(data: GeminiResult) -> str:
    combined_text = (
        data.summary.lower()
        + " "
        + data.classification.lower()
        + " "
        + str(data.entities).lower()
        + " "
        + " ".join(data.action_items).lower()
    )

    confidential_keywords = [
        "confidential",
        "nda",
        "non-disclosure",
        "bank account",
        "salary",
        "customer information",
        "internal workflow",
        "legal terms",
        "private"
    ]

    internal_keywords = [
        "invoice",
        "payment",
        "amount",
        "purchase order",
        "vendor",
        "supplier",
        "contract",
        "budget",
        "approval"
    ]

    if any(keyword in combined_text for keyword in confidential_keywords):
        return "confidential"

    if any(keyword in combined_text for keyword in internal_keywords):
        return "internal"

    return "public"


def generate_routing_tag(data: GeminiResult, sensitivity: str) -> str:
    classification = data.classification.lower()

    if data.confidence_score < 0.7:
        return "needs-review"

    if sensitivity == "confidential":
        return "escalate"

    if classification in ["contract", "vendor_agreement"]:
        return "legal-review"

    if classification in ["invoice", "purchase_order"]:
        return "finance-review"

    return "auto-approved"


def adjusted_confidence(data: GeminiResult) -> float:
    entity_count = 0

    for value in data.entities.values():
        if isinstance(value, list):
            entity_count += len(value)

    adjusted = data.confidence_score + min(entity_count * 0.01, 0.05)

    return round(min(adjusted, 1.0), 2)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/categories")
def categories():
    return {
        "categories": [
            "invoice",
            "contract",
            "purchase_order",
            "vendor_agreement",
            "business_report",
            "other"
        ]
    }


@app.post("/sensitivity")
def sensitivity(data: GeminiResult):
    level = detect_sensitivity(data)
    return {"sensitivity": level}


@app.post("/enrich")
def enrich(data: GeminiResult):
    department = map_department(data.classification)
    sensitivity_level = detect_sensitivity(data)
    routing_tag = generate_routing_tag(data, sensitivity_level)

    return {
        "document_id": str(uuid.uuid4()),
        "department": department,
        "sensitivity": sensitivity_level,
        "routing_tag": routing_tag,
        "processed_at": datetime.datetime.utcnow().isoformat(),
        "adjusted_confidence_score": adjusted_confidence(data)
    }

def extract_text_from_txt(file_bytes: bytes) -> str:
    return file_bytes.decode("utf-8", errors="ignore")


def extract_text_from_pdf(file_bytes: bytes) -> str:
    text_parts = []

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
        temp_file.write(file_bytes)
        temp_path = temp_file.name

    try:
        pdf_document = fitz.open(temp_path)

        for page_index, page in enumerate(pdf_document):
            page_text = page.get_text()
            if page_text:
                text_parts.append(page_text)

        pdf_document.close()

    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    return "\n".join(text_parts).strip()


def extract_text_from_docx(file_bytes: bytes) -> str:
    text_parts = []

    with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as temp_file:
        temp_file.write(file_bytes)
        temp_path = temp_file.name

    try:
        document = docx.Document(temp_path)

        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)

        for table in document.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    if cell.text.strip():
                        row_text.append(cell.text.strip())
                if row_text:
                    text_parts.append(" | ".join(row_text))

    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    return "\n".join(text_parts).strip()


@app.post("/extract")
async def extract_document(file: UploadFile = File(...)):
    filename = file.filename or "unknown_file"
    file_bytes = await file.read()

    lower_filename = filename.lower()
    content_type = file.content_type or ""

    try:
        if lower_filename.endswith(".txt") or content_type == "text/plain":
            extracted_text = extract_text_from_txt(file_bytes)
            file_type = "text/plain"

        elif lower_filename.endswith(".pdf") or content_type == "application/pdf":
            extracted_text = extract_text_from_pdf(file_bytes)
            file_type = "application/pdf"

        elif lower_filename.endswith(".docx") or content_type in [
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ]:
            extracted_text = extract_text_from_docx(file_bytes)
            file_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type for file: {filename}"
            )

        if not extracted_text:
            extracted_text = ""

        return {
            "filename": filename,
            "file_type": file_type,
            "extracted_text": extracted_text,
            "text_length": len(extracted_text)
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to extract text from {filename}: {str(e)}"
        )