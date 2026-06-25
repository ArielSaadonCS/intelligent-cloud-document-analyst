# Intelligent Cloud Document Analyst — n8n + Gemini AI

## Project Overview

This project implements an end-to-end intelligent document processing system using **n8n**, **Google Gemini API**, **Google Drive**, **Google Sheets**, **Gmail**, and a custom **FastAPI microservice**.

The selected project scenario is:

**Business Documents** — invoices, contracts, purchase orders, vendor agreements, and business reports.

The workflow automatically detects a new business document uploaded to Google Drive, downloads it, validates the file type, extracts text from the document, sends the extracted content to Gemini for structured AI analysis, enriches the AI result using a custom Python API, stores the final output in Google Sheets, generates a Markdown report, uploads the report to Google Drive, and sends a Gmail notification containing a link to the exact Google Sheets result row.

---

## Selected Scenario

The selected scenario is **Business Documents**.

The system is designed to process documents such as:

- invoices
- contracts
- purchase orders
- vendor agreements
- business reports

The prompt, classification logic, metadata enrichment, routing logic, Google Sheets schema, and email notification are all customized for this business document scenario.

---

## Main Capabilities

- Watches a Google Drive folder for newly uploaded files.
- Validates that the uploaded file type is supported.
- Supports text extraction from:
  - `.txt`
  - `.pdf`
  - `.docx`
- Uses a custom FastAPI `/extract` endpoint for document parsing.
- Sends extracted document text to Google Gemini through an n8n HTTP Request node.
- Requests a strict structured JSON response from Gemini.
- Classifies documents into business categories.
- Extracts entities such as organizations, dates, and monetary amounts.
- Generates recommended business action items.
- Enriches Gemini output using a custom FastAPI `/enrich` endpoint.
- Saves final results to Google Sheets as a cloud results database.
- Builds a direct Google Sheets row link for each processed document.
- Generates a Markdown analysis report.
- Uploads the generated report to Google Drive.
- Sends a Gmail notification after successful processing.
- Includes error handling, retry logic, file validation, and empty-text validation.

---

## End-to-End Architecture

```text
Google Drive Trigger
        ↓
IF Supported File Type
        ↓ true
Download File
        ↓
Extract Text API
        ↓
IF Text Extracted
        ↓ true
Build Gemini Prompt
        ↓
Gemini Analysis
        ↓
Parse Gemini JSON
        ↓
Metadata Enrichment API
        ↓
Merge Results
        ↓
Append to Google Sheets
        ↓
Build Google Sheets Row Link
        ↓
Build Output Report
        ↓
Convert Report to Binary
        ↓
Upload Output Report
        ↓
Send Email Notification
```

Error path:

```text
IF Supported File Type
        ↓ false
Send Unsupported File Email / Stop Processing

IF Text Extracted
        ↓ false
Send Extraction Failed Email / Stop Processing
```

A separate n8n error workflow can also be used:

```text
Error Trigger
        ↓
Send Error Notification
```

---

## Technology Stack

| Component | Technology |
|---|---|
| Workflow orchestration | n8n self-hosted with Docker |
| Input folder | Google Drive |
| Output folder | Google Drive |
| AI model | Google Gemini Flash |
| AI API integration | n8n HTTP Request node |
| Metadata API | Python FastAPI |
| Text extraction API | Python FastAPI |
| PDF parsing | PyMuPDF |
| DOCX parsing | python-docx |
| TXT parsing | UTF-8 plain text decoding |
| Cloud results database | Google Sheets |
| Email notification | Gmail |
| Output report format | Markdown |

---

## Google Drive Folders

The workflow uses two Google Drive folders:

```text
Google Drive/
│
├── incoming_docs/
│   └── New business documents are uploaded here
│
└── output_docs/
    └── Generated Markdown analysis reports are uploaded here
```

The workflow starts when a new file is created in the `incoming_docs` folder.

---

## Local Project Structure

```text
intelligent-cloud-document-analyst/
│
├── metadata_api/
│   ├── main.py
│   └── requirements.txt
│
├── sample_docs/
│   ├── invoice_example.txt
│   ├── contract_example.docx
│   └── purchase_order_example.pdf
│
├── workflow/
│   └── business_document_analyst_workflow.json
│
└── README.md
```

---

## FastAPI Microservice

The project includes a custom FastAPI microservice. It is used for both document text extraction and business metadata enrichment.

### API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check endpoint |
| GET | `/categories` | Returns supported business document categories |
| POST | `/extract` | Extracts text from TXT, PDF, and DOCX files |
| POST | `/sensitivity` | Classifies document sensitivity |
| POST | `/enrich` | Enriches Gemini output with business metadata |

---

## FastAPI Requirements

`requirements.txt`:

```text
fastapi
uvicorn
pydantic
python-multipart
PyMuPDF
python-docx
```

Install dependencies:

```bash
cd metadata_api
pip install -r requirements.txt
```

Run the API:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Health check:

```text
http://127.0.0.1:8000/health
```

Expected response:

```json
{"status":"ok"}
```

Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

The Swagger page should show:

- `GET /health`
- `GET /categories`
- `POST /extract`
- `POST /sensitivity`
- `POST /enrich`

---

## Docker Networking Note

n8n is running inside Docker, while FastAPI runs on the host machine.

Because of this, n8n should call the FastAPI service using:

```text
http://host.docker.internal:8000
```

Examples:

```text
http://host.docker.internal:8000/extract
http://host.docker.internal:8000/enrich
```

The FastAPI service must be started with:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

This allows the Docker container to access the API running on the host.

---

## Document Extraction

Document extraction is handled by the FastAPI `/extract` endpoint.

Supported formats:

| File Type | Extraction Method |
|---|---|
| TXT | UTF-8 decoding |
| PDF | PyMuPDF |
| DOCX | python-docx |

The n8n workflow sends the downloaded Google Drive binary file to the `/extract` endpoint using multipart form-data.

n8n HTTP Request configuration:

```text
Method: POST
URL: http://host.docker.internal:8000/extract
Authentication: None
Body Content Type: Form-Data
Field Name: file
Field Type: Binary File
Input Data Field Name: data
```

Example `/extract` response:

```json
{
  "filename": "invoice_example.txt",
  "file_type": "text/plain",
  "extracted_text": "Invoice Number: INV-2025-1042...",
  "text_length": 512
}
```

---

## Gemini AI Analysis

Gemini is called through an n8n HTTP Request node.

The workflow uses a Gemini Flash model through the Gemini REST API.

Example URL used:

```text
https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent
```

The Gemini API key is stored securely in n8n credentials and sent as an HTTP header:

```text
x-goog-api-key
```

The key is not hardcoded inside the workflow.

---

## Gemini Prompt

The workflow builds a business-specific prompt before calling Gemini.

The prompt asks Gemini to return only valid JSON with the following structure:

```json
{
  "summary": "2-3 sentence summary of the document",
  "classification": "one of: [invoice, contract, purchase_order, vendor_agreement, business_report, other]",
  "sentiment": "one of: [positive, neutral, negative]",
  "entities": {
    "people": ["list of person names"],
    "organizations": ["list of organization names"],
    "dates": ["list of dates mentioned"],
    "amounts": ["list of monetary amounts"]
  },
  "action_items": ["list of recommended business actions"],
  "confidence_score": 0.0
}
```

This strict JSON format makes the output easier to parse, validate, enrich, and store.

---

## Parsing Gemini Output

Gemini returns the response inside:

```text
candidates[0].content.parts[0].text
```

The workflow uses a Code node named `Parse Gemini JSON` to:

1. Extract the text response.
2. Remove possible Markdown code fences.
3. Parse the result with `JSON.parse`.
4. Convert the response into clean n8n fields.

Clean fields after parsing:

- `summary`
- `classification`
- `sentiment`
- `entities`
- `action_items`
- `confidence_score`
- `filename`
- `file_type`
- `extracted_text`

---

## Metadata Enrichment

After Gemini analysis, the parsed result is sent to the FastAPI `/enrich` endpoint.

n8n HTTP Request configuration:

```text
Method: POST
URL: http://host.docker.internal:8000/enrich
Authentication: None
Body Content Type: JSON
```

The `/enrich` endpoint adds business metadata:

- `document_id`
- `department`
- `sensitivity`
- `routing_tag`
- `processed_at`
- `adjusted_confidence_score`

Example response:

```json
{
  "document_id": "47643917-60b3-4092-898b-19cd532fcb33",
  "department": "Finance",
  "sensitivity": "internal",
  "routing_tag": "finance-review",
  "processed_at": "2026-06-25T08:07:33.107022",
  "adjusted_confidence_score": 1.0
}
```

---

## Business Enrichment Logic

The metadata API maps business document types to internal departments.

| Classification | Department |
|---|---|
| invoice | Finance |
| contract | Legal |
| purchase_order | Operations |
| vendor_agreement | Procurement |
| business_report | Management |
| other | General Business |

Sensitivity is assigned based on document content and keywords.

Examples:

| Condition | Sensitivity |
|---|---|
| Contains confidential, NDA, bank account, salary, customer information | confidential |
| Contains invoice, payment, purchase order, vendor, supplier, contract, budget | internal |
| No sensitive or internal indicators | public |

Routing tags are assigned based on confidence, sensitivity, and classification.

Examples:

| Condition | Routing Tag |
|---|---|
| Confidence score below 0.7 | needs-review |
| Confidential document | escalate |
| Contract or vendor agreement | legal-review |
| Invoice or purchase order | finance-review |
| Otherwise | auto-approved |

---

## Google Sheets Results Database

The workflow appends one row per processed document into Google Sheets.

Required columns:

```text
document_id
filename
file_type
processed_at
classification
department
sentiment
confidence_score
summary
routing_tag
sensitivity
action_items
```

These columns match the final merged result generated by the workflow.

---

## Google Sheets Row Link

After appending a row to Google Sheets, the workflow builds a direct link to the result row.

Example format:

```text
https://docs.google.com/spreadsheets/d/<SPREADSHEET_ID>/edit#gid=0&range=A2:L2
```

This link is included in the Gmail notification so the recipient can open the exact row that was created for the processed document.

---

## Output Report Generation

The workflow generates a Markdown report for each processed document.

The report includes:

- document ID
- file name
- file type
- processing timestamp
- classification
- department
- sentiment
- confidence score
- summary
- sensitivity
- routing tag
- action items
- extracted entities

Example output file name:

```text
invoice_example_analysis_report.md
```

Because the Google Drive upload node expects binary input, the workflow converts the Markdown report into a binary field named:

```text
data
```

The report is then uploaded to:

```text
Google Drive/output_docs
```

---

## Gmail Notification

After successful processing, the workflow sends an HTML email using Gmail.

The email contains:

- file name
- document ID
- processed timestamp
- classification
- department
- sentiment
- confidence score
- sensitivity
- routing tag
- summary
- action items
- link to the exact Google Sheets result row

Example email subject:

```text
[invoice] New document processed: invoice_example.txt
```

---

## Error Handling

The workflow includes several error handling layers.

### 1. File Type Validation

An IF node named `IF Supported File Type` checks the uploaded file extension before processing.

Condition:

```text
{{ $json.fileExtension }} matches regex (?i)^(txt|pdf|docx)$
```

Supported extensions:

```text
txt
pdf
docx
```

If the file type is supported, the workflow continues to `Download File`.

If the file type is unsupported, the workflow follows the false branch and can send an unsupported-file email notification or stop processing.

---

### 2. Empty Text Validation

After the `/extract` API call, an IF node named `IF Text Extracted` checks that extracted text exists before sending content to Gemini.

Recommended condition:

```text
{{ $json.extracted_text && $json.extracted_text.length > 20 }}
```

If text was extracted successfully, the workflow continues to `Build Gemini Prompt`.

If the extracted text is empty or too short, the workflow follows the false branch and can send an extraction-failed email notification.

This is important for scanned PDFs or files without readable text.

---

### 3. Retry on External API Calls

Retry-on-fail settings are enabled or recommended for external HTTP calls.

Recommended settings:

```text
Extract Text API:
Retry On Fail: enabled
Max Tries: 2
Wait Between Tries: 1000 ms

Gemini Analysis:
Retry On Fail: enabled
Max Tries: 3
Wait Between Tries: 2000 ms

Metadata Enrichment:
Retry On Fail: enabled
Max Tries: 3
Wait Between Tries: 2000 ms
```

This helps handle temporary failures, timeouts, or rate limit issues.

---

### 4. FastAPI Error Responses

The FastAPI service returns clear HTTP errors for:

- unsupported file types
- PDF extraction failures
- DOCX extraction failures
- empty or invalid file input
- metadata enrichment errors

This makes workflow debugging easier and gives n8n structured failure information.

---

### 5. Optional n8n Error Workflow

A separate n8n workflow can be created with an `Error Trigger`.

Suggested structure:

```text
Error Trigger
        ↓
Send Error Notification
```

The error email can include:

- workflow name
- execution ID
- last executed node
- error message

Example error email subject:

```text
[n8n Error] Business Document Analyst failed
```

This provides a global error handling layer for unexpected failures.

---

## Testing

The workflow was tested with three sample business documents:

| File | Format | Expected Classification |
|---|---|---|
| invoice_example.txt | TXT | invoice |
| contract_example.docx | DOCX | contract |
| purchase_order_example.pdf | PDF | purchase_order |

For each document, the workflow successfully produced:

- extracted text
- Gemini JSON analysis
- metadata enrichment
- Google Sheets row
- direct Google Sheets row link
- Markdown output report
- Gmail notification

---

## Example Final Output

Example merged result for an invoice:

```json
{
  "document_id": "47643917-60b3-4092-898b-19cd532fcb33",
  "filename": "invoice_example.txt",
  "file_type": "text/plain",
  "processed_at": "2026-06-25T08:07:33.107022",
  "classification": "invoice",
  "department": "Finance",
  "sentiment": "neutral",
  "confidence_score": 1,
  "summary": "This document is an invoice from CloudTech Solutions Ltd. to Ariel Software Services for cloud consulting, API integration, and automation workflow services completed in April 2025.",
  "routing_tag": "finance-review",
  "sensitivity": "internal",
  "action_items": "Review the invoice details, Approve the amount, Forward it to the finance department for payment processing"
}
```

---

## Security Notes

- Gemini API key is stored in n8n credentials.
- API keys are not hardcoded in the workflow.
- Google Drive, Google Sheets, and Gmail use OAuth credentials.
- Business document sensitivity is evaluated by the metadata API.
- Confidential documents can be routed with an `escalate` routing tag.
- The workflow keeps processing logic separated from credentials and secrets.

---

## Known Limitations

- Scanned PDFs without selectable text may not return useful extracted text.
- Embedded images inside PDFs are not fully analyzed visually.
- Gemini Vision support is not implemented in the core workflow.
- Current workflow processes one uploaded file per trigger event.
- Advanced dashboards and vector search are not included in the core implementation.

---

## Future Improvements

Possible future improvements:

- Add Gemini Vision for scanned pages, charts, and image-based PDFs.
- Add OCR fallback for scanned documents.
- Add daily email digest of all processed documents.
- Add a Google Sheets dashboard with charts.
- Add semantic search using embeddings and a vector database.
- Add support for ZIP batch processing.
- Add stronger schema validation for Gemini JSON output.
- Add more advanced error routing and logging.
- Add a high-priority alert when a confidential document is detected.

---

## How to Run the Full System

1. Start n8n with Docker.

2. Start the FastAPI service:

```bash
cd metadata_api
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

3. Confirm the FastAPI service is running:

```text
http://127.0.0.1:8000/health
```

4. Confirm Swagger is available:

```text
http://127.0.0.1:8000/docs
```

5. Activate the n8n workflow.

6. Upload a supported business document to:

```text
Google Drive/incoming_docs
```

7. Confirm that the workflow:
   - validates the file type
   - downloads the file
   - extracts text
   - checks that text was extracted
   - sends the text to Gemini
   - parses Gemini JSON
   - enriches the result with metadata
   - appends a row to Google Sheets
   - creates a Google Sheets row link
   - generates a Markdown report
   - uploads the report to `output_docs`
   - sends a Gmail notification

---

## Submission Checklist

- [ ] Exported n8n workflow JSON
- [ ] FastAPI source code: `main.py`
- [ ] Python dependencies: `requirements.txt`
- [ ] README.md
- [ ] Sample TXT document
- [ ] Sample DOCX document
- [ ] Sample PDF document
- [ ] Screenshot of the full n8n workflow
- [ ] Screenshot of FastAPI `/docs`
- [ ] Screenshot of FastAPI `/health`
- [ ] Screenshot of Google Drive `incoming_docs`
- [ ] Screenshot of Google Drive `output_docs`
- [ ] Screenshot of Google Sheets results
- [ ] Screenshot of Gmail notification with Google Sheets row link
- [ ] Screenshot or explanation of error handling nodes

---

## Project Status

The core project is complete and tested for the **Business Documents** scenario.

Supported input formats:

```text
TXT
PDF
DOCX
```

Output channels:

```text
Google Sheets
Google Drive Markdown Report
Gmail Notification
```

Error handling includes:

```text
File type validation
Empty text validation
Retry-on-fail for HTTP nodes
FastAPI error responses
Optional global n8n error workflow
```

The system simulates a real enterprise document intelligence workflow for business document processing.
