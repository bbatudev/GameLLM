"""
Mod1 Konfigürasyon Dosyası
==========================
Tüm ayarlanabilir sabitler burada tanımlanır.
"""

import os
from pathlib import Path

# Proje Root'unu belirle
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(SCRIPT_DIR)))

# =================================================================
# VERİTABANI AYARLARI
# =================================================================
SQLITE_DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'database', 'game_assistant.db')
CHROMA_DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'database', 'chroma_db')

# Log dosyası
LOG_DIR = os.path.join(PROJECT_ROOT, 'docs')
LOG_FILE = os.path.join(LOG_DIR, 'mod1_new.log')

# =================================================================
# ARAMA AYARLARI
# =================================================================
# Semantic search threshold - bu değerin altındaki sonuçlar göz ardı edilir
MIN_SIMILARITY_THRESHOLD = 0.35

# Maksimum sonuç sayısı
MAX_RESULTS = 10

# Semantic search'ten kaç sonuç isteneceği (filtreleme öncesi)
SEMANTIC_SEARCH_LIMIT = 50

# Full-text search'te maksimum keyword sayısı
FTS_MAX_KEYWORDS = 5

# FTS sonuç sayısı
FTS_RESULT_LIMIT = 10

# SQL filter sonuç sayısı
SQL_RESULT_LIMIT = 20

# =================================================================
# FİLTRELEME AYARLARI
# =================================================================
# Çocuk güvenliği için minimum puan
CHILD_SAFE_MIN_RATING = 70

# Yüksek puan filtresi için minimum puan
HIGH_RATING_MIN_RATING = 80

# Çocuk sorgularında dışlanacak temalar
CHILD_UNSAFE_THEMES = ['Horror', 'Thriller', 'Survival', 'Psychological Horror', 'Psychological horror']

# Çocuk sorgularında dışlanacak türler
CHILD_UNSAFE_GENRES = ['Horror']

# Yetişkin içerik bildiren anahtar kelimeler (oyun adında)
ADULT_CONTENT_KEYWORDS = ['south park', 'gta', 'grand theft', 'mortal kombat', 'doom', 'wolfenstein']

# =================================================================
# KARAKTER ARAMASI AYARLARI
# =================================================================
CHARACTER_SEARCH_LIMIT = 5

# Karakter eşleşmesi similarity skoru
CHARACTER_MATCH_SIMILARITY = 0.75

# =================================================================
# KARAKTER ALIASES (Takma Adlar)
# =================================================================
CHARACTER_ALIASES = {
    'geralt': ['geralt', 'rivya', 'witcher', 'wiedźmin', 'ak kurt'],
    'kratos': ['kratos', 'spartan', 'god of war', 'savaş tanrısı'],
    'arthur': ['arthur morgan', 'arthur', 'red dead', 'kovboy'],
    'joel': ['joel miller', 'joel', 'last of us'],
    'ellie': ['ellie', 'ellie williams', 'last of us'],
    'link': ['link', 'zelda', 'hyrule'],
    'master chief': ['master chief', 'chief', 'spartan 117', 'halo'],
    'aloy': ['aloy', 'horizon', 'nora'],
    'shepard': ['shepard', 'commander shepard', 'mass effect'],
    'cloud': ['cloud', 'cloud strife', 'final fantasy'],
    'solid snake': ['solid snake', 'snake', 'big boss', 'metal gear'],
    'lara': ['lara', 'lara croft', 'tomb raider'],
    'nathan drake': ['nathan drake', 'drake', 'nate', 'uncharted'],
    'ezio': ['ezio', 'ezio auditore', 'assassin'],
    'v': ['v', 'cyberpunk', 'night city'],
    'jin sakai': ['jin', 'jin sakai', 'ghost', 'tsushima'],
    'senua': ['senua', 'hellblade'],
    'atreus': ['atreus', 'boy', 'loki'],
}

# =================================================================
# LOGLAMA AYARLARI
# =================================================================
LOG_LEVEL = 'INFO'  # DEBUG, INFO, WARNING, ERROR

# Semantic search sonuçlarını detaylı kayıt et
LOG_SEMANTIC_DETAILS = False

# SQL sorgularını kayıt et
LOG_SQL_QUERIES = False

# =================================================================
# PERFORMANS AYARLARI
# =================================================================
# Veritabanı bağlantı timeout (saniye)
DB_TIMEOUT = 30

# Vector search timeout (saniye)
VECTOR_SEARCH_TIMEOUT = 10

# =================================================================
# REGEX PATTERN AYARLARI
# =================================================================
# Puan filtresi için Türkçe karakterler
TURKISH_CHARS = r"[a-zA-ZçğıöşüÇĞİÖŞÜ']"

# =================================================================
# KÜME AYARLARI
# =================================================================
# Vector database model
VECTOR_MODEL = 'sentence-transformers/paraphrase-multilingual-mpnet-base-v2'

# Vector embedding dimension
VECTOR_DIMENSION = 768

# =================================================================
# ARAMA ÖNCELIKLERI (Priority Order)
# =================================================================
SEARCH_PRIORITY = {
    'character_match': 0.75,      # Karakter eşleşmesi
    'semantic': 'variable',        # Değişken (gerçek similarity)
    'fts': 0.25,                   # Full-text search
    'sql_filter': 0.0              # SQL filter
}
