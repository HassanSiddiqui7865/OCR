# PDF OCR API

A FastAPI service for performing OCR (Optical Character Recognition) on PDF documents using EasyOCR with automatic structured field extraction for medical lab reports.

## Features

- 🚀 **FastAPI** - Modern, fast web framework
- 📄 **PDF Support** - Process base64 encoded PDFs or direct file uploads
- 🔍 **EasyOCR** - High-accuracy OCR engine
- 🌍 **Multi-language** - Support for 80+ languages
- 📊 **Structured Extraction** - Automatically extracts structured fields from medical lab reports
- 🏗️ **Clean Architecture** - Organized codebase with proper separation of concerns
- ⚡ **Auto-reload** - Development server with automatic reload on code changes

## Prerequisites

### System Dependencies

#### Windows
1. **Poppler** (for PDF to image conversion)
   - Download from: https://github.com/oschwartz10612/poppler-windows/releases/latest
   - Extract the release folder to `poppler/` in the project root
   - The app will automatically detect it

#### Linux (Ubuntu/Debian)
```bash
sudo apt-get update
sudo apt-get install -y poppler-utils
```

#### macOS
```bash
brew install poppler
```

### Python Dependencies

Install Python 3.8+ and then:

```bash
pip install -r requirements.txt
```

**Note for Python 3.13+**: The requirements use compatible versions with pre-built wheels.

## Installation

1. Clone or download this repository

2. Install system dependencies (see Prerequisites)

3. Install Python dependencies:
```bash
pip install -r requirements.txt
```

4. (Optional) Place Poppler in `poppler/` folder in project root

## Project Structure

```
OCR/
├── src/
│   ├── main.py              # FastAPI app entry point
│   ├── models/
│   │   └── schemas.py       # Pydantic models (request/response schemas)
│   ├── services/
│   │   ├── ocr_service.py   # OCR processing logic
│   │   └── field_extractor.py  # Structured field extraction
│   ├── api/
│   │   └── routes.py        # API endpoints
│   └── utils/
│       ├── config.py        # Configuration (Poppler setup)
│       └── helpers.py       # Helper functions
├── requirements.txt
├── README.md
└── poppler/                 # Poppler binaries (optional, auto-detected)
```

## Usage

### Start the Server

```bash
python src/main.py
```

Or with uvicorn:
```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

Or using Python module syntax:
```bash
python -m src.main
```

The API will be available at:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

**Note:** The server runs with auto-reload enabled by default, so it will automatically restart when you modify code files.

### API Endpoints

#### 1. Health Check
```bash
GET /health
```

#### 2. OCR with Base64 PDF
```bash
POST /ocr
Content-Type: application/json

{
  "pdf_base64": "base64_encoded_pdf_string",
  "languages": ["en"],  # or ["en", "fr"] for multiple languages
  "dpi": 300
}
```

**Response:**
```json
{
  "success": true,
  "text": "Extracted text from all pages...",
  "pages": [
    {
      "page_number": 1,
      "text": "Page 1 text...",
      "char_count": 1234
    }
  ],
  "total_pages": 1,
  "processing_time": 2.34,
  "extracted_fields": {
    "facility_name": "Atlas Medical",
    "patient_name": "John Doe",
    "lab_accession_number": "DDRP25122362",
    "patient_dob": "02/22/2007",
    "patient_gender": "Male",
    "drug_allergies": null,
    "provider": "Dr. Smith",
    "phone": null,
    "pathogens_detected": [
      {
        "organism": "Staphylococcus aureus",
        "group": "Pos",
        "load": "19X1x1045",
        "severity": "High"
      }
    ],
    "resistance_genes_detected": null,
    "medications": [
      {
        "medication_name": "Amoxicillin-Clavulanate",
        "coverage_for": "STAPH; S.PNEUMO",
        "route": "PO",
        "dose": "875/125 mg x 5-7 days",
        "considerations": "Avoid use with penicillin allergy..."
      }
    ]
  }
}
```

#### 3. OCR with File Upload
```bash
POST /ocr/file
Content-Type: multipart/form-data

file: <pdf_file>
languages: en  # or "en,fr" for multiple
dpi: 300
```

### Example Usage

#### Python Example
```python
import requests
import base64

# Read PDF file
with open("document.pdf", "rb") as f:
    pdf_bytes = f.read()
    pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')

# Make OCR request
response = requests.post(
    "http://localhost:8000/ocr",
    json={
        "pdf_base64": pdf_base64,
        "languages": ["en"],
        "dpi": 300
    }
)

result = response.json()
print("Raw Text:", result["text"])
print("Extracted Fields:", result["extracted_fields"])
```

#### cURL Example
```bash
# Convert PDF to base64
PDF_BASE64=$(base64 -i document.pdf)

# Make request
curl -X POST "http://localhost:8000/ocr" \
  -H "Content-Type: application/json" \
  -d "{
    \"pdf_base64\": \"$PDF_BASE64\",
    \"languages\": [\"en\"],
    \"dpi\": 300
  }"
```

## Structured Field Extraction

The API automatically extracts structured fields from medical lab reports:

- **Lab Information**: Facility name, accession number, report date, lab director
- **Patient Information**: Name, DOB, gender, drug allergies, phone
- **Provider Information**: Provider name, phone
- **Specimen Information**: Type, collection date, received date
- **Test Results**: 
  - Pathogens detected (organism, group, load, severity)
  - Resistance genes detected
  - Resistance genes tested
  - Negative organisms tested
- **Medications**: Name, coverage, route, dose, considerations
- **Additional**: Pharmacist analysis, specimen notes

All fields return `null` if empty or contain "N/A"/"NIA" values.

## Language Support

EasyOCR supports 80+ languages. Common language codes:
- `en` - English
- `fr` - French
- `es` - Spanish
- `de` - German
- `ch_sim` - Chinese (Simplified)
- `ja` - Japanese
- `ko` - Korean
- `ar` - Arabic

Full list: https://www.jaided.ai/easyocr/

## Configuration

### DPI Settings

Higher DPI = better quality but slower processing:
- `150` - Fast, lower quality
- `300` - Balanced (recommended)
- `600` - High quality, slower

## Troubleshooting

### Poppler not found
```
Error: Poppler is not installed or not in PATH
```

**Solution**: 
1. Download Poppler from: https://github.com/oschwartz10612/poppler-windows/releases/latest
2. Extract to `poppler/` folder in project root
3. Restart the server

### EasyOCR model download
First run will download language models (can be large). Ensure internet connection.

### Memory issues
For large PDFs or high DPI:
- Reduce DPI (e.g., 200 instead of 300)
- Process pages individually
- Increase system memory

## License

This project uses open-source libraries:
- FastAPI (MIT)
- EasyOCR (Apache 2.0)
- pdf2image (MIT)

## Support

For issues and questions, please open an issue on the repository.
