<div align="center">

# 🎮 NLP Game Character Assistant

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![ChromaDB](https://img.shields.io/badge/Vector%20DB-ChromaDB-green)](https://www.trychroma.com/)
[![LLM](https://img.shields.io/badge/AI-Llama--3-orange)](https://ollama.ai/)
[![Architecture](https://img.shields.io/badge/Architecture-Modular-purple)](#-architecture)

**An intelligent ecosystem bridging the gap between gamers and their digital worlds.**

[🇹🇷 Türkçe İnceleme](#-nlp-oyun-karakter-asistanı-inceleme) | [🇺🇸 English Overview](#-nlp-game-character-assistant-overview)

![GameLLM GUI](assets/Gui%20giris.jpeg)

</div>

---

# 🇺🇸 NLP Game Character Assistant: Overview

This project is not just a chatbot or a simple recommendation engine. It is a comprehensive **AI-driven ecosystem** designed to understand gamers' intent, simulate authentic character personalities, and provide deep, context-aware interactions.

By combining **Vector Search (Semantic Understanding)** with **SQL (Structured Precision)** and **Fine-Tuned LLMs (Creative Generation)**, this system offers a level of depth that standard rule-based assistants cannot match.

## 🏛️ The Three Pillars

The system is built upon three distinct, specialized modules working in harmony:

### 1. The Analyst (Smart Game Advisor)
*Beyond matching keywords, it understands "vibe".*

*   **Hybrid Search Architecture**: Combines the precision of SQL filters (Rating > 80, Genre = RPG) with the nuance of Vector Search ("I want a game that feels like a lonely journey in a ruined world").
*   **Intelligent Filtering**: Automatically extracts constraints from natural language. If you ask for "horror games from 2020", it understands 'Horror' is a genre and '2020' is a date, without manual toggles.
*   **Color-Coded Analysis**: Provides visually distinct, ranked recommendations explaining *why* a game was chosen.

![The Analyst Example](assets/Mod1%20ornek.jpeg)

### 2. The Performer (Character Interaction System)
*Not just text generation, but roleplay simulation.*

*   **Distinct Personality Families**: Characters aren't just one-off prompts. They belong to 9 carefully crafted "Personality Families" (e.g., The Stoic, The Chaotic, The Noir Narrator) to ensure consistent voice.
*   **RAG (Retrieval-Augmented Generation)**: Characters "know" their world. When you ask Geralt about Ciri, the system retrieves relevant lore chunks from the vector database, ensuring the AI responses are lore-accurate, not hallucinations.
*   **Fine-Tuned Models**: We didn't just use base Llama-3. Instead, we used **LoRA (Low-Rank Adaptation)** fine-tuning on a curated dataset of thousands of character dialogues to capture specific nuances, idioms, and speech patterns.

<div align="center">
  <img src="assets/Mod2%20konusulacak%20karakter%20secim%20ekrani.jpeg" alt="Character Selection" width="45%">
  <img src="assets/Mod2%20chat%20ornegi.jpeg" alt="Roleplay Example" width="45%">
</div>

### 3. The Matchmaker (Psychological Profiling)
*Finding your digital mirror.*

*   **Vector-Based Matching**: Unlike traditional quizzes that use simple if/else logic (`if answer==A then points+=5`), this module maps user answers into a high-dimensional vector space.
*   **Semantic Resonance**: It measures the cosine similarity between your "personality vector" and the vectors of hundreds of game characters to find your true psychological counterpart.

<div align="center">
  <img src="assets/MOD3%20soru%20ornegi.jpeg" alt="Matchmaker Question" width="45%">
  <img src="assets/Mod3%20sonuc%20ornegi.jpeg" alt="Matchmaker Result" width="45%">
</div>

## � Technical Philosophy

### Why Hybrid Search?
Pure vector search can be "dreamy" but inaccurate with hard constraints (giving you a 70-rated game when you asked for 90+). Pure SQL is precise but blind to context. By merging them, we get the best of both worlds: **Semantic understanding with mathematical precision.**

### Why Local AI?
This project is designed to run locally using **Ollama** and **ChromaDB**. This ensures:
*   **Privacy**: Your conversations and data never leave your machine.
*   **Speed**: No network latency for database lookups.
*   **Ownership**: You own the models, the data, and the experience.

---

<br><br>

# 🇹🇷 NLP Oyun Karakter Asistanı: İnceleme

[⬆️ Back to Top / Yukarı Dön](#-nlp-game-character-assistant)

![GameLLM Arayüz](assets/Gui%20giris.jpeg)

Bu proje basit bir chatbot veya öneri motoru değildir. Oyuncuların niyetini anlamak, otantik karakter kişiliklerini simüle etmek ve derin, bağlam odaklı etkileşimler sunmak için tasarlanmış kapsamlı bir **Yapay Zeka Ekosistemidir**.

**Vektör Arama (Anlamsal Anlama)**, **SQL (Yapısal Hassasiyet)** ve **Fine-Tuned LLM'leri (Yaratıcı Üretim)** birleştirerek, standart kural tabanlı asistanların sunamayacağı bir derinlik sunar.

## 🏛️ Üç Temel Sütun

Sistem, uyum içinde çalışan üç farklı ve özelleşmiş modül üzerine inşa edilmiştir:

### 1. Analist (Akıllı Oyun Danışmanı)
*Sadece kelimeleri değil, "atmosferi" anlar.*

*   **Hibrit Arama Mimarisi**: SQL filtrelerinin kesinliğini (Puan > 80, Tür = RPG) Vektör Aramasının nüansıyla ("Yıkılmış bir dünyada yalnız hissettiren bir yolculuk istiyorum") birleştirir.
*   **Akıllı Filtreleme**: Doğal dilden kısıtlamaları otomatik olarak çıkarır. "2020 yapımı korku oyunları" dediğinizde, 'Korku'nun bir tür ve '2020'nin bir tarih olduğunu manuel ayar gerektirmeden anlar.
*   **Görsel Analiz**: Oyunların *neden* seçildiğini açıklayan, renk kodlu ve sıralı öneriler sunar.

![Analist Örneği](assets/Mod1%20ornek.jpeg)

### 2. Aktör (Karakter Etkileşim Sistemi)
*Sadece metin üretimi değil, rol yapma simülasyonu.*

*   **Özgün Kişilik Aileleri**: Karakterler sadece basit promptlardan ibaret değildir. Tutarlı bir ses tonu sağlamak için 9 özenle hazırlanmış "Kişilik Ailesine" (örn: Stoik, Kaotik, Noir Anlatıcı) aittirler.
*   **RAG (Bilgi Destekli Üretim)**: Karakterler dünyalarını "tanır". Geralt'a Ciri'yi sorduğunuzda, sistem vektör veritabanından ilgili hikaye parçalarını çeker ve AI cevabının uydurma değil, hikayeye sadık olmasını sağlar.
*   **Fine-Tuned Modeller**: Sadece temel Llama-3 kullanmadık. Bunun yerine, binlerce karakter diyaloğundan oluşan özel bir veri seti üzerinde **LoRA (Low-Rank Adaptation)** eğitimi uygulayarak karakterlerin nüanslarını, deyimlerini ve konuşma kalıplarını modele öğrettik.

<div align="center">
  <img src="assets/Mod2%20konusulacak%20karakter%20secim%20ekrani.jpeg" alt="Karakter Seçimi" width="45%">
  <img src="assets/Mod2%20chat%20ornegi.jpeg" alt="Rol Yapma Örneği" width="45%">
</div>

### 3. Çöpçatan (Psikolojik Profilleme)
*Dijital aynanızı bulur.*

*   **Vektör Tabanlı Eşleştirme**: Basit if/else mantığı kullanan geleneksel testlerin aksine (`cevap==A ise puan+=5`), bu modül cevaplarınızı çok boyutlu bir vektör uzayına haritalar.
*   **Anlamsal Rezonans**: "Kişilik vektörünüz" ile yüzlerce oyun karakterinin vektörleri arasındaki kosinüs benzerliğini ölçerek gerçek psikolojik eşinizi bulur.

<div align="center">
  <img src="assets/MOD3%20soru%20ornegi.jpeg" alt="Çöpçatan Soru" width="45%">
  <img src="assets/Mod3%20sonuc%20ornegi.jpeg" alt="Çöpçatan Sonuç" width="45%">
</div>

## 🧠 Teknik Felsefe

### Neden Hibrit Arama?
Saf vektör arama bazen "hayalperest" olabilir ve kesin kısıtlamalarda hata yapabilir (90+ puan isterken 70 puanlık oyun önermek gibi). Saf SQL ise kesindir ama bağlama kördür. İkisini birleştirerek her iki dünyanın en iyisini elde ediyoruz: **Matematiksel kesinlik ile anlamsal kavrayış.**

### Neden Yerel AI?
Bu proje **Ollama** ve **ChromaDB** kullanarak tamamen yerel çalışacak şekilde tasarlanmıştır. Bu şunları sağlar:
*   **Gizlilik**: Konuşmalarınız ve verileriniz asla bilgisayarınızdan dışarı çıkmaz.
*   **Hız**: Veritabanı sorguları için ağ gecikmesi yaşanmaz.
*   **Sahiplik**: Modellere, veriye ve deneyime tamamen siz sahipsiniz.
