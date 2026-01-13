"""Pydantic models for request/response schemas"""
from pydantic import BaseModel
from typing import Optional, List


class OCRRequest(BaseModel):
    """Request model for base64 encoded PDF"""
    pdf_base64: str
    languages: Optional[List[str]] = ["en"]  # Languages for EasyOCR (e.g., ["en", "fr"])
    dpi: Optional[int] = 300  # DPI for PDF to image conversion


class PathogenDetected(BaseModel):
    """Pathogen information"""
    organism: Optional[str] = None
    group: Optional[str] = None  # Gram Pos/Neg
    load: Optional[str] = None  # Estimated load value
    severity: Optional[str] = None  # High/Moderate/Low


class Medication(BaseModel):
    """Medication information"""
    medication_name: Optional[str] = None
    coverage_for: Optional[str] = None
    route: Optional[str] = None
    dose: Optional[str] = None
    considerations: Optional[str] = None


class ExtractedFields(BaseModel):
    """Structured fields extracted from OCR text"""
    # Lab Information
    facility_name: Optional[str] = None
    lab_accession_number: Optional[str] = None
    report_date: Optional[str] = None
    lab_director: Optional[str] = None
    
    # Patient Information
    patient_name: Optional[str] = None
    patient_dob: Optional[str] = None
    patient_gender: Optional[str] = None
    drug_allergies: Optional[str] = None  # null if N/A or NIA
    
    # Provider Information
    provider: Optional[str] = None
    phone: Optional[str] = None  # Phone after provider field
    
    # Specimen Information
    specimen_type: Optional[str] = None
    date_collected: Optional[str] = None
    date_received: Optional[str] = None
    
    # Test Results
    pathogens_detected: List[PathogenDetected] = []
    resistance_genes_detected: Optional[str] = None  # null if "NO RESISTANT GENES DETECTED"
    resistance_genes_tested: List[str] = []
    negative_organisms_tested: List[str] = []
    
    # Medications
    medications: List[Medication] = []
    
    # Additional Information
    pharmacist_analysis: Optional[str] = None
    specimen_notes: Optional[str] = None


class OCRResponse(BaseModel):
    """Response model for OCR results"""
    success: bool
    text: str
    pages: List[dict]
    total_pages: int
    processing_time: Optional[float] = None
    extracted_fields: Optional[ExtractedFields] = None
