"""
Transformer Enhanced Game Advisor
================================
Gelişmiş transformer tabanlı oyun öneri sistemi.

Özellikler:
- Transformer modelleri ile sorgu anlama
- Dinamik filtreleme mekanizması
- Niyet sınıflandırması
- BERT/sentence-transformers entegrasyonu
- Chroma DB entegrasyonu
- Güven skorları ve alternatif öneriler
"""

import sqlite3
import os
import json
import logging
import time
import sys
import re
from typing import List, Dict, Any, Tuple, Optional, Set
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

# Loglama ayarları
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('docs/transformer_advisor.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Veritabanı yolları
SQLITE_DB_PATH = 'data/database/game_assistant.db'
CHROMA_DB_PATH = 'data/database/chroma_db'

class QueryIntent(Enum):
    """Sorgu niyetlerini temsil eder"""
    GAME_SEARCH = "game_search"
    GENRE_SEARCH = "genre_search"
    THEME_SEARCH = "theme_search"
    MODE_SEARCH = "mode_search"
    PERSPECTIVE_SEARCH = "perspective_search"
    SPECIFIC_GAME = "specific_game"
    CONCEPTUAL = "conceptual"
    TECHNOLOGY = "technology"
    NEGATIVE_CONSTRAINT = "negative_constraint"
    UNKNOWN = "unknown"

@dataclass
class FilterDetection:
    """Filtre tespit sonucunu temsil eder"""
    filter_type: str
    filter_value: str
    confidence: float
    source: str  # 'keyword', 'semantic', 'transformer'
    reasoning: str

@dataclass
class QueryAnalysis:
    """Sorgu analiz sonucunu temsil eder"""
    original_query: str
    cleaned_query: str
    intent: QueryIntent
    detected_filters: List[FilterDetection]
    confidence_scores: Dict[str, float]
    processing_time: float
    alternative_suggestions: List[str]

class TransformerEnhancedAdvisor:
    """Transformer tabanlı gelişmiş oyun danışmanı"""
    
    def __init__(self):
        """Danışmanı başlatır"""
        logger.info("Transformer Enhanced Game Advisor başlatılıyor...")
        
        # Bileşenleri başlat
        self.db_manager = None
        self.vector_db = None
        self.transformer_model = None
        self.intent_classifier = None
        
        # Sistem başlatma
        self._initialize_components()
        
        # Gelişmiş anahtar kelime eşleşmeleri
        self._initialize_keyword_mappings()
        
        # Konseptsel eşleşmeler
        self._initialize_conceptual_mappings()
        
        # Teknoloji özellikleri
        self._initialize_technology_mappings()
        
        logger.info("Transformer Enhanced Game Advisor başlatıldı")
    
    def _initialize_components(self):
        """Sistem bileşenlerini başlatır"""
        try:
            # Veritabanı yöneticisi
            self.db_manager = DatabaseManager()
            
            # Vektör veritabanı
            self.vector_db = VectorDatabase()
            
            # Transformer model
            self._initialize_transformer_model()
            
            logger.info("Tüm bileşenler başarıyla başlatıldı")
            
        except Exception as e:
            logger.error(f"Bileşen başlatma hatası: {e}")
            raise
    
    def _initialize_transformer_model(self):
        """Transformer modelini başlatır"""
        try:
            from sentence_transformers import SentenceTransformer
            import numpy as np
            
            # Çok dilli model
            self.transformer_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            
            # Niyet sınıflandırıcısı için örnek etiketler
            self.intent_examples = {
                QueryIntent.GAME_SEARCH: [
                    "oyun öner", "oyun bul", "ne oynayabilirim", "game recommendation",
                    "suggest a game", "find me a game"
                ],
                QueryIntent.GENRE_SEARCH: [
                    "aksiyon oyunu", "rpg oyun", "strateji oyun", "action game",
                    "rpg game", "strategy game", "macera oyunu"
                ],
                QueryIntent.THEME_SEARCH: [
                    "fantastik oyun", "bilim kurgu oyun", "korku oyunu", "fantasy game",
                    "sci-fi game", "horror game", "tarihi oyun"
                ],
                QueryIntent.MODE_SEARCH: [
                    "tek oyunculu", "çok oyunculu", "multiplayer", "single player",
                    "co-op", "işbirlikçi oyun"
                ],
                QueryIntent.PERSPECTIVE_SEARCH: [
                    "birinci şahıs", "üçüncü şahıs", "first person", "third person",
                    "kuş bakışı", "izometrik"
                ],
                QueryIntent.SPECIFIC_GAME: [
                    "gta 5 gibi", "witcher benzeri", "minecraft tarzı", "like gta",
                    "similar to witcher", "minecraft style"
                ],
                QueryIntent.CONCEPTUAL: [
                    "sanatsal bir oyun", "edebi oyun", "fikir oyunu", "artistic game",
                    "literary game", "thought-provoking game"
                ],
                QueryIntent.TECHNOLOGY: [
                    "virtual reality", "vr oyun", "sanal gerçeklik", "vr game",
                    "ray tracing", "dlss", "4k oyun"
                ],
                QueryIntent.NEGATIVE_CONSTRAINT: [
                    "sadece singleplayer", "multiplayer olmasın", "tek başına",
                    "only singleplayer", "no multiplayer", "just single player"
                ]
            }
            
            logger.info("Transformer modeli başlatıldı")
            
        except ImportError:
            logger.error("sentence-transformers kütüphanesi bulunamadı")
            raise
        except Exception as e:
            logger.error(f"Transformer model başlatma hatası: {e}")
            raise
    
    def _initialize_keyword_mappings(self):
        """Gelişmiş anahtar kelime eşleşmelerini başlatır"""
        self.genre_keywords = {
            'aksiyon': 'Action', 'action': 'Action', 'shooter': 'Shooter',
            'rpg': 'Role-playing (RPG)', 'rol yapma': 'Role-playing (RPG)',
            'macera': 'Adventure', 'adventure': 'Adventure',
            'strateji': 'Strategy', 'strategy': 'Strategy', 'rts': 'Real Time Strategy (RTS)',
            'yarış': 'Racing', 'racing': 'Racing',
            'korku': 'Horror', 'horror': 'Horror',
            'hayatta kalma': 'Survival', 'survival': 'Survival',
            'fantastik': 'Fantasy', 'fantasy': 'Fantasy',
            'bilim kurgu': 'Science fiction', 'sci-fi': 'Science fiction',
            'gizem': 'Mystery', 'mystery': 'Mystery',
            'simülatör': 'Simulator', 'simulator': 'Simulator',
            'spor': 'Sport', 'sport': 'Sport',
            'dövüş': 'Fighting', 'fighting': 'Fighting',
            'moba': 'MOBA', 'battle royale': 'Battle Royale'
        }
        
        self.theme_keywords = {
            'fantastik': 'Fantasy', 'fantasy': 'Fantasy',
            'bilim kurgu': 'Science fiction', 'sci-fi': 'Science fiction',
            'korku': 'Horror', 'horror': 'Horror',
            'askeri': 'Warfare', 'military': 'Warfare',
            'tarih': 'Historical', 'historical': 'Historical',
            'sanatsal': 'Artistic', 'artistic': 'Artistic',
            'edebi': 'Literary', 'literary': 'Literary',
            'çocuk': 'Kids', 'kids': 'Kids',
            'eğitici': 'Educational', 'educational': 'Educational'
        }
        
        self.mode_keywords = {
            'tek oyunculu': 'Single player', 'single player': 'Single player',
            'tek başına': 'Single player', 'sadece tek': 'Single player',
            'çok oyunculu': 'Multiplayer', 'multiplayer': 'Multiplayer',
            'çoklu': 'Multiplayer', 'online': 'Massively Multiplayer Online (MMO)',
            'işbirlikçi': 'Co-operative', 'cooperative': 'Co-operative',
            'co-op': 'Co-operative', 'bölünmüş ekran': 'Split screen',
            'split screen': 'Split screen', 'mmorpg': 'Massively Multiplayer Online (MMO)',
            'mmo': 'Massively Multiplayer Online (MMO)'
        }
        
        self.perspective_keywords = {
            'first person': 'First person', 'birinci şahıs': 'First person',
            '1st person': 'First person', 'fps': 'First person',
            'third person': 'Third person', 'üçüncü şahıs': 'Third person',
            '3rd person': 'Third person', 'tps': 'Third person',
            'isometric': 'Bird view / Isometric', 'izometrik': 'Bird view / Isometric',
            'bird view': 'Bird view / Isometric', 'kuş bakışı': 'Bird view / Isometric',
            'top down': 'Bird view / Isometric', 'yukarıdan aşağı': 'Bird view / Isometric',
            'side view': 'Side view', 'yan görünüm': 'Side view', '2d': 'Side view'
        }
    
    def _initialize_conceptual_mappings(self):
        """Konseptsel eşleşmeleri başlatır"""
        self.conceptual_keywords = {
            'sanatsal': {
                'filters': ['Artistic', 'Indie', 'Visual Novel'],
                'keywords': ['sanatsal', 'artistik', 'görsel', 'estetik', 'artistic', 'aesthetic']
            },
            'edebi': {
                'filters': ['Visual Novel', 'Narrative', 'Story Rich'],
                'keywords': ['edebi', 'hikaye', 'roman', 'narrative', 'literary', 'story']
            },
            'fikir': {
                'filters': ['Puzzle', 'Strategy', 'Educational'],
                'keywords': ['fikir', 'zeka', 'bulmaca', 'thought', 'puzzle', 'intelligence']
            },
            'duygusal': {
                'filters': ['Drama', 'Romance', 'Story Rich'],
                'keywords': ['duygusal', 'hisset', 'romantik', 'emotional', 'romantic', 'drama']
            },
            'rahatlatıcı': {
                'filters': ['Simulation', 'Casual', 'Educational'],
                'keywords': ['rahatlatıcı', 'sakin', 'gevşe', 'relaxing', 'calm', 'casual']
            }
        }
    
    def _initialize_technology_mappings(self):
        """Teknoloji özelliklerini başlatır"""
        self.technology_keywords = {
            'virtual reality': {
                'filters': ['Virtual Reality'],
                'keywords': ['virtual reality', 'vr', 'sanal gerçeklik', 'vr oyun']
            },
            'ray tracing': {
                'filters': ['High Graphics'],
                'keywords': ['ray tracing', 'ışın izleme', 'rtx', 'dlss', '4k']
            },
            'multiplayer online': {
                'filters': ['Massively Multiplayer Online (MMO)', 'Multiplayer'],
                'keywords': ['online', 'çevrimiçi', 'mmorpg', 'mmo']
            },
            'cross platform': {
                'filters': ['Cross-platform'],
                'keywords': ['cross platform', 'çapraz platform', 'multi platform']
            }
        }
    
    def classify_query_intent(self, query: str) -> Tuple[QueryIntent, float]:
        """Sorgu niyetini sınıflandırır"""
        try:
            query_lower = query.lower()
            query_embedding = self.transformer_model.encode([query_lower])
            
            best_intent = QueryIntent.UNKNOWN
            best_score = 0.0
            
            # Her niyet için benzerlik hesapla
            for intent, examples in self.intent_examples.items():
                example_embeddings = self.transformer_model.encode(examples)
                
                # Ortalama benzerlik hesapla
                similarities = []
                for example_embedding in example_embeddings:
                    # Cosine similarity
                    similarity = np.dot(query_embedding[0], example_embedding) / (
                        np.linalg.norm(query_embedding[0]) * np.linalg.norm(example_embedding)
                    )
                    similarities.append(similarity)
                
                avg_similarity = np.mean(similarities)
                
                if avg_similarity > best_score:
                    best_score = avg_similarity
                    best_intent = intent
            
            # Eşik değeri kontrolü
            if best_score < 0.3:
                best_intent = QueryIntent.UNKNOWN
            
            return best_intent, float(best_score)
            
        except Exception as e:
            logger.error(f"Niyet sınıflandırma hatası: {e}")
            return QueryIntent.UNKNOWN, 0.0
    
    def detect_filters_with_transformer(self, query: str) -> QueryAnalysis:
        """Transformer tabanlı filtre tespiti yapar"""
        start_time = time.time()
        
        # Sorguyu temizle
        cleaned_query = self._clean_query(query)
        
        # Niyet sınıflandırması
        intent, intent_confidence = self.classify_query_intent(cleaned_query)
        
        detected_filters = []
        confidence_scores = {}
        
        # Anahtar kelime tabanlı filtre tespiti
        keyword_filters = self._detect_keyword_filters(cleaned_query)
        detected_filters.extend(keyword_filters)
        
        # Konseptsel filtre tespiti
        conceptual_filters = self._detect_conceptual_filters(cleaned_query)
        detected_filters.extend(conceptual_filters)
        
        # Teknoloji filtreleri
        technology_filters = self._detect_technology_filters(cleaned_query)
        detected_filters.extend(technology_filters)
        
        # Olumsuz kısıtlamaları anlama
        negative_filters = self._detect_negative_constraints(cleaned_query)
        detected_filters.extend(negative_filters)
        
        # Spesifik oyun isimlerini tespit et
        specific_games = self._detect_specific_games(cleaned_query)
        detected_filters.extend(specific_games)
        
        # Semantic filtre tespiti
        semantic_filters = self._detect_semantic_filters(cleaned_query)
        detected_filters.extend(semantic_filters)
        
        # Güven skorlarını hesapla
        confidence_scores['intent'] = intent_confidence
        confidence_scores['overall'] = self._calculate_overall_confidence(detected_filters)
        
        # Alternatif öneriler
        alternative_suggestions = self._generate_alternative_suggestions(
            cleaned_query, intent, detected_filters
        )
        
        processing_time = time.time() - start_time
        
        # Analiz sonucunu oluştur
        analysis = QueryAnalysis(
            original_query=query,
            cleaned_query=cleaned_query,
            intent=intent,
            detected_filters=detected_filters,
            confidence_scores=confidence_scores,
            processing_time=processing_time,
            alternative_suggestions=alternative_suggestions
        )
        
        # Analiz logla
        self._log_query_analysis(analysis)
        
        return analysis
    
    def _clean_query(self, query: str) -> str:
        """Sorguyu temizler ve normalize eder"""
        # Küçük harfe çevir
        query = query.lower()
        
        # Özel karakterleri temizle
        query = re.sub(r'[^\w\s]', ' ', query)
        
        # Fazla boşlukları temizle
        query = re.sub(r'\s+', ' ', query).strip()
        
        return query
    
    def _detect_keyword_filters(self, query: str) -> List[FilterDetection]:
        """Anahtar kelime tabanlı filtre tespiti yapar"""
        filters = []
        
        # Tür filtreleri
        for keyword, genre in self.genre_keywords.items():
            if keyword in query:
                confidence = self._calculate_keyword_confidence(keyword, query)
                filters.append(FilterDetection(
                    filter_type='genre',
                    filter_value=genre,
                    confidence=confidence,
                    source='keyword',
                    reasoning=f"'{keyword}' anahtar kelimesi tespit edildi"
                ))
        
        # Tema filtreleri
        for keyword, theme in self.theme_keywords.items():
            if keyword in query:
                confidence = self._calculate_keyword_confidence(keyword, query)
                filters.append(FilterDetection(
                    filter_type='theme',
                    filter_value=theme,
                    confidence=confidence,
                    source='keyword',
                    reasoning=f"'{keyword}' anahtar kelimesi tespit edildi"
                ))
        
        # Mod filtreleri
        for keyword, mode in self.mode_keywords.items():
            if keyword in query:
                confidence = self._calculate_keyword_confidence(keyword, query)
                filters.append(FilterDetection(
                    filter_type='mode',
                    filter_value=mode,
                    confidence=confidence,
                    source='keyword',
                    reasoning=f"'{keyword}' anahtar kelimesi tespit edildi"
                ))
        
        # Perspektif filtreleri
        for keyword, perspective in self.perspective_keywords.items():
            if keyword in query:
                confidence = self._calculate_keyword_confidence(keyword, query)
                filters.append(FilterDetection(
                    filter_type='perspective',
                    filter_value=perspective,
                    confidence=confidence,
                    source='keyword',
                    reasoning=f"'{keyword}' anahtar kelimesi tespit edildi"
                ))
        
        return filters
    
    def _detect_conceptual_filters(self, query: str) -> List[FilterDetection]:
        """Konseptsel filtreleri tespit eder"""
        filters = []
        
        for concept, config in self.conceptual_keywords.items():
            for keyword in config['keywords']:
                if keyword in query:
                    confidence = self._calculate_keyword_confidence(keyword, query)
                    for filter_value in config['filters']:
                        filters.append(FilterDetection(
                            filter_type='conceptual',
                            filter_value=filter_value,
                            confidence=confidence * 0.8,  # Konseptsel filtreler daha düşük güven
                            source='conceptual',
                            reasoning=f"'{keyword}' konseptsel anahtar kelimesi tespit edildi"
                        ))
                    break
        
        return filters
    
    def _detect_technology_filters(self, query: str) -> List[FilterDetection]:
        """Teknoloji filtrelerini tespit eder"""
        filters = []
        
        for tech, config in self.technology_keywords.items():
            for keyword in config['keywords']:
                if keyword in query:
                    confidence = self._calculate_keyword_confidence(keyword, query)
                    for filter_value in config['filters']:
                        filters.append(FilterDetection(
                            filter_type='technology',
                            filter_value=filter_value,
                            confidence=confidence * 0.9,
                            source='technology',
                            reasoning=f"'{keyword}' teknoloji anahtar kelimesi tespit edildi"
                        ))
                    break
        
        return filters
    
    def _detect_negative_constraints(self, query: str) -> List[FilterDetection]:
        """Olumsuz kısıtlamaları tespit eder"""
        filters = []
        
        negative_patterns = [
            (r'(?:sadece|only|tek)\s+(?:tek|single)', 'exclude_multiplayer'),
            (r'(?:olmasın|değil|no|not)\s+(?:çok|multi)', 'exclude_multiplayer'),
            (r'(?:sadece|only|tek)\s+(?:çok|multi)', 'exclude_singleplayer'),
            (r'(?:olmasın|değil|no|not)\s+(?:tek|single)', 'exclude_singleplayer')
        ]
        
        for pattern, constraint_type in negative_patterns:
            if re.search(pattern, query):
                filters.append(FilterDetection(
                    filter_type='negative_constraint',
                    filter_value=constraint_type,
                    confidence=0.9,
                    source='pattern',
                    reasoning=f"Olumsuz kısıtlama deseni tespit edildi: {pattern}"
                ))
        
        return filters
    
    def _detect_specific_games(self, query: str) -> List[FilterDetection]:
        """Spesifik oyun isimlerini tespit eder"""
        filters = []
        
        # Veritabanından oyun isimlerini al
        try:
            games = self.db_manager.execute_query("SELECT name FROM oyunlar LIMIT 100")
            game_names = [game['name'].lower() for game in games]
            
            for game_name in game_names:
                if game_name in query:
                    filters.append(FilterDetection(
                        filter_type='specific_game',
                        filter_value=game_name,
                        confidence=0.95,
                        source='database',
                        reasoning=f"Spesifik oyun ismi tespit edildi: {game_name}"
                    ))
                    break  # Sadece ilk eşleşmeyi al
        
        except Exception as e:
            logger.error(f"Oyun isimleri alınırken hata: {e}")
        
        return filters
    
    def _detect_semantic_filters(self, query: str) -> List[FilterDetection]:
        """Semantic filtreleri tespit eder"""
        filters = []
        
        try:
            # Mevcut filtreleri vektörize et
            available_filters = self.db_manager.get_available_filters()
            
            # Her filtre kategorisi için semantic benzerlik hesapla
            for category, filter_list in available_filters.items():
                if not filter_list:
                    continue
                
                # Filtreleri vektörize et
                filter_embeddings = self.transformer_model.encode(filter_list)
                query_embedding = self.transformer_model.encode([query])
                
                # Benzerlik hesapla
                similarities = []
                for i, filter_embedding in enumerate(filter_embeddings):
                    similarity = np.dot(query_embedding[0], filter_embedding) / (
                        np.linalg.norm(query_embedding[0]) * np.linalg.norm(filter_embedding)
                    )
                    similarities.append((filter_list[i], similarity))
                
                # En yüksek benzerlikli filtreleri al
                similarities.sort(key=lambda x: x[1], reverse=True)
                
                # Eşik değeri üzerindekileri ekle
                for filter_name, similarity in similarities[:3]:  # İlk 3'ü al
                    if similarity > 0.6:  # Semantic eşik
                        filters.append(FilterDetection(
                            filter_type=category[:-1],  # 'genres' -> 'genre'
                            filter_value=filter_name,
                            confidence=float(similarity) * 0.7,  # Semantic filtreler daha düşük güven
                            source='semantic',
                            reasoning=f"Semantic benzerlik tespit edildi: {filter_name} ({similarity:.2f})"
                        ))
        
        except Exception as e:
            logger.error(f"Semantic filtre tespiti hatası: {e}")
        
        return filters
    
    def _calculate_keyword_confidence(self, keyword: str, query: str) -> float:
        """Anahtar kelime güven skorunu hesaplar"""
        # Tam eşleşme için yüksek güven
        if keyword == query:
            return 1.0
        
        # Kelime sıklığına göre güven skoru
        word_count = len(query.split())
        keyword_length = len(keyword.split())
        
        # Kısa anahtar kelimeler için daha düşük güven
        base_confidence = min(0.9, 0.5 + (keyword_length / word_count) * 0.4)
        
        # Konuma göre güven ayarı (başta veya sonda olanlar daha güvenilir)
        if query.startswith(keyword) or query.endswith(keyword):
            base_confidence += 0.1
        
        return min(1.0, base_confidence)
    
    def _calculate_overall_confidence(self, filters: List[FilterDetection]) -> float:
        """Genel güven skorunu hesaplar"""
        if not filters:
            return 0.0
        
        # En yüksek güven skorunu al
        max_confidence = max(f.confidence for f in filters)
        
        # Filtre sayısına göre güven ayarı
        filter_count = len(filters)
        if filter_count > 5:
            return max_confidence * 0.8  # Çok filtre varsa güveni azalt
        elif filter_count > 2:
            return max_confidence * 0.9
        
        return max_confidence
    
    def _generate_alternative_suggestions(self, query: str, intent: QueryIntent, 
                                         filters: List[FilterDetection]) -> List[str]:
        """Alternatif öneriler üretir"""
        suggestions = []
        
        # Düşük güven durumunda alternatifler üret
        if any(f.confidence < 0.5 for f in filters):
            # Niyete göre alternatifler
            if intent == QueryIntent.GENRE_SEARCH:
                suggestions.extend(["aksiyon oyunu", "macera oyunu", "strateji oyunu"])
            elif intent == QueryIntent.THEME_SEARCH:
                suggestions.extend(["fantastik oyun", "bilim kurgu oyun", "korku oyunu"])
            elif intent == QueryIntent.MODE_SEARCH:
                suggestions.extend(["tek oyunculu oyun", "çok oyunculu oyun", "işbirlikçi oyun"])
            
            # Tespit edilen filtrelere göre alternatifler
            detected_values = [f.filter_value for f in filters if f.confidence > 0.6]
            if detected_values:
                suggestions.append(f"{detected_values[0]} benzeri oyunlar")
        
        return suggestions[:3]  # En fazla 3 öneri
    
    def _log_query_analysis(self, analysis: QueryAnalysis):
        """Sorgu analizini loglar"""
        log_data = {
            'timestamp': datetime.now().isoformat(),
            'original_query': analysis.original_query,
            'cleaned_query': analysis.cleaned_query,
            'intent': analysis.intent.value,
            'confidence_scores': analysis.confidence_scores,
            'detected_filters': [
                {
                    'type': f.filter_type,
                    'value': f.filter_value,
                    'confidence': f.confidence,
                    'source': f.source,
                    'reasoning': f.reasoning
                }
                for f in analysis.detected_filters
            ],
            'processing_time': analysis.processing_time,
            'alternative_suggestions': analysis.alternative_suggestions
        }
        
        logger.info(f"Query Analysis: {json.dumps(log_data, ensure_ascii=False, indent=2)}")
    
    def recommend_games(self, user_query: str) -> Dict[str, Any]:
        """Gelişmiş oyun önerisi yapar"""
        start_time = time.time()
        logger.info(f"Enhanced öneri isteği: '{user_query}'")
        
        try:
            # Sorgu analizi yap
            analysis = self.detect_filters_with_transformer(user_query)
            
            # Filtreleri uygula
            filtered_results = self._apply_enhanced_filters(analysis)
            
            # Sonuçları formatla
            response = {
                'query': user_query,
                'analysis': {
                    'intent': analysis.intent.value,
                    'confidence_scores': analysis.confidence_scores,
                    'detected_filters': [
                        {
                            'type': f.filter_type,
                            'value': f.filter_value,
                            'confidence': round(f.confidence, 3),
                            'source': f.source,
                            'reasoning': f.reasoning
                        }
                        for f in analysis.detected_filters
                    ],
                    'processing_time': round(analysis.processing_time, 3),
                    'alternative_suggestions': analysis.alternative_suggestions
                },
                'recommendations': []
            }
            
            # Önerileri formatla
            for i, game in enumerate(filtered_results[:10]):
                response['recommendations'].append({
                    'rank': i + 1,
                    'id': int(game['id']),
                    'name': game['name'],
                    'title': game['name'],
                    'summary': game['summary'],
                    'storyline': game['storyline'],
                    'rating': game['rating'],
                    'genres': game.get('genres', ''),
                    'match_score': round(game.get('similarity', 0.5) * 100, 1),
                    'similarity_score': game.get('similarity', 0.5)
                })
            
            processing_time = time.time() - start_time
            logger.info(f"Enhanced öneri tamamlandı: {len(response['recommendations'])} sonuç, {processing_time:.2f}s")
            
            return response
            
        except Exception as e:
            logger.error(f"Enhanced öneri hatası: {e}")
            return {
                'query': user_query,
                'error': str(e),
                'recommendations': []
            }
    
    def _apply_enhanced_filters(self, analysis: QueryAnalysis) -> List[Dict[str, Any]]:
        """Gelişmiş filtreleri uygular"""
        # Anlamsal arama yap
        semantic_results = self.vector_db.semantic_search(analysis.cleaned_query, n_results=50)
        
        # Filtreleri uygula
        filtered_results = self._apply_filters_to_results(semantic_results, analysis.detected_filters)
        
        # Spesifik oyun araması
        specific_game_filters = [f for f in analysis.detected_filters if f.filter_type == 'specific_game']
        if specific_game_filters:
            specific_results = self._search_similar_games(specific_game_filters[0].filter_value)
            # Sonuçları birleştir
            filtered_results.extend(specific_results)
        
        # Tekrarları temizle ve sırala
        seen_ids = set()
        unique_results = []
        for game in filtered_results:
            if game['id'] not in seen_ids:
                seen_ids.add(game['id'])
                unique_results.append(game)
        
        # Benzerlik ve puana göre sırala
        unique_results.sort(key=lambda x: (x.get('similarity', 0.5), x.get('rating', 0)), reverse=True)
        
        return unique_results
    
    def _apply_filters_to_results(self, games: List[Dict[str, Any]], 
                                 filters: List[FilterDetection]) -> List[Dict[str, Any]]:
        """Oyun sonuçlarına filtreleri uygular"""
        filtered_results = []
        
        for game in games:
            # SQLite'dan detaylı bilgileri al
            game_details = self.db_manager.get_game_details(game['id'])
            if not game_details:
                continue
            
            # Her filtre türünü kontrol et
            game_passed = True
            
            for filter_detection in filters:
                if not self._check_filter_compatibility(game_details, filter_detection):
                    game_passed = False
                    break
            
            if game_passed:
                filtered_result = {
                    'id': game['id'],
                    'name': game['name'],
                    'summary': game['summary'],
                    'storyline': game['storyline'],
                    'rating': game_details.get('total_rating', 0),
                    'genres': game_details.get('genres', ''),
                    'similarity': game.get('similarity', 0.5)
                }
                filtered_results.append(filtered_result)
        
        return filtered_results
    
    def _check_filter_compatibility(self, game_details: Dict[str, Any], 
                                  filter_detection: FilterDetection) -> bool:
        """Oyunun filtre ile uyumlu olup olmadığını kontrol eder"""
        filter_type = filter_detection.filter_type
        filter_value = filter_detection.filter_value
        
        if filter_type == 'genre':
            game_genres = game_details.get('genres', '').lower()
            return filter_value.lower() in game_genres
        
        elif filter_type == 'theme':
            # Tema kontrolü için veritabanı sorgusu
            query = '''
                SELECT t.name
                FROM temalar t
                JOIN oyun_temalar ot ON t.id = ot.tema_id
                WHERE ot.oyun_id = ? AND t.name = ?
            '''
            result = self.db_manager.execute_query(query, (game_details['id'], filter_value))
            return len(result) > 0
        
        elif filter_type == 'mode':
            query = '''
                SELECT m.name
                FROM oyun_modlari m
                JOIN oyun_modlar om ON m.id = om.mod_id
                WHERE om.oyun_id = ? AND m.name = ?
            '''
            result = self.db_manager.execute_query(query, (game_details['id'], filter_value))
            return len(result) > 0
        
        elif filter_type == 'perspective':
            query = '''
                SELECT p.name
                FROM perspektifler p
                JOIN oyun_perspektifler op ON p.id = op.perspektif_id
                WHERE op.oyun_id = ? AND p.name = ?
            '''
            result = self.db_manager.execute_query(query, (game_details['id'], filter_value))
            return len(result) > 0
        
        elif filter_type == 'negative_constraint':
            if filter_value == 'exclude_multiplayer':
                query = '''
                    SELECT m.name
                    FROM oyun_modlari m
                    JOIN oyun_modlar om ON m.id = om.mod_id
                    WHERE om.oyun_id = ? AND m.name LIKE '%Multiplayer%'
                '''
                result = self.db_manager.execute_query(query, (game_details['id'],))
                return len(result) == 0  # Multiplayer olmamalı
            
            elif filter_value == 'exclude_singleplayer':
                query = '''
                    SELECT m.name
                    FROM oyun_modlari m
                    JOIN oyun_modlar om ON m.id = om.mod_id
                    WHERE om.oyun_id = ? AND m.name LIKE '%Single player%'
                '''
                result = self.db_manager.execute_query(query, (game_details['id'],))
                return len(result) == 0  # Single player olmamalı
        
        elif filter_type == 'technology':
            # Teknoloji filtreleri için özel kontrol
            if filter_value == 'Virtual Reality':
                query = '''
                    SELECT p.name
                    FROM perspektifler p
                    JOIN oyun_perspektifler op ON p.id = op.perspektif_id
                    WHERE op.oyun_id = ? AND p.name LIKE '%Virtual Reality%'
                '''
                result = self.db_manager.execute_query(query, (game_details['id'],))
                return len(result) > 0
            
            elif filter_value == 'High Graphics':
                # Yüksek grafik için puan kontrolü
                return game_details.get('total_rating', 0) > 85
        
        return True  # Bilinmeyen filtre türleri için varsayılan olarak true
    
    def _search_similar_games(self, game_name: str) -> List[Dict[str, Any]]:
        """Benzer oyunları arar"""
        try:
            # Önce oyunu bul
            query = "SELECT id, name, summary, storyline, total_rating FROM oyunlar WHERE name LIKE ?"
            results = self.db_manager.execute_query(query, (f"%{game_name}%",))
            
            if not results:
                return []
            
            base_game = results[0]
            
            # Benzer oyunları bul (tür, tema, mod gibi özelliklere göre)
            similar_query = '''
                SELECT DISTINCT o.id, o.name, o.summary, o.storyline, o.total_rating
                FROM oyunlar o
                WHERE o.id != ?
                AND o.id IN (
                    SELECT oyun_id FROM oyun_turler WHERE tur_id IN (
                        SELECT tur_id FROM oyun_turler WHERE oyun_id = ?
                    )
                    UNION
                    SELECT oyun_id FROM oyun_temalar WHERE tema_id IN (
                        SELECT tema_id FROM oyun_temalar WHERE oyun_id = ?
                    )
                    UNION
                    SELECT oyun_id FROM oyun_modlar WHERE mod_id IN (
                        SELECT mod_id FROM oyun_modlar WHERE oyun_id = ?
                    )
                )
                ORDER BY o.total_rating DESC
                LIMIT 10
            '''
            
            similar_results = self.db_manager.execute_query(
                similar_query, 
                (base_game['id'], base_game['id'], base_game['id'], base_game['id'])
            )
            
            games = []
            for row in similar_results:
                games.append({
                    'id': row['id'],
                    'name': row['name'],
                    'summary': row['summary'],
                    'storyline': row['storyline'],
                    'rating': row['total_rating'],
                    'similarity': 0.7  # Benzer oyunlar için varsayılan benzerlik
                })
            
            return games
            
        except Exception as e:
            logger.error(f"Benzer oyun arama hatası: {e}")
            return []
    
    def close(self):
        """Bağlantıları kapatır"""
        try:
            if self.db_manager:
                self.db_manager.close()
            logger.info("Enhanced Advisor bağlantıları kapatıldı")
        except Exception as e:
            logger.error(f"Bağlantılar kapatılırken hata: {e}")


# Mevcut sistem sınıflarını import et (gerçek implementasyonda bu dosyalar ayrı olacak)
# Şimdilik mevcut kodu buraya dahil edeceğiz
import numpy as np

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
            results = self.execute_query(query, (game_id,))
            return results[0] if results else {}
        except Exception as e:
            logger.error(f"Oyun detayları alınırken hata: {e}")
            return {}
    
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


def run_enhanced_test_queries():
    """Gelişmiş test sorgularını çalıştırır"""
    test_queries = [
        # Konseptsel sorgular
        "sanatsal bir oyun",
        "edebi bir oyun öner",
        "fikir zorlayan oyun",
        
        # Teknoloji sorguları
        "virtual reality oyun",
        "vr oyun önerisi",
        "ray tracing destekli oyun",
        
        # Olumsuz kısıtlamalar
        "sadece singleplayer oyun",
        "multiplayer olmasın",
        "tek başına oynanabilen oyun",
        
        # Spesifik oyunlar
        "mafia 2 gibi oyunlar",
        "gta 5 benzeri",
        "witcher tarzı oyun",
        
        # Karmışık sorgular
        "sanatsal ve tek oyunculu bir oyun",
        "vr destekli multiplayer oyun",
        "edebi ve sadece singleplayer"
    ]
    
    print("\n" + "="*80)
    print("TRANSFORMER ENHANCED ADVISOR TEST SORGULARI")
    print("="*80)
    
    advisor = TransformerEnhancedAdvisor()
    
    try:
        for query in test_queries:
            print(f"\n[Sorgu] '{query}'")
            print("-" * 60)
            
            result = advisor.recommend_games(query)
            
            if 'error' in result:
                print(f"Hata: {result['error']}")
                continue
            
            # Analiz bilgilerini göster
            analysis = result['analysis']
            print(f"Niyet: {analysis['intent']}")
            print(f"Genel Güven: {analysis['confidence_scores']['overall']:.3f}")
            
            if analysis['detected_filters']:
                print("Tespit edilen filtreler:")
                for filter_info in analysis['detected_filters']:
                    print(f"  - {filter_info['type']}: {filter_info['value']} "
                          f"(Güven: {filter_info['confidence']:.3f}, Kaynak: {filter_info['source']})")
            
            if analysis['alternative_suggestions']:
                print(f"Alternatif öneriler: {', '.join(analysis['alternative_suggestions'])}")
            
            # Önerileri göster
            for i, rec in enumerate(result['recommendations'][:3], 1):
                print(f"\n{i}. {rec['name']} (Eşleşme: {rec['match_score']}%, Puan: {rec['rating']})")
                if rec['genres']:
                    print(f"   Türler: {rec['genres']}")
                summary = rec['summary'][:100] + "..." if len(rec['summary']) > 100 else rec['summary']
                print(f"   Özet: {summary}")
            
            print("="*60)
    
    finally:
        advisor.close()


def compare_with_original_system():
    """Transformer sistemini orijinal sistemle karşılaştırır"""
    # Orijinal sistemi import et
    try:
        from mod1_optimized import SmartGameAdvisor as OriginalAdvisor
    except ImportError:
        print("Orijinal sistem bulunamadı: mod1_optimized.py")
        return
    
    test_queries = [
        "sanatsal bir oyun",
        "virtual reality oyun",
        "sadece singleplayer",
        "mafia 2 gibi"
    ]
    
    print("\n" + "="*80)
    print("SİSTEM KARŞILAŞTIRMASI")
    print("="*80)
    
    enhanced_advisor = TransformerEnhancedAdvisor()
    original_advisor = OriginalAdvisor()
    
    try:
        for query in test_queries:
            print(f"\n[Karşılaştırma] '{query}'")
            print("-" * 60)
            
            # Enhanced sistem
            enhanced_result = enhanced_advisor.recommend_games(query)
            print(f"Enhanced System - {len(enhanced_result['recommendations'])} sonuç")
            if enhanced_result['recommendations']:
                top_enhanced = enhanced_result['recommendations'][0]
                print(f"  1. {top_enhanced['name']} (Eşleşme: {top_enhanced['match_score']}%)")
            
            # Orijinal sistem
            original_result = original_advisor.recommend_games(query)
            print(f"Original System - {len(original_result['recommendations'])} sonuç")
            if original_result['recommendations']:
                top_original = original_result['recommendations'][0]
                print(f"  1. {top_original['name']} (Eşleşme: {top_original['match_score']}%)")
            
            print("="*60)
    
    finally:
        enhanced_advisor.close()
        original_advisor.close()


def main():
    """Ana fonksiyon"""
    print("Transformer Enhanced Game Advisor")
    print("=" * 60)
    
    # Gerekli kütüphanelerin kontrolü
    try:
        import chromadb
        from sentence_transformers import SentenceTransformer
        import numpy as np
    except ImportError as e:
        print(f"Eksik kütüphane: {e}")
        print("Lütfen aşağıdaki komutla kurulum yapın:")
        print("pip install chromadb sentence-transformers numpy")
        return
    
    # Test sorgularını çalıştır
    run_enhanced_test_queries()
    
    # Karşılaştırma yap
    compare_with_original_system()
    
    # Interactive mod
    print("\n" + "="*80)
    print("INTERAKTİF MOD")
    print("="*80)
    print("Çıkmak için 'exit' yazabilirsiniz.")
    
    advisor = TransformerEnhancedAdvisor()
    
    try:
        while True:
            try:
                query = input("\n>> Ne tür bir oyun arıyorsunuz? ").strip()
                if query.lower() == 'exit':
                    print("Görüşmek üzere!")
                    break
                if not query:
                    continue
                
                print("\n" + "="*70)
                result = advisor.recommend_games(query)
                
                if 'error' in result:
                    print(f"Hata: {result['error']}")
                    continue
                
                if not result['recommendations']:
                    print("Bu sorgu için uygun bir oyun bulunamadı.")
                    if result['analysis']['alternative_suggestions']:
                        print(f"Alternatif öneriler: {', '.join(result['analysis']['alternative_suggestions'])}")
                else:
                    print(f"\n{len(result['recommendations'])} oyun bulundu:")
                    
                    # Analiz bilgilerini göster
                    analysis = result['analysis']
                    print(f"Niyet: {analysis['intent']} (Güven: {analysis['confidence_scores']['overall']:.3f})")
                    
                    if analysis['detected_filters']:
                        print("Tespit edilen filtreler:")
                        for filter_info in analysis['detected_filters']:
                            print(f"  - {filter_info['value']} (Güven: {filter_info['confidence']:.3f})")
                    
                    for i, rec in enumerate(result['recommendations'], 1):
                        print(f"\n{i}. {rec['name']} (Eşleşme: {rec['match_score']}%, Puan: {rec['rating']})")
                        if rec['genres']:
                            print(f"   Türler: {rec['genres']}")
                        if rec['summary']:
                            summary = rec['summary'][:150] + "..." if len(rec['summary']) > 150 else rec['summary']
                            print(f"   Özet: {summary}")
                
                print("="*70)
                
            except KeyboardInterrupt:
                print("\nÇıkış yapılıyor...")
                break
            except Exception as e:
                logger.error(f"Interactive mod hatası: {e}")
                print(f"Bir hata oluştu: {e}")
    
    finally:
        advisor.close()


if __name__ == "__main__":
    main()