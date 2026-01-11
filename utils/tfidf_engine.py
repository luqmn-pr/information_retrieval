import math
import numpy as np
import pandas as pd
from .preprocessing import preprocess

class TFIDFEngine:
    """
    TF-IDF calculation and document retrieval engine
    """
    
    def __init__(self):
        self.df_docs = pd.DataFrame(columns=['filename', 'content', 'tokens'])
        self.vocabulary = []
        self.df_tf = None
        self.df_idf = None
        self.df_tfidf = None
    
    def add_document(self, filename, content):
        """Add a document to the corpus"""
        tokens = preprocess(content)
        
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
        if len(self.df_docs) > 0:
            self._calculate_tfidf()
        else:
            self.reset()
    
    def reset(self):
        """Clear all documents"""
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
    
    def get_preprocessing_steps(self, filename):
        """Get preprocessing steps for a specific document"""
        doc = self.df_docs[self.df_docs['filename'] == filename]
        if doc.empty:
            return None
        
        content = doc.iloc[0]['content']
        return preprocess(content, return_steps=True)