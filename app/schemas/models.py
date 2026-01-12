"""
Pydantic Models (Schemas)
Request/Response models for FastAPI endpoints
"""
from pydantic import BaseModel, Field
from typing import Optional


# ============ Request Models ============

class SearchQuery(BaseModel):
    """Search query request."""
    query: str = Field(..., description="Search query in Indonesian", min_length=1)
    top_k: int = Field(default=10, description="Maximum number of results", ge=1, le=100)


# ============ Response Models ============

class SearchResult(BaseModel):
    """Single search result."""
    filename: str
    score: float
    snippet: str
    token_count: int


class SearchResponse(BaseModel):
    """Search response with multiple results."""
    query: str
    results: list[SearchResult]
    total_results: int


class DocumentInfo(BaseModel):
    """Document information."""
    filename: str
    content_preview: str
    token_count: int
    filepath: str


class StatsResponse(BaseModel):
    """Corpus statistics response."""
    total_documents: int
    vocabulary_size: int
    is_calculated: bool
    documents: list[str]


class PreprocessingStep(BaseModel):
    """Preprocessing details for a document."""
    original: str
    case_folded: str
    cleaned: str
    stopword_removed: str
    stemmed: str
    tokens: list[str]
    token_count: int


class TFIDFMatrixResponse(BaseModel):
    """TF-IDF matrix data for visualization."""
    documents: list[str]
    terms: list[str]
    matrix: list[dict]


class TermContribution(BaseModel):
    """Term contribution to similarity."""
    query_tfidf: float
    doc_tfidf: float
    contribution: float


class DocumentSimilarity(BaseModel):
    """Similarity details for a single document."""
    filename: str
    similarity: float
    term_contributions: dict[str, TermContribution]


class SimilarityDetailResponse(BaseModel):
    """Detailed similarity calculation response."""
    query: str
    query_tokens: list[str]
    matching_terms: list[str]
    query_vector_norm: float
    similarities: list[dict]


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    success: bool = True


class ErrorResponse(BaseModel):
    """Error response."""
    error: str
    detail: Optional[str] = None


class UploadResponse(BaseModel):
    """File upload response."""
    message: str
    filename: str
    success: bool = True
