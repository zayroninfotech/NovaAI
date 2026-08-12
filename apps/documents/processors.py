import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)


class DocumentProcessor:
    def __init__(self):
        self.chunk_size = 1000
        self.chunk_overlap = 200

    def extract_text(self, file_path: str, file_type: str) -> dict:
        file_type = file_type.lower()
        if file_type == "pdf":
            return self._extract_pdf(file_path)
        elif file_type in ["docx", "doc"]:
            return self._extract_docx(file_path)
        elif file_type in ["xlsx", "xls"]:
            return self._extract_excel(file_path)
        elif file_type == "txt":
            return self._extract_txt(file_path)
        elif file_type in ["png", "jpg", "jpeg"]:
            return self._extract_image_ocr(file_path)
        raise ValueError(f"Unsupported file type: {file_type}")

    def _extract_pdf(self, file_path: str) -> dict:
        import fitz  # PyMuPDF
        doc = fitz.open(file_path)
        pages = []
        for i, page in enumerate(doc):
            text = page.get_text()
            if not text.strip():
                # Try OCR for scanned pages
                text = self._ocr_image_from_pdf_page(page)
            pages.append({"page": i + 1, "text": text})
        doc.close()
        return {"pages": pages, "page_count": len(pages)}

    def _ocr_image_from_pdf_page(self, page) -> str:
        try:
            import pytesseract
            from PIL import Image
            import io
            mat = page.get_pixmap(dpi=300)
            img_bytes = mat.tobytes("png")
            img = Image.open(io.BytesIO(img_bytes))
            return pytesseract.image_to_string(img)
        except Exception as e:
            logger.warning(f"OCR failed: {e}")
            return ""

    def _extract_docx(self, file_path: str) -> dict:
        ext = Path(file_path).suffix.lower()
        if ext == ".doc":
            return self._extract_doc_legacy(file_path)
        from docx import Document
        doc = Document(file_path)
        text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
        return {"pages": [{"page": 1, "text": text}], "page_count": 1}

    def _extract_doc_legacy(self, file_path: str) -> dict:
        # Try docx2txt first, then antiword, then raw binary strip
        text = ""
        try:
            import docx2txt
            text = docx2txt.process(file_path)
        except Exception:
            pass
        if not text.strip():
            try:
                import subprocess
                result = subprocess.run(["antiword", file_path], capture_output=True, text=True, timeout=30)
                text = result.stdout
            except Exception:
                pass
        if not text.strip():
            # Last resort: read bytes and strip binary, keep printable ASCII
            with open(file_path, "rb") as f:
                raw = f.read()
            import re
            text = re.sub(rb'[^\x20-\x7e\n\r\t]', b' ', raw).decode("ascii", errors="ignore")
            text = re.sub(r' {4,}', ' ', text)
            text = "\n".join(line for line in text.splitlines() if len(line.strip()) > 3)
        return {"pages": [{"page": 1, "text": text or "Could not extract text from .doc file."}], "page_count": 1}

    def _extract_excel(self, file_path: str) -> dict:
        import pandas as pd
        xl = pd.ExcelFile(file_path)
        pages = []
        for i, sheet_name in enumerate(xl.sheet_names):
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            text = f"Sheet: {sheet_name}\n{df.to_string()}"
            pages.append({"page": i + 1, "text": text, "sheet": sheet_name})
        return {"pages": pages, "page_count": len(pages)}

    def _extract_txt(self, file_path: str) -> dict:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        return {"pages": [{"page": 1, "text": text}], "page_count": 1}

    def _extract_image_ocr(self, file_path: str) -> dict:
        import pytesseract
        from PIL import Image
        img = Image.open(file_path)
        text = pytesseract.image_to_string(img)
        return {"pages": [{"page": 1, "text": text}], "page_count": 1}

    def chunk_text(self, pages: list) -> list:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        chunks = []
        chunk_index = 0
        for page_data in pages:
            page_num = page_data["page"]
            page_chunks = splitter.split_text(page_data["text"])
            for chunk_text in page_chunks:
                if chunk_text.strip():
                    chunks.append({
                        "index": chunk_index,
                        "content": chunk_text,
                        "page_number": page_num,
                    })
                    chunk_index += 1
        return chunks
