# -*- coding: utf-8 -*-
"""
Game Lore Index Builder
=======================
RAG veri dosyalarını (God of War, Cyberpunk) ChromaDB'ye yükler.

Kullanım:
    python scripts/build_lore_index.py
"""

import json
import os
import re
import sys
from pathlib import Path

# Project root'a ekle
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import chromadb
from sentence_transformers import SentenceTransformer

# =============================================================================
# CONFIG
# =============================================================================

CHROMA_DB_PATH = PROJECT_ROOT / "chroma_db"
EMBEDDING_MODEL = "BAAI/bge-m3"

# RAG veri dosyaları - Q&A JSON formatı öncelikli
LORE_FILES = {
    "god_of_war_lore": {
        "qa_file": PROJECT_ROOT / "data" / "god_of_war_qa.json",  # Q&A formatı (öncelikli)
        "raw_file": PROJECT_ROOT / "ragverihazirligi",  # Fallback
    },
    "cyberpunk_lore": {
        "raw_file": PROJECT_ROOT / "ragverihazirlikcyber",
    },
}

# =============================================================================
# Q&A FILE PARSING
# =============================================================================

def parse_qa_file(file_path: Path, collection_name: str) -> list[dict]:
    """
    Q&A JSON dosyasını chunk'lara dönüştürür.
    
    Her Q&A çifti için:
    - text: Soru + Cevap (embedding için)
    - metadata: keywords, category
    """
    with open(file_path, "r", encoding="utf-8") as f:
        qa_data = json.load(f)
    
    chunks = []
    for i, qa in enumerate(qa_data):
        question = qa.get("question", "")
        answer = qa.get("answer", "")
        keywords = qa.get("keywords", [])
        category = qa.get("category", "general")
        
        # Embedding için: soru + anahtar kelimeler + cevap
        # Bu sayede hem "Tyr nerede" hem de sadece "Tyr" sorguları eşleşir
        search_text = f"{question}\n\nAnahtar kelimeler: {', '.join(keywords)}\n\nCevap: {answer}"
        
        chunk = {
            "id": f"{collection_name}_qa_{i:03d}",
            "text": search_text,
            "title": question[:100],
            "source": file_path.name,
            "category": category,
            "answer": answer  # Saf cevap (prompt için)
        }
        chunks.append(chunk)
    
    return chunks


# =============================================================================
# CHUNKING FUNCTIONS
# =============================================================================

def parse_lore_file(file_path: Path) -> list[dict]:
    """
    Lore dosyasını başlık bazlı chunk'lara böler.
    
    Her chunk:
    {
        "id": "god_of_war_lore_001",
        "text": "...",
        "title": "God of War 1",
        "source": "ragverihazirligi"
    }
    """
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    chunks = []
    
    # Ana bölümleri tespit et (=== BAŞLIK === veya GOD OF WAR gibi)
    # Pattern: Büyük harfli başlıklar veya === ile çevrili başlıklar
    sections = re.split(r'\n(?=(?:===|GOD OF WAR|GHOST OF SPARTA|RAGNAROK|Cyberpunk|Bölüm \d+|God of War))', content)
    
    for i, section in enumerate(sections):
        section = section.strip()
        if not section or len(section) < 100:  # Çok kısa chunk'ları atla
            continue
        
        # Başlığı çıkar
        lines = section.split('\n')
        title = lines[0].strip().replace('===', '').strip()[:100]
        
        # Chunk oluştur
        chunk = {
            "id": f"{file_path.stem}_{i:03d}",
            "text": section,
            "title": title,
            "source": file_path.name
        }
        chunks.append(chunk)
    
    return chunks


def smart_chunk_content(content: str, source_name: str, max_chunk_size: int = 1500) -> list[dict]:
    """
    İçeriği akıllıca chunk'lara böler:
    - Numaralı bölümleri tespit et (1. 2. 3. vb.)
    - Başlık bazlı bölümleri tespit et
    - Çok uzun bölümleri paragraf bazlı böl
    """
    chunks = []
    
    # Numaralı bölümleri veya büyük harfli başlıkları tespit et
    # Pattern: "1. ", "2. ", "A. ", veya büyük harfle başlayan paragraflar
    major_sections = re.split(r'\n(?=\d+\.\s+[A-ZÇĞİÖŞÜa-zçğıöşü])', content)
    
    # Eğer numaralı bölüm bulunamazsa, paragraf bazlı böl
    if len(major_sections) < 3:
        major_sections = re.split(r'\n\n+', content)
    
    current_chunk = ""
    current_title = ""
    chunk_idx = 0
    
    for section in major_sections:
        section = section.strip()
        if not section or len(section) < 50:  # Çok kısa bölümleri atla
            continue
        
        # Başlığı çıkar
        first_line = section.split('\n')[0].strip()[:100]
        
        # Chunk boyutu kontrolü
        if len(current_chunk) + len(section) < max_chunk_size:
            if not current_title:
                current_title = first_line
            current_chunk += "\n\n" + section
        else:
            # Mevcut chunk'ı kaydet
            if current_chunk and len(current_chunk) > 100:
                chunks.append({
                    "id": f"{source_name}_{chunk_idx:03d}",
                    "text": current_chunk.strip(),
                    "title": current_title,
                    "source": source_name
                })
                chunk_idx += 1
            
            # Yeni chunk başlat
            current_chunk = section
            current_title = first_line
    
    # Son chunk'ı kaydet
    if current_chunk and len(current_chunk) > 100:
        chunks.append({
            "id": f"{source_name}_{chunk_idx:03d}",
            "text": current_chunk.strip(),
            "title": current_title,
            "source": source_name
        })
    
    return chunks


# =============================================================================
# CHROMADB FUNCTIONS
# =============================================================================

def build_index(collection_name: str, file_config: dict, client: chromadb.PersistentClient, embedder: SentenceTransformer):
    """Tek bir lore koleksiyonu için index oluştur. Q&A veya raw dosyayı destekler."""
    
    print(f"\n{'='*60}")
    print(f"📚 Building index: {collection_name}")
    print(f"{'='*60}")
    
    chunks = []
    source_file = None
    
    # Q&A dosyası varsa öncelikli kullan
    qa_file = file_config.get("qa_file")
    raw_file = file_config.get("raw_file")
    
    if qa_file and qa_file.exists():
        print(f"   📋 Using Q&A format: {qa_file.name}")
        chunks = parse_qa_file(qa_file, collection_name)
        source_file = qa_file
    elif raw_file and raw_file.exists():
        print(f"   📄 Using raw format: {raw_file.name}")
        with open(raw_file, "r", encoding="utf-8") as f:
            content = f.read()
        chunks = smart_chunk_content(content, collection_name)
        source_file = raw_file
    else:
        print(f"❌ No valid file found for {collection_name}")
        return None
    
    print(f"📦 Created {len(chunks)} chunks")
    
    # Mevcut collection'ı sil (varsa)
    try:
        client.delete_collection(collection_name)
        print(f"🗑️  Deleted existing collection: {collection_name}")
    except:
        pass
    
    # Yeni collection oluştur
    collection = client.create_collection(
        name=collection_name,
        metadata={"description": f"Game lore: {source_file.name}", "format": "qa" if qa_file else "raw"}
    )
    
    # Embedding oluştur ve ekle
    print(f"🔄 Generating embeddings...")
    
    texts = [c["text"] for c in chunks]
    ids = [c["id"] for c in chunks]
    metadatas = [{"title": c["title"], "source": c["source"]} for c in chunks]
    
    # Batch embedding
    embeddings = embedder.encode(texts, show_progress_bar=True, normalize_embeddings=True)
    
    # ChromaDB'ye ekle
    collection.add(
        ids=ids,
        embeddings=embeddings.tolist(),
        documents=texts,
        metadatas=metadatas
    )
    
    print(f"✅ Added {len(chunks)} documents to {collection_name}")
    
    # Test sorgusu
    print(f"\n🧪 Test query...")
    test_query = "Kratos" if "god_of_war" in collection_name else "V Night City"
    test_embedding = embedder.encode([test_query], normalize_embeddings=True)
    
    results = collection.query(
        query_embeddings=test_embedding.tolist(),
        n_results=1
    )
    
    if results["documents"][0]:
        preview = results["documents"][0][0][:200]
        print(f"   Query: '{test_query}'")
        print(f"   Top result: {preview}...")
    
    return collection


def main():
    """Ana fonksiyon."""
    
    print("=" * 60)
    print("🎮 GAME LORE INDEX BUILDER")
    print("=" * 60)
    
    # ChromaDB client
    print(f"\n📁 ChromaDB path: {CHROMA_DB_PATH}")
    client = chromadb.PersistentClient(path=str(CHROMA_DB_PATH))
    
    # Embedding model
    print(f"🤖 Loading embedding model: {EMBEDDING_MODEL}")
    embedder = SentenceTransformer(EMBEDDING_MODEL)
    print(f"   Model loaded successfully!")
    
    # Her koleksiyon için index oluştur
    for collection_name, file_config in LORE_FILES.items():
        build_index(collection_name, file_config, client, embedder)
    
    # Özet
    print("\n" + "=" * 60)
    print("📊 SUMMARY")
    print("=" * 60)
    
    collections = client.list_collections()
    for col in collections:
        if "lore" in col.name:
            count = col.count()
            print(f"   {col.name}: {count} documents")
    
    print("\n✅ Index building complete!")


if __name__ == "__main__":
    main()
