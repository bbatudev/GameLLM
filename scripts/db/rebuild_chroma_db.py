"""
ChromaDB Yeniden Oluşturma Scripti
==================================
Bu script, SQLite veritabanındaki (game_assistant.db) güncel verileri
kullanarak ChromaDB'yi yeniden oluşturur.

Kullanım:
    python scripts/db/rebuild_chroma_db.py
"""

import sqlite3
import os
import sys
import shutil
import logging
import json

# Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Yollar
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
SQLITE_DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'database', 'game_assistant.db')
CHROMA_DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'database', 'chroma_db_bge_m3')
CHARACTER_TRAITS_PATH = os.path.join(PROJECT_ROOT, 'data', 'database', 'character_traits.json')


def load_character_traits():
    """Karakter trait'lerini JSON dosyasından yükle (sadece aktif karakterler)"""
    if os.path.exists(CHARACTER_TRAITS_PATH):
        with open(CHARACTER_TRAITS_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # Önce active_characters'a bak, yoksa eski format (characters) kullan
            return data.get('active_characters', data.get('characters', {}))
    return {}

def main():
    print("=" * 60)
    print("ChromaDB Yeniden Oluşturma Scripti")
    print("=" * 60)
    
    # Bağımlılık kontrolü
    try:
        import chromadb
        from sentence_transformers import SentenceTransformer
    except ImportError as e:
        logger.error(f"Eksik kütüphane: {e}")
        logger.error("pip install chromadb sentence-transformers")
        return
    
    # SQLite bağlantısı
    if not os.path.exists(SQLITE_DB_PATH):
        logger.error(f"SQLite veritabanı bulunamadı: {SQLITE_DB_PATH}")
        return
    
    conn = sqlite3.connect(SQLITE_DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Mevcut ChromaDB'yi yedekle ve sil
    if os.path.exists(CHROMA_DB_PATH):
        backup_path = CHROMA_DB_PATH + "_backup_before_rebuild"
        try:
            if os.path.exists(backup_path):
                shutil.rmtree(backup_path)
            shutil.copytree(CHROMA_DB_PATH, backup_path)
            logger.info(f"Mevcut ChromaDB yedeklendi: {backup_path}")
            shutil.rmtree(CHROMA_DB_PATH)
            logger.info("Mevcut ChromaDB silindi")
        except PermissionError:
            logger.error("ChromaDB dosyaları başka bir uygulama tarafından kullanılıyor!")
            logger.error("Lütfen önce Oyun Öneri Sistemi (GUI) uygulamasını kapatın ve tekrar deneyin.")
            return
        except Exception as e:
            logger.error(f"ChromaDB silinirken hata: {e}")
            return
    
    # Yeni ChromaDB oluştur
    os.makedirs(CHROMA_DB_PATH, exist_ok=True)
    chroma_client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
    
    # Model yükle (BAAI/bge-m3)
    logger.info("BAAI/bge-m3 modeli yükleniyor...")
    model = SentenceTransformer('BAAI/bge-m3')
    logger.info("Model yüklendi")
    
    # ===== GAMES COLLECTION =====
    logger.info("Games collection oluşturuluyor...")
    games_collection = chroma_client.get_or_create_collection(
        name="games",
        metadata={"description": "Oyun veritabanı"}
    )
    
    # Oyunları çek
    cursor.execute("""
        SELECT id, name, summary, storyline, total_rating 
        FROM oyunlar 
        WHERE summary IS NOT NULL AND summary != ''
    """)
    games = cursor.fetchall()
    logger.info(f"{len(games)} oyun bulundu")
    
    # Batch olarak ekle
    batch_size = 100
    for i in range(0, len(games), batch_size):
        batch = games[i:i+batch_size]
        
        ids = []
        documents = []
        metadatas = []
        
        for game in batch:
            game_id = str(game['id'])
            name = game['name'] or ""
            summary = game['summary'] or ""
            storyline = game['storyline'] or ""
            rating = game['total_rating'] or 0
            
            # Arama için birleştirilmiş metin
            search_text = f"{name}. {summary}. {storyline}"
            
            ids.append(game_id)
            documents.append(search_text)
            metadatas.append({
                'name': name,
                'summary': summary,
                'storyline': storyline,
                'rating': rating
            })
        
        # Embedding oluştur ve ekle
        embeddings = model.encode(documents).tolist()
        
        games_collection.add(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )
        
        logger.info(f"  Oyunlar: {i+len(batch)}/{len(games)} eklendi")
    
    logger.info(f"Games collection tamamlandı: {games_collection.count()} kayıt")
    
    # ===== CHARACTERS COLLECTION =====
    logger.info("Characters collection oluşturuluyor...")
    characters_collection = chroma_client.get_or_create_collection(
        name="characters",
        metadata={"description": "Karakter veritabanı - Trait-optimized"}
    )
    
    # Karakter trait'lerini yükle
    character_traits = load_character_traits()
    logger.info(f"Trait dosyasından {len(character_traits)} karakter trait'i yüklendi")
    
    # Karakterleri çek - güncel tablo şemasına göre
    cursor.execute("""
        SELECT id, name, personality, speaking_style, backstory, quotes 
        FROM karakterler 
        WHERE name IS NOT NULL AND name != ''
    """)
    characters = cursor.fetchall()
    logger.info(f"{len(characters)} karakter bulundu")
    
    if len(characters) > 0:
        for i in range(0, len(characters), batch_size):
            batch = characters[i:i+batch_size]
            
            ids = []
            documents = []
            metadatas = []
            
            for char in batch:
                char_id = str(char['id'])
                name = char['name'] or ""
                personality = char['personality'] or ""
                speaking_style = char['speaking_style'] or ""
                backstory = char['backstory'] or ""
                quotes = char['quotes'] or ""
                
                # Trait'leri al (varsa)
                traits = ""
                if char_id in character_traits:
                    traits = character_traits[char_id].get('traits', '')
                
                # YENİ: Trait-optimized search text
                # Trait'ler başta ekleniyor (keyword matching için)
                if traits:
                    # Trait'ler 1x + personality + backstory
                    search_text = f"TRAITS: {traits}. CHARACTER: {name}. {personality}. {backstory}. STYLE: {speaking_style}"
                else:
                    search_text = f"CHARACTER: {name}. {personality}. {backstory}. STYLE: {speaking_style}"
                
                ids.append(char_id)
                documents.append(search_text)
                metadatas.append({
                    'name': name,
                    'personality': personality,
                    'backstory': backstory,
                    'speaking_style': speaking_style,
                    'traits': traits  # Metadata'ya da ekle (keyword matching için)
                })
            
            # Embedding oluştur ve ekle
            embeddings = model.encode(documents).tolist()
            
            characters_collection.add(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas
            )
            
            logger.info(f"  Karakterler: {i+len(batch)}/{len(characters)} eklendi")
        
        logger.info(f"Characters collection tamamlandı: {characters_collection.count()} kayıt")
    else:
        logger.warning("Karakter tablosu boş veya bulunamadı")
    
    conn.close()
    
    print("\n" + "=" * 60)
    print("ChromaDB başarıyla yeniden oluşturuldu!")
    print(f"  - Games: {games_collection.count()} kayıt")
    print(f"  - Characters: {characters_collection.count()} kayıt")
    print(f"  - Konum: {CHROMA_DB_PATH}")
    print("=" * 60)

if __name__ == "__main__":
    main()
