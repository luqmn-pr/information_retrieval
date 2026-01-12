"""
Preprocessing Module - OPTIMIZED VERSION
NLP Pipeline for Indonesian text using Sastrawi library (ECS Algorithm)

Optimizations:
1. Stemmer result caching - same words don't get stemmed twice
2. Batch processing support
"""
import re
from functools import lru_cache
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

# Initialize Sastrawi tools (singleton pattern for performance)
_stemmer = None
_stopword_remover = None

# Stemmer cache - stores word -> stemmed_word mappings
_stem_cache = {}


def get_stemmer():
    """Get or create Sastrawi stemmer instance."""
    global _stemmer
    if _stemmer is None:
        factory = StemmerFactory()
        _stemmer = factory.create_stemmer()
    return _stemmer


def get_stopword_remover():
    """Get or create Sastrawi stopword remover instance."""
    global _stopword_remover
    if _stopword_remover is None:
        stop_factory = StopWordRemoverFactory()
        _stopword_remover = stop_factory.create_stop_word_remover()
    return _stopword_remover


def case_folding(text: str) -> str:
    """Convert text to lowercase."""
    return text.lower()


def cleaning(text: str) -> str:
    """Remove numbers and punctuation, keep only letters and spaces."""
    return re.sub(r'[^a-z\s]', '', text)


def stopword_removal(text: str) -> str:
    """Remove Indonesian stopwords using Sastrawi."""
    remover = get_stopword_remover()
    return remover.remove(text)


def stem_word_cached(word: str) -> str:
    """
    Stem a single word with caching.
    This is the KEY OPTIMIZATION - avoids re-stemming the same word.
    """
    global _stem_cache
    
    if word in _stem_cache:
        return _stem_cache[word]
    
    stemmer = get_stemmer()
    stemmed = stemmer.stem(word)
    _stem_cache[word] = stemmed
    return stemmed


def stemming_cached(text: str) -> str:
    """
    Apply Enhanced Confix Stripping (ECS) stemming with caching.
    Each unique word is only stemmed once across all documents.
    """
    words = text.split()
    stemmed_words = [stem_word_cached(word) for word in words]
    return ' '.join(stemmed_words)


def tokenize(text: str) -> list[str]:
    """Split text into tokens (words)."""
    return text.split()


def preprocess(text: str, verbose: bool = False) -> list[str]:
    """
    Full preprocessing pipeline for Indonesian text.
    
    Steps:
    1. Case Folding - convert to lowercase
    2. Cleaning - remove numbers and punctuation
    3. Stopword Removal - remove common Indonesian words
    4. Stemming (ECS) - reduce words to root form (CACHED)
    5. Tokenization - split into word list
    
    Args:
        text: Input text to preprocess
        verbose: If True, print each step (for debugging)
    
    Returns:
        List of preprocessed tokens
    """
    # 1. Case Folding
    text_lower = case_folding(text)
    
    # 2. Cleaning
    text_clean = cleaning(text_lower)
    
    # 3. Stopword Removal
    text_stop = stopword_removal(text_clean)
    
    # 4. Stemming (ECS) - WITH CACHING
    text_stemmed = stemming_cached(text_stop)
    
    # 5. Tokenization
    tokens = tokenize(text_stemmed)
    
    if verbose:
        print(f"Original: {text[:50]}...")
        print(f"Case Folding: {text_lower[:50]}...")
        print(f"Cleaned: {text_clean[:50]}...")
        print(f"Stopword Removed: {text_stop[:50]}...")
        print(f"Stemmed: {text_stemmed[:50]}...")
        print(f"Tokens: {tokens[:10]}...")
    
    return tokens


def get_preprocessing_details(text: str) -> dict:
    """
    Get detailed preprocessing steps for explainability.
    
    Returns a dictionary with each preprocessing step's output.
    """
    original = text
    
    # Step 1: Case Folding
    text_lower = case_folding(text)
    
    # Step 2: Cleaning
    text_clean = cleaning(text_lower)
    
    # Step 3: Stopword Removal
    text_stop = stopword_removal(text_clean)
    
    # Step 4: Stemming (with cache)
    text_stemmed = stemming_cached(text_stop)
    
    # Step 5: Tokenization
    tokens = tokenize(text_stemmed)
    
    return {
        "original": original[:500] + ("..." if len(original) > 500 else ""),
        "case_folded": text_lower[:500] + ("..." if len(text_lower) > 500 else ""),
        "cleaned": text_clean[:500] + ("..." if len(text_clean) > 500 else ""),
        "stopword_removed": text_stop[:500] + ("..." if len(text_stop) > 500 else ""),
        "stemmed": text_stemmed[:500] + ("..." if len(text_stemmed) > 500 else ""),
        "tokens": tokens,
        "token_count": len(tokens)
    }


def get_cache_stats() -> dict:
    """Get statistics about the stemmer cache."""
    return {
        "cached_words": len(_stem_cache),
        "sample": list(_stem_cache.items())[:10]
    }


def clear_cache():
    """Clear the stemmer cache."""
    global _stem_cache
    _stem_cache = {}
