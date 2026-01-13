"""Field extraction service for structured data from OCR text"""
import re
import logging
from typing import List
from src.models.schemas import ExtractedFields, PathogenDetected, Medication
from src.utils.helpers import normalize_value

logger = logging.getLogger(__name__)


class FieldExtractor:
    """Service for extracting structured fields from OCR text"""
    
    @staticmethod
    def extract_fields_from_text(text: str) -> ExtractedFields:
        """Extract structured fields from OCR text with improved edge case handling"""
        fields = {
            "pathogens_detected": [],
            "resistance_genes_tested": [],
            "negative_organisms_tested": [],
            "medications": []
        }
        
        lines = text.split('\n')
        
        # ==================== BASIC FIELD EXTRACTION ====================
        
        # Simple field patterns (label: value on same line)
        simple_patterns = {
            "facility_name": r'Facility\s+Name:\s*([^\n]+)',
            "patient_name": r'Patient\s+Name:\s*([^\n]+)',
            "lab_accession_number": r'(?:Lab\s+)?Accession\s*#?:\s*([^\n]+)',
            "provider": r'Provider:\s*([^\n]+)',
            "patient_dob": r'Patient\s+DOB:\s*([^\n]+)',
            "patient_gender": r'Patient\s+Gender:\s*([^\n]+)',
            "drug_allergies": r'Drug\s+Allergies:\s*([^\n]+)',
            "specimen_type": r'Specimen\s+Type:\s*([^\n]+)',
            "date_collected": r'Date\s+Collected:\s*([^\n]+)',
            "date_received": r'Date\s+Received:\s*([^\n]+)',
            "lab_director": r'Lab\s+Director:\s*([^\n]+)',
        }
        
        for field, pattern in simple_patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            fields[field] = normalize_value(match.group(1) if match else None)
        
        # Report Date (check both "Date Reported" and "Report Date")
        date_reported = re.search(r'Date\s+Reported:\s*([^\n]+)', text, re.IGNORECASE)
        report_date = re.search(r'Report\s+Date:\s*([^\n]+)', text, re.IGNORECASE)
        fields["report_date"] = normalize_value(
            (date_reported.group(1) if date_reported else None) or 
            (report_date.group(1) if report_date else None)
        )
        
        # Phone (context-aware: after Provider field)
        provider_idx = None
        for i, line in enumerate(lines):
            if re.search(r'Provider:', line, re.IGNORECASE):
                provider_idx = i
                break
        
        if provider_idx is not None:
            for i in range(provider_idx + 1, min(provider_idx + 5, len(lines))):
                phone_match = re.search(r'Phone:\s*([^\n]+)', lines[i], re.IGNORECASE)
                if phone_match:
                    fields["phone"] = normalize_value(phone_match.group(1))
                    break
        
        # ==================== RESISTANCE GENES DETECTION ====================
        
        no_resistance = re.search(r'NO\s+RESISTANT?\s+GENES?\s+DETECTED', text, re.IGNORECASE)
        fields["resistance_genes_detected"] = None if no_resistance else None
        
        # ==================== PATHOGENS DETECTED ====================
        
        pathogen_start_idx = None
        pathogen_end_idx = None
        
        for i, line in enumerate(lines):
            if re.search(r'Pathogens?\s+Detected|Organism.*Est.*Microbial\s+Load', line, re.IGNORECASE):
                pathogen_start_idx = i + 1
            if pathogen_start_idx and re.search(r'^(ATA\s+Medication|Medication\s+Route|Focus\s+Therapy)', line, re.IGNORECASE):
                pathogen_end_idx = i
                break
        
        if pathogen_start_idx and pathogen_end_idx:
            pathogen_section = lines[pathogen_start_idx:pathogen_end_idx]
            
            current_pathogen = {}
            
            for i, line in enumerate(pathogen_section):
                line = line.strip()
                
                # Skip empty lines and "NO RESISTANT GENES DETECTED"
                if not line or 'NO RESISTANT GENES' in line.upper():
                    continue
                
                # Skip header-like lines
                if re.search(r'^(Resistance|Potential|Med\s+Class|Organism|Est)', line, re.IGNORECASE):
                    continue
                
                # Check if this is an organism name (2+ word capitalized name)
                # Look ahead to see if next line has "Gram"
                if i + 1 < len(pathogen_section):
                    next_line = pathogen_section[i + 1].strip()
                    if re.search(r'Gram\s+(Pos|Neg)', next_line, re.IGNORECASE):
                        # This line is likely an organism name
                        if re.match(r'^[A-Z][a-zA-Z]+\s+[a-zA-Z]+', line):
                            # Save previous pathogen if exists
                            if current_pathogen.get("organism"):
                                fields["pathogens_detected"].append(PathogenDetected(**current_pathogen))
                            current_pathogen = {"organism": line}
                            continue
                
                # Extract Gram type
                gram_match = re.search(r'Gram\s+(Pos|Neg)', line, re.IGNORECASE)
                if gram_match and current_pathogen.get("organism"):
                    current_pathogen["group"] = gram_match.group(1)
                    continue
                
                # Extract microbial load (pattern: numbers with X, ^, scientific notation)
                # Handle OCR errors: O/0, i/x, various separators
                # Pattern: digit(s) + X/x + digit(s) + x/^/X + digit(s)
                # Also handle cases like "2OXix10^5" where O=0, i=x
                load_match = re.search(r'^([0-9Oo]+[XxIi][0-9Oo]+[x\^XxIi][0-9Oo]+)$', line, re.IGNORECASE)
                if load_match and current_pathogen.get("organism") and not current_pathogen.get("load"):
                    # Normalize OCR errors: O->0, i->x (when in context of scientific notation)
                    load_value = load_match.group(1)
                    # Replace O with 0 (common OCR error - O looks like 0)
                    load_value = re.sub(r'O', '0', load_value, flags=re.IGNORECASE)
                    # Replace "Xix" or "xix" with "Xx" or "xx" (i is OCR error for x, remove duplicate x)
                    load_value = re.sub(r'([Xx])[Ii]([xX])', r'\g<1>x', load_value, flags=re.IGNORECASE)
                    # Also handle standalone i between X and digit or ^
                    load_value = re.sub(r'([Xx])[Ii]([0-9\^])', r'\g<1>x\g<2>', load_value, flags=re.IGNORECASE)
                    current_pathogen["load"] = load_value
                    continue
                
                # Extract severity
                severity_match = re.search(r'^(High|Moderate|Low)$', line, re.IGNORECASE)
                if severity_match and current_pathogen.get("organism"):
                    current_pathogen["severity"] = severity_match.group(1).capitalize()
                    continue
            
            # Save last pathogen
            if current_pathogen.get("organism"):
                fields["pathogens_detected"].append(PathogenDetected(**current_pathogen))
        
        # ==================== MEDICATIONS ====================
        
        med_start_idx = None
        med_end_idx = None
        
        for i, line in enumerate(lines):
            if re.search(r'ATA\s+Medication\s+Guidance|Focus\s+Therapy', line, re.IGNORECASE):
                med_start_idx = i + 1
            if med_start_idx and re.search(r'^(PHARMACIST\s+ANALYSIS|SPECTRUM\s+OF\s+ACTIVITY)', line, re.IGNORECASE):
                med_end_idx = i
                break
        
        if not med_end_idx:
            med_end_idx = len(lines)
        
        if med_start_idx:
            med_section = lines[med_start_idx:med_end_idx]
            
            current_med = {}
            in_considerations = False
            considerations_buffer = []
            
            for i, line in enumerate(med_section):
                line = line.strip()
                
                # Skip empty lines and category markers
                if not line:
                    continue
                
                # Detect category changes (save current med and reset)
                if re.search(r'^(First\s+Line|Alternative|Additional\s+Options|Medication\s+Route\s+Dose)$', line, re.IGNORECASE):
                    if current_med.get("medication_name"):
                        if considerations_buffer:
                            current_med["considerations"] = normalize_value(' '.join(considerations_buffer))
                        fields["medications"].append(Medication(**current_med))
                    current_med = {}
                    in_considerations = False
                    considerations_buffer = []
                    continue
                
                # OR / PLUS indicate new medication in same category
                if re.search(r'^(OR|PLUS)$', line, re.IGNORECASE):
                    if current_med.get("medication_name"):
                        if considerations_buffer:
                            current_med["considerations"] = normalize_value(' '.join(considerations_buffer))
                        fields["medications"].append(Medication(**current_med))
                    current_med = {}
                    in_considerations = False
                    considerations_buffer = []
                    continue
                
                # Medication name detection (comes before "PO")
                if not current_med.get("medication_name"):
                    # Check if next line is "PO"
                    if i + 1 < len(med_section):
                        next_line = med_section[i + 1].strip()
                        if next_line == "PO":
                            # Skip known non-medication lines
                            if not re.search(r'^(Coverage|Considerations|Route|Dose|Average)', line, re.IGNORECASE):
                                current_med["medication_name"] = line
                                continue
                
                # Route
                if line == "PO" and not current_med.get("route"):
                    current_med["route"] = "PO"
                    continue
                
                # Dose (after PO, contains dosage info)
                if not current_med.get("dose") and current_med.get("route"):
                    # Match dosage patterns
                    if re.search(r'\d+[/-]?\d*\s*mg|BID|QD|q\d+h|day\s+\d+', line, re.IGNORECASE):
                        dose_text = line
                        # Check if next line has duration
                        if i + 1 < len(med_section):
                            next_line = med_section[i + 1].strip()
                            if re.search(r'^\s*then\s+\d+', next_line, re.IGNORECASE):
                                dose_text += " " + next_line
                            elif re.search(r'x\s+\d+[-–]\d+\s+days', next_line, re.IGNORECASE):
                                dose_text += " " + next_line
                        current_med["dose"] = normalize_value(dose_text)
                        continue
                
                # Coverage For
                coverage_match = re.search(r'Coverage\s+For:\s*(.+)', line, re.IGNORECASE)
                if coverage_match:
                    current_med["coverage_for"] = normalize_value(coverage_match.group(1))
                    continue
                
                # Considerations (multi-line)
                if 'Considerations:' in line:
                    in_considerations = True
                    # Extract text after "Considerations:"
                    cons_text = line.split('Considerations:', 1)[1].strip()
                    if cons_text:
                        considerations_buffer.append(cons_text)
                    continue
                
                # Continue considerations if in that section
                if in_considerations:
                    # Stop at next medication field or section
                    if re.search(r'^(Medication|Coverage|Average\s+Retail|OR|PLUS|First|Alternative)', line, re.IGNORECASE):
                        in_considerations = False
                        if considerations_buffer:
                            current_med["considerations"] = normalize_value(' '.join(considerations_buffer))
                            considerations_buffer = []
                    else:
                        # Skip "Average Retail Price" lines
                        if not re.search(r'Average\s+Retail\s+Price', line, re.IGNORECASE):
                            considerations_buffer.append(line)
            
            # Save last medication
            if current_med.get("medication_name"):
                if considerations_buffer:
                    current_med["considerations"] = normalize_value(' '.join(considerations_buffer))
                fields["medications"].append(Medication(**current_med))
        
        # ==================== RESISTANCE GENES TESTED ====================
        
        resistance_section = re.search(
            r'NEGATIVE\s+RESISTANCE\s+GENES\s+TESTED\s+([^\n]+(?:\n(?!NEGATIVE|Report\s+Date|Page:)[^\n]+)*)',
            text, re.IGNORECASE | re.DOTALL
        )
        if resistance_section:
            genes_text = resistance_section.group(1)
            genes = [g.strip() for g in re.split(r'[,\n]+', genes_text) if g.strip() and len(g.strip()) > 1]
            fields["resistance_genes_tested"] = genes
        
        # ==================== NEGATIVE ORGANISMS TESTED ====================
        
        negative_org_section = re.search(
            r'NEGATIVE\s+ORGANISMS\s+TESTED\s+([^\n]+(?:\n(?!NEGATIVE\s+RESISTANCE|Report\s+Date|Page:)[^\n]+)*)',
            text, re.IGNORECASE | re.DOTALL
        )
        if negative_org_section:
            orgs_text = negative_org_section.group(1)
            organisms = [o.strip() for o in re.split(r'[,;]+', orgs_text) if o.strip() and len(o.strip()) > 2]
            # Clean up organisms (remove trailing/leading artifacts)
            organisms = [re.sub(r'^(and|or)\s+', '', o, flags=re.IGNORECASE).strip() for o in organisms]
            fields["negative_organisms_tested"] = [o for o in organisms if o]
        
        # ==================== PHARMACIST ANALYSIS ====================
        
        pharm_section = re.search(
            r'PHARMACIST\s+ANALYSIS\s+(.+?)(?=\n\n|NEGATIVE\s+ORGANISMS|Report\s+Date|Page:|$)',
            text, re.IGNORECASE | re.DOTALL
        )
        if pharm_section:
            fields["pharmacist_analysis"] = normalize_value(pharm_section.group(1).strip())
        
        # ==================== SPECIMEN NOTES ====================
        
        specimen_notes = re.search(
            r'SPECIMEN\s+NOTES:\s+(.+?)(?=\n\nElectronically|Electronically\s+Approved|Page:|$)',
            text, re.IGNORECASE | re.DOTALL
        )
        if specimen_notes:
            fields["specimen_notes"] = normalize_value(specimen_notes.group(1).strip())
        
        return ExtractedFields(**fields)
