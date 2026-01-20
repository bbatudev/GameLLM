# Oyun Öneri Sistemi - GUI Arayüzü

## Açıklama

Bu proje, oyun öneri sistemi için tkinter tabanlı grafiksel kullanıcı arayüzü (GUI) sağlar. Tüm üç modu (Mod1, Mod2, Mod3) destekler.

## Özellikler

### Mod 1: Akıllı Oyun Danışmanı
- Gelişmiş filtreleme ile oyun önerileri
- Tür, tema, mod, perspektif ve puan filtreleri
- Negatif filtreleme (hariç tutma)
- Çocuk güvenliği filtreleri
- Sorgu geçmişini kaydetme/yükleme

### Mod 2: Karakter Sohbeti
- Oyun karakterleriyle sohbet etme
- LLM + RAG ile zenginleştirilmiş yanıtlar
- Karakter bilgisi paneli
- Bağlam ve hikaye kullanım göstergeleri
- Sohbet geçmişini kaydetme/yükleme

### Mod 3: Kişilik Testi
- 20 soruluk kişilik testi
- Kişilik analizine göre karakter eşleştirme
- İlerleme göstergesi
- Test sonuçlarını kaydetme/yükleme

## Kurulum

### Gereksinimler

```bash
pip install chromadb sentence-transformers transformers torch peft
```

### Veritabanı Hazırlığı

Mod1 ve Mod3 için ChromaDB veritabanının hazırlanmış olması gerekir:

```bash
cd scripts/db
python setup_chroma_db.py
```

Mod2 için karakter verilerinin hazırlanmış olması gerekir.

## Kullanım

### GUI Uygulamasını Başlatma

```bash
python src/gui/mod_gui.py
```

### Ekran Akışı

1. **Oyun Bilgisi Ekranı**: Sistem hakkında bilgi ve mevcut modlar
2. **Mod Seçimi Ekranı**: Mod1, Mod2 veya Mod3 seçimi
3. **Mod İçi Özelleştirme**: Seçilen modun özellikleri

### Mod1 Kullanımı

1. Mod1 sekmesine gidin
2. Aramak istediğiniz oyun türünü sorgu alanına girin
3. "Ara" butonuna tıklayın
4. Sonuçları ve aktif filtreleri görün
5. Filtreleri kaydetmek için "Kaydet" butonunu kullanın

### Mod2 Kullanımı

1. Mod2 sekmesine gidin
2. Açılır menüden bir karakter seçin
3. "Yükle" butonuna tıklayarak karakter bilgilerini görün
4. Mesajınızı girin ve "Gönder" butonuna tıklayın
5. Karakter yanıtını ve bağlam/hikaye göstergelerini görün
6. Sohbet geçmişini kaydetmek için "Kaydet" butonunu kullanın

### Mod3 Kullanımı

1. Mod3 sekmesine gidin
2. Her soruyu okuyun ve seçeneklerden birini seçin
3. Tüm 20 soruyu tamamlayın
4. Sonuç ekranında eşleşen karakteri görün
5. Test sonuçlarını kaydetmek için "Kaydet" butonunu kullanın

## Kullanıcı Özelleştirmeleri

Kullanıcı özelleştirmeleri `data/user_data/user_customizations.json` dosyasında saklanır:

- Mod1 son sorguları ve filtreleri
- Mod2 sohbet geçmişi ve seçilen karakter
- Mod3 test sonuçları

## Dil Desteği

Uygulama sadece Türkçe dil desteği sağlar.

## Dosya Yapısı

```
src/gui/
├── __init__.py          # Paket başlatma dosyası
├── mod_gui.py          # Ana GUI uygulaması
└── README.md           # Bu dosya
```

## Sorun Giderme

### Mod1 Hataları

- **Veritabanı bulunamadı**: SQLite veritabanının `data/database/game_assistant.db` yolunda olduğundan emin olun
- **Vektör veritabanı hatası**: ChromaDB'nin `data/database/chroma_db_bge_m3` yolunda olduğundan emin olun

### Mod2 Hataları

- **Model yüklenemedi**: Model dosyalarının `models/` yolunda olduğundan emin olun
- **Karakter bulunamadı**: Karakter JSON dosyalarının `src/modules/mod2/simdilik surada/` yolunda olduğundan emin olun

### Mod3 Hataları

- **Sonuç bulunamadı**: Karakter vektör veritabanının hazır olduğundan emin olun

## Geliştirme

### Kod Yapısı

- `ModGUI`: Ana uygulama sınıfı
- `_create_info_screen()`: Oyun bilgisi ekranı
- `_create_modes_screen()`: Mod seçimi ekranı
- `_create_mod1_tab()`: Mod1 sekmesi
- `_create_mod2_tab()`: Mod2 sekmesi
- `_create_mod3_tab()`: Mod3 sekmesi
- Lazy loading: Modüller sadece ilk kullanımda yüklenir

### Modül Entegrasyonu

GUI, mevcut modül sınıflarını doğrudan kullanır:

- `SmartGameAdvisor` (mod1_new.py)
- `Mod2RAGChat` (mod2_rag_chat.py)
- `PersonalityTest` (character_test.py)

## Lisans

Bu proje, oyun öneri sistemi için GUI arayüzü olarak geliştirilmiştir.
