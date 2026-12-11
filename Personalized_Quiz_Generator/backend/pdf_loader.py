import pymupdf
from pathlib import Path
import pytesseract
from PIL import Image
import io
import re
import json
import time

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\tesseract.exe"

# Known shifted keyword signatures arising from the +1 ASCII font displacement
CORRUPT_SIGNATURES = [
    "JNQPSU", "QBOEBT", "MBNCEB", "QSJOU", "TLMFBSO",
    "1FSGPSN", "TDPSF", "SFBE@", "JOQVU@", "GSPN"
]

def detect_page_corruption(page):
    """
    Evaluates whether a page has corrupted or unusable text extraction from PyMuPDF.
    Returns: (is_corrupt: bool, reason: str)
    """
    text = page.get_text().strip()

    # 1. Page with minimal or no extracted text (e.g. scanned cover, image diagrams)
    if len(text) < 50:
        return True, "Minimal or empty text (<50 chars)"

    # 2. Presence of embedded font unprintable control characters (ASCII 0-31 excluding \t, \n, \r)
    control_chars = re.findall(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text)
    if len(control_chars) >= 3:
        return True, f"Control characters detected ({len(control_chars)} found)"

    # 3. Known shifted keyword tokens from the +1 font offset
    for sig in CORRUPT_SIGNATURES:
        if sig in text:
            return True, f"Shifted font signature found: '{sig}'"

    # 4. Font-level span analysis for FreeMono and FreeSans anomalies
    blocks = page.get_text("dict").get("blocks", [])
    for b in blocks:
        if "lines" in b:
            for line in b["lines"]:
                for span in line["spans"]:
                    font = span.get("font", "")
                    span_text = span.get("text", "")
                    if "FreeMono" in font or "FreeSans" in font:
                        if any(c in span_text for c in ["\x02", "\x10", "\x11", "\x1c", "\x1f"]):
                            return True, f"Control characters inside font '{font}'"
                        if any(sig in span_text for sig in CORRUPT_SIGNATURES):
                            return True, f"Shifted token inside font '{font}'"

    return False, "Clean PyMuPDF text"


def extract_text_using_ocr(page):
    """Convert a PDF page to an image and run Tesseract OCR."""
    pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False)
    image = Image.open(io.BytesIO(pix.tobytes("png")))
    text = pytesseract.image_to_string(image, lang="eng")
    return text.strip()


def load_pdf(pdf_path, max_pages=None, save_json_path=None):
    """
    Extracts text page-by-page using a hybrid PyMuPDF + Tesseract OCR pipeline.
    Optionally caches the extracted pages to a JSON file.
    """
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    document = pymupdf.open(pdf_path)
    total_pages = len(document)
    pages_to_process = min(max_pages, total_pages) if max_pages else total_pages
    pages = []

    print(f"\nProcessing {pages_to_process} pages from '{pdf_path.name}'...")
    start_time = time.time()

    try:
        for page_idx in range(pages_to_process):
            page_number = page_idx + 1
            page = document[page_idx]

            is_corrupt, reason = detect_page_corruption(page)

            if not is_corrupt:
                text = page.get_text().strip()
                method = "PyMuPDF"
            else:
                print(f"[Page {page_number:3d}/{pages_to_process}] Fallback to OCR ({reason})")
                text = extract_text_using_ocr(page)
                method = "Tesseract OCR"

            pages.append({
                "page_number": page_number,
                "text": text,
                "extraction_method": method,
                "detection_reason": reason
            })

            # Print interval progress every 50 pages for PyMuPDF
            if page_number % 50 == 0:
                print(f"--- Progress: {page_number}/{pages_to_process} pages processed ---")

    finally:
        document.close()

    elapsed = time.time() - start_time
    print(f"\nExtraction completed in {elapsed:.1f} seconds.")

    if save_json_path:
        out_file = Path(save_json_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(pages, f, ensure_ascii=False, indent=2)
        print(f"Results successfully cached to '{save_json_path}'.")

    return pages

# Alias so both names work seamlessly across imports
extract_pages_from_pdf = load_pdf


if __name__ == "__main__":
    pdf_file = "dataset\A First Course in Machine Learning; Volume in Machine Learning and Pattern Recognition Series – CRC-Taylor & Francis-Chapman & Hall.pdf"
    output_json = "dataset/extracted_pages.json"

    # Process all 415 pages and save to JSON
    results = load_pdf(pdf_file, max_pages=None, save_json_path=output_json)

    pymupdf_count = sum(1 for p in results if p["extraction_method"] == "PyMuPDF")
    ocr_count = sum(1 for p in results if p["extraction_method"] == "Tesseract OCR")

    print("\n" + "=" * 50)
    print(f"Total Pages Processed : {len(results)}")
    print(f"PyMuPDF Pages (Fast)  : {pymupdf_count}")
    print(f"OCR Fallback Pages    : {ocr_count}")
    print("=" * 50)