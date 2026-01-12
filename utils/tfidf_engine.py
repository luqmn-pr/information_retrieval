import math
import numpy as np
import pandas as pd
from concurrent.futures import ProcessPoolExecutor, as_completed
from tqdm import tqdm
import multiprocessing

from .preprocessing import preprocess
from .file_handlers import extract_text_from_path, scan_dataset_folder
from .cache_manager import get_cached_tokens, cache_tokens, remove_from_cache, clear_cache

# Limit workers to avoid memory issues
MAX_WORKERS = min(4, multiprocessing.cpu_count())

def _process_single_document(args):
    """
    Process a single document (for parallel execution)
    Returns: (filename, content, tokens, filepath) or (filename, None, None, None) on error
    """
    filename, filepath, folder_type = args
    
    try:
        # Check cache first
        cached_tokens = get_cached_tokens(filename, filepath)
        
        if cached_tokens is not None:
            # Load content for storage (still needed for display)
            content = extract_text_from_path(filepath)
            return (filename, content, cached_tokens, filepath, True)  # True = from cache
        
        # Extract and preprocess
        content = extract_text_from_path(filepath)
        
        if not content.strip():
            return (filename, None, None, filepath, False)
        
        tokens = preprocess(content)
        
        # Cache the result
        cache_tokens(filename, filepath, tokens)
        
        return (filename, content, tokens, filepath, False)  # False = freshly processed
        
    except Exception as e:
        print(f"Error processing {filename}: {e}")
        return (filename, None, None, filepath, False)


class TFIDFEngine:
    """
    TF-IDF calculation and document retrieval engine
    With parallel processing and caching support
    """
    
    def __init__(self):
        self.df_docs = pd.DataFrame(columns=['filename', 'content', 'tokens'])
        self.vocabulary = []
        self.df_tf = None
        self.df_idf = None
        self.df_tfidf = None
        self.loading_progress = {'current': 0, 'total': 0, 'status': 'idle'}
    
    def load_from_dataset(self, use_parallel=True):
        """
        Load all documents from dataset folder on startup
        With parallel processing and caching support
        Returns: number of documents loaded
        """
        documents = scan_dataset_folder()
        total_docs = len(documents)
        
        if total_docs == 0:
            print("No documents found in dataset folder")
            return 0
        
        self.loading_progress = {'current': 0, 'total': total_docs, 'status': 'loading'}
        
        loaded_count = 0
        cached_count = 0
        
        print(f"\n📂 Found {total_docs} documents to process")
        
        if use_parallel and total_docs > 5:
            # Parallel processing for many documents
            print(f"🚀 Using parallel processing ({MAX_WORKERS} workers)")
            
            with ProcessPoolExecutor(max_workers=MAX_WORKERS) as executor:
                futures = {executor.submit(_process_single_document, doc): doc for doc in documents}
                
                with tqdm(total=total_docs, desc="Loading documents", unit="doc") as pbar:
                    for future in as_completed(futures):
                        result = future.result()
                        filename, content, tokens, filepath, from_cache = result
                        
                        if content is not None and tokens is not None:
                            # Check if already loaded
                            if filename not in self.df_docs['filename'].values:
                                new_doc = pd.DataFrame([{
                                    'filename': filename,
                                    'content': content,
                                    'tokens': tokens
                                }])
                                self.df_docs = pd.concat([self.df_docs, new_doc], ignore_index=True)
                                loaded_count += 1
                                if from_cache:
                                    cached_count += 1
                        
                        self.loading_progress['current'] += 1
                        pbar.update(1)
        else:
            # Sequential processing for few documents
            print("📝 Using sequential processing")
            
            with tqdm(documents, desc="Loading documents", unit="doc") as pbar:
                for filename, filepath, folder_type in pbar:
                    pbar.set_postfix_str(f"{filename[:30]}...")
                    
                    # Check if already loaded
                    if filename in self.df_docs['filename'].values:
                        self.loading_progress['current'] += 1
                        continue
                    
                    # Check cache
                    cached_tokens = get_cached_tokens(filename, filepath)
                    
                    try:
                        content = extract_text_from_path(filepath)
                        
                        if content.strip():
                            if cached_tokens is not None:
                                tokens = cached_tokens
                                cached_count += 1
                            else:
                                tokens = preprocess(content)
                                cache_tokens(filename, filepath, tokens)
                            
                            new_doc = pd.DataFrame([{
                                'filename': filename,
                                'content': content,
                                'tokens': tokens
                            }])
                            self.df_docs = pd.concat([self.df_docs, new_doc], ignore_index=True)
                            loaded_count += 1
                            
                    except Exception as e:
                        print(f"Error loading {filename}: {e}")
                    
                    self.loading_progress['current'] += 1
        
        # Calculate TF-IDF once after all documents are loaded
        if loaded_count > 0:
            print("\n📊 Calculating TF-IDF matrix...")
            self._calculate_tfidf()
        
        self.loading_progress['status'] = 'complete'
        
        print(f"\n✅ Loaded {loaded_count} documents ({cached_count} from cache)")
        
        return loaded_count
    
    def add_document(self, filename, content):
        """Add a document to the corpus"""
        tokens = preprocess(content)
        
        # Cache tokens (with content hash since we don't have filepath for uploaded files)
        cache_tokens(filename, None, tokens, content)
        
        # Create new row
        new_doc = pd.DataFrame([{
            'filename': filename,
            'content': content,
            'tokens': tokens
        }])
        
        # Append to df_docs
        self.df_docs = pd.concat([self.df_docs, new_doc], ignore_index=True)
        
        # Recalculate TF-IDF
        self._calculate_tfidf()
    
    def remove_document(self, filename):
        """Remove a document from corpus"""
        self.df_docs = self.df_docs[self.df_docs['filename'] != filename]
        
        # Remove from cache
        remove_from_cache(filename)
        
        if len(self.df_docs) > 0:
            self._calculate_tfidf()
        else:
            self.reset()
    
    def reset(self):
        """Clear all documents and cache"""
        clear_cache()
        self.__init__()
    
    def _calculate_tfidf(self):
        """Calculate TF-IDF matrix"""
        if len(self.df_docs) == 0:
            return
        
        # 1. Build vocabulary
        all_tokens = [token for sublist in self.df_docs['tokens'] for token in sublist]
        self.vocabulary = sorted(list(set(all_tokens)))
        
        # 2. Calculate TF
        tf_data = []
        for doc_tokens in self.df_docs['tokens']:
            doc_tf_vector = [doc_tokens.count(term) for term in self.vocabulary]
            tf_data.append(doc_tf_vector)
        
        self.df_tf = pd.DataFrame(
            tf_data, 
            columns=self.vocabulary, 
            index=self.df_docs['filename']
        )
        
        # 3. Calculate IDF
        N = len(self.df_docs)
        idf_data = []
        
        for term in self.vocabulary:
            df_count = sum([1 for tokens in self.df_docs['tokens'] if term in tokens])
            idf_val = math.log10(N / df_count) if df_count > 0 else 0
            idf_data.append(idf_val)
        
        self.df_idf = pd.DataFrame([idf_data], columns=self.vocabulary, index=['IDF'])
        
        # 4. Calculate TF-IDF
        self.df_tfidf = self.df_tf.mul(self.df_idf.iloc[0], axis=1)
    
    def search(self, query):
        """
        Search documents using query
        Returns ranked results with similarity scores
        """
        if len(self.df_docs) == 0:
            return pd.DataFrame(columns=['filename', 'similarity'])
        
        # Preprocess query
        query_tokens = preprocess(query)
        
        # Calculate query TF
        query_tf = [query_tokens.count(term) for term in self.vocabulary]
        
        # Calculate query TF-IDF
        query_tfidf = np.array(query_tf) * self.df_idf.iloc[0].values
        
        # Calculate similarity with all documents
        results = []
        for filename, doc_vector in self.df_tfidf.iterrows():
            sim_score = self._cosine_similarity(query_tfidf, doc_vector.values)
            results.append({
                'filename': filename,
                'similarity': round(sim_score, 4)
            })
        
        # Create and sort results
        df_results = pd.DataFrame(results)
        df_results = df_results.sort_values(by='similarity', ascending=False)
        
        return df_results
    
    def _cosine_similarity(self, vec_a, vec_b):
        """Calculate cosine similarity between two vectors"""
        dot_product = np.dot(vec_a, vec_b)
        norm_a = np.linalg.norm(vec_a)
        norm_b = np.linalg.norm(vec_b)
        
        if norm_a == 0 or norm_b == 0:
            return 0.0
        
        return dot_product / (norm_a * norm_b)
    
    def get_stats(self):
        """Get corpus statistics"""
        total_tokens = sum([len(tokens) for tokens in self.df_docs['tokens']])
        
        return {
            'total_documents': len(self.df_docs),
            'total_tokens': total_tokens,
            'vocabulary_size': len(self.vocabulary),
            'status': 'ready' if len(self.df_docs) > 0 else 'empty'
        }
    
    def get_loading_progress(self):
        """Get current loading progress"""
        return self.loading_progress
    
    def get_preprocessing_steps(self, filename):
        """Get preprocessing steps for a specific document"""
        doc = self.df_docs[self.df_docs['filename'] == filename]
        if doc.empty:
            return None
        
        content = doc.iloc[0]['content']
        return preprocess(content, return_steps=True)