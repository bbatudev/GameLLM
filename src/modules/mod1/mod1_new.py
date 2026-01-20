"""
Mod 1: Akıllı Oyun Danışmanı (The Analyst) - Konsolide Sürüm
============================================================
Kullanıcının isteklerine göre en uygun oyunları öneren, tüm özellikleri içeren tek dosya.

Özellikler:
- İnteraktif renkli arayüz
- Regex tabanlı gelişmiş puan filtreleme (>80, 70 altı vb.)
- Chroma DB vektör araması
- SQLite tabanlı akıllı filtreleme (Tür, Tema, Mod, Perspektif)
"""

import sqlite3
import os
import json
import logging
import time
import sys
import re
from typing import List, Dict, Any, Tuple, Optional
import locale
from functools import lru_cache

# Renkli çıktı için ANSI kodları
class Colors:
    RESET = '\033[0m'
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'

# Loglama ayarları
log_file = 'docs/mod1_new.log'
# Klasör yoksa oluştur
os.makedirs(os.path.dirname(log_file), exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Veritabanı yolları - script'in bulunduğu klasöre göre çözümle
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR)))
SQLITE_DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'database', 'game_assistant.db')
CHROMA_DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'database', 'chroma_db')

# Gerekli kütüphanelerin kontrolü
def check_dependencies():
    missing_deps = []
    try:
        import chromadb
    except ImportError:
        missing_deps.append("chromadb")
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        missing_deps.append("sentence-transformers")
    
    if missing_deps:
        logger.error(f"Eksik kütüphaneler: {', '.join(missing_deps)}")
        logger.error(f"pip install {' '.join(missing_deps)}")
        return False
    return True

class DatabaseManager:
    """Veritabanı işlemlerini yönetir"""
    
    def __init__(self):
        self.conn = None
        self._connect()
    
    def _connect(self):
        try:
            if not os.path.exists(SQLITE_DB_PATH):
                raise FileNotFoundError(f"Veritabanı bulunamadı: {SQLITE_DB_PATH}")
            self.conn = sqlite3.connect(SQLITE_DB_PATH, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            logger.info("SQLite bağlantısı başarılı")
        except Exception as e:
            logger.error(f"SQLite bağlantı hatası: {e}")
            raise
    
    def execute_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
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
            return []
    
    def get_available_filters(self) -> Dict[str, List[str]]:
        filters = {'genres': [], 'themes': [], 'modes': [], 'perspectives': []}
        try:
            filters['genres'] = [g['name'] for g in self.execute_query("SELECT name FROM turler ORDER BY name")]
            filters['themes'] = [t['name'] for t in self.execute_query("SELECT name FROM temalar ORDER BY name")]
            filters['modes'] = [m['name'] for m in self.execute_query("SELECT name FROM oyun_modlari ORDER BY name")]
            filters['perspectives'] = [p['name'] for p in self.execute_query("SELECT name FROM perspektifler ORDER BY name")]
        except Exception as e:
            logger.error(f"Filtreler alınırken hata: {e}")
        return filters
    
    def close(self):
        if self.conn:
            self.conn.close()

import locale

# Path Fix for Direct Execution
if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
    if project_root not in sys.path:
        sys.path.append(project_root)

from src.modules.db.vector_db_manager import VectorDatabase
from .config import CHARACTER_ALIASES

class SmartFilterSystem:
    """Akıllı filtreleme sistemini yönetir"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.available_filters = db_manager.get_available_filters()
        
        # Anahtar kelime tanımları (kısaltılmış liste, gerekirse genişletilebilir)
        self.genre_keywords = {
            'aksiyon': 'Action', 'action': 'Action', 'rpg': 'Role-playing (RPG)', 
            'macera': 'Adventure', 'strateji': 'Strategy', 'yarış': 'Racing', 
            'korku': 'Horror', 'fps': 'Shooter', 'simülasyon': 'Simulator', 
            'spor': 'Sport', 'bulmaca': 'Puzzle'
        }
        self.theme_keywords = {
            'fantastik': 'Fantasy', 'bilim kurgu': 'Science fiction', 'sci-fi': 'Science fiction',
            'tarih': 'Historical', 'savaş': 'Warfare', 'aksiyon': 'Action', 'macera': 'Adventure',
            'korku': 'Horror', 'komedi': 'Comedy', 'hayatta kalma': 'Survival'
        }
        self.mode_keywords = {
            'tek oyunculu': 'Single player', 'çok oyunculu': 'Multiplayer',
            'co-op': 'Co-operative', 'mmo': 'Massively Multiplayer Online (MMO)',
            'massively multiplayer': 'Massively Multiplayer Online (MMO)'
        }
        self.perspective_keywords = {
            'fps': 'First person', 'tps': 'Third person', 'izometrik': 'Bird view / Isometric',
            '2d': 'Side view'
        }

    def extract_rating_filter(self, query: str) -> Tuple[float, float]:
        """Regex ile puan filtresi çıkarır - İyileştirilmiş versiyon"""
        query_lower = query.lower()
        min_rating = None
        max_rating = None

        # Türkçe karakterleri destekleyen regex pattern'ları
        TR_CHARS = r"[a-zA-ZçğıöşüÇĞİÖŞÜ']"
        
        # GREATER PATTERNS (YÜKSEKTEKİ SKOR - Min Rating)
        greater_patterns = [
            # "80 üzeri", "90 puanın üstünde", "80 üzerinde"
            rf'(\d+(?:\.\d{{1,2}})?)\s*(?:{TR_CHARS}{{0,20}})?\s*(?:üzeri|uzeri|üstü|ustu|üstünde|ustunde|üzerinde|uzerinde)',
            # "yüksek puanlı", "80+ puan"
            rf'(\d+(?:\.\d{{1,2}})?)\s*(?:{TR_CHARS}{{0,20}})?\s*(?:büyük|buyuk|yüksek|yuksek|fazla)',
            # "rating 80 >", "skor > 80", "puan bazında 85"
            r'(?:rating|puan|skor|score)\s*(?:>|büyük|bazında|uzerinde|üzerinde)\s*(\d+(?:\.\d{{1,2}})?)',
            # "80+" format
            r'(\d+(?:\.\d{{1,2}})?)\s*\+(?:\s*puan)?',
            # "minimum 75", "en az 70"
            r'(?:minimum|minumum|en\s+az|en\s+yüksek)\s+(\d+(?:\.\d{{1,2}})?)'
        ]
        
        for pattern in greater_patterns:
            matches = re.finditer(pattern, query_lower, re.IGNORECASE)
            for match in matches:
                val_str = None
                # Tüm capture group'ları kontrol et
                for g in match.groups():
                    if g and (g.replace('.','',1).replace(',','',1).isdigit()):
                        val_str = g
                        break
                
                if val_str:
                    try:
                        val = float(val_str.replace(',', '.'))
                        if 0 <= val <= 100: 
                            min_rating = val
                            break
                    except: 
                        pass
            if min_rating: 
                break

        # LESS PATTERNS (DÜŞÜK SKOR - Max Rating)
        less_patterns = [
            # "60 puanının altındaki", "50 altı", "düşük puanlı"
            rf'(\d+(?:\.\d{{1,2}})?)\s*(?:{TR_CHARS}{{0,20}})?\s*(?:altı|alti|altında|altinda|altındaki|altindaki|altında)',
            # "düşük puanlı", "60 az", "kötü puanlı"
            rf'(\d+(?:\.\d{{1,2}})?)\s*(?:{TR_CHARS}{{0,20}})?\s*(?:düşük|dusuk|küçük|kucuk|az|kötü|kotu)',
            # "rating < 60", "puan < 70"
            r'(?:rating|puan|skor|score)\s*<\s*(\d+(?:\.\d{{1,2}})?)',
            # "60 - altı" format
            r'(\d+(?:\.\d{{1,2}})?)\s*-\s*(?:altı|alti)',
            # "maksimum 70", "en fazla 80"
            r'(?:maksimum|maksumum|en\s+fazla|en\s+düşük)\s+(\d+(?:\.\d{{1,2}})?)'
        ]
        
        for pattern in less_patterns:
            matches = re.finditer(pattern, query_lower, re.IGNORECASE)
            for match in matches:
                val_str = None
                for g in match.groups():
                    if g and (g.replace('.','',1).replace(',','',1).isdigit()):
                        val_str = g
                        break
                
                if val_str:
                    try:
                        val = float(val_str.replace(',', '.'))
                        if 0 <= val <= 100:
                            max_rating = val
                            break
                    except: 
                        pass
            if max_rating: 
                break
        
        # RANGE PATTERN (ARALIK: X ile Y arası)
        range_patterns = [
            r'(\d+(?:\.\d{{1,2}})?)\s*(?:ile|ve|-|to|dan|dan)\s*(\d+(?:\.\d{{1,2}})?)\s*(?:arası|arasinda|between|aras)',
            r'(\d+(?:\.\d{{1,2}})?)\s*(?:ile|ve)\s*(\d+(?:\.\d{{1,2}})?)\s*(?:puan|rating|skor)'
        ]
        
        for pattern in range_patterns:
            range_match = re.search(pattern, query_lower, re.IGNORECASE)
            if range_match:
                try:
                    val1_str = range_match.group(1)
                    val2_str = range_match.group(2)
                    min_val = float(val1_str.replace(',', '.'))
                    max_val = float(val2_str.replace(',', '.'))
                    if 0 <= min_val <= 100 and 0 <= max_val <= 100:
                        min_rating = min(min_val, max_val)
                        max_rating = max(min_val, max_val)
                        break
                except: 
                    pass
        
        return min_rating, max_rating

    def detect_filters(self, query: str) -> Dict[str, Any]:
        """Kullanıcı sorgusundan filtreleri çıkarır"""
        query_lower = query.lower()
        filters = {
            'detected_genres': [], 'detected_themes': [], 'detected_modes': [],
            'detected_perspectives': [], 'min_rating': None, 'max_rating': None,
            'exclude_modes': [], 'exclude_genres': [], 'exclude_themes': [], 'logic': []
        }
        
        # Puan Filtresi (Regex)
        min_r, max_r = self.extract_rating_filter(query)
        if min_r:
            filters['min_rating'] = min_r
            filters['logic'].append(f'Puan >= {min_r}')
        if max_r:
            filters['max_rating'] = max_r
            filters['logic'].append(f'Puan <= {max_r}')
        
        # Child Safety: Horror, Violence, Adult content exclusion for children queries
        if 'çocuk' in query_lower or 'cocuk' in query_lower or 'aile' in query_lower or 'çocuklara' in query_lower or 'çocuklara' in query_lower:
            # Korku teması hariç
            child_unsafe_themes = ['Horror', 'Thriller', 'Survival', 'Psychological Horror', 'Psychological horror']
            for theme in child_unsafe_themes:
                if theme in self.available_filters['themes']:
                    if theme not in filters['exclude_themes']:
                        filters['exclude_themes'].append(theme)
            
            # Şiddet içerikli türler hariç
            child_unsafe_genres = ['Horror']
            for genre in child_unsafe_genres:
                if genre in self.available_filters['genres']:
                    if genre not in filters['exclude_genres']:
                        filters['exclude_genres'].append(genre)
            
            # Çocuk güvenliği bayrağı
            filters['child_safe'] = True
            filters['logic'].append('Çocuk güvenliği: Horror/Thriller/Psychological HARİÇ')
            
            # Manuel Puan Anahtar Kelimeleri (Yedek)
            if not filters.get('min_rating'):
                filters['min_rating'] = 70
                filters['logic'].append('Çocuklar için min puan: 70')
        elif 'yüksek puan' in query_lower:
            filters['min_rating'] = 80
            filters['logic'].append('Yüksek puan min 80')

        # Özel Durumlar - Battle Royale ve MOBA için hem türlerde hem modlarda ara
        if 'battle royale' in query_lower:
            # Önce modlarda ara
            if 'Battle Royale' in self.available_filters['modes']:
                filters['detected_modes'].append('Battle Royale')
                filters['logic'].append('Battle Royale modu tespit edildi')
            # Sonra türlerde ara (varsa)
            if 'Battle Royale' in self.available_filters['genres']:
                filters['detected_genres'].append('Battle Royale')
                filters['logic'].append('Battle Royale türü tespit edildi')
        
        if 'moba' in query_lower:
            # Önce türlerde ara
            if 'MOBA' in self.available_filters['genres']:
                filters['detected_genres'].append('MOBA')
                filters['logic'].append('MOBA türü tespit edildi')
            # Sonra modlarda ara (varsa)
            if 'MOBA' in self.available_filters['modes']:
                filters['detected_modes'].append('MOBA')
                filters['logic'].append('MOBA modu tespit edildi')
        
        # Diğer Filtreler (Dictionary tabanlı)
        # Genre için negatif kontrolü ekliyoruz
        for kw, val in self.genre_keywords.items():
            if kw in query_lower and val in self.available_filters['genres']:
                # Negatiflik kontrolü: "aksiyon olmayan", "rpg hariç"
                neg_pattern = re.compile(rf'{kw}\s*(?:türünde)?\s*(?:olmayan|olmayacak|değil|degil|harici|hariç|haric|dışında|disinda)')
                # Önce negatif kontrolü yap
                if neg_pattern.search(query_lower):
                    if val not in filters['exclude_genres']:
                        filters['exclude_genres'].append(val)
                        filters['logic'].append(f'{val} türü HARİÇ tutuldu')
                else:
                    # Negatif değilse pozitif ekle
                    if val not in filters['detected_genres']:
                        filters['detected_genres'].append(val)
                        filters['logic'].append(f'{val} tespit edildi')

        # Temalar (Themes)
        for kw, val in self.theme_keywords.items():
            if kw in query_lower and val in self.available_filters['themes']:
                # Negatif kontrol
                neg_pattern = re.compile(rf'{kw}\s*(?:teması)?\s*(?:olmayan|olmayacak|içermeyen|icermeyen|değil|degil|harici|hariç|haric|dışında|disinda)')
                # Önce negatif kontrolü yap
                if neg_pattern.search(query_lower):
                    if val not in filters['exclude_themes']:
                        filters['exclude_themes'].append(val)
                        filters['logic'].append(f'{val} teması HARİÇ tutuldu')
                else:
                    # Negatif değilse pozitif ekle
                    if val not in filters['detected_themes']:
                        filters['detected_themes'].append(val)
                        filters['logic'].append(f'{val} tespit edildi')

        # Modlar ve Perspektifler (Negatiflik ihtiyacı az ama eklenebilir, şimdilik standart)
        for d, target_list, src_list in [
            (self.mode_keywords, filters['detected_modes'], self.available_filters['modes']),
            (self.perspective_keywords, filters['detected_perspectives'], self.available_filters['perspectives'])
        ]:
            for kw, val in d.items():
                if kw in query_lower and val in src_list and val not in target_list:
                    target_list.append(val)
                    filters['logic'].append(f'{val} tespit edildi')
        
        return filters

class SmartGameAdvisor:
    """Ana Danışman Sınıfı"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.vector_db = VectorDatabase()
        self.filter_system = SmartFilterSystem(self.db_manager)
    
    def close(self):
        self.db_manager.close()
    
    @lru_cache(maxsize=500)
    def get_game_details(self, game_id: str) -> Dict[str, Any]:
        query = '''
            SELECT o.id, o.name, o.summary, o.storyline, o.total_rating,
                   GROUP_CONCAT(DISTINCT t.name) as genres,
                   GROUP_CONCAT(DISTINCT tm.name) as themes,
                   GROUP_CONCAT(DISTINCT omd.name) as modes,
                   GROUP_CONCAT(DISTINCT p.name) as perspectives
            FROM oyunlar o
            LEFT JOIN oyun_turler ot ON o.id = ot.oyun_id
            LEFT JOIN turler t ON ot.tur_id = t.id
            LEFT JOIN oyun_temalar otm ON o.id = otm.oyun_id
            LEFT JOIN temalar tm ON otm.tema_id = tm.id
            LEFT JOIN oyun_modlar om ON o.id = om.oyun_id
            LEFT JOIN oyun_modlari omd ON om.mod_id = omd.id
            LEFT JOIN oyun_perspektifler op ON o.id = op.oyun_id
            LEFT JOIN perspektifler p ON op.perspektif_id = p.id
            WHERE o.id = ? GROUP BY o.id
        '''
        res = self.db_manager.execute_query(query, (game_id,))
        return res[0] if res else {}

    def apply_filters(self, games: List[Dict[str, Any]], filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Arama sonuçlarına (semantic search çıktısı) sonradan filtre uygular"""
        filtered = []
        for game in games:
            details = self.get_game_details(game['id'])
            if not details: continue
            
            # Puan Kontrolü
            rating = details.get('total_rating') or 0
            if filters['min_rating'] and rating < filters['min_rating']: continue
            if filters['max_rating'] and rating > filters['max_rating']: continue
            
            # Helper function: String içindeki virgülle ayrılmış değerleri kontrol et
            def contains_tag(tags_str: str, tag_list: List[str]) -> bool:
                """
                Virgülle ayrılmış tags içinde herhangi bir tag var mı kontrol et.
                Örnek: tags_str = "Action, Adventure, RPG"
                """
                if not tags_str or not tag_list:
                    return False
                # Her item'i trim et ve lowercase yap
                tags = [t.strip().lower() for t in str(tags_str).split(',')]
                for tag in tag_list:
                    tag_lower = tag.lower().strip()
                    # Tam eşleşme kontrol et
                    if tag_lower in tags:
                        return True
                return False
            
            # Helper function: Tag var mı kontrol et (pozitif)
            def has_any_tag(tags_str: str, tag_list: List[str]) -> bool:
                return contains_tag(tags_str, tag_list)
            
            # Helper function: Tag yok mu kontrol et (negatif)
            def has_no_tag(tags_str: str, tag_list: List[str]) -> bool:
                return not contains_tag(tags_str, tag_list)
            
            # Tür Kontrolü (Pozitif)
            if filters['detected_genres']:
                if not has_any_tag(details.get('genres', ''), filters['detected_genres']): 
                    continue
            
            # Negatif Tür Kontrolü
            if filters['exclude_genres']:
                if not has_no_tag(details.get('genres', ''), filters['exclude_genres']): 
                    continue
            
            # Tema Kontrolü (Pozitif)
            if filters['detected_themes']:
                if not has_any_tag(details.get('themes', ''), filters['detected_themes']): 
                    continue
            
            # Negatif Tema Kontrolü
            if filters.get('exclude_themes'):
                if not has_no_tag(details.get('themes', ''), filters['exclude_themes']): 
                    continue
            
            # Mod Kontrolü (Pozitif)
            if filters['detected_modes']:
                if not has_any_tag(details.get('modes', ''), filters['detected_modes']): 
                    continue
            
            # Negatif Mod Kontrolü
            if filters.get('exclude_modes'):
                if not has_no_tag(details.get('modes', ''), filters['exclude_modes']): 
                    continue
            
            # Perspektif Kontrolü (Pozitif)
            if filters['detected_perspectives']:
                if not has_any_tag(details.get('perspectives', ''), filters['detected_perspectives']): 
                    continue
            
            # Negatif Perspektif Kontrolü (YENİ)
            if filters.get('exclude_perspectives'):
                if not has_no_tag(details.get('perspectives', ''), filters['exclude_perspectives']): 
                    continue
            
            # Child Safety: Adult content filtering
            if filters.get('child_safe', False):
                # South Park gibi yetişkin içerikli oyunları filtrele
                game_name = details.get('name', '').lower()
                adult_keywords = ['south park', 'gta', 'grand theft', 'mortal kombat', 'doom', 'wolfenstein']
                if any(kw in game_name for kw in adult_keywords): continue
            
            filtered.append({**game, 'rating': rating, 'genres': details.get('genres','')})
        
        return filtered

    def get_games_by_sql(self, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Akıllı etiketlere göre SQL ile doğrudan oyun çeker"""
        sql = "SELECT DISTINCT o.id, o.name, o.summary, o.total_rating FROM oyunlar o WHERE 1=1"
        params = []
        
        # Tür (Genre)
        if filters['detected_genres']:
            p_list = []
            for g in filters['detected_genres']:
                res = self.db_manager.execute_query("SELECT id FROM turler WHERE name=?", (g,))
                if res: p_list.append(res[0]['id'])
            if p_list:
                pl = ','.join(['?' for _ in p_list])
                sql += f" AND o.id IN (SELECT oyun_id FROM oyun_turler WHERE tur_id IN ({pl}))"
                params.extend(p_list)
        
        # Hariç Tutulan Tür (Exclude Genre)
        if filters['exclude_genres']:
            n_list = []
            for g in filters['exclude_genres']:
                res = self.db_manager.execute_query("SELECT id FROM turler WHERE name=?", (g,))
                if res: n_list.append(res[0]['id'])
            if n_list:
                pl = ','.join(['?' for _ in n_list])
                # NOT IN kullanarak hariç tut
                sql += f" AND o.id NOT IN (SELECT oyun_id FROM oyun_turler WHERE tur_id IN ({pl}))"
                params.extend(n_list)
        
        # Tema (Theme) - NEW POSITIVE FILTER
        if filters['detected_themes']:
            t_list = []
            for t in filters['detected_themes']:
                res = self.db_manager.execute_query("SELECT id FROM temalar WHERE name=?", (t,))
                if res: t_list.append(res[0]['id'])
            if t_list:
                pl = ','.join(['?' for _ in t_list])
                sql += f" AND o.id IN (SELECT oyun_id FROM oyun_temalar WHERE tema_id IN ({pl}))"
                params.extend(t_list)

        # Hariç Tutulan Tema (Exclude Theme)
        if filters.get('exclude_themes'):
            t_list = []
            for t in filters['exclude_themes']:
                res = self.db_manager.execute_query("SELECT id FROM temalar WHERE name=?", (t,))
                if res: t_list.append(res[0]['id'])
            if t_list:
                pl = ','.join(['?' for _ in t_list])
                sql += f" AND o.id NOT IN (SELECT oyun_id FROM oyun_temalar WHERE tema_id IN ({pl}))"
                params.extend(t_list)
        # Mod (Game Mode) - POSITIVE
        if filters['detected_modes']:
            m_list = []
            for m in filters['detected_modes']:
                res = self.db_manager.execute_query("SELECT id FROM oyun_modlari WHERE name=?", (m,))
                if res: m_list.append(res[0]['id'])
            if m_list:
                pl = ','.join(['?' for _ in m_list])
                sql += f" AND o.id IN (SELECT oyun_id FROM oyun_modlar WHERE mod_id IN ({pl}))"
                params.extend(m_list)

        # Hariç Tutulan Mod (Exclude Mode) - NEW
        if filters.get('exclude_modes'):
            ex_m_list = []
            for m in filters['exclude_modes']:
                res = self.db_manager.execute_query("SELECT id FROM oyun_modlari WHERE name=?", (m,))
                if res: ex_m_list.append(res[0]['id'])
            if ex_m_list:
                pl = ','.join(['?' for _ in ex_m_list])
                sql += f" AND o.id NOT IN (SELECT oyun_id FROM oyun_modlar WHERE mod_id IN ({pl}))"
                params.extend(ex_m_list)

        # Perspektif (Perspective) - POSITIVE
        if filters.get('detected_perspectives'):
            pr_list = []
            for pr in filters['detected_perspectives']:
                res = self.db_manager.execute_query("SELECT id FROM perspektifler WHERE name=?", (pr,))
                if res: pr_list.append(res[0]['id'])
            if pr_list:
                pl = ','.join(['?' for _ in pr_list])
                sql += f" AND o.id IN (SELECT oyun_id FROM oyun_perspektifler WHERE perspektif_id IN ({pl}))"
                params.extend(pr_list)

        # Hariç Tutulan Perspektif (Exclude Perspective) - NEW
        if filters.get('exclude_perspectives'):
            ex_pr_list = []
            for pr in filters['exclude_perspectives']:
                res = self.db_manager.execute_query("SELECT id FROM perspektifler WHERE name=?", (pr,))
                if res: ex_pr_list.append(res[0]['id'])
            if ex_pr_list:
                pl = ','.join(['?' for _ in ex_pr_list])
                sql += f" AND o.id NOT IN (SELECT oyun_id FROM oyun_perspektifler WHERE perspektif_id IN ({pl}))"
                params.extend(ex_pr_list)

        # Puan
        if filters['min_rating']:
            sql += " AND o.total_rating >= ?"
            params.append(filters['min_rating'])
        if filters['max_rating']:
            sql += " AND o.total_rating <= ?"
            params.append(filters['max_rating'])
            
        sql += " ORDER BY o.total_rating DESC LIMIT 20"
        
        rows = self.db_manager.execute_query(sql, tuple(params) if params else None)
        # SQL results have no semantic similarity - they only match by tags/filters
        return [{'id': r['id'], 'name': r['name'], 'summary': r['summary'], 'rating': r['total_rating'], 'similarity': 0.55, 'match_type': 'sql_filter'} for r in rows]

    def search_by_text(self, keywords: List[str], limit: int = 10) -> List[Dict[str, Any]]:
        """
        Full-Text Search: Oyun adı veya açıklamasında keyword arar.
        Args:
            keywords: Aranacak kelimeler listesi
            limit: Maksimum sonuç sayısı
        Returns:
            Eşleşen oyunlar listesi
        """
        if not keywords:
            return []
        
        # Build LIKE clauses for each keyword
        conditions = []
        params = []
        for kw in keywords:
            kw_clean = kw.strip().lower()
            if len(kw_clean) >= 2:  # Min 2 karakter
                conditions.append("(LOWER(o.name) LIKE ? OR LOWER(o.summary) LIKE ?)")
                params.extend([f"%{kw_clean}%", f"%{kw_clean}%"])
        
        if not conditions:
            return []
        
        sql = f"""
            SELECT DISTINCT o.id, o.name, o.summary, o.total_rating
            FROM oyunlar o
            WHERE {' OR '.join(conditions)}
            ORDER BY o.total_rating DESC
            LIMIT ?
        """
        params.append(limit)
        
        rows = self.db_manager.execute_query(sql, tuple(params))
        results = []
        for r in rows:
            # FTS sonuçlarına 0.25 similarity ver (semantic'ten düşük, SQL filter'dan yüksek)
            results.append({
                'id': r['id'],
                'name': r['name'],
                'summary': r['summary'],
                'rating': r['total_rating'],
                'similarity': 0.25,
                'match_type': 'text_search'
            })
        
        logger.info(f"FTS: {len(keywords)} keyword -> {len(results)} sonuç")
        return results

    def search_by_character(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Karakter araması: Karakter ismi verildiğinde o karakterin oyununu döndürür.
        Args:
            query: Arama sorgusu (karakter ismi içerebilir)
            limit: Maksimum sonuç sayısı
        Returns:
            Eşleşen oyunlar listesi
        """
        query_lower = query.lower()
        matched_games = []
        
        # Check if query contains any character aliases from config
        for char_name, aliases in CHARACTER_ALIASES.items():
            if any(alias in query_lower for alias in aliases):
                # Search for character in database
                sql = """
                    SELECT DISTINCT o.id, o.name, o.summary, o.total_rating
                    FROM oyunlar o
                    JOIN karakter_oyunlar ko ON o.id = ko.oyun_id
                    JOIN karakterler k ON ko.karakter_id = k.id
                    WHERE LOWER(k.name) LIKE ?
                    ORDER BY o.total_rating DESC
                    LIMIT ?
                """
                rows = self.db_manager.execute_query(sql, (f"%{char_name}%", limit))
                
                for r in rows:
                    # Karakter eşleşmeleri yüksek priority (0.75 similarity)
                    matched_games.append({
                        'id': r['id'],
                        'name': r['name'],
                        'summary': r['summary'],
                        'rating': r['total_rating'],
                        'similarity': 0.75,
                        'match_type': 'character_match',
                        'matched_character': char_name
                    })
        
        if matched_games:
            logger.info(f"Karakter araması: {len(matched_games)} oyun bulundu")
        
        return matched_games

    # Minimum semantic similarity threshold - below this, results are considered irrelevant
    MIN_SIMILARITY_THRESHOLD = 0.35
    
    def recommend(self, query: str) -> Dict[str, Any]:
        """Ana öneri metodu - 4 arama stratejisini birleştirir (improved error handling)"""
        try:
            filters = self.filter_system.detect_filters(query)
        except Exception as e:
            logger.error(f"Filtreleme hatası: {e}", exc_info=True)
            filters = {
                'detected_genres': [], 'detected_themes': [], 'detected_modes': [],
                'detected_perspectives': [], 'min_rating': None, 'max_rating': None,
                'exclude_modes': [], 'exclude_genres': [], 'exclude_themes': [], 
                'logic': ['Filtreleme hatası, varsayılan arama yapılacak']
            }
        
        # Query Expansion: Türkçe sorguyu İngilizce anahtar kelimelerle zenginleştir
        try:
            from .query_expander import get_expander
            expander = get_expander()
            expanded_query = expander.expand(query)
            
            # Log expansion for debugging
            if expanded_query != query:
                logger.info(f"Sorgu genişletildi: '{query}' -> '{expanded_query[:100]}...'")
            else:
                logger.info(f"Sorgu: {query}")
        except Exception as e:
            logger.warning(f"Sorgu genişletme hatası: {e}")
            expanded_query = query
        
        logger.info(f"Aktif Filtreler: {filters['logic']}")
        
        # =================================================================
        # ARAMA KAYNAKLARI (Priority sırasına göre)
        # =================================================================
        
        # 1. KARAKTER ARAMASI (En yüksek priority: 0.75)
        try:
            character_results = self.search_by_character(query)
        except Exception as e:
            logger.warning(f"Karakter araması hatası: {e}")
            character_results = []
        
        # 2. SEMANTIC SEARCH (Vektör) - with expanded query
        try:
            semantic_raw = self.vector_db.semantic_search(expanded_query, n_results=50)
            semantic_above_threshold = [
                g for g in semantic_raw 
                if g.get('similarity', 0) >= self.MIN_SIMILARITY_THRESHOLD
            ]
            semantic_filtered = self.apply_filters(semantic_above_threshold, filters)
            logger.info(f"Semantic: {len(semantic_raw)} ham -> {len(semantic_above_threshold)} threshold üstü -> {len(semantic_filtered)} filtreli")
        except Exception as e:
            logger.warning(f"Semantic search hatası: {e}")
            semantic_filtered = []
        
        # 3. FULL-TEXT SEARCH (FTS) - Oyun adı/açıklama içinde
        try:
            # Query'den keyword'leri çıkar (genişletilmiş sorgudan)
            fts_keywords = [w for w in expanded_query.split() if len(w) >= 3]
            fts_results = self.search_by_text(fts_keywords[:5], limit=10)  # Max 5 keyword
        except Exception as e:
            logger.warning(f"Full-text search hatası: {e}")
            fts_results = []
        
        # 4. SQL FILTER SEARCH (Tag-based) - Fallback
        try:
            sql_results = []
            has_specific_filters = (
                filters['detected_genres'] or 
                filters['detected_modes'] or 
                filters['detected_themes'] or
                filters.get('min_rating') or 
                filters.get('max_rating')
            )
            if has_specific_filters or len(semantic_filtered) < 3:
                sql_results = self.get_games_by_sql(filters)
                logger.info(f"SQL sonuçları: {len(sql_results)}")
        except Exception as e:
            logger.warning(f"SQL filter search hatası: {e}")
            sql_results = []
        
        # =================================================================
        # SONUÇLARI BİRLEŞTİR (Priority order)
        # =================================================================
        combined = {}
        
        # Priority 1: Karakter eşleşmeleri (similarity: 0.75)
        for g in character_results:
            game_id = str(g['id'])
            if game_id not in combined:
                combined[game_id] = g
            else:
                # Aynı oyun karakter aramasıyla da bulunmuşsa, daha yüksek similarity'yi al
                if g.get('similarity', 0) > combined[game_id].get('similarity', 0):
                    combined[game_id] = g
        
        # Priority 2: Semantic search sonuçları (gerçek similarity)
        for g in semantic_filtered:
            game_id = str(g['id'])
            if game_id not in combined:
                combined[game_id] = g
            elif g.get('similarity', 0) > combined[game_id].get('similarity', 0):
                combined[game_id] = g  # Daha yüksek similarity varsa güncelle
        
        # Priority 3: FTS sonuçları (similarity: 0.25)
        for g in fts_results:
            game_id = str(g['id'])
            if game_id not in combined:
                combined[game_id] = g
            # FTS sonuçlarını sadece daha düşük priority varsa koru (duplicate kontrol)
        
        # Priority 4: SQL filter sonuçları (similarity: 0.0)
        for g in sql_results:
            game_id = str(g['id'])
            if game_id not in combined:
                combined[game_id] = g
            # SQL sonuçlarını daha yüksek priority sonuçlara karşı koru
        
        # =================================================================
        # SIRALAMA VE SONUÇ
        # =================================================================
        final_list = sorted(
            list(combined.values()), 
            key=lambda x: (x.get('similarity', 0), x.get('rating', 0)), 
            reverse=True
        )
        
        # Duplicate check: Aynı oyun adıyla birden fazla var mı kontrol et
        seen_names = set()
        unique_final_list = []
        for game in final_list:
            game_name_key = game.get('name', '').lower()
            if game_name_key not in seen_names:
                unique_final_list.append(game)
                seen_names.add(game_name_key)
        
        # Log top results for debugging
        if unique_final_list:
            top_3 = [(g['name'], round(g.get('similarity', 0), 3), g.get('match_type', 'semantic')) for g in unique_final_list[:3]]
            logger.info(f"Top 3 (Unique): {top_3}")
        
        return {
            'query': query,
            'filters': filters,
            'results': unique_final_list[:10]
        }

def main():
    print(f"{Colors.CYAN}{Colors.BOLD}*** MOD 1: AKILLI OYUN DANIŞMANI (YENİ) ***{Colors.RESET}")
    print("Çıkmak için 'exit' yazın.\n")
    
    if not check_dependencies(): return
    
    advisor = SmartGameAdvisor()
    
    while True:
        try:
            q = input(f"{Colors.YELLOW}>> Ne tür bir oyun arıyorsunuz? {Colors.RESET}").strip()
            if q.lower() == 'exit': break
            if not q: continue
            
            resp = advisor.recommend(q)
            results = resp['results']
            
            if not results:
                print(f"{Colors.RED}Oyun bulunamadı.{Colors.RESET}")
                continue
                
            print(f"\n{Colors.GREEN}Bulunan Oyunlar ({len(results)}):{Colors.RESET}")
            if resp['filters']['logic']:
                print(f"Aktif Filtreler: {', '.join(resp['filters']['logic'])}")
            
            for i, r in enumerate(results, 1):
                print(f"\n{Colors.BOLD}{i}. {r['name']}{Colors.RESET} (Puan: {r.get('rating', 0)})")
                print(f"   {r.get('summary', '')[:120]}...")
            print("-" * 50)
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            logger.error(f"Hata: {e}")
            print(f"{Colors.RED}Bir hata oluştu.{Colors.RESET}")
    
    advisor.close()

if __name__ == '__main__':
    main()
