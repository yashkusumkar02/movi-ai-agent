import easyocr
import numpy as np
from PIL import Image
from io import BytesIO
from typing import Dict, Any, Optional
from db import SessionLocal, DailyTrip
from difflib import SequenceMatcher

# Initialize OCR reader (lazy loading)
_reader: Optional[easyocr.Reader] = None

def get_ocr_reader() -> easyocr.Reader:
    """Lazy load OCR reader"""
    global _reader
    if _reader is None:
        _reader = easyocr.Reader(['en'], gpu=False)
    return _reader

def find_best_trip_match(text: str, threshold: float = 0.6) -> Optional[Dict[str, Any]]:
    """Find the best matching trip display name from extracted text"""
    db = SessionLocal()
    try:
        trips = db.query(DailyTrip).all()
        
        best_match = None
        best_score = 0.0
        
        for trip in trips:
            # Check similarity with trip display name
            score = SequenceMatcher(None, text.lower(), trip.display_name.lower()).ratio()
            
            if score > best_score and score >= threshold:
                best_score = score
                best_match = {
                    "trip_id": trip.trip_id,
                    "display_name": trip.display_name,
                    "score": score
                }
        
        return best_match
    finally:
        db.close()

def process_screenshot(image_bytes: bytes) -> Dict[str, Any]:
    """Process screenshot using OCR and find matching trip"""
    try:
        # Load image
        image = Image.open(BytesIO(image_bytes))
        image_np = np.array(image)
        
        # Get OCR reader
        reader = get_ocr_reader()
        
        # Perform OCR
        results = reader.readtext(image_np)
        
        # Extract all text
        extracted_texts = [text for (_, text, _) in results]
        
        # Try to find trip matches in extracted text
        best_match = None
        best_score = 0.0
        
        for extracted_text in extracted_texts:
            match = find_best_trip_match(extracted_text)
            if match and match["score"] > best_score:
                best_score = match["score"]
                best_match = match
        
        if best_match:
            return {
                "success": True,
                "trip_id": best_match["trip_id"],
                "display_name": best_match["display_name"],
                "confidence": best_match["score"],
                "extracted_texts": extracted_texts
            }
        else:
            return {
                "success": False,
                "error": "No matching trip found in screenshot",
                "extracted_texts": extracted_texts
            }
    
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to process image: {str(e)}"
        }
