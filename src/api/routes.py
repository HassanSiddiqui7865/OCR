"""FastAPI routes for OCR API"""
import base64
import logging
import time
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from src.models.schemas import OCRRequest, OCRResponse
from src.services.ocr_service import OCRService
from src.services.field_extractor import FieldExtractor

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "PDF OCR API",
        "version": "1.0.0",
        "engine": "EasyOCR"
    }


@router.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy", "engine": "EasyOCR"}


@router.post("/ocr", response_model=OCRResponse)
async def perform_ocr(request: OCRRequest):
    """
    Perform OCR on base64 encoded PDF using EasyOCR
    
    - **pdf_base64**: Base64 encoded PDF string
    - **languages**: List of language codes for EasyOCR (default: ["en"])
    - **dpi**: DPI for PDF to image conversion (default: 300)
    """
    start_time = time.time()
    
    try:
        # Decode base64 PDF
        try:
            pdf_bytes = base64.b64decode(request.pdf_base64)
            logger.info(f"Decoded PDF, size: {len(pdf_bytes)} bytes")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid base64 encoding: {str(e)}")
        
        # Convert PDF to images
        images = OCRService.pdf_to_images(pdf_bytes, dpi=request.dpi)
        
        if not images:
            raise HTTPException(status_code=400, detail="PDF contains no pages")
        
        # Process each page
        pages = []
        all_text = []
        
        for page_num, image in enumerate(images, 1):
            page_text = OCRService.ocr_with_easyocr(image, request.languages)
            
            pages.append({
                "page_number": page_num,
                "text": page_text,
                "char_count": len(page_text)
            })
            all_text.append(page_text)
        
        processing_time = time.time() - start_time
        
        # Extract structured fields
        full_text = "\n\n--- Page Break ---\n\n".join(all_text)
        extracted_fields = None
        try:
            extracted_fields = FieldExtractor.extract_fields_from_text(full_text)
        except Exception as e:
            logger.warning(f"Field extraction failed: {str(e)}")
        
        return OCRResponse(
            success=True,
            text=full_text,
            pages=pages,
            total_pages=len(images),
            processing_time=round(processing_time, 2),
            extracted_fields=extracted_fields
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/ocr/file")
async def perform_ocr_from_file(
    file: UploadFile = File(...),
    languages: str = Form("en"),  # Comma-separated languages
    dpi: int = Form(300)
):
    """
    Perform OCR on uploaded PDF file (alternative to base64 endpoint)
    """
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="File must be a PDF")
    
    try:
        pdf_bytes = await file.read()
        pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')
        
        # Parse languages from comma-separated string
        lang_list = [lang.strip() for lang in languages.split(",")]
        
        request = OCRRequest(
            pdf_base64=pdf_base64,
            languages=lang_list,
            dpi=dpi
        )
        
        return await perform_ocr(request)
        
    except Exception as e:
        logger.error(f"Error processing file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
