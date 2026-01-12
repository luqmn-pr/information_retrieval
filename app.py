from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

# Import our custom utilities
from utils.file_handlers import (
    extract_text_from_file, 
    save_uploaded_file, 
    delete_file_from_dataset,
    clear_all_dataset_files
)
from utils.tfidf_engine import TFIDFEngine
from utils.preprocessing import preprocess
from utils.cache_manager import get_cache_stats, clear_cache

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Allowed file extensions
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'docx', 'doc'}

# Global TF-IDF Engine (shared across all users)
engine = TFIDFEngine()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ============================================================================
# STARTUP: Load documents from dataset folder
# ============================================================================

def load_dataset_on_startup():
    """Load all documents from dataset folder when server starts"""
    print("\n" + "="*60)
    print("🚀 Starting Document Loading...")
    print("="*60)
    
    loaded = engine.load_from_dataset(use_parallel=True)
    
    print("="*60)
    print(f"✅ Startup complete: {loaded} documents loaded")
    print("="*60 + "\n")

# ============================================================================
# ROUTES - Pages
# ============================================================================

@app.route('/')
def index():
    """Dashboard / Home Page"""
    return render_template('dashboard.html')

@app.route('/preprocessing')
def preprocessing():
    """Preprocessing Pipeline Page"""
    return render_template('preprocessing.html')

@app.route('/tfidf')
def tfidf():
    """TF-IDF Explanation Page"""
    return render_template('tfidf.html')

@app.route('/similarity')
def similarity():
    """Similarity Results Page"""
    return render_template('similarity.html')

# ============================================================================
# API ROUTES - Data & Operations
# ============================================================================

@app.route('/api/stats', methods=['GET'])
def api_stats():
    """Get current corpus statistics"""
    stats = engine.get_stats()
    return jsonify(stats)

@app.route('/api/loading-progress', methods=['GET'])
def api_loading_progress():
    """Get current loading progress"""
    progress = engine.get_loading_progress()
    return jsonify(progress)

@app.route('/api/cache-stats', methods=['GET'])
def api_cache_stats():
    """Get cache statistics"""
    stats = get_cache_stats()
    return jsonify(stats)

@app.route('/api/clear-cache', methods=['POST'])
def api_clear_cache():
    """Clear preprocessing cache"""
    clear_cache()
    return jsonify({'success': True, 'message': 'Cache cleared'})

@app.route('/api/documents', methods=['GET'])
def api_documents():
    """Get list of all documents"""
    documents = []
    for idx, row in engine.df_docs.iterrows():
        # Calculate file size estimation (characters)
        size_bytes = len(row['content'].encode('utf-8'))
        size_mb = size_bytes / (1024 * 1024)
        
        if size_mb > 1:
            size_str = f"{size_mb:.2f} MB"
        elif size_bytes > 1024:
            size_str = f"{size_bytes / 1024:.0f} KB"
        else:
            size_str = f"{size_bytes} B"
        
        documents.append({
            'filename': row['filename'],
            'size': size_str,
            'status': 'indexed',
            'token_count': len(row['tokens'])
        })
    
    return jsonify(documents)

@app.route('/api/upload', methods=['POST'])
def api_upload():
    """Upload and process document(s) - saves to dataset folder"""
    if 'files[]' not in request.files:
        return jsonify({'error': 'No files provided'}), 400
    
    files = request.files.getlist('files[]')
    
    uploaded = []
    errors = []
    
    for file in files:
        if file and file.filename and allowed_file(file.filename):
            try:
                filename = secure_filename(file.filename)
                
                # Check if file already exists
                if filename in engine.df_docs['filename'].values:
                    errors.append(f"{filename}: File already exists")
                    continue
                
                # Extract text from file (in-memory first)
                content = extract_text_from_file(file)
                
                if not content.strip():
                    errors.append(f"{filename}: Empty or unreadable content")
                    continue
                
                # Save file to dataset folder
                save_uploaded_file(file, filename)
                
                # Add to engine (will be cached automatically)
                engine.add_document(filename, content)
                uploaded.append(filename)
                
            except Exception as e:
                errors.append(f"{filename}: {str(e)}")
        else:
            errors.append(f"{file.filename}: Unsupported file type")
    
    return jsonify({
        'success': len(uploaded) > 0,
        'uploaded': uploaded,
        'errors': errors,
        'total': len(uploaded)
    })

@app.route('/api/documents/<filename>', methods=['DELETE'])
def api_delete_document(filename):
    """Delete a document from both engine and disk"""
    if filename not in engine.df_docs['filename'].values:
        return jsonify({'error': 'Document not found'}), 404
    
    # Remove from engine (also removes from cache)
    engine.remove_document(filename)
    
    # Remove from disk
    delete_file_from_dataset(filename)
    
    return jsonify({'success': True, 'message': f'{filename} deleted'})

@app.route('/api/reset', methods=['POST'])
def api_reset():
    """Reset all documents - clears engine, cache, and deletes all files"""
    # Clear all files from dataset folders
    deleted_count = clear_all_dataset_files()
    
    # Reset engine (also clears cache)
    engine.reset()
    
    return jsonify({
        'success': True, 
        'message': f'All documents cleared ({deleted_count} files deleted)'
    })

@app.route('/api/search', methods=['POST'])
def api_search():
    """Search documents with query"""
    data = request.get_json()
    query = data.get('query', '').strip()
    
    if not query:
        return jsonify({'error': 'Query is required'}), 400
    
    if len(engine.df_docs) == 0:
        return jsonify({'error': 'No documents in corpus'}), 400
    
    # Preprocess query to get tokens
    query_tokens = preprocess(query)
    
    # Perform search
    results = engine.search(query)
    
    # Convert to JSON-friendly format
    results_list = results.to_dict('records')
    
    return jsonify({
        'query': query,
        'query_tokens': query_tokens,
        'results': results_list,
        'total_results': len(results_list)
    })

@app.route('/api/preprocessing/<filename>', methods=['GET'])
def api_preprocessing_steps(filename):
    """Get preprocessing steps for a specific document"""
    steps = engine.get_preprocessing_steps(filename)
    
    if steps is None:
        return jsonify({'error': 'Document not found'}), 404
    
    return jsonify({
        'filename': filename,
        'steps': steps
    })

@app.route('/api/tfidf-matrix', methods=['GET'])
def api_tfidf_matrix():
    """Get TF-IDF matrix data"""
    if engine.df_tfidf is None or len(engine.df_docs) == 0:
        return jsonify({'error': 'No documents processed'}), 400
    
    # Get sample terms (top 10 by average TF-IDF)
    avg_tfidf = engine.df_tfidf.mean(axis=0).sort_values(ascending=False)
    sample_terms = list(avg_tfidf.head(10).index)
    
    # Prepare TF data
    tf_data = []
    for term in sample_terms:
        row = {'term': term}
        for filename in engine.df_tf.index:
            row[filename] = int(engine.df_tf.loc[filename, term])
        tf_data.append(row)
    
    # Prepare IDF data
    idf_data = {}
    for term in sample_terms:
        idf_data[term] = round(engine.df_idf.loc['IDF', term], 3)
    
    # Prepare TF-IDF data
    tfidf_data = []
    for term in sample_terms:
        row = {'term': term}
        for filename in engine.df_tfidf.index:
            row[filename] = round(engine.df_tfidf.loc[filename, term], 3)
        tfidf_data.append(row)
    
    return jsonify({
        'documents': list(engine.df_docs['filename']),
        'sample_terms': sample_terms,
        'tf_matrix': tf_data,
        'idf_vector': idf_data,
        'tfidf_matrix': tfidf_data,
        'vocabulary_size': len(engine.vocabulary)
    })

@app.route('/api/similarity-detail', methods=['POST'])
def api_similarity_detail():
    """Get detailed similarity calculation for a query"""
    data = request.get_json()
    query = data.get('query', '').strip()
    
    if not query:
        return jsonify({'error': 'Query is required'}), 400
    
    if len(engine.df_docs) == 0:
        return jsonify({'error': 'No documents in corpus'}), 400
    
    # Get search results
    results = engine.search(query)
    
    # Get query preprocessing steps
    query_steps = preprocess(query, return_steps=True)
    
    # Get top 5 documents for detailed view
    top_docs = results.head(5).to_dict('records')
    
    return jsonify({
        'query': query,
        'query_steps': query_steps,
        'top_results': top_docs,
        'all_results': results.to_dict('records')
    })

# ============================================================================
# Error Handlers
# ============================================================================

@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({'error': 'File too large. Maximum size is 16MB'}), 413

@app.errorhandler(404)
def not_found(error):
    # Simple JSON response instead of template
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Endpoint not found'}), 404
    return jsonify({'error': 'Page not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

# ============================================================================
# Run Application
# ============================================================================

if __name__ == '__main__':
    # Load documents from dataset folder on startup
    load_dataset_on_startup()
    
    # Run Flask server
    app.run(debug=True, host='0.0.0.0', port=5000)