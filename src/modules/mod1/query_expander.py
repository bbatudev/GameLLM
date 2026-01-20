"""
Sorgu Genişletme Modülü - Türkçe Sorguyu İngilizceye Çevirme
=============================================================
Kullanıcının Türkçe sorgusunu analiz edip, İngilizce anahtar kelimelerle zenginleştirir.
Bu, semantic search'ün başarısını arttırır.
"""

import re
from typing import List, Tuple

class QueryExpander:
    """Sorguyu Türkçe-İngilizce kelime eşlemesiyle zenginleştir"""
    
    def __init__(self):
        # Türkçe -> İngilizce kelime haritası (oyun/gameplay terimleri)
        self.translation_map = {
            # Tür (Genre)
            'aksiyon': 'action',
            'rpg': 'rpg role-playing',
            'macera': 'adventure',
            'strateji': 'strategy',
            'yarış': 'racing',
            'korku': 'horror',
            'fps': 'first person shooter',
            'simülasyon': 'simulator simulation',
            'spor': 'sport sports',
            'bulmaca': 'puzzle',
            'platform': 'platformer',
            'metroidvania': 'metroidvania',
            
            # Tema (Theme)
            'fantastik': 'fantasy',
            'bilim kurgu': 'science fiction sci-fi',
            'sci-fi': 'science fiction',
            'tarih': 'historical',
            'savaş': 'warfare',
            'komedi': 'comedy',
            'hayatta kalma': 'survival',
            'gizem': 'mystery',
            'polisiye': 'detective noir',
            
            # Gameplay
            'açık dünya': 'open world',
            'sandbox': 'sandbox',
            'multiplayer': 'multiplayer',
            'çok oyunculu': 'multiplayer',
            'tek oyunculu': 'single player',
            'co-op': 'cooperative',
            'pve': 'pve',
            'pvp': 'pvp',
            'mmo': 'mmo massively multiplayer',
            'koop': 'cooperative co-op',
            
            # Perspektif
            'birinci şahıs': 'first person',
            'üçüncü şahıs': 'third person',
            'üstten görünüş': 'isometric bird view',
            '2d': 'side scrolling 2d',
            'izometrik': 'isometric',
            
            # Karakter Türleri
            'superhero': 'superhero',
            'anti-hero': 'anti-hero',
            'anti kahraman': 'anti-hero',
            'orc': 'orc',
            'elf': 'elf',
            'İnsan': 'human',
            'robot': 'robot',
            'android': 'android',
            
            # Mekanikler
            'stealth': 'stealth',
            'gizlilik': 'stealth',
            'puzzle': 'puzzle',
            'bulmaca': 'puzzle',
            'combat': 'combat',
            'savaş': 'combat',
            'parkour': 'parkour',
            'crafting': 'crafting',
            'üretim': 'crafting',
            'moral': 'moral choices dialogue',
            
            # Koşullar
            'zor': 'difficult hard challenging',
            'easy': 'easy casual',
            'casual': 'casual',
            'hardcore': 'hardcore',
            'roguelike': 'roguelike',
            'roguelite': 'roguelike roguelite',
            
            # Stüdyo/Seriler
            'batman': 'batman arkham',
            'witcher': 'witcher geralt',
            'fallout': 'fallout post-apocalyptic',
            'skyrim': 'skyrim elder scrolls',
            'gta': 'grand theft auto',
            'gow': 'god of war kratos',
            'uncharted': 'uncharted nathan drake',
            'last of us': 'last of us tlou',
            'halo': 'halo master chief',
            'destiny': 'destiny looter shooter',
            'borderlands': 'borderlands loot shooter',
            'fortnite': 'fortnite battle royale',
            'apex': 'apex legends',
            'valorant': 'valorant tactical',
            'csgo': 'counter-strike tactical shooter',
        }
    
    def expand(self, query: str) -> str:
        """
        Sorguyu Türkçe-İngilizce çevirilerle genişlet.
        
        Args:
            query: Orijinal sorgu (Türkçe/İngilizce karışık)
        
        Returns:
            Genişletilmiş sorgu
        """
        query_lower = query.lower()
        expanded_terms = [query]  # Orijinal sorgu daima dahil
        
        # Her çeviri eşlemesini kontrol et
        for turkish, english in self.translation_map.items():
            # Kelimeyi sorguda ara (kelime sınırları ile)
            pattern = rf'\b{re.escape(turkish)}\b'
            if re.search(pattern, query_lower):
                expanded_terms.append(english)
        
        # Genişletilmiş sorguyu birleştir
        expanded_query = ' '.join(expanded_terms)
        
        # Duplikasyonları kaldır (tutarlılık için)
        unique_words = []
        seen = set()
        for word in expanded_query.split():
            word_lower = word.lower()
            if word_lower not in seen:
                unique_words.append(word)
                seen.add(word_lower)
        
        return ' '.join(unique_words)

# Global instance
_expander = None

def get_expander() -> QueryExpander:
    """QueryExpander singleton'ını döndür"""
    global _expander
    if _expander is None:
        _expander = QueryExpander()
    return _expander

# Test
if __name__ == '__main__':
    expander = get_expander()
    
    test_queries = [
        "aksiyon oyunları",
        "rpg ve fantastik oyunlar",
        "çok oyunculu fps oyunları",
        "korku türünde olmayan adventure",
        "battle royale oyunları",
    ]
    
    for q in test_queries:
        expanded = expander.expand(q)
        print(f"Orijinal: {q}")
        print(f"Genişletilmiş: {expanded}\n")
