# -*- coding: utf-8 -*-
"""
RAG + Fine-tuned Model Entegrasyonu
===================================
Bu script, ChromaDB'den bağlam çekip fine-tuned modele besler.

Kullanım:
1. Önce modeli Unsloth ile fine-tune et
2. GGUF'u Ollama'ya yükle
3. Bu script'i çalıştır
"""

import json
import chromadb
from chromadb.config import Settings
from typing import Optional
import requests  # Ollama API için

# =============================================================================
# AYARLAR
# =============================================================================
CHROMA_DB_PATH = "data/database/chroma_db"
OLLAMA_MODEL = "game-characters"  # Fine-tuned model adı
OLLAMA_URL = "http://localhost:11434/api/generate"

# =============================================================================
# CHROMA DB BAĞLANTISI
# =============================================================================
def get_chroma_client():
    """ChromaDB client'ı başlat."""
    return chromadb.PersistentClient(path=CHROMA_DB_PATH)

def get_character_context(client, character_name: str, query: str, n_results: int = 3) -> str:
    """
    Karakter için RAG bağlamı çek.
    
    Args:
        client: ChromaDB client
        character_name: Karakter adı (örn: "Geralt of Rivia")
        query: Kullanıcı sorusu
        n_results: Kaç sonuç getirileceği
    
    Returns:
        Bağlam metni
    """
    try:
        collection = client.get_collection("characters")
        
        # Karakter adı + sorgu ile ara
        search_query = f"{character_name} {query}"
        
        results = collection.query(
            query_texts=[search_query],
            n_results=n_results,
            where={"name": character_name} if character_name else None
        )
        
        if not results["documents"] or not results["documents"][0]:
            return ""
        
        # Sonuçları birleştir
        context_parts = []
        for doc, metadata in zip(results["documents"][0], results["metadatas"][0]):
            context_parts.append(doc)
        
        return "\n\n".join(context_parts)
    
    except Exception as e:
        print(f"RAG hatası: {e}")
        return ""

# =============================================================================
# KARAKTER BİLGİSİ YÜKLE
# =============================================================================
def load_character_data(character_name: str) -> Optional[dict]:
    """karakterler.json'dan karakter bilgisi yükle."""
    try:
        with open("data/karakterler.json", "r", encoding="utf-8") as f:
            characters = json.load(f)
        
        for char in characters:
            if char["name"].lower() == character_name.lower():
                return char
        return None
    except Exception as e:
        print(f"Karakter yükleme hatası: {e}")
        return None

def build_character_context(char_data: dict) -> str:
    """Karakter verisinden bağlam oluştur."""
    parts = []
    
    if char_data.get("personality"):
        parts.append(f"Kişilik: {char_data['personality']}")
    
    if char_data.get("backstory"):
        parts.append(f"Geçmiş: {char_data['backstory']}")
    
    if char_data.get("speaking_style"):
        parts.append(f"Konuşma Tarzı: {char_data['speaking_style']}")
    
    if char_data.get("game"):
        parts.append(f"Oyun: {char_data['game']}")
    
    return "\n\n".join(parts)

# =============================================================================
# OLLAMA API
# =============================================================================
def generate_with_ollama(
    character_name: str,
    user_message: str,
    context: str = "",
    temperature: float = 0.7,
    max_tokens: int = 512
) -> str:
    """
    Ollama API ile cevap üret.
    
    Args:
        character_name: Karakter adı
        user_message: Kullanıcı mesajı
        context: RAG bağlamı
        temperature: Yaratıcılık seviyesi
        max_tokens: Maksimum token sayısı
    
    Returns:
        Model cevabı
    """
    # System prompt
    system_prompt = f"{character_name} olarak cevap ver."
    
    # Bağlam varsa ekle
    if context:
        system_prompt += f"\n\nKarakter Bilgisi:\n{context}"
    
    # Ollama API isteği
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": user_message,
        "system": system_prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens,
        }
    }
    
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=60)
        response.raise_for_status()
        return response.json().get("response", "")
    except requests.exceptions.ConnectionError:
        return "❌ Ollama çalışmıyor. 'ollama serve' komutunu çalıştırın."
    except Exception as e:
        return f"❌ Hata: {e}"

# =============================================================================
# ANA CHAT FONKSİYONU
# =============================================================================
def chat_with_character(
    character_name: str,
    user_message: str,
    use_rag: bool = True,
    use_character_db: bool = True
) -> str:
    """
    Karakter ile sohbet et.
    
    Args:
        character_name: Karakter adı
        user_message: Kullanıcı mesajı
        use_rag: ChromaDB RAG kullan
        use_character_db: karakterler.json'dan bilgi çek
    
    Returns:
        Karakter cevabı
    """
    context_parts = []
    
    # 1. Karakter bilgisi yükle
    if use_character_db:
        char_data = load_character_data(character_name)
        if char_data:
            context_parts.append(build_character_context(char_data))
    
    # 2. RAG bağlamı çek
    if use_rag:
        try:
            client = get_chroma_client()
            rag_context = get_character_context(client, character_name, user_message)
            if rag_context:
                context_parts.append(f"İlgili Bilgi:\n{rag_context}")
        except Exception as e:
            print(f"RAG uyarısı: {e}")
    
    # 3. Bağlamı birleştir
    full_context = "\n\n---\n\n".join(context_parts) if context_parts else ""
    
    # 4. Cevap üret
    return generate_with_ollama(character_name, user_message, full_context)

# =============================================================================
# İNTERAKTİF CHAT
# =============================================================================
def interactive_chat():
    """İnteraktif sohbet modu."""
    print("=" * 60)
    print("🎮 Oyun Karakterleri Chat - RAG + Fine-tuned Model")
    print("=" * 60)
    print("\nKomutlar:")
    print("  /karakter <isim>  - Karakter değiştir")
    print("  /rag on/off       - RAG aç/kapat")
    print("  /quit             - Çıkış")
    print("=" * 60)
    
    current_character = "Geralt of Rivia"
    use_rag = True
    
    print(f"\n🎭 Aktif Karakter: {current_character}")
    print(f"📚 RAG: {'Açık' if use_rag else 'Kapalı'}")
    
    while True:
        try:
            user_input = input("\n❓ Sen: ").strip()
            
            if not user_input:
                continue
            
            # Komutları kontrol et
            if user_input.startswith("/"):
                parts = user_input.split(maxsplit=1)
                cmd = parts[0].lower()
                
                if cmd == "/quit":
                    print("👋 Görüşürüz!")
                    break
                
                elif cmd == "/karakter" and len(parts) > 1:
                    current_character = parts[1]
                    print(f"🎭 Karakter değiştirildi: {current_character}")
                    continue
                
                elif cmd == "/rag":
                    if len(parts) > 1:
                        use_rag = parts[1].lower() in ["on", "açık", "true", "1"]
                    else:
                        use_rag = not use_rag
                    print(f"📚 RAG: {'Açık' if use_rag else 'Kapalı'}")
                    continue
                
                else:
                    print("❌ Bilinmeyen komut")
                    continue
            
            # Cevap al
            print(f"\n💬 {current_character}:", end=" ")
            response = chat_with_character(
                current_character,
                user_input,
                use_rag=use_rag
            )
            print(response)
            
        except KeyboardInterrupt:
            print("\n👋 Görüşürüz!")
            break

# =============================================================================
# TEST
# =============================================================================
def test_rag_integration():
    """RAG entegrasyonunu test et."""
    print("=" * 60)
    print("🧪 RAG Entegrasyon Testi")
    print("=" * 60)
    
    test_cases = [
        ("Geralt of Rivia", "Ciri hakkında ne düşünüyorsun?"),
        ("Kratos", "Oğlun Atreus'a ne öğrettin?"),
        ("Arthur Morgan", "Dutch hakkında ne düşünüyorsun?"),
        ("Johnny Silverhand", "Arasaka'yı neden yıkmak istiyorsun?"),
    ]
    
    for character, question in test_cases:
        print(f"\n{'='*40}")
        print(f"👤 {character}")
        print(f"❓ {question}")
        print("-" * 40)
        
        # RAG olmadan
        print("\n📭 RAG KAPALI:")
        response_no_rag = chat_with_character(character, question, use_rag=False)
        print(response_no_rag[:300] + "..." if len(response_no_rag) > 300 else response_no_rag)
        
        # RAG ile
        print("\n📬 RAG AÇIK:")
        response_with_rag = chat_with_character(character, question, use_rag=True)
        print(response_with_rag[:300] + "..." if len(response_with_rag) > 300 else response_with_rag)

# =============================================================================
# MAIN
# =============================================================================
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        test_rag_integration()
    else:
        interactive_chat()
