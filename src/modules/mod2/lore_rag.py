# -*- coding: utf-8 -*-
"""
Lore RAG Module
===============
Oyun hikayesi bilgisi için RAG retrieval sınıfı.
ChromaDB'den alakalı lore bilgisini çeker.
"""

import sys
from pathlib import Path
from typing import Optional

# Project root
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import chromadb
from sentence_transformers import SentenceTransformer

# =============================================================================
# CONFIG
# =============================================================================

CHROMA_DB_PATH = PROJECT_ROOT / "chroma_db"
EMBEDDING_MODEL = "BAAI/bge-m3"

# Karakter → Oyun eşleştirmesi
CHARACTER_GAME_MAP = {
    # God of War karakterleri
    "kratos": "god_of_war",
    "atreus": "god_of_war",
    "loki": "god_of_war",
    "mimir": "god_of_war",
    "freya": "god_of_war",
    "baldur": "god_of_war",
    "thor": "god_of_war",
    "odin": "god_of_war",
    "brok": "god_of_war",
    "sindri": "god_of_war",
    "faye": "god_of_war",
    "zeus": "god_of_war",
    "athena": "god_of_war",
    "ares": "god_of_war",
    "calliope": "god_of_war",
    
    
    # Cyberpunk karakterleri
    "v": "cyberpunk",
    "johnny silverhand": "cyberpunk",
    "johnny": "cyberpunk",
    "judy alvarez": "cyberpunk",
    "judy": "cyberpunk",
    "panam palmer": "cyberpunk",
    "panam": "cyberpunk",
    "jackie welles": "cyberpunk",
    "jackie": "cyberpunk",
    "evelyn parker": "cyberpunk",
    "evelyn": "cyberpunk",
    "takemura": "cyberpunk",
    "rogue": "cyberpunk",
    "adam smasher": "cyberpunk",
    "saburo arasaka": "cyberpunk",
    "yorinobu arasaka": "cyberpunk",
    "dexter deshawn": "cyberpunk",
}

# Collection isimleri
COLLECTIONS = {
    "god_of_war": "god_of_war_lore",
    "cyberpunk": "cyberpunk_lore",
}


# =============================================================================
# LORE RAG CLASS
# =============================================================================

class LoreRAG:
    """
    Oyun hikayesi bilgisi için RAG retrieval sınıfı.
    
    Kullanım:
        rag = LoreRAG()
        context = rag.retrieve("Baldur kim?", "god_of_war")
        if context:
            print("Found lore:", context)
        else:
            print("No relevant lore found")
    """
    
    def __init__(self, lazy_load: bool = True):
        """
        Args:
            lazy_load: True ise model sadece ilk kullanımda yüklenir
        """
        self.client = None
        self.embedder = None
        self.collections = {}
        self._initialized = False
        
        if not lazy_load:
            self._initialize()
    
    def _initialize(self):
        """ChromaDB ve embedding modelini yükle."""
        if self._initialized:
            return
        
        print("🔄 LoreRAG: Initializing...")
        
        # ChromaDB client
        self.client = chromadb.PersistentClient(path=str(CHROMA_DB_PATH))
        
        # Embedding model
        self.embedder = SentenceTransformer(EMBEDDING_MODEL)
        
        # Collection'ları yükle
        for game, collection_name in COLLECTIONS.items():
            try:
                self.collections[game] = self.client.get_collection(collection_name)
                count = self.collections[game].count()
                print(f"   ✅ Loaded {collection_name}: {count} documents")
            except Exception as e:
                print(f"   ⚠️ Collection not found: {collection_name} - Run build_lore_index.py first!")
        
        self._initialized = True
        print("✅ LoreRAG: Ready")
    
    def detect_game(self, character_name: str) -> Optional[str]:
        """
        Karakter adından oyunu tespit et.
        
        Args:
            character_name: Karakter adı
            
        Returns:
            "god_of_war" veya "cyberpunk" veya None
        """
        name_lower = character_name.lower().strip()
        
        # Direkt eşleşme
        if name_lower in CHARACTER_GAME_MAP:
            return CHARACTER_GAME_MAP[name_lower]
        
        # Kısmi eşleşme
        for char, game in CHARACTER_GAME_MAP.items():
            if char in name_lower or name_lower in char:
                return game
        
        return None
    
    def retrieve(
        self, 
        query: str, 
        game: str, 
        threshold: float = 1.2,  # bge-m3 L2 distances are typically 0.8-1.1 for related content
        n_results: int = 3
    ) -> Optional[str]:
        """
        Sorguya uygun lore bilgisi çeker.
        
        Args:
            query: Kullanıcı sorusu
            game: Oyun adı ("god_of_war" veya "cyberpunk")
            threshold: Benzerlik eşiği (0-1). Düşük = daha alakalı
            n_results: Kaç sonuç getirileceği
            
        Returns:
            Alakalı lore metni veya None (eşik aşılırsa)
        """
        self._initialize()
        
        # Collection kontrolü
        if game not in self.collections:
            print(f"⚠️ LoreRAG: Unknown game '{game}'")
            return None
        
        collection = self.collections[game]
        
        # Embedding oluştur
        query_embedding = self.embedder.encode([query], normalize_embeddings=True)
        
        # Sorgu yap
        results = collection.query(
            query_embeddings=query_embedding.tolist(),
            n_results=n_results
        )
        
        # Sonuç kontrolü
        if not results["documents"] or not results["documents"][0]:
            return None
        
        # Mesafe kontrolü (ChromaDB L2 distance kullanır)
        # L2 distance: 0 = aynı, 2 = tam zıt (normalized vectors için)
        distances = results["distances"][0]
        
        # En yakın sonucun mesafesini kontrol et
        if distances[0] > threshold:
            # Çok uzak = alakasız
            print(f"   LoreRAG: Distance {distances[0]:.3f} > threshold {threshold} - skipping")
            return None
        
        # Alakalı chunk'ları birleştir
        relevant_chunks = []
        for i, (doc, dist, meta) in enumerate(zip(
            results["documents"][0],
            results["distances"][0],
            results["metadatas"][0]
        )):
            if dist <= threshold:
                title = meta.get("title", "")
                relevant_chunks.append(f"[{title}]\n{doc}")
        
        if not relevant_chunks:
            return None
        
        # Tek metin olarak döndür
        context = "\n\n---\n\n".join(relevant_chunks)
        
        return context
    
    def retrieve_for_character(
        self, 
        query: str, 
        character_name: str,
        threshold: float = 1.2,  # bge-m3 L2 distances are typically 0.8-1.1 for related content
        n_results: int = 3
    ) -> Optional[str]:
        """
        Karakter adından oyunu otomatik tespit edip lore çeker.
        
        Args:
            query: Kullanıcı sorusu
            character_name: Karakter adı
            threshold: Benzerlik eşiği
            n_results: Sonuç sayısı
            
        Returns:
            Alakalı lore metni veya None
        """
        game = self.detect_game(character_name)
        
        if not game:
            print(f"   LoreRAG: Unknown character '{character_name}'")
            return None
        
        return self.retrieve(query, game, threshold, n_results)


# =============================================================================
# TEST
# =============================================================================

def test_lore_rag():
    """LoreRAG sınıfını test et."""
    
    print("=" * 60)
    print("🧪 LORE RAG TEST")
    print("=" * 60)
    
    rag = LoreRAG(lazy_load=False)
    
    # Test 1: God of War
    print("\n--- Test 1: God of War ---")
    query = "Baldur kim ve neden öldü?"
    result = rag.retrieve(query, "god_of_war")
    if result:
        print(f"✅ Query: {query}")
        print(f"   Result preview: {result[:300]}...")
    else:
        print(f"❌ No result for: {query}")
    
    # Test 2: Cyberpunk
    print("\n--- Test 2: Cyberpunk ---")
    query = "Johnny Silverhand Arasaka kulesini neden bastı?"
    result = rag.retrieve(query, "cyberpunk")
    if result:
        print(f"✅ Query: {query}")
        print(f"   Result preview: {result[:300]}...")
    else:
        print(f"❌ No result for: {query}")
    
    # Test 3: Alakasız sorgu (threshold testi)
    print("\n--- Test 3: Irrelevant query ---")
    query = "Bugün hava nasıl?"
    result = rag.retrieve(query, "god_of_war", threshold=0.3)  # Düşük threshold
    if result:
        print(f"⚠️ Unexpectedly found result for irrelevant query")
    else:
        print(f"✅ Correctly returned None for irrelevant query")
    
    # Test 4: Character detection
    print("\n--- Test 4: Character detection ---")
    for char in ["Kratos", "V", "Johnny Silverhand", "Unknown"]:
        game = rag.detect_game(char)
        print(f"   {char} → {game}")
    
    print("\n✅ Tests complete!")


if __name__ == "__main__":
    test_lore_rag()
