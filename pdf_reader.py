import fitz

def extract_pdf_text(pdf_bytes):
    """Extract selectable text from a PDF byte stream."""
    document = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        pages = []
        for page_number, page in enumerate(document, start=1):
            page_text = page.get_text("text").strip()
            if page_text:
                pages.append(f"[Page {page_number}]\n{page_text}")
        return "\n\n".join(pages)
    finally:
        document.close()
