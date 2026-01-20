"""
İngilizce Oyun Özetlerini Türkçeye Çevirme Scripti
==================================================
Bu script, game_assistant.db'deki İngilizce özetleri tespit eder ve
Google Translate API (ücretsiz deep-translator) ile Türkçeye çevirir.

Kullanım:
    pip install deep-translator
    python scripts/db/translate_summaries.py
"""

import sqlite3
import os
import time

# deep-translator kurulu değilse kur
try:
    from deep_translator import GoogleTranslator
except ImportError:
    print("deep-translator kurulu değil, kurulum yapılıyor...")
    os.system('pip install deep-translator')
    from deep_translator import GoogleTranslator

# Veritabanı yolu
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
DB_PATH = os.path.join(PROJECT_ROOT, 'data', 'database', 'game_assistant.db')

# İngilizce tespit için anahtar kelimeler
ENGLISH_KEYWORDS = ['the', 'and', 'you', 'with', 'for', 'are', 'that', 'this', 
                    'from', 'your', 'have', 'will', 'been', 'their', 'player', 
                    'game', 'world', 'into', 'can', 'must', 'where', 'through']

def is_english(text):
    """Metnin İngilizce olup olmadığını kontrol eder"""
    if not text:
        return False
    text_lower = text.lower()
    english_count = sum(1 for kw in ENGLISH_KEYWORDS if f' {kw} ' in f' {text_lower} ')
    return english_count >= 3

def translate_to_turkish(text):
    """Metni Türkçeye çevirir"""
    try:
        # Uzun metinleri parçala (Google Translate limit: ~5000 karakter)
        if len(text) > 4500:
            text = text[:4500]
        
        translator = GoogleTranslator(source='en', target='tr')
        translated = translator.translate(text)
        return translated
    except Exception as e:
        print(f"  Çeviri hatası: {e}")
        return None

def main():
    print("=" * 60)
    print("İngilizce Özetleri Türkçeye Çevirme Scripti")
    print("=" * 60)
    
    # Veritabanına bağlan
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # İngilizce özetleri bul
    cursor.execute("SELECT id, name, summary, storyline FROM oyunlar WHERE summary IS NOT NULL AND summary != ''")
    games = cursor.fetchall()
    
    english_games = []
    for game in games:
        game_id, name, summary, storyline = game
        if is_english(summary):
            english_games.append({
                'id': game_id,
                'name': name,
                'summary': summary,
                'storyline': storyline
            })
    
    print(f"\nToplam oyun: {len(games)}")
    print(f"İngilizce özet: {len(english_games)}")
    
    if not english_games:
        print("\nÇevrilecek İngilizce özet bulunamadı!")
        conn.close()
        return
    
    print(f"\n{len(english_games)} oyun çevrilecek...\n")
    
    # Çeviri işlemi
    translated_count = 0
    failed_count = 0
    
    for i, game in enumerate(english_games):
        print(f"[{i+1}/{len(english_games)}] {game['name']}...")
        
        # Summary çevir
        new_summary = translate_to_turkish(game['summary'])
        if new_summary:
            # Storyline varsa ve İngilizceyse onu da çevir
            new_storyline = game['storyline']
            if game['storyline'] and is_english(game['storyline']):
                translated_storyline = translate_to_turkish(game['storyline'])
                if translated_storyline:
                    new_storyline = translated_storyline
            
            # Veritabanını güncelle
            cursor.execute("""
                UPDATE oyunlar 
                SET summary = ?, storyline = ?
                WHERE id = ?
            """, (new_summary, new_storyline, game['id']))
            
            translated_count += 1
            print(f"  ✓ Çevrildi")
        else:
            failed_count += 1
            print(f"  ✗ Başarısız")
        
        # Rate limiting - çok hızlı istek atmamak için
        time.sleep(0.5)
    
    # Değişiklikleri kaydet
    conn.commit()
    conn.close()
    
    print("\n" + "=" * 60)
    print(f"Çeviri tamamlandı!")
    print(f"  - Başarılı: {translated_count}")
    print(f"  - Başarısız: {failed_count}")
    print("=" * 60)

if __name__ == "__main__":
    main()
