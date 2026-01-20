import sqlite3
import os

db_path = 'data/database/game_assistant.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Boş storyline sayısı
cursor.execute("SELECT COUNT(*) FROM oyunlar WHERE storyline IS NULL OR storyline = ''")
empty_story = cursor.fetchone()[0]
print(f"Boş storyline sayısı: {empty_story}")

# Kalan İngilizce özetler (tahmini) - Daha sıkı kontrol
# Sadece 'summary' içinde bariz İngilizce kelimelere bakıyoruz
keywords = ['the', 'and', 'with', 'game', 'player', 'world', 'this', 'that']
cursor.execute("SELECT id, name, summary FROM oyunlar")
rows = cursor.fetchall()

eng_games = []
for r in rows:
    summary = r[2] if r[2] else ""
    summary_lower = summary.lower()
    match_count = sum(1 for k in keywords if f' {k} ' in f' {summary_lower} ')
    if match_count >= 2: # Eşik değerini 2'ye düşürdüm
        eng_games.append(r[1])

print(f"Olası İngilizce Özeti Olanlar ({len(eng_games)}):")
for name in eng_games[:10]:
    print(f" - {name}")

# Boş storyline olanların listesi (ilk 20)
if empty_story > 0:
    print(f"\nBoş Storyline Olanlar (İlk 20):")
    cursor.execute("SELECT name FROM oyunlar WHERE storyline IS NULL OR storyline = '' LIMIT 20")
    for row in cursor.fetchall():
        print(f" - {row[0]}")

conn.close()
