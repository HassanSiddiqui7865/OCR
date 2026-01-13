"""OCR service for PDF processing"""
import logging
from typing import List
from PIL import Image
import pdf2image
import easyocr
import numpy as np
from fastapi import HTTPException

logger = logging.getLogger(__name__)

# Initialize EasyOCR reader (lazy loading)
easyocr_reader = None


def get_easyocr_reader(languages: List[str] = ["en"]):
    """Lazy initialization of EasyOCR reader"""
    global easyocr_reader
    if easyocr_reader is None:
        logger.info(f"Initializing EasyOCR reader with languages: {languages}")
        easyocr_reader = easyocr.Reader(languages, gpu=False)
    return easyocr_reader


class OCRService:
    """Service for OCR operations"""
    
    @staticmethod
    def pdf_to_images(pdf_bytes: bytes, dpi: int = 300) -> List[Image.Image]:
        """Convert PDF bytes to list of PIL Images"""
        try:
            images = pdf2image.convert_from_bytes(pdf_bytes, dpi=dpi)
            logger.info(f"Converted PDF to {len(images)} images at {dpi} DPI")
            return images
        except pdf2image.exceptions.PDFInfoNotInstalledError:
            error_msg = (
                "Poppler is not installed or not in PATH. "
                "Please install Poppler:\n"
                "1. Download from: https://github.com/oschwartz10612/poppler-windows/releases\n"
                "2. Extract to 'poppler' folder in project root\n"
                "3. Restart the server"
            )
            logger.error(error_msg)
            raise HTTPException(status_code=500, detail=error_msg)
        except Exception as e:
            logger.error(f"Error converting PDF to images: {str(e)}")
            raise HTTPException(status_code=400, detail=f"Failed to convert PDF: {str(e)}")
    
    @staticmethod
    def ocr_with_easyocr(image: Image.Image, languages: List[str] = ["en"]) -> str:
        """Perform OCR using EasyOCR"""
        try:
            reader = get_easyocr_reader(languages)
            img_array = np.array(image)
            results = reader.readtext(img_array)
            text = "\n".join([result[1] for result in results])
            return text.strip()
        except Exception as e:
            logger.error(f"EasyOCR error: {str(e)}")
            raise HTTPException(status_code=500, detail=f"EasyOCR failed: {str(e)}")
