"""
File Handlers Module
Utilities for reading various document formats (TXT, PDF, DOCX)
"""
import os
import PyPDF2
import docx
from pathlib import Path


def read_txt(file_path: str) -> str:
    """Read content from a TXT file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        # Try with different encoding
        with open(file_path, 'r', encoding='latin-1') as f:
            return f.read()


def read_pdf(file_path: str) -> str:
    """Read content from a PDF file."""
    text = ""
    try:
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + " "
    except Exception as e:
        print(f"Error reading PDF {file_path}: {e}")
    return text.strip()


def read_docx(file_path: str) -> str:
    """Read content from a DOCX file."""
    try:
        doc = docx.Document(file_path)
        return " ".join([para.text for para in doc.paragraphs if para.text])
    except Exception as e:
        print(f"Error reading DOCX {file_path}: {e}")
        return ""


def extract_text(file_path: str) -> str:
    """
    Extract text from a file based on its extension.
    Supports: .txt, .pdf, .docx
    """
    ext = Path(file_path).suffix.lower()
    
    if ext == '.txt':
        return read_txt(file_path)
    elif ext == '.pdf':
        return read_pdf(file_path)
    elif ext in ['.docx', '.doc']:
        return read_docx(file_path)
    else:
        raise ValueError(f"Unsupported file format: {ext}")


def get_file_extension(filename: str) -> str:
    """Get the file extension from filename."""
    return Path(filename).suffix.lower()


def get_folder_for_extension(ext: str) -> str:
    """
    Get the appropriate folder name for a file extension.
    """
    ext = ext.lower()
    if ext == '.pdf':
        return 'pdf'
    elif ext in ['.docx', '.doc']:
        return 'doc'
    elif ext == '.txt':
        return 'texts'
    else:
        raise ValueError(f"Unsupported file extension: {ext}")


async def save_uploaded_file(file, base_path: str) -> tuple[str, str]:
    """
    Save an uploaded file to the appropriate folder.
    Returns: (saved_path, folder_name)
    """
    ext = get_file_extension(file.filename)
    folder = get_folder_for_extension(ext)
    
    # Create folder if it doesn't exist
    folder_path = os.path.join(base_path, folder)
    os.makedirs(folder_path, exist_ok=True)
    
    # Save file
    file_path = os.path.join(folder_path, file.filename)
    
    content = await file.read()
    with open(file_path, 'wb') as f:
        f.write(content)
    
    return file_path, folder


def delete_file(file_path: str) -> bool:
    """Delete a file from disk."""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False
    except Exception as e:
        print(f"Error deleting file {file_path}: {e}")
        return False
