import io
import PyPDF2
import docx

def read_txt_from_bytes(file_bytes):
    """Read text from uploaded TXT file (in-memory)"""
    try:
        return file_bytes.decode('utf-8')
    except Exception as e:
        print(f"Error reading TXT: {e}")
        return ""

def read_pdf_from_bytes(file_bytes):
    """Read text from uploaded PDF file (in-memory)"""
    text = ""
    try:
        pdf_file = io.BytesIO(file_bytes)
        reader = PyPDF2.PdfReader(pdf_file)
        for page in reader.pages:
            text += page.extract_text() + " "
    except Exception as e:
        print(f"Error reading PDF: {e}")
    return text

def read_docx_from_bytes(file_bytes):
    """Read text from uploaded DOCX file (in-memory)"""
    try:
        docx_file = io.BytesIO(file_bytes)
        doc = docx.Document(docx_file)
        return " ".join([para.text for para in doc.paragraphs])
    except Exception as e:
        print(f"Error reading DOCX: {e}")
        return ""

def extract_text_from_file(file_storage):
    """
    Extract text from Flask FileStorage object
    Supports: .txt, .pdf, .docx
    """
    filename = file_storage.filename
    file_bytes = file_storage.read()
    
    if filename.endswith('.txt'):
        return read_txt_from_bytes(file_bytes)
    elif filename.endswith('.pdf'):
        return read_pdf_from_bytes(file_bytes)
    elif filename.endswith('.docx'):
        return read_docx_from_bytes(file_bytes)
    else:
        raise ValueError(f"Unsupported file format: {filename}")