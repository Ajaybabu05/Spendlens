"""
Receipt OCR Processor - Tesseract Version
Extracts amount, date, and description from receipt images
"""

import pytesseract
from PIL import Image
import re
from datetime import datetime
from dateutil import parser as date_parser
import cv2
import numpy as np

# Configure Tesseract path (Windows)
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

class ReceiptOCR:
    def __init__(self):
        self.categories = {
            'Food': ['restaurant', 'cafe', 'pizza', 'burger', 'coffee', 'food', 'kitchen', 'dine'],
            'Groceries': ['grocery', 'supermarket', 'mart', 'store', 'market', 'walmart', 'target'],
            'Transport': ['uber', 'lyft', 'taxi', 'metro', 'bus', 'train', 'gas', 'fuel', 'petrol'],
            'Shopping': ['mall', 'shop', 'boutique', 'retail', 'clothing'],
            'Entertainment': ['cinema', 'movie', 'theater', 'theatre', 'concert', 'park'],
            'Bills & Utilities': ['electric', 'water', 'internet', 'phone', 'bill'],
            'Healthcare': ['hospital', 'clinic', 'pharmacy', 'medical', 'doctor', 'health'],
        }
    
    def preprocess_image(self, image_path):
        """Preprocess image for better OCR results"""
        try:
            img = cv2.imread(image_path)
            
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Apply thresholding
            thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
            
            # Noise removal
            denoised = cv2.fastNlMeansDenoising(thresh)
            
            return denoised
        except Exception as e:
            print(f"Preprocessing error: {e}")
            return cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    
    def extract_text(self, image_path):
        """Extract text from receipt image"""
        try:
            # Preprocess image
            processed_img = self.preprocess_image(image_path)
            
            # Extract text using Tesseract
            text = pytesseract.image_to_string(processed_img)
            return text
        except Exception as e:
            print(f"Error extracting text: {e}")
            return ""
    
    def extract_amount(self, text):
        """Extract monetary amount from text"""
        # Look for patterns like: $123.45, 123.45, Rs. 123, ₹123
        patterns = [
            r'(?:total|amount|sum|paid|balance|grand\s*total)[:\s]*(?:rs\.?|₹|\$)?\s*(\d+(?:,\d{3})*(?:\.\d{2})?)',
            r'(?:rs\.?|₹|\$)\s*(\d+(?:,\d{3})*(?:\.\d{2})?)',
            r'\b(\d+(?:,\d{3})*\.\d{2})\b'
        ]
        
        amounts = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                for m in matches:
                    try:
                        amounts.append(float(m.replace(',', '')))
                    except:
                        continue
        
        # Return the largest amount found (likely the total)
        if amounts:
            return max(amounts)
        
        return None
    
    def extract_date(self, text):
        """Extract date from text"""
        # Common date patterns
        date_patterns = [
            r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}',
            r'\d{4}[-/]\d{1,2}[-/]\d{1,2}',
            r'\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{2,4}'
        ]
        
        for pattern in date_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                try:
                    # Try to parse the date
                    parsed_date = date_parser.parse(matches[0], fuzzy=True)
                    return parsed_date.strftime('%Y-%m-%d')
                except:
                    continue
        
        # Default to today if no date found
        return datetime.now().strftime('%Y-%m-%d')
    
    def extract_merchant(self, text):
        """Extract merchant/store name (usually at the top)"""
        lines = text.split('\n')
        # Take first few non-empty lines
        for line in lines[:5]:
            line = line.strip()
            if line and len(line) > 3 and not line.replace(' ', '').replace('-', '').replace('/', '').isdigit():
                return line
        return "Receipt"
    
    def detect_category(self, text):
        """Detect expense category based on keywords"""
        text_lower = text.lower()
        
        for category, keywords in self.categories.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return category
        
        return "Other"
    
    def process_receipt(self, image_path):
        """Main function to process receipt and extract all information"""
        text = self.extract_text(image_path)
        
        if not text or len(text.strip()) < 10:
            return {
                'success': False,
                'error': 'Could not extract text from receipt'
            }
        
        amount = self.extract_amount(text)
        date = self.extract_date(text)
        merchant = self.extract_merchant(text)
        category = self.detect_category(text)
        
        return {
            'success': True,
            'amount': amount,
            'date': date,
            'description': merchant,
            'category': category,
            'raw_text': text  # For debugging
        }


# Helper function to use in Flask route
def process_receipt_image(image_path):
    """Process receipt and return extracted data"""
    ocr = ReceiptOCR()
    result = ocr.process_receipt(image_path)
    return result


# Test function
if __name__ == "__main__":
    # Test with a receipt image
    import sys
    if len(sys.argv) > 1:
        result = process_receipt_image(sys.argv[1])
        print("Extracted Data:")
        print(f"Success: {result.get('success')}")
        print(f"Amount: ₹{result.get('amount', 'N/A')}")
        print(f"Date: {result.get('date', 'N/A')}")
        print(f"Description: {result.get('description', 'N/A')}")
        print(f"Category: {result.get('category', 'N/A')}")
        print(f"\nRaw text:\n{result.get('raw_text', '')}")
    else:
        print("Usage: python receipt_ocr_tesseract.py <path_to_receipt_image>")