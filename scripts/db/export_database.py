#!/usr/bin/env python3
"""
Veritabani Export Scripti
=========================
SQLite veritabanindaki tum verileri JSON formatinda export eder.
"""

import sqlite3
import json
import os
from datetime import datetime

# Veritabani yolu
DB_PATH = 'data/database/game_assistant.db'
EXPORT_DIR = 'data/database/database_export'

def export_table_to_json(table_name, output_dir):
    """Tabloyu JSON olarak export eder"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    try:
        cursor.execute(f"SELECT * FROM {table_name}")
        rows = cursor.fetchall()

        # Row'lari dict'e cevir
        data = [dict(row) for row in rows]

        # Dosya adi olustur
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{table_name}_{timestamp}.json"
        filepath = os.path.join(output_dir, filename)

        # JSON olarak kaydet
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"  [OK] {table_name}: {len(data)} kayit -> {filename}")
        return filename

    except Exception as e:
        print(f"  [HATA] {table_name}: {e}")
        return None
    finally:
        conn.close()

def export_all_tables():
    """Tum tablolari export eder"""
    print("VERITABANI EXPORT BASLATILIYOR")
    print("=" * 50)

    # Export klasorunu kontrol et
    if not os.path.exists(EXPORT_DIR):
        os.makedirs(EXPORT_DIR)
        print(f"[INFO] Export klasoru olusturuldu: {EXPORT_DIR}")

    # Tablolari export et
    tables = [
        'oyunlar', 'karakterler', 'turler', 'temalar',
        'oyun_modlari', 'perspektifler', 'oyun_turler',
        'oyun_temalar', 'oyun_modlar', 'oyun_perspektifler',
        'karakter_oyunlar'
    ]

    exported_files = []
    for table in tables:
        filename = export_table_to_json(table, EXPORT_DIR)
        if filename:
            exported_files.append(filename)

    print("\n" + "=" * 50)
    print(f"[TAMAM] {len(exported_files)} tablo export edildi")
    print(f"[INFO] Export klasoru: {os.path.abspath(EXPORT_DIR)}")

    # Ozet raporu
    print("\n[OZET] Export Edilen Dosyalar:")
    for filename in exported_files:
        print(f"  - {filename}")

    return exported_files

def export_to_single_json():
    """Tum verileri tek bir JSON dosyasina export eder"""
    print("\nTEK DOSYA EXPORT (All-in-One)")
    print("=" * 50)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    all_data = {}

    tables = [
        'oyunlar', 'karakterler', 'turler', 'temalar',
        'oyun_modlari', 'perspektifler', 'oyun_turler',
        'oyun_temalar', 'oyun_modlar', 'oyun_perspektifler',
        'karakter_oyunlar'
    ]

    for table in tables:
        cursor.execute(f"SELECT * FROM {table}")
        rows = cursor.fetchall()
        all_data[table] = [dict(row) for row in rows]
        print(f"  [OK] {table}: {len(all_data[table])} kayit")

    conn.close()

    # Dosya adi olustur
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"game_assistant_complete_{timestamp}.json"
    filepath = os.path.join(EXPORT_DIR, filename)

    # JSON olarak kaydet
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)

    print(f"\n[TAMAM] Tek dosya export edildi: {filename}")
    print(f"[INFO] Konum: {os.path.abspath(filepath)}")

    return filepath

def main():
    """Ana fonksiyon"""
    print("SECENEKLER:")
    print("1. Her tablo ayri JSON dosyasi olarak export")
    print("2. Tum veriler tek JSON dosyasina export")
    print("3. Her ikisi de")

    choice = input("\nSeciminiz (1-3): ").strip()

    if choice == "1":
        export_all_tables()
    elif choice == "2":
        export_to_single_json()
    elif choice == "3":
        export_all_tables()
        export_to_single_json()
    else:
        print("[HATA] Gecersiz secim!")

if __name__ == "__main__":
    main()