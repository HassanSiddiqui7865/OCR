"""Helper utility functions"""
from typing import Optional


def normalize_value(value: Optional[str]) -> Optional[str]:
    """Normalize field values: return null if empty, N/A, or NIA"""
    if not value:
        return None
    value = value.strip()
    if value.upper() in ["N/A", "NA", "NIA", "NONE", "", "NULL"]:
        return None
    return value
