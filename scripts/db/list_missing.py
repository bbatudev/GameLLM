import sqlite3
conn = sqlite3.connect('data/database/game_assistant.db')
cursor = conn.cursor()
cursor.execute("SELECT id, name FROM oyunlar WHERE storyline IS NULL OR storyline = ''")
for r in cursor.fetchall():
    print(f"{r[0]}|{r[1]}")
conn.close()
