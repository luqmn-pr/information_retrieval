"""
API Routes
FastAPI REST endpoints for the TF-IDF Document Retrieval System
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, status
from typing import List

from ..core.tfidf_engine import engine
from ..core.file_handlers import save_uploaded_file, extract_text, get_file_extension
from ..core.preprocessing import get_cache_stats, clear_cache
from ..schemas.models import (
    SearchQuery, SearchResponse, SearchResult,
    DocumentInfo, StatsResponse, PreprocessingStep,
    TFIDFMatrixResponse, SimilarityDetailResponse,
    MessageResponse, UploadResponse, ErrorResponse
)

router = APIRouter(prefix="/api", tags=["API"])


@router.get("/stats", response_model=StatsResponse)
async def get_stats():
    """
    Get corpus statistics.
    
    Returns total documents, vocabulary size, and list of document names.
    """
    return engine.get_stats()


@router.get("/documents", response_model=List[DocumentInfo])
async def get_documents():
    """
    Get list of all documents with basic info.
    """
    return engine.get_documents()


@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload a new document.
    
    Supports: .txt, .pdf, .docx
    
    The document will be added to the corpus and TF-IDF will be recalculated.
    """
    # Validate file extension
    ext = get_file_extension(file.filename)
    if ext not in ['.txt', '.pdf', '.docx', '.doc']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format: {ext}. Supported: .txt, .pdf, .docx"
        )
    
    try:
        # Save file to appropriate folder
        filepath, folder = await save_uploaded_file(file, "dataset")
        
        # Extract text content
        content = extract_text(filepath)
        
        if not content.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract text from file or file is empty"
            )
        
        # Add to engine
        success = engine.add_document(file.filename, content, filepath)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to add document to engine"
            )
        
        return UploadResponse(
            message=f"Document '{file.filename}' uploaded successfully",
            filename=file.filename,
            success=True
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete("/documents/{filename}", response_model=MessageResponse)
async def delete_document(filename: str):
    """
    Delete a document from the corpus.
    
    This will remove the document from the engine and delete the file from disk.
    TF-IDF will be recalculated.
    """
    success = engine.remove_document(filename)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{filename}' not found"
        )
    
    return MessageResponse(
        message=f"Document '{filename}' deleted successfully",
        success=True
    )


@router.post("/reset", response_model=MessageResponse)
async def reset_documents():
    """
    Reset all documents in the corpus.
    
    This will delete ALL documents from the engine and disk.
    Use with caution!
    """
    count = engine.reset_all()
    
    return MessageResponse(
        message=f"Reset complete. {count} documents removed.",
        success=True
    )


@router.post("/search", response_model=SearchResponse)
async def search_documents(query: SearchQuery):
    """
    Search for documents matching the query.
    
    Uses TF-IDF weighting and Cosine Similarity to rank results.
    Query is preprocessed using the same pipeline as documents
    (case folding, cleaning, stopword removal, stemming).
    """
    results = engine.search(query.query, query.top_k)
    
    return SearchResponse(
        query=query.query,
        results=[SearchResult(**r) for r in results],
        total_results=len(results)
    )


@router.get("/preprocessing/{filename}", response_model=PreprocessingStep)
async def get_preprocessing_detail(filename: str):
    """
    Get preprocessing details for a specific document.
    
    Shows step-by-step preprocessing results for explainability:
    - Original text
    - Case folded
    - Cleaned (punctuation/numbers removed)
    - Stopwords removed
    - Stemmed (using ECS algorithm)
    - Final tokens
    """
    details = engine.get_preprocessing_detail(filename)
    
    if details is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{filename}' not found"
        )
    
    return PreprocessingStep(**details)


@router.get("/tfidf-matrix", response_model=TFIDFMatrixResponse)
async def get_tfidf_matrix():
    """
    Get TF-IDF matrix data for visualization.
    
    Returns the top 50 terms by total TF-IDF score for all documents.
    """
    return engine.get_tfidf_matrix_data(max_terms=50)


@router.post("/similarity-detail", response_model=SimilarityDetailResponse)
async def get_similarity_detail(query: SearchQuery):
    """
    Get detailed similarity calculation for a query.
    
    Shows:
    - Query tokens after preprocessing
    - Matching terms in vocabulary
    - Per-document similarity scores
    - Term contributions to each similarity score
    
    Useful for understanding why certain documents rank higher.
    """
    result = engine.get_similarity_detail(query.query)
    
    if 'error' in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result['error']
        )
    
    return SimilarityDetailResponse(**result)


# ============ OPTIMIZATION ENDPOINTS ============

@router.get("/loading-progress")
async def get_loading_progress():
    """
    Get current document loading progress.
    
    Useful for monitoring bulk document loading status.
    Returns current/total count and status message.
    """
    return engine.get_loading_progress()


@router.get("/cache-stats")
async def get_stemmer_cache_stats():
    """
    Get stemmer cache statistics.
    
    Shows how many unique words have been cached by the stemmer.
    Higher cache hit rate = faster preprocessing.
    """
    return get_cache_stats()


@router.post("/clear-cache", response_model=MessageResponse)
async def clear_stemmer_cache():
    """
    Clear the stemmer cache.
    
    Useful if you want to re-stem all words from scratch.
    Note: This will make subsequent preprocessing slower until cache is rebuilt.
    """
    clear_cache()
    return MessageResponse(
        message="Stemmer cache cleared successfully",
        success=True
    )


@router.post("/reload-documents", response_model=MessageResponse)
async def reload_documents():
    """
    Reload all documents from the dataset folder.
    
    Uses parallel processing for faster loading.
    Progress can be monitored via /api/loading-progress endpoint.
    """
    count = engine.load_documents("dataset", max_workers=4)
    return MessageResponse(
        message=f"Reloaded {count} documents using parallel processing",
        success=True
    )
