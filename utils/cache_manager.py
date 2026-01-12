"""
Cache Manager for Preprocessing Results
Stores preprocessed tokens to avoid repeated stemming on restart
"""

import os
import json
import hashlib
from datetime import datetime

# Cache directory
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.cache')
CACHE_FILE = os.path.join(CACHE_DIR, 'preprocessing_cache.json')

def _ensure_cache_dir():
    """Ensure cache directory exists"""
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)

def _get_file_hash(filepath):
    """Calculate MD5 hash of file content for cache validation"""
    try:
        with open(filepath, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()
    except Exception:
        return None

def load_cache():
    """Load preprocessing cache from disk"""
    _ensure_cache_dir()
    
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Could not load cache: {e}")
            return {}
    return {}

def save_cache(cache_data):
    """Save preprocessing cache to disk"""
    _ensure_cache_dir()
    
    try:
        with open(CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Warning: Could not save cache: {e}")

def get_cached_tokens(filename, filepath):
    """
    Get cached tokens for a file if valid
    Returns: tokens list or None if not cached/invalid
    """
    cache = load_cache()
    
    if filename not in cache:
        return None
    
    cached = cache[filename]
    current_hash = _get_file_hash(filepath)
    
    # Validate cache - check if file has changed
    if cached.get('hash') == current_hash:
        return cached.get('tokens')
    
    return None

def cache_tokens(filename, filepath, tokens, content=None):
    """
    Cache tokens for a file
    """
    cache = load_cache()
    
    file_hash = _get_file_hash(filepath) if filepath else hashlib.md5(content.encode()).hexdigest() if content else None
    
    cache[filename] = {
        'hash': file_hash,
        'tokens': tokens,
        'cached_at': datetime.now().isoformat()
    }
    
    save_cache(cache)

def remove_from_cache(filename):
    """Remove a file from cache"""
    cache = load_cache()
    
    if filename in cache:
        del cache[filename]
        save_cache(cache)

def clear_cache():
    """Clear all cache"""
    _ensure_cache_dir()
    
    if os.path.exists(CACHE_FILE):
        os.remove(CACHE_FILE)
    
    return True

def get_cache_stats():
    """Get cache statistics"""
    cache = load_cache()
    
    return {
        'cached_files': len(cache),
        'filenames': list(cache.keys())
    }
