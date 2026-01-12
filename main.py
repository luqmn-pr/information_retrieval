"""
Indonesian Document Retrieval System
FastAPI Application Entry Point

TF-IDF based search engine for Indonesian documents using:
- Sastrawi library for Indonesian NLP (ECS stemming)
- Vector Space Model with TF-IDF weighting
- Cosine Similarity for document ranking
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

from app.core.tfidf_engine import engine
from app.routes.api import router as api_router


# Dataset path
DATASET_PATH = "dataset"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    
    Startup: Load documents from dataset folder and calculate TF-IDF
    Shutdown: Cleanup (if needed)
    """
    print("=" * 50)
    print("Starting Indonesian Document Retrieval System")
    print("=" * 50)
    
    # Create dataset folders if they don't exist
    for folder in ['pdf', 'doc', 'texts']:
        os.makedirs(os.path.join(DATASET_PATH, folder), exist_ok=True)
    
    # Load documents and calculate TF-IDF
    doc_count = engine.load_documents(DATASET_PATH)
    print(f"Loaded {doc_count} documents from dataset")
    print("=" * 50)
    
    yield
    
    # Shutdown
    print("Shutting down...")


# Create FastAPI application
app = FastAPI(
    title="Indonesian Document Retrieval API",
    description="""
## TF-IDF Based Search Engine for Indonesian Documents

### Features:
- **Document Upload**: Support for PDF, DOCX, and TXT files
- **Indonesian NLP**: Preprocessing with Sastrawi (ECS stemming algorithm)
- **TF-IDF Weighting**: Vector Space Model for document representation
- **Cosine Similarity**: Accurate document ranking
- **Explainable AI**: View preprocessing steps and similarity calculations

### Endpoints:
- `/api/stats` - Corpus statistics
- `/api/documents` - List all documents
- `/api/upload` - Upload new document
- `/api/search` - Search with query
- `/api/tfidf-matrix` - View TF-IDF matrix
- `/api/similarity-detail` - Detailed similarity calculation
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Mount static files
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Setup templates
templates_dir = os.path.join(os.path.dirname(__file__), "templates")
templates = None
if os.path.exists(templates_dir):
    templates = Jinja2Templates(directory=templates_dir)

# Include API routes
app.include_router(api_router)


# ============ Frontend Routes ============

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Render main dashboard."""
    if templates:
        stats = engine.get_stats()
        return templates.TemplateResponse("dashboard.html", {
            "request": request,
            "stats": stats
        })
    else:
        return HTMLResponse(content="""
        <html>
            <head><title>Indonesian Document Retrieval</title></head>
            <body>
                <h1>Indonesian Document Retrieval API</h1>
                <p>API is running. Visit <a href="/docs">/docs</a> for Swagger UI.</p>
                <p>Templates not configured. Create templates folder with HTML files for the frontend.</p>
            </body>
        </html>
        """)


@app.get("/preprocessing", response_class=HTMLResponse)
async def preprocessing_page(request: Request):
    """Render preprocessing visualization page."""
    if templates:
        documents = engine.get_documents()
        return templates.TemplateResponse("preprocessing.html", {
            "request": request,
            "documents": documents
        })
    return HTMLResponse("<p>Templates not configured</p>")


@app.get("/tfidf", response_class=HTMLResponse)
async def tfidf_page(request: Request):
    """Render TF-IDF matrix visualization page."""
    if templates:
        matrix_data = engine.get_tfidf_matrix_data()
        return templates.TemplateResponse("tfidf.html", {
            "request": request,
            "matrix_data": matrix_data
        })
    return HTMLResponse("<p>Templates not configured</p>")


@app.get("/similarity", response_class=HTMLResponse)
async def similarity_page(request: Request):
    """Render similarity calculation page."""
    if templates:
        return templates.TemplateResponse("similarity.html", {
            "request": request
        })
    return HTMLResponse("<p>Templates not configured</p>")


# ============ Health Check ============

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "documents_loaded": len(engine.df_docs),
        "vocabulary_size": len(engine.vocabulary)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
