"""
Mod 1: Akıllı Oyun Danışmanı (The Analyst)
=========================================
Kullanıcının isteklerine göre en uygun oyunları öneren sistem.
"""

import re
import sqlite3
import os
import json
from typing import List, Dict, Any, Tuple

# ... imports ... (chromadb etc check remains same)
try:
    import chromadb
    from sentence_transformers import SentenceTransformer
    print("[OK] Gerekli kütüphaneler yüklü")
except ImportError as e:
    print(f"[HATA] Gerekli kütüphane eksik: {e}")
    print("Lütfen önce setup_chroma_db.py scriptini çalıştırın")
    exit(1)

# Veritabanı yolları
SQLITE_DB_PATH = 'data/database/game_assistant.db'
CHROMA_DB_PATH = 'data/database/chroma_db'

class SmartGameAdvisor:
    def __init__(self):
        """Akıllı oyun danışmanını başlatır"""
        # Chroma istemcisini bağla
        self.chroma_client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
        
        # Koleksiyonları al
        self.games_collection = self.chroma_client.get_collection("games")
        
        # Sentence transformer modeli
        self.model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        
        # SQLite bağlantısı
        self.conn = sqlite3.connect(SQLITE_DB_PATH)
        self.conn.row_factory = sqlite3.Row  # Sonuçları sözlük olarak almak için
        
        print("[OK] Akıllı Oyun Danışmanı başlatıldı")
    
    def get_game_details(self, game_id: str) -> Dict[str, Any]:
        """Belirli bir oyunun detaylarını SQLite'dan çeker"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT o.id, o.name, o.summary, o.storyline, o.total_rating,
                   GROUP_CONCAT(t.name, ', ') as genres
            FROM oyunlar o
            LEFT JOIN oyun_turler ot ON o.id = ot.oyun_id
            LEFT JOIN turler t ON ot.tur_id = t.id
            WHERE o.id = ?
            GROUP BY o.id
        ''', (game_id,))
        
        result = cursor.fetchone()
        if result:
            return dict(result)
        return {}
    
    def get_games_by_genre(self, genre: str) -> List[Dict[str, Any]]:
        """Belirli bir türe sahip oyunları çeker"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT DISTINCT o.id, o.name, o.summary, o.storyline, o.total_rating
            FROM oyunlar o
            JOIN oyun_turler ot ON o.id = ot.oyun_id
            JOIN turler t ON ot.tur_id = t.id
            WHERE t.name LIKE ?
            ORDER BY o.total_rating DESC
            LIMIT 20
        ''', (f"%{genre}%",))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def semantic_search(self, query: str, n_results: int = 10) -> List[Dict[str, Any]]:
        """Anlamsal arama yapar"""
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
            
            # Benzerlik skorunu hesapla (düşük mesafe = yüksek benzerlik)
            # Cosine distance 0-2 aralığında, 0 en benzer, 2 en benzemez
            # Bunu 0-1 aralığına normalize et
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
    
    def extract_rating_filter(self, query: str) -> Tuple[float, float]:
        """
        Sorgudaki puan filtrelerini regex ile çıkarır.
        Örnekler: "70 üzeri", "rating > 80", "50 den küçük"
        Dönüş: (min_rating, max_rating) - Değer yoksa None
        """
        query_lower = query.lower()
        min_rating = None
        max_rating = None

        # Sayı bulma regex'i (0-100 arası)
        # Sadece sayı değil, bağlamına bakacağız.

        # 1. "X üzeri", "X den büyük", "X ten yüksek", "> X", "X+"
        greater_patterns = [
            r'(\d+)\s*(?:üzeri|uzeri|üstü|ustu|den büyük|den buyuk|ten yüksek|ten yuksek)',
            r'(?:rating|puan|skor)\s*>\s*(\d+)',
            r'(\d+)\s*\+'
        ]

        for pattern in greater_patterns:
            match = re.search(pattern, query_lower)
            if match:
                try:
                    val = float(match.group(1))
                    if 0 <= val <= 100:
                        min_rating = val
                        break # İlk bulunanı al
                except:
                    pass
        
        # 2. "X altı", "X den küçük", "X ten düşük", "< X"
        less_patterns = [
            r'(\d+)\s*(?:altı|alti|den küçük|den kucuk|ten düşük|ten dusuk)',
            r'(?:rating|puan|skor)\s*<\s*(\d+)'
        ]

        for pattern in less_patterns:
            match = re.search(pattern, query_lower)
            if match:
                try:
                    val = float(match.group(1))
                    if 0 <= val <= 100:
                        max_rating = val
                        break
                except:
                    pass
        
        # 3. "X puan", "rating X" (Genelde "en az X" manasına gelir ama "civarında" da olabilir.
        # Biz şimdilik "en az X" varsayalım, eğer yukarıdakiler bulunamadıysa.)
        if min_rating is None and max_rating is None:
            simple_patterns = [
                r'(?:rating|puan|skor)\s*(\d+)',
                r'(\d+)\s*(?:puan|rating|skor)'
            ]
            for pattern in simple_patterns:
                match = re.search(pattern, query_lower)
                if match:
                    try:
                        val = float(match.group(1))
                        # 10'dan küçük sayılar genelde "top 10" vs olabilir, rating olmayabilir.
                        # Rating genelde 10-100 arası ifade edilir bu sistemde.
                        if 10 <= val <= 100:
                            min_rating = val
                            break
                    except:
                        pass

        return min_rating, max_rating

    def smart_filter_detection(self, query: str) -> Dict[str, Any]:
        """
        Kullanıcı sorgusundan filtreleme niyetini çıkarır
        Veritabanındaki mevcut özelliklere göre filtreleme yapar
        """
        query_lower = query.lower()
        cursor = self.conn.cursor()
        
        # Mevcut veritabanı özelliklerini al
        try:
            cursor.execute("SELECT name FROM turler")
            available_genres = [row[0] for row in cursor.fetchall()]
        except:
            available_genres = []
        
        try:
            cursor.execute("SELECT name FROM temalar")
            available_themes = [row[0] for row in cursor.fetchall()]
        except:
            available_themes = []
        
        try:
            cursor.execute("SELECT name FROM oyun_modlari")
            available_modes = [row[0] for row in cursor.fetchall()]
        except:
            available_modes = []
        
        try:
            cursor.execute("SELECT name FROM perspektifler")
            available_perspectives = [row[0] for row in cursor.fetchall()]
        except:
            available_perspectives = []
        
        # Filtreleme sonuçları
        filters = {
            'detected_genres': [],
            'detected_themes': [],
            'detected_modes': [],
            'detected_perspectives': [],
            'min_rating': None,
            'max_rating': None,  # EKLENDİ
            'exclude_modes': [],
            'logic': []
        }

        # --- Regex ile Puan Filtresi ---
        min_r, max_r = self.extract_rating_filter(query)
        if min_r is not None:
            filters['min_rating'] = min_r
            filters['logic'].append(f'Puan filtresi tespit edildi: En az {min_r}')
        if max_r is not None:
            filters['max_rating'] = max_r
            filters['logic'].append(f'Puan filtresi tespit edildi: En çok {max_r}')
        
        # Battle Royale özel durumu
        if 'battle royale' in query_lower:
            # Battle Royale bir mod olarak mevcut
            if 'Battle Royale' in available_modes:
                filters['detected_modes'].append('Battle Royale')
                filters['logic'].append('Battle Royale modu isteniyor')
            else:
                filters['logic'].append('Battle Royale modu bulunamadı')
        
        # MOBA özel durumu
        if 'moba' in query_lower:
            # MOBA bir tür olarak mevcut
            if 'MOBA' in available_genres:
                filters['detected_genres'].append('MOBA')
                filters['logic'].append('MOBA türü isteniyor')
            else:
                filters['logic'].append('MOBA türü bulunamadı')
        
        # Genel tür filtrelemesi
        genre_keywords = {
            'aksiyon': 'Action',
            'action': 'Action',
            'rpg': 'Role-playing (RPG)',
            'rol yapma': 'Role-playing (RPG)',
            'macera': 'Adventure',
            'adventure': 'Adventure',
            'strateji': 'Strategy',
            'strategy': 'Strategy',
            'yarış': 'Racing',
            'racing': 'Racing',
            'korku': 'Horror',
            'horror': 'Horror',
            'fps': 'Shooter',
            'shooter': 'Shooter',
            'bilgisayar stratejisi': 'Real Time Strategy (RTS)',
            'rts': 'Real Time Strategy (RTS)',
            'savaş': 'Tactical',
            'tactical': 'Tactical',
            'hayatta kalma': 'Survival',
            'survival': 'Survival',
            'fantastik': 'Fantasy',
            'fantasy': 'Fantasy',
            'bilim kurgu': 'Science fiction',
            'sci-fi': 'Science fiction',
            'bilim kurgu': 'Science fiction',
            'gizem': 'Mystery',
            'mystery': 'Mystery',
            'parti': 'Party',
            'party': 'Party',
            'eğitici': 'Educational',
            'educational': 'Educational',
            'çocuk': 'Kids',
            'kids': 'Kids',
            'açık dünya': 'Open world',
            'open world': 'Open world',
            'savaş': 'Warfare',
            'warfare': 'Warfare',
            'gizlilik': 'Stealth',
            'stealth': 'Stealth',
            'komedi': 'Comedy',
            'comedy': 'Comedy',
            'dram': 'Drama',
            'drama': 'Drama',
            'iş': 'Business',
            'business': 'Business',
            'gerilim': 'Thriller',
            'thriller': 'Thriller',
            'hayatta kalma': 'Survival',
            'survival': 'Survival',
            'tarih': 'Historical',
            'historical': 'Historical',
            'bilgi kurgu': 'Non-fiction',
            'non-fiction': 'Non-fiction',
            'kum': 'Sandbox',
            'sandbox': 'Sandbox',
            '4x': '4X (explore, expand, exploit, and exterminate)',
            'romantik': 'Romance',
            'romance': 'Romance',
            'görsel roman': 'Visual Novel',
            'visual novel': 'Visual Novel',
            'kart': 'Card & Board Game',
            'card': 'Card & Board Game',
            'bilmece': 'Quiz/Trivia',
            'quiz': 'Quiz/Trivia',
            'müzik': 'Music',
            'music': 'Music',
            'platform': 'Platform',
            'bulmaca': 'Puzzle',
            'puzzle': 'Puzzle',
            'simülatör': 'Simulator',
            'simulator': 'Simulator',
            'spor': 'Sport',
            'sport': 'Sport',
            'dövüş': 'Fighting',
            'fighting': 'Fighting',
            'nişan': 'Point-and-click',
            'point-and-click': 'Point-and-click',
            'bağımsız': 'Indie',
            'indie': 'Indie',
            'arcade': 'Arcade',
            'vur ve kes': "Hack and slash/Beat 'em up",
            'hack and slash': "Hack and slash/Beat 'em up",
            'beat em up': "Hack and slash/Beat 'em up",
            'sıra tabanlı strateji': 'Turn-based strategy (TBS)',
            'turn-based': 'Turn-based strategy (TBS)',
            'tbs': 'Turn-based strategy (TBS)'
        }
        
        # Tema anahtar kelimeleri
        theme_keywords = {
            'fantastik': 'Fantasy',
            'fantasy': 'Fantasy',
            'bilim kurgu': 'Science fiction',
            'sci-fi': 'Science fiction',
            'korku': 'Horror',
            'horror': 'Horror',
            'askeri': 'Warfare',
            'military': 'Warfare',
            'tarih': 'Historical',
            'historical': 'Historical'
        }
        
        # Anahtar kelimelere göre temaları bul
        for keyword, theme in theme_keywords.items():
            if keyword in query_lower and theme in available_themes:
                if theme not in filters['detected_themes']:
                    filters['detected_themes'].append(theme)
                    filters['logic'].append(f'{theme} teması tespit edildi')
        
        # Anahtar kelimelere göre türleri bul
        for keyword, genre in genre_keywords.items():
            if keyword in query_lower and genre in available_genres:
                if genre not in filters['detected_genres']:
                    filters['detected_genres'].append(genre)
                    filters['logic'].append(f'{genre} türü tespit edildi')
        
        # Mod filtrelemesi
        mode_keywords = {
            'tek oyunculu': 'Single player',
            'single player': 'Single player',
            'tek başına': 'Single player',
            'çok oyunculu': 'Multiplayer',
            'multiplayer': 'Multiplayer',
            'çoklu': 'Multiplayer',
            'işbirlikçi': 'Co-operative',
            'cooperative': 'Co-operative',
            'co-op': 'Co-operative',
            'bölünmüş ekran': 'Split screen',
            'split screen': 'Split screen',
            'mmorpg': 'Massively Multiplayer Online (MMO)',
            'mmo': 'Massively Multiplayer Online (MMO)',
            'çevrimiçi çok oyunculu': 'Massively Multiplayer Online (MMO)',
            'online': 'Massively Multiplayer Online (MMO)'
        }
        
        # Anahtar kelimelere göre modları bul
        for keyword, mode in mode_keywords.items():
            if keyword in query_lower and mode in available_modes:
                if mode not in filters['detected_modes']:
                    filters['detected_modes'].append(mode)
                    filters['logic'].append(f'{mode} modu tespit edildi')
        
        # Hariç tutma filtreleri
        if 'tek oyunculu olmasın' in query_lower or 'single player değil' in query_lower:
            if 'Single player' in available_modes:
                filters['exclude_modes'].append('Single player')
                filters['logic'].append('Tek oyunculu modu hariç tutuluyor')
        
        if 'çok oyunculu olmasın' in query_lower or 'multiplayer değil' in query_lower:
            if 'Multiplayer' in available_modes:
                filters['exclude_modes'].append('Multiplayer')
                filters['logic'].append('Çok oyunculu modu hariç tutuluyor')
        
        # Manuel kelime bazlı puan filtreleri (Regex bulamazsa veya destek için)
        if filters['min_rating'] is None:
            if 'çocuk' in query_lower or 'cocuk' in query_lower:
                filters['min_rating'] = 70
                filters['logic'].append('Çocuklar için yüksek puan filtresi (min: 70)')
            
            if 'yüksek puanlı' in query_lower or 'en iyi' in query_lower:
                filters['min_rating'] = 80
                filters['logic'].append('Yüksek puan filtresi (min: 80)')
        
        # Perspektif filtrelemesi
        perspective_keywords = {
            'third person': 'Third person',
            'üçüncü şahıs': 'Third person',
            '3rd person': 'Third person',
            'first person': 'First person',
            'birinci şahıs': 'First person',
            '1st person': 'First person',
            'isometric': 'Bird view / Isometric',
            'izometrik': 'Bird view / Isometric',
            'bird view': 'Bird view / Isometric',
            'kuş bakışı': 'Bird view / Isometric',
            'side view': 'Side view',
            'yan görünüm': 'Side view',
            '2d': 'Side view',
            'top down': 'Bird view / Isometric',  # Top Down mevcut değil, en yakın alternatif
            'yukarıdan aşağı': 'Bird view / Isometric'  # Yukarıdan aşağı mevcut değil, en yakın alternatif
        }
        
        # Anahtar kelimelere göre perspektifleri bul
        for keyword, perspective in perspective_keywords.items():
            if keyword in query_lower and perspective in available_perspectives:
                if perspective not in filters['detected_perspectives']:
                    filters['detected_perspectives'].append(perspective)
                    filters['logic'].append(f'{perspective} perspektifi tespit edildi')
        
        return filters
    
    def recommend_games(self, user_query: str) -> Dict[str, Any]:
        """
        Kullanıcı sorgusuna göre oyun önerir
        """
        print(f"[SORGU] '{user_query}'")
        
        # Akıllı filtreleme yap
        filters = self.smart_filter_detection(user_query)
        
        # Önce akıllı etiketlere göre arama yap
        intelligent_results = self.get_games_by_intelligent_tags(user_query, filters)
        
        # Sonra hibrit arama yap
        hybrid_results = self.hybrid_search_with_filters(user_query, filters)
        
        # İki sonuç setini birleştir
        all_results = intelligent_results + hybrid_results
        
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
                'max_rating': filters.get('max_rating'),  # EKLENDİ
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
        
        return response
    
    def hybrid_search_with_filters(self, query: str, filters: Dict[str, Any], 
                                  max_results: int = 10) -> List[Dict[str, Any]]:
        """
        Hibrit arama: Anlamsal arama + akıllı filtreleme
        """
        # 1. Anlamsal arama yap
        semantic_results = self.semantic_search(query, n_results=50)
        
        # 2. Sonuçları filtrele
        filtered_results = []
        
        for game in semantic_results:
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
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT t.name
                    FROM temalar t
                    JOIN oyun_temalar ot ON t.id = ot.tema_id
                    WHERE ot.oyun_id = ?
                ''', (game['id'],))
                game_themes = [row[0] for row in cursor.fetchall()]
                
                if not any(theme in game_themes for theme in filters['detected_themes']):
                    continue
            
            # Mod filtresi
            if filters['detected_modes']:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT m.name
                    FROM oyun_modlari m
                    JOIN oyun_modlar om ON m.id = om.mod_id
                    WHERE om.oyun_id = ?
                ''', (game['id'],))
                game_modes = [row[0] for row in cursor.fetchall()]
                
                if not any(mode in game_modes for mode in filters['detected_modes']):
                    continue
            
            # Hariç tutulan modlar
            if filters['exclude_modes']:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT m.name
                    FROM oyun_modlari m
                    JOIN oyun_modlar om ON m.id = om.mod_id
                    WHERE om.oyun_id = ?
                ''', (game['id'],))
                game_modes = [row[0] for row in cursor.fetchall()]
                
                if any(mode in game_modes for mode in filters['exclude_modes']):
                    continue
            
            # Perspektif filtresi
            if filters['detected_perspectives']:
                cursor = self.conn.cursor()
                cursor.execute('''
                    SELECT p.name
                    FROM perspektifler p
                    JOIN oyun_perspektifler op ON p.id = op.perspektif_id
                    WHERE op.oyun_id = ?
                ''', (game['id'],))
                game_perspectives = [row[0] for row in cursor.fetchall()]
                
                if not any(perspective in game_perspectives for perspective in filters['detected_perspectives']):
                    continue
            
            # Puan filtresi - MIN ve MAX EKLENDİ
            rating = game_details.get('total_rating', 0)
            if rating is None: rating = 0 # Handle NoneType
            
            if filters['min_rating'] and rating < filters['min_rating']:
                continue
            if filters.get('max_rating') and rating > filters['max_rating']:
                continue
            
            # Filtrelenmiş sonuca ekle
            filtered_result = {
                'id': game['id'],
                'name': game['name'],
                'summary': game['summary'],
                'storyline': game['storyline'],
                'rating': rating,
                'genres': game_details.get('genres', ''),
                'similarity': game['similarity']
            }
            filtered_results.append(filtered_result)
        
        # 3. Sonuçları benzerlik ve puana göre sırala
        filtered_results.sort(key=lambda x: (x['similarity'], x['rating']), reverse=True)
        
        return filtered_results[:max_results]
    
    def get_games_by_intelligent_tags(self, query: str, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Akıllı etiketlere göre oyunları bulur
        """
        cursor = self.conn.cursor()
        
        # SQL sorgusunu oluştur
        sql = "SELECT DISTINCT o.id, o.name, o.summary, o.storyline, o.total_rating FROM oyunlar o WHERE 1=1"
        params = []
        
        # Tema filtresi - EKLENDİ
        if filters['detected_themes']:
            # Tema filtresi için JOIN kullan
            theme_ids = []
            for theme in filters['detected_themes']:
                cursor.execute("SELECT id FROM temalar WHERE name = ?", (theme,))
                result = cursor.fetchone()
                if result:
                    theme_ids.append(result[0])
            
            if theme_ids:
                placeholders = ','.join(['?' for _ in theme_ids])
                sql += f" AND o.id IN (SELECT oyun_id FROM oyun_temalar WHERE tema_id IN ({placeholders}))"
                params.extend(theme_ids)
        
        # Battle Royale filtresi
        if 'Battle Royale' in filters['detected_modes']:
            sql += " AND o.is_battle_royale = 1"
        
        # MOBA filtresi
        if 'MOBA' in filters['detected_genres']:
            sql += " AND o.is_moba = 1"
        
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
            # Perspektif filtresi için JOIN kullan
            perspective_ids = []
            for perspective in filters['detected_perspectives']:
                cursor.execute("SELECT id FROM perspektifler WHERE name = ?", (perspective,))
                result = cursor.fetchone()
                if result:
                    perspective_ids.append(result[0])
            
            if perspective_ids:
                placeholders = ','.join(['?' for _ in perspective_ids])
                sql += f" AND o.id IN (SELECT oyun_id FROM oyun_perspektifler WHERE perspektif_id IN ({placeholders}))"
                params.extend(perspective_ids)
        
        # Puan filtresi - MIN ve MAX düzeltildi
        if filters['min_rating']:
            sql += " AND o.total_rating >= ?"
            params.append(filters['min_rating'])
        
        if filters.get('max_rating'):
            sql += " AND o.total_rating <= ?"
            params.append(filters['max_rating'])
        
        # Sıralama
        sql += " ORDER BY o.total_rating DESC LIMIT 20"
        
        cursor.execute(sql, params)
        games = []
        
        for row in cursor.fetchall():
            games.append({
                'id': row[0],
                'name': row[1],
                'summary': row[2],
                'storyline': row[3],
                'rating': row[4],
                'similarity': 0.5  # Varsayılan benzerlik skoru
            })
        
        return games
    
    def close(self):
        """Veritabanı bağlantısını kapatır"""
        self.conn.close()

def main():
    """Ana fonksiyon"""
    # Interactive modda danışmanı başlat
    advisor = SmartGameAdvisor()
    
    print("\n************************************************************")
    print("**** Akıllı Oyun Danışmanına Hoş Geldiniz! ****")
    print("**** Çıkmak için 'exit' yazabilirsiniz. ****")
    print("************************************************************\n")

    while True:
        try:
            query = input(">> Ne tür bir oyun arıyorsunuz? ")
            if query.lower() == 'exit':
                print("Görüşmek üzere!")
                break
            if not query:
                continue
            
            print("\n============================================================")
            print(f"[Sorgu] '{query}'")
            
            recommendations = advisor.recommend_games(query)
            
            if not recommendations:
                print("Bu sorgu için uygun bir oyun bulunamadı.")
            else:
                print("\nÖneriler:")
                for i, rec in enumerate(recommendations, 1):
                    print(f"\n{i}. {rec['name']} (Eşleşme: {rec.get('match_score', 0):.1f}%, Puan: {rec.get('final_score', rec.get('rating', 0))})")
                    if 'genres' in rec and rec['genres']:
                        print(f"   Türler: {', '.join(rec['genres'])}")
                    if 'summary' in rec and rec['summary']:
                        # Özeti 150 karakterle sınırla
                        summary = rec['summary']
                        if len(summary) > 150:
                            summary = summary[:147] + "..."
                        print(f"   Özet: {summary}")
            print("============================================================\n")

        except KeyboardInterrupt:
            print("\nÇıkış yapılıyor...")
            break
        except Exception as e:
            print(f"[HATA] Beklenmedik bir hata oluştu: {e}")

if __name__ == "__main__":
    main()
