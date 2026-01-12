import io
import os
import pdfplumber
import docx

# Base dataset path (relative to project root)
DATASET_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'dataset')

def read_txt_from_bytes(file_bytes):
    """Read text from uploaded TXT file (in-memory)"""
    try:
        return file_bytes.decode('utf-8')
    except Exception as e:
        print(f"Error reading TXT: {e}")
        return ""

def read_pdf_from_bytes(file_bytes):
    """Read text from uploaded PDF file (in-memory) using pdfplumber"""
    text = ""
    try:
        pdf_file = io.BytesIO(file_bytes)
        with pdfplumber.open(pdf_file) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + " "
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

# ============================================================================
# Functions for reading from disk (file paths) - OPTIMIZED
# ============================================================================

def read_txt_from_path(filepath):
    """Read text from TXT file on disk"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        # Try with different encoding
        try:
            with open(filepath, 'r', encoding='latin-1') as f:
                return f.read()
        except Exception as e:
            print(f"Error reading TXT from path: {e}")
            return ""
    except Exception as e:
        print(f"Error reading TXT from path: {e}")
        return ""

def read_pdf_from_path(filepath):
    """Read text from PDF file on disk using pdfplumber (faster than PyPDF2)"""
    text = ""
    try:
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + " "
    except Exception as e:
        print(f"Error reading PDF from path: {e}")
    return text

def read_docx_from_path(filepath):
    """Read text from DOCX file on disk"""
    try:
        doc = docx.Document(filepath)
        return " ".join([para.text for para in doc.paragraphs])
    except Exception as e:
        print(f"Error reading DOCX from path: {e}")
        return ""

def extract_text_from_path(filepath):
    """
    Extract text from a file on disk
    Supports: .txt, .pdf, .docx, .doc
    """
    filename = os.path.basename(filepath).lower()
    
    if filename.endswith('.txt'):
        return read_txt_from_path(filepath)
    elif filename.endswith('.pdf'):
        return read_pdf_from_path(filepath)
    elif filename.endswith('.docx') or filename.endswith('.doc'):
        return read_docx_from_path(filepath)
    else:
        raise ValueError(f"Unsupported file format: {filename}")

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
    elif filename.endswith('.docx') or filename.endswith('.doc'):
        return read_docx_from_bytes(file_bytes)
    else:
        raise ValueError(f"Unsupported file format: {filename}")

# ============================================================================
# Folder/File Management Utilities
# ============================================================================

def get_target_folder(filename):
    """
    Determine target folder based on file extension
    Returns: 'pdf', 'doc', or 'text'
    """
    filename_lower = filename.lower()
    if filename_lower.endswith('.pdf'):
        return 'pdf'
    elif filename_lower.endswith('.docx') or filename_lower.endswith('.doc'):
        return 'doc'
    elif filename_lower.endswith('.txt'):
        return 'text'
    else:
        raise ValueError(f"Unsupported file format: {filename}")

def save_uploaded_file(file_storage, filename):
    """
    Save uploaded file to appropriate dataset folder
    Returns: full path where file was saved
    """
    folder = get_target_folder(filename)
    target_dir = os.path.join(DATASET_PATH, folder)
    
    # Ensure directory exists
    os.makedirs(target_dir, exist_ok=True)
    
    filepath = os.path.join(target_dir, filename)
    
    # Reset file pointer and save
    file_storage.seek(0)
    file_storage.save(filepath)
    
    return filepath

def delete_file_from_dataset(filename):
    """
    Delete file from dataset folder
    Returns: True if deleted, False if not found
    """
    try:
        folder = get_target_folder(filename)
        filepath = os.path.join(DATASET_PATH, folder, filename)
        
        if os.path.exists(filepath):
            os.remove(filepath)
            return True
        return False
    except Exception as e:
        print(f"Error deleting file: {e}")
        return False

def scan_dataset_folder():
    """
    Scan dataset folder and return list of all documents
    Returns: list of tuples (filename, filepath, folder_type)
    """
    documents = []
    
    folders = {
        'pdf': ['pdf'],
        'doc': ['docx', 'doc'],
        'text': ['txt']
    }
    
    for folder_name, extensions in folders.items():
        folder_path = os.path.join(DATASET_PATH, folder_name)
        
        if not os.path.exists(folder_path):
            os.makedirs(folder_path, exist_ok=True)
            continue
        
        for filename in os.listdir(folder_path):
            # Check if file has valid extension
            ext = filename.split('.')[-1].lower() if '.' in filename else ''
            if ext in extensions:
                filepath = os.path.join(folder_path, filename)
                documents.append((filename, filepath, folder_name))
    
    return documents

def clear_all_dataset_files():
    """
    Remove all files from dataset folders
    Returns: number of files deleted
    """
    count = 0
    folders = ['pdf', 'doc', 'text']
    
    for folder in folders:
        folder_path = os.path.join(DATASET_PATH, folder)
        if os.path.exists(folder_path):
            for filename in os.listdir(folder_path):
                filepath = os.path.join(folder_path, filename)
                if os.path.isfile(filepath):
                    os.remove(filepath)
                    count += 1
    
    return count