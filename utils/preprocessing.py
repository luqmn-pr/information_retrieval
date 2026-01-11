import re
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

# Initialize Sastrawi (singleton pattern)
_stemmer = None
_stopword_remover = None

def get_stemmer():
    global _stemmer
    if _stemmer is None:
        factory = StemmerFactory()
        _stemmer = factory.create_stemmer()
    return _stemmer

def get_stopword_remover():
    global _stopword_remover
    if _stopword_remover is None:
        factory = StopWordRemoverFactory()
        _stopword_remover = factory.create_stop_word_remover()
    return _stopword_remover

def preprocess(text, return_steps=False):
    """
    Preprocess Indonesian text using ECS algorithm
    
    Args:
        text: Raw text string
        return_steps: If True, return dict with all intermediate steps
    
    Returns:
        tokens (list) or dict with all steps if return_steps=True
    """
    stemmer = get_stemmer()
    stopword_remover = get_stopword_remover()
    
    # 1. Case Folding
    text_lower = text.lower()
    
    # 2. Cleaning (Remove numbers and punctuation)
    text_clean = re.sub(r'[^a-z\s]', '', text_lower)
    
    # 3. Stopword Removal
    text_stop = stopword_remover.remove(text_clean)
    
    # 4. Stemming (ECS)
    text_stemmed = stemmer.stem(text_stop)
    
    # 5. Tokenization
    tokens = text_stemmed.split()
    
    if return_steps:
        return {
            'original': text[:200],  # Limit for display
            'case_folding': text_lower[:200],
            'cleaning': text_clean[:200],
            'stopword_removal': text_stop[:200],
            'stemming': text_stemmed[:200],
            'tokens': tokens
        }
    
    return tokens