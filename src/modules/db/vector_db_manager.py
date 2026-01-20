import os
import logging
from typing import List, Dict, Any

# Logging settings
logger = logging.getLogger(__name__)

class VectorDatabase:
    """
    Centralized Vector Database Logic for Game Advisor and Character Tests.
    Supports Mod 1 (Games) and Mod 3 (Characters).
    """
    
    def __init__(self):
        self.chroma_client = None
        self.games_collection = None
        self.characters_collection = None
        self.model = None
        self._initialize()
    
    def _initialize(self):
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer
            
            # Paths - Determine project root dynamically
            # Assuming this file is in src/modules/db/
            SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
            PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR)))
            
            # BAAI/bge-m3 specific path
            CHROMA_DB_PATH_BGE = os.path.join(PROJECT_ROOT, 'data', 'database', 'chroma_db_bge_m3')
            
            self.chroma_client = chromadb.PersistentClient(path=CHROMA_DB_PATH_BGE)
            
            # Collections
            try:
                self.games_collection = self.chroma_client.get_collection("games")
            except Exception:
                logger.warning("Games collection not found.")

            try:
                self.characters_collection = self.chroma_client.get_collection("characters")
            except Exception:
                logger.warning("Characters collection not found.")
            
            # Model: BAAI/bge-m3
            self.model = SentenceTransformer('BAAI/bge-m3')
            logger.info("Vector Database Initialized (Model: BAAI/bge-m3)")
            
        except ImportError:
            logger.error("Missing dependencies: chromadb, sentence-transformers")
            raise
        except Exception as e:
            logger.error(f"Vector DB Initialization Error: {e}")
            raise
    
    def semantic_search(self, query: str, n_results: int = 10) -> List[Dict[str, Any]]:
        """Search for games (Mod 1)"""
        if not self.games_collection:
            return []
            
        try:
            query_embedding = self.model.encode([query])
            results = self.games_collection.query(
                query_embeddings=query_embedding.tolist(),
                n_results=n_results
            )
            
            games = []
            if not results['ids']: return []

            for i, game_id in enumerate(results['ids'][0]):
                metadata = results['metadatas'][0][i]
                distance = results['distances'][0][i]
                # Convert distance to similarity score
                similarity = max(0, min(1, 1 - (distance / 2)))
                
                games.append({
                    'id': game_id,
                    'name': metadata.get('name', ''),
                    'summary': metadata.get('summary', ''),
                    'storyline': metadata.get('storyline', ''),
                    'rating': metadata.get('rating', 0),
                    'similarity': similarity
                })
            return games
        except Exception as e:
            logger.error(f"Game Search Error: {e}")
            return []

    def search_characters(self, 
                          query: str, 
                          n_results: int = 5, 
                          excluded_ids: List[str] = None,
                          negative_query: str = None) -> Dict[str, Any]:
        """
        Search for characters (Mod 3) - OPTIMIZED VERSION.
        
        Improvements:
        1. Hybrid scoring: Semantic similarity + Keyword matching bonus
        2. Stronger anti-trait penalty (0.05 per match instead of 0.01)
        3. Trait-based keyword bonus for direct matches
        """
        if not self.characters_collection:
            logger.error("Characters collection not available.")
            return {'ids': [[]], 'metadatas': [[]], 'distances': [[]]}
        
        try:
            # 1. Base Search (Positive)
            query_embedding = self.model.encode([query])
            
            # Fetch more results initially to allow for filtering/re-ranking
            fetch_count = n_results * 5  # Daha fazla aday getir
            if excluded_ids:
                fetch_count += len(excluded_ids)
                
            results = self.characters_collection.query(
                query_embeddings=query_embedding.tolist(),
                n_results=fetch_count
            )
            
            if not results or not results['ids']:
                 return {'ids': [[]], 'metadatas': [[]], 'distances': [[]]}

            # 2. Process Results (Filter & Re-rank with Hybrid Scoring)
            excluded_set = set(excluded_ids) if excluded_ids else set()
            
            # Parse query terms for keyword matching
            query_terms = [t.strip().lower() for t in query.replace(',', ' ').split() if len(t.strip()) > 2]
            
            # Parse anti-traits
            anti_terms = []
            if negative_query:
                anti_terms = [t.strip().lower() for t in negative_query.split(',') if t.strip()]

            ids = results['ids'][0]
            metas = results['metadatas'][0]
            dists = results['distances'][0]
            
            valid_candidates = []
            for i, char_id in enumerate(ids):
                if char_id in excluded_set:
                    continue
                
                meta = metas[i]
                base_dist = dists[i]
                
                # === HYBRID SCORING ===
                
                # 1. Karakter text'ini oluştur (traits dahil)
                char_traits = meta.get('traits', '').lower()
                char_text = f"{meta.get('name','')} {meta.get('personality','')} {meta.get('backstory','')} {char_traits}".lower()
                
                # 2. KEYWORD BONUS: Query term'leri karakter trait'lerinde bulunursa bonus ver
                keyword_bonus = 0.0
                for term in query_terms:
                    if term in char_traits:
                        # Trait'te doğrudan eşleşme = güçlü bonus
                        keyword_bonus += 0.03
                    elif term in char_text:
                        # Genel text'te eşleşme = küçük bonus
                        keyword_bonus += 0.01
                
                # 3. ANTI-TRAIT PENALTY: Negatif trait'ler bulunursa ceza ver (GÜÇLENDİRİLDİ)
                penalty = 0.0
                for term in anti_terms:
                    if term in char_traits:
                        # Trait'te doğrudan anti-match = ağır ceza
                        penalty += 0.08
                    elif term in char_text:
                        # Genel text'te anti-match = orta ceza
                        penalty += 0.04
                
                # 4. Final score hesapla (düşük = iyi)
                # Bonus'u çıkar (distance azalır = daha iyi), penalty'yi ekle (distance artar = daha kötü)
                final_distance = base_dist - keyword_bonus + penalty
                
                # Debug log (sadece top adaylar için)
                if i < 10:
                    logger.debug(f"  {meta.get('name')}: base={base_dist:.3f}, bonus={keyword_bonus:.3f}, penalty={penalty:.3f}, final={final_distance:.3f}")

                valid_candidates.append({
                    'id': char_id,
                    'metadata': meta,
                    'distance': final_distance,
                    'base_distance': base_dist,
                    'keyword_bonus': keyword_bonus,
                    'penalty': penalty
                })
            
            # 3. Sort by final distance (Ascending - düşük daha iyi)
            valid_candidates.sort(key=lambda x: x['distance'])
            
            # 4. Return Top N
            top_n = valid_candidates[:n_results]
            
            return {
                'ids': [[c['id'] for c in top_n]],
                'metadatas': [[c['metadata'] for c in top_n]],
                'distances': [[c['distance'] for c in top_n]]
            }

        except Exception as e:
            logger.error(f"Character Search Error: {e}")
            return {'ids': [[]], 'metadatas': [[]], 'distances': [[]]}
