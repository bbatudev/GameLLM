"""
Mod 1: Akıllı Oyun Danışmanı (The Analyst) - Optimize Edilmiş Sürüm
===================================================================
Kullanıcının isteklerine göre en uygun oyunları öneren tek dosyalı sistem.

Özellikler:
- Akıllı oyun önerileri
- Chroma DB vektör araması
- Gelişmiş filtreleme (tür, mod, perspektif, tema)
- Hata yönetimi ve loglama
- Performans optimizasyonu
- Kolay kullanım için main fonksiyonu
"""

import sqlite3
import os
import json
import logging
import time
import sys
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime

# Loglama ayarları
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('docs/mod1_advisor.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Veritabanı yolları
SQLITE_DB_PATH = 'data/database/game_assistant.db'
CHROMA_DB_PATH = 'data/database/chroma_db'

# Gerekli kütüphanelerin kontrolü
def check_dependencies():
    """Gerekli kütüphanelerin kurulu olup olmadığını kontrol eder"""
    missing_deps = []
    
    try:
        import chromadb
        from chromadb.config import Settings
    except ImportError:
        missing_deps.append("chromadb")
    
    try:
        import sentence_transformers
    except ImportError:
        missing_deps.append("sentence-transformers")
    
    try:
        import numpy
    except ImportError:
        missing_deps.append("numpy")
    
    if missing_deps:
        logger.error(f"Eksik kütüphaneler: {', '.join(missing_deps)}")
        logger.error("Lütfen aşağıdaki komutlarla kurulum yapın:")
        logger.error(f"pip install {' '.join(missing_deps)}")
        return False
    
    return True

class DatabaseManager:
    """Veritabanı işlemlerini yönetir"""
    
    def __init__(self):
        """Veritabanı bağlantısını başlatır"""
        self.conn = None
        self._connect()
    
    def _connect(self):
        """SQLite bağlantısı kurar"""
        try:
            if not os.path.exists(SQLITE_DB_PATH):
                raise FileNotFoundError(f"Veritabanı bulunamadı: {SQLITE_DB_PATH}")
            
            self.conn = sqlite3.connect(SQLITE_DB_PATH, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row  # Sonuçları sözlük olarak almak için
            logger.info("Veritabanı bağlantısı başarılı")
        except Exception as e:
            logger.error(f"Veritabanı bağlantı hatası: {e}")
            raise
    
    def get_connection(self):
        """Veritabanı bağlantısını döndürür"""
        if not self.conn:
            self._connect()
        return self.conn
    
    def execute_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
        """SQL sorgusu çalıştırır"""
        try:
            cursor = self.conn.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            if query.strip().upper().startswith('SELECT'):
                return [dict(row) for row in cursor.fetchall()]
            else:
                self.conn.commit()
                return []
        except Exception as e:
            logger.error(f"Sorgu hatası: {e}")
            logger.error(f"Sorgu: {query}")
            logger.error(f"Parametreler: {params}")
            return []
    
    def get_available_filters(self) -> Dict[str, List[str]]:
        """Mevcut filtreleme seçeneklerini döndürür"""
        filters = {
            'genres': [],
            'themes': [],
            'modes': [],
            'perspectives': []
        }
        
        try:
            # Türler
            genres = self.execute_query("SELECT name FROM turler ORDER BY name")
            filters['genres'] = [g['name'] for g in genres]
            
            # Temalar
            themes = self.execute_query("SELECT name FROM temalar ORDER BY name")
            filters['themes'] = [t['name'] for t in themes]
            
            # Modlar
            modes = self.execute_query("SELECT name FROM oyun_modlari ORDER BY name")
            filters['modes'] = [m['name'] for m in modes]
            
            # Perspektifler
            perspectives = self.execute_query("SELECT name FROM perspektifler ORDER BY name")
            filters['perspectives'] = [p['name'] for p in perspectives]
            
        except Exception as e:
            logger.error(f"Filtreler alınırken hata: {e}")
        
        return filters
    
    def close(self):
        """Veritabanı bağlantısını kapatır"""
        if self.conn:
            self.conn.close()
            logger.info("Veritabanı bağlantısı kapatıldı")

class VectorDatabase:
    """Vektör veritabanı işlemlerini yönetir"""
    
    def __init__(self):
        """Vektör veritabanını başlatır"""
        self.chroma_client = None
        self.games_collection = None
        self.characters_collection = None
        self.model = None
        self._initialize()
    
    def _initialize(self):
        """Vektör veritabanını başlatır"""
        try:
            import chromadb
            from chromadb.config import Settings
            from sentence_transformers import SentenceTransformer
            
            # Chroma istemcisini oluştur
            self.chroma_client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
            
            # Koleksiyonları al
            self.games_collection = self.chroma_client.get_collection("games")
            
            # Sentence transformer modeli
            self.model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            
            logger.info("Vektör veritabanı başlatıldı")
            
        except Exception as e:
            logger.error(f"Vektör veritabanı başlatma hatası: {e}")
            raise
    
    def semantic_search(self, query: str, n_results: int = 10) -> List[Dict[str, Any]]:
        """Anlamsal arama yapar"""
        try:
            query_embedding = self.model.encode([query])
            
            results = self.games_collection.query(
                query_embeddings=query_embedding.tolist(),
                n_results=n_results
            )
            
            # Sonuçları işle
            games = []
            for i, game_id in enumerate(results['ids'][0]):
                metadata = results['metadatas'][0][i]
                distance = results['distances'][0][i]
                
                # Benzerlik skorunu hesapla
                similarity = max(0, min(1, 1 - (distance / 2)))
                
                games.append({
                    'id': game_id,
                    'name': metadata['name'],
                    'summary': metadata['summary'],
                    'storyline': metadata['storyline'],
                    'rating': metadata['rating'],
                    'similarity': similarity
                })
            
            return games
            
        except Exception as e:
            logger.error(f"Anlamsal arama hatası: {e}")
            return []

class SmartFilterSystem:
    """Akıllı filtreleme sistemini yönetir"""
    
    def __init__(self, db_manager: DatabaseManager):
        """Filtreleme sistemini başlatır"""
        self.db_manager = db_manager
        self.available_filters = db_manager.get_available_filters()
        
        # Anahtar kelime eşleşmeleri
        self.genre_keywords = {
            'aksiyon': 'Action', 'action': 'Action',
            'rpg': 'Role-playing (RPG)', 'rol yapma': 'Role-playing (RPG)',
            'macera': 'Adventure', 'adventure': 'Adventure',
            'strateji': 'Strategy', 'strategy': 'Strategy',
            'yarış': 'Racing', 'racing': 'Racing',
            'korku': 'Horror', 'horror': 'Horror',
            'fps': 'Shooter', 'shooter': 'Shooter',
            'bilgisayar stratejisi': 'Real Time Strategy (RTS)', 'rts': 'Real Time Strategy (RTS)',
            'savaş': 'Tactical', 'tactical': 'Tactical',
            'hayatta kalma': 'Survival', 'survival': 'Survival',
            'fantastik': 'Fantasy', 'fantasy': 'Fantasy',
            'bilim kurgu': 'Science fiction', 'sci-fi': 'Science fiction',
            'gizem': 'Mystery', 'mystery': 'Mystery',
            'parti': 'Party', 'party': 'Party',
            'eğitici': 'Educational', 'educational': 'Educational',
            'çocuk': 'Kids', 'kids': 'Kids',
            'açık dünya': 'Open world', 'open world': 'Open world',
            'gizlilik': 'Stealth', 'stealth': 'Stealth',
            'komedi': 'Comedy', 'comedy': 'Comedy',
            'gerilim': 'Thriller', 'thriller': 'Thriller',
            'tarih': 'Historical', 'historical': 'Historical',
            'kum': 'Sandbox', 'sandbox': 'Sandbox',
            'simülatör': 'Simulator', 'simulator': 'Simulator',
            'spor': 'Sport', 'sport': 'Sport',
            'dövüş': 'Fighting', 'fighting': 'Fighting'
        }
        
        self.theme_keywords = {
            'fantastik': 'Fantasy', 'fantasy': 'Fantasy',
            'bilim kurgu': 'Science fiction', 'sci-fi': 'Science fiction',
            'korku': 'Horror', 'horror': 'Horror',
            'askeri': 'Warfare', 'military': 'Warfare',
            'tarih': 'Historical', 'historical': 'Historical'
        }
        
        self.mode_keywords = {
            'tek oyunculu': 'Single player', 'single player': 'Single player',
            'tek başına': 'Single player',
            'çok oyunculu': 'Multiplayer', 'multiplayer': 'Multiplayer',
            'çoklu': 'Multiplayer',
            'işbirlikçi': 'Co-operative', 'cooperative': 'Co-operative',
            'co-op': 'Co-operative',
            'bölünmüş ekran': 'Split screen', 'split screen': 'Split screen',
            'mmorpg': 'Massively Multiplayer Online (MMO)', 'mmo': 'Massively Multiplayer Online (MMO)',
            'çevrimiçi çok oyunculu': 'Massively Multiplayer Online (MMO)', 'online': 'Massively Multiplayer Online (MMO)'
        }
        
        self.perspective_keywords = {
            'third person': 'Third person', 'üçüncü şahıs': 'Third person', '3rd person': 'Third person',
            'first person': 'First person', 'birinci şahıs': 'First person', '1st person': 'First person',
            'isometric': 'Bird view / Isometric', 'izometrik': 'Bird view / Isometric',
            'bird view': 'Bird view / Isometric', 'kuş bakışı': 'Bird view / Isometric',
            'side view': 'Side view', 'yan görünüm': 'Side view', '2d': 'Side view',
            'top down': 'Bird view / Isometric', 'yukarıdan aşağı': 'Bird view / Isometric'
        }
    
    def detect_filters(self, query: str) -> Dict[str, Any]:
        """Kullanıcı sorgusundan filtreleme niyetini çıkarır"""
        query_lower = query.lower()
        
        filters = {
            'detected_genres': [],
            'detected_themes': [],
            'detected_modes': [],
            'detected_perspectives': [],
            'min_rating': None,
            'exclude_modes': [],
            'logic': []
        }
        
        # Battle Royale özel durumu
        if 'battle royale' in query_lower:
            if 'Battle Royale' in self.available_filters['modes']:
                filters['detected_modes'].append('Battle Royale')
                filters['logic'].append('Battle Royale modu isteniyor')
            else:
                filters['logic'].append('Battle Royale modu bulunamadı')
        
        # MOBA özel durumu
        if 'moba' in query_lower:
            if 'MOBA' in self.available_filters['genres']:
                filters['detected_genres'].append('MOBA')
                filters['logic'].append('MOBA türü isteniyor')
            else:
                filters['logic'].append('MOBA türü bulunamadı')
        
        # Tür filtrelemesi
        for keyword, genre in self.genre_keywords.items():
            if keyword in query_lower and genre in self.available_filters['genres']:
                if genre not in filters['detected_genres']:
                    filters['detected_genres'].append(genre)
                    filters['logic'].append(f'{genre} türü tespit edildi')
        
        # Tema filtrelemesi
        for keyword, theme in self.theme_keywords.items():
            if keyword in query_lower and theme in self.available_filters['themes']:
                if theme not in filters['detected_themes']:
                    filters['detected_themes'].append(theme)
                    filters['logic'].append(f'{theme} teması tespit edildi')
        
        # Mod filtrelemesi
        for keyword, mode in self.mode_keywords.items():
            if keyword in query_lower and mode in self.available_filters['modes']:
                if mode not in filters['detected_modes']:
                    filters['detected_modes'].append(mode)
                    filters['logic'].append(f'{mode} modu tespit edildi')
        
        # Hariç tutma filtreleri
        if 'tek oyunculu olmasın' in query_lower or 'single player değil' in query_lower:
            if 'Single player' in self.available_filters['modes']:
                filters['exclude_modes'].append('Single player')
                filters['logic'].append('Tek oyunculu modu hariç tutuluyor')
        
        if 'çok oyunculu olmasın' in query_lower or 'multiplayer değil' in query_lower:
            if 'Multiplayer' in self.available_filters['modes']:
                filters['exclude_modes'].append('Multiplayer')
                filters['logic'].append('Çok oyunculu modu hariç tutuluyor')
        
        # Puan filtresi
        if 'çocuk' in query_lower or 'cocuk' in query_lower:
            filters['min_rating'] = 70
            filters['logic'].append('Çocuklar için yüksek puan filtresi (min: 70)')
        
        if 'yüksek puanlı' in query_lower or 'en iyi' in query_lower:
            filters['min_rating'] = 80
            filters['logic'].append('Yüksek puan filtresi (min: 80)')
        
        # Perspektif filtrelemesi
        for keyword, perspective in self.perspective_keywords.items():
            if keyword in query_lower and perspective in self.available_filters['perspectives']:
                if perspective not in filters['detected_perspectives']:
                    filters['detected_perspectives'].append(perspective)
                    filters['logic'].append(f'{perspective} perspektifi tespit edildi')
        
        return filters

class SmartGameAdvisor:
    """Ana akıllı oyun danışmanı sınıfı"""
    
    def __init__(self):
        """Akıllı oyun danışmanını başlatır"""
        logger.info("Akıllı Oyun Danışmanı başlatılıyor...")
        
        # Bileşenleri başlat
        self.db_manager = DatabaseManager()
        self.vector_db = VectorDatabase()
        self.filter_system = SmartFilterSystem(self.db_manager)
        
        logger.info("Akıllı Oyun Danışmanı başlatıldı")
    
    def get_game_details(self, game_id: str) -> Dict[str, Any]:
        """Belirli bir oyunun detaylarını çeker"""
        try:
            query = '''
                SELECT o.id, o.name, o.summary, o.storyline, o.total_rating,
                       GROUP_CONCAT(t.name, ', ') as genres
                FROM oyunlar o
                LEFT JOIN oyun_turler ot ON o.id = ot.oyun_id
                LEFT JOIN turler t ON ot.tur_id = t.id
                WHERE o.id = ?
                GROUP BY o.id
            '''
            results = self.db_manager.execute_query(query, (game_id,))
            return results[0] if results else {}
        except Exception as e:
            logger.error(f"Oyun detayları alınırken hata: {e}")
            return {}
    
    def apply_filters_to_results(self, games: List[Dict[str, Any]], filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Oyun sonuçlarına filtreleri uygular"""
        filtered_results = []
        
        for game in games:
            # SQLite'dan detaylı bilgileri al
            game_details = self.get_game_details(game['id'])
            if not game_details:
                continue
            
            # Tür filtresi
            if filters['detected_genres']:
                game_genres = game_details.get('genres', '').lower()
                if not any(genre.lower() in game_genres for genre in filters['detected_genres']):
                    continue
            
            # Tema filtresi
            if filters['detected_themes']:
                query = '''
                    SELECT t.name
                    FROM temalar t
                    JOIN oyun_temalar ot ON t.id = ot.tema_id
                    WHERE ot.oyun_id = ?
                '''
                theme_results = self.db_manager.execute_query(query, (game['id'],))
                game_themes = [t['name'] for t in theme_results]
                
                if not any(theme in game_themes for theme in filters['detected_themes']):
                    continue
            
            # Mod filtresi
            if filters['detected_modes']:
                query = '''
                    SELECT m.name
                    FROM oyun_modlari m
                    JOIN oyun_modlar om ON m.id = om.mod_id
                    WHERE om.oyun_id = ?
                '''
                mode_results = self.db_manager.execute_query(query, (game['id'],))
                game_modes = [m['name'] for m in mode_results]
                
                if not any(mode in game_modes for mode in filters['detected_modes']):
                    continue
            
            # Hariç tutulan modlar
            if filters['exclude_modes']:
                query = '''
                    SELECT m.name
                    FROM oyun_modlari m
                    JOIN oyun_modlar om ON m.id = om.mod_id
                    WHERE om.oyun_id = ?
                '''
                mode_results = self.db_manager.execute_query(query, (game['id'],))
                game_modes = [m['name'] for m in mode_results]
                
                if any(mode in game_modes for mode in filters['exclude_modes']):
                    continue
            
            # Perspektif filtresi
            if filters['detected_perspectives']:
                query = '''
                    SELECT p.name
                    FROM perspektifler p
                    JOIN oyun_perspektifler op ON p.id = op.perspektif_id
                    WHERE op.oyun_id = ?
                '''
                perspective_results = self.db_manager.execute_query(query, (game['id'],))
                game_perspectives = [p['name'] for p in perspective_results]
                
                if not any(perspective in game_perspectives for perspective in filters['detected_perspectives']):
                    continue
            
            # Puan filtresi
            if filters['min_rating'] and game_details.get('total_rating', 0) < filters['min_rating']:
                continue
            
            # Filtrelenmiş sonuca ekle
            filtered_result = {
                'id': game['id'],
                'name': game['name'],
                'summary': game['summary'],
                'storyline': game['storyline'],
                'rating': game_details.get('total_rating', 0),
                'genres': game_details.get('genres', ''),
                'similarity': game['similarity']
            }
            filtered_results.append(filtered_result)
        
        return filtered_results
    
    def get_games_by_intelligent_tags(self, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Akıllı etiketlere göre oyunları bulur"""
        sql = "SELECT DISTINCT o.id, o.name, o.summary, o.storyline, o.total_rating FROM oyunlar o WHERE 1=1"
        params = []
        
        # Tema filtresi
        if filters['detected_themes']:
            theme_ids = []
            for theme in filters['detected_themes']:
                results = self.db_manager.execute_query("SELECT id FROM temalar WHERE name = ?", (theme,))
                if results:
                    theme_ids.append(results[0]['id'])
            
            if theme_ids:
                placeholders = ','.join(['?' for _ in theme_ids])
                sql += f" AND o.id IN (SELECT oyun_id FROM oyun_temalar WHERE tema_id IN ({placeholders}))"
                params.extend(theme_ids)
        
        # Tür filtresi (Genre)
        if filters['detected_genres']:
            genre_ids = []
            for genre in filters['detected_genres']:
                # MOBA ve Battle Royale gibi özel durumlar hem tür hem mod olabilir
                # Bu yüzden is_moba gibi flagler yerine doğrudan tür tablosuna bakmak daha güvenli
                results = self.db_manager.execute_query("SELECT id FROM turler WHERE name = ?", (genre,))
                if results:
                    genre_ids.append(results[0]['id'])
            
            if genre_ids:
                placeholders = ','.join(['?' for _ in genre_ids])
                sql += f" AND o.id IN (SELECT oyun_id FROM oyun_turler WHERE tur_id IN ({placeholders}))"
                params.extend(genre_ids)

        # Battle Royale filtresi (Mod olarak da kontrol et)
        if 'Battle Royale' in filters['detected_modes']:
            sql += " AND o.is_battle_royale = 1"
        
        # Çok oyunculu filtresi
        if 'Multiplayer' in filters['detected_modes']:
            sql += " AND o.is_multiplayer = 1"
        
        # Tek oyunculu filtresi
        if 'Single player' in filters['detected_modes']:
            sql += " AND o.is_single_player = 1"
        
        # İşbirlikçi filtresi
        if 'Co-operative' in filters['detected_modes']:
            sql += " AND o.is_cooperative = 1"
        
        # Hariç tutulan modlar
        if 'Multiplayer' in filters['exclude_modes']:
            sql += " AND o.is_multiplayer = 0"
        
        if 'Single player' in filters['exclude_modes']:
            sql += " AND o.is_single_player = 0"
        
        # Perspektif filtresi
        if filters['detected_perspectives']:
            perspective_ids = []
            for perspective in filters['detected_perspectives']:
                results = self.db_manager.execute_query("SELECT id FROM perspektifler WHERE name = ?", (perspective,))
                if results:
                    perspective_ids.append(results[0]['id'])
            
            if perspective_ids:
                placeholders = ','.join(['?' for _ in perspective_ids])
                sql += f" AND o.id IN (SELECT oyun_id FROM oyun_perspektifler WHERE perspektif_id IN ({placeholders}))"
                params.extend(perspective_ids)
        
        # Puan filtresi
        if filters['min_rating']:
            sql += " AND o.total_rating >= ?"
            params.append(filters['min_rating'])
        
        # Sıralama
        sql += " ORDER BY o.total_rating DESC LIMIT 20"
        
        results = self.db_manager.execute_query(sql, tuple(params) if params else None)
        
        games = []
        for row in results:
            games.append({
                'id': row['id'],
                'name': row['name'],
                'summary': row['summary'],
                'storyline': row['storyline'],
                'rating': row['total_rating'],
                'similarity': 0.5  # Varsayılan benzerlik skoru
            })
        
        return games
    
    def recommend_games(self, user_query: str) -> Dict[str, Any]:
        """Kullanıcı sorgusuna göre oyun önerir"""
        start_time = time.time()
        logger.info(f"Öneri isteği: '{user_query}'")
        
        try:
            # Akıllı filtreleme yap
            filters = self.filter_system.detect_filters(user_query)
            logger.info(f"Tespit edilen filtreler: {filters['logic']}")
            
            # Anlamsal arama yap
            semantic_results = self.vector_db.semantic_search(user_query, n_results=50)
            
            # Sonuçları filtrele
            filtered_semantic = self.apply_filters_to_results(semantic_results, filters)
            
            # Akıllı etiketlere göre ara
            intelligent_results = self.get_games_by_intelligent_tags(filters)
            
            # İki sonuç setini birleştir
            all_results = filtered_semantic + intelligent_results
            
            # Aynı oyunları tekrar etmemek için ID'ye göre filtrele
            seen_ids = set()
            unique_results = []
            for game in all_results:
                if game['id'] not in seen_ids:
                    seen_ids.add(game['id'])
                    unique_results.append(game)
            
            # Sonuçları benzerlik ve puana göre sırala
            unique_results.sort(key=lambda x: (x['similarity'], x['rating']), reverse=True)
            
            # Sonuçları formatla
            response = {
                'query': user_query,
                'detected_filters': {
                    'genres': filters['detected_genres'] if filters['detected_genres'] else None,
                    'themes': filters['detected_themes'] if filters['detected_themes'] else None,
                    'modes': filters['detected_modes'] if filters['detected_modes'] else None,
                    'perspectives': filters['detected_perspectives'] if filters['detected_perspectives'] else None,
                    'exclude_modes': filters['exclude_modes'] if filters['exclude_modes'] else None,
                    'min_rating': filters['min_rating'],
                    'logic': filters['logic']
                },
                'recommendations': []
            }
            
            for i, game in enumerate(unique_results[:10]):  # İlk 10 sonucu al
                response['recommendations'].append({
                    'rank': i + 1,
                    'id': int(game['id']),  # Ensure ID is integer
                    'name': game['name'],
                    'title': game['name'],  # Add title field for compatibility
                    'summary': game['summary'],
                    'storyline': game['storyline'],
                    'rating': game['rating'],
                    'genres': game.get('genres', ''),
                    'match_score': round(game['similarity'] * 100, 1),
                    'similarity_score': game['similarity']  # Add similarity_score field
                })
            
            processing_time = time.time() - start_time
            logger.info(f"Öneri tamamlandı: {len(response['recommendations'])} sonuç, {processing_time:.2f}s")
            
            return response
            
        except Exception as e:
            logger.error(f"Öneri hatası: {e}")
            return {
                'query': user_query,
                'error': str(e),
                'recommendations': []
            }
    
    def close(self):
        """Bağlantıları kapatır"""
        try:
            self.db_manager.close()
            logger.info("Bağlantılar kapatıldı")
        except Exception as e:
            logger.error(f"Bağlantılar kapatılırken hata: {e}")

def run_test_queries(advisor: SmartGameAdvisor):
    """Test sorgularını çalıştırır"""
    test_queries = [
        "aksiyon oyunu",
        "fantastik rpg",
        "çok oyunculu strateji",
        "tek oyunculu macera",
        "bilim kurgu shooter",
        "çocuklar için oyun",
        "yüksek puanlı survival",
        "battle royale",
        "moba oyunu",
        "birinci şahıs korku"
    ]
    
    print("\n" + "="*60)
    print("TEST SORGULARI")
    print("="*60)
    
    for query in test_queries:
        print(f"\n[Sorgu] '{query}'")
        print("-" * 40)
        
        result = advisor.recommend_games(query)
        
        if 'error' in result:
            print(f"Hata: {result['error']}")
            continue
        
        print(f"Tespit edilen filtreler: {', '.join(result['detected_filters']['logic'])}")
        
        for i, rec in enumerate(result['recommendations'][:3], 1):
            print(f"{i}. {rec['name']} (Eşleşme: {rec['match_score']}%, Puan: {rec['rating']})")
            if rec['genres']:
                print(f"   Türler: {rec['genres']}")
            summary = rec['summary'][:100] + "..." if len(rec['summary']) > 100 else rec['summary']
            print(f"   Özet: {summary}")

def main():
    """Ana fonksiyon"""
    print("Mod 1: Akıllı Oyun Danışmanı - Optimize Edilmiş Sürüm")
    print("=" * 60)
    
    # Bağımlılıkları kontrol et
    if not check_dependencies():
        return
    
    try:
        # Danışmanı başlat
        advisor = SmartGameAdvisor()
        
        # Test sorgularını çalıştır
        run_test_queries(advisor)
        
        # Interactive mod
        print("\n" + "="*60)
        print("INTERAKTİF MOD")
        print("="*60)
        print("Çıkmak için 'exit' yazabilirsiniz.")
        
        while True:
            try:
                query = input("\n>> Ne tür bir oyun arıyorsunuz? ").strip()
                if query.lower() == 'exit':
                    print("Görüşmek üzere!")
                    break
                if not query:
                    continue
                
                print("\n" + "="*50)
                result = advisor.recommend_games(query)
                
                if 'error' in result:
                    print(f"Hata: {result['error']}")
                    continue
                
                if not result['recommendations']:
                    print("Bu sorgu için uygun bir oyun bulunamadı.")
                else:
                    print(f"\n{len(result['recommendations'])} oyun bulundu:")
                    
                    if result['detected_filters']['logic']:
                        print(f"Tespit edilen filtreler: {', '.join(result['detected_filters']['logic'])}")
                    
                    for i, rec in enumerate(result['recommendations'], 1):
                        print(f"\n{i}. {rec['name']} (Eşleşme: {rec['match_score']}%, Puan: {rec['rating']})")
                        if rec['genres']:
                            print(f"   Türler: {rec['genres']}")
                        if rec['summary']:
                            summary = rec['summary'][:150] + "..." if len(rec['summary']) > 150 else rec['summary']
                            print(f"   Özet: {summary}")
                
                print("="*50)
                
            except KeyboardInterrupt:
                print("\nÇıkış yapılıyor...")
                break
            except Exception as e:
                logger.error(f"Interactive mod hatası: {e}")
                print(f"Bir hata oluştu: {e}")
        
        # Bağlantıları kapat
        advisor.close()
        
    except Exception as e:
        logger.error(f"Ana program hatası: {e}")
        print(f"Program başlatılırken hata: {e}")

if __name__ == "__main__":
    main()