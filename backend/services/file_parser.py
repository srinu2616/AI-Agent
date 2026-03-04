import fitz  # PyMuPDF
import docx
from pydantic import BaseModel
import io

def extract_text_from_file(filename: str, file_bytes: bytes) -> str:
    """
    Extracts text from a given file based on its extension.
    Supported extensions: .txt, .pdf, .docx
    """
    ext = filename.split('.')[-1].lower()
    
    if ext == 'txt':
        return file_bytes.decode('utf-8')
        
    elif ext == 'pdf':
        text = ""
        # fitz allows opening from a memory buffer
        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            for page in doc:
                text += page.get_text() + "\n"
        return text
        
    elif ext == 'docx':
        text = ""
        # docx needs a file-like object
        file_stream = io.BytesIO(file_bytes)
        doc = docx.Document(file_stream)
        for para in doc.paragraphs:
            text += para.text + "\n"
        return text
        
    else:
        raise ValueError(f"Unsupported file extension: {ext}")
