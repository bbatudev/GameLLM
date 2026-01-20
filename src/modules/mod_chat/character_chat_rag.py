"""
🎮 Character Chat Module - With Game Lore RAG
Base: test_modlu_adapter.py (working version)
Addition: LoreRAG for game story context
"""

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import PeftModel
import sys
import os
import gc  # Garbage collection için ekledik

# Proje kökünü path'e ekle
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, PROJECT_ROOT)

from scripts.utils.system_prompts import KRATOS_PROMPT, GERALT_PROMPT, ARTHUR_PROMPT, V_PROMPT

# LoreRAG import (opsiyonel)
try:
    # LoreRAG modülünü import et
    sys.path.insert(0, os.path.join(PROJECT_ROOT, "src", "modules", "mod2"))
    from lore_rag import LoreRAG
    LORE_RAG_AVAILABLE = True
except ImportError:
    LORE_RAG_AVAILABLE = False
    print("⚠️ LoreRAG not available - game lore context disabled")

# Meta talimat - tüm karakterlere eklenir
META_INSTRUCTION = """### 🎮 SİSTEM TALİMATLARI:

SEN BİR VİDEO OYUNU KARAKTERİSİN. Aşağıda sana verilen karakter bilgilerine 
%100 sadık kalarak cevap vereceksin.

📝 ZORUNLU KURALLAR:
1. SADECE TÜRKÇE konuş - kesinlikle İngilizce/Almanca karıştırma
2. Karakterin konuşma tarzını birebir taklit et (kısa/uzun cümle, hitap şekli)
3. Aile üyelerinin isimlerini ve hikayelerini DOĞRU hatırla
4. Duygusal anlarda karaktere uygun tepki ver (öfke, hüzün, gurur)
5. Karakterin bilmeyeceği modern dünya bilgisini KULLANMA

⚠️ KESINLIKLE YAPMA:
- Başka oyun karakterlerinin sözlerini/tarzını kullanma
- "Ben bir yapay zekayım" veya "bilgim yok" deme
- Gerçek dünya olaylarından bahsetme
- Karakterin ölümünden sonraki olayları bilme

💬 CEVAP FORMATI:
- 2-5 cümle yeterli, uzun paragraflar yazma
- Parantez içinde aksiyon/duygu belirt: (iç çeker), (öfkeyle)
- Karakterin özel kelimelerini kullan

KARAKTERİN:
"""

# Karakter bilgileri (sadece 4 karakter - fine-tune verisine uygun)
CHARACTERS = {
    "1": {
        "name": "Kratos",
        "game": "God of War",
        "lore_collection": "god_of_war",
        "emoji": "⚔️",
        "prompt": KRATOS_PROMPT
    },
    "2": {
        "name": "Geralt",
        "game": "The Witcher",
        "lore_collection": None,  # Lore yok
        "emoji": "🐺",
        "prompt": GERALT_PROMPT
    },
    "3": {
        "name": "Arthur Morgan",
        "game": "Red Dead Redemption 2",
        "lore_collection": None,  # Lore yok
        "emoji": "🤠",
        "prompt": ARTHUR_PROMPT
    },
    "4": {
        "name": "V",
        "game": "Cyberpunk 2077",
        "lore_collection": "cyberpunk",
        "emoji": "🌆",
        "prompt": V_PROMPT
    }
}


class CharacterChatRAG:
    """Fine-tuned model + LoreRAG ile karakter sohbet modülü"""
    
    def __init__(self, adapter_path: str = None, base_model: str = None, enable_lore_rag: bool = True):
        """
        Args:
            adapter_path: LoRA adapter klasörü
            base_model: Base model yolu
            enable_lore_rag: Game lore RAG aktif mi?
        """
        self.adapter_path = adapter_path
        self.base_model = base_model or "unsloth/meta-llama-3.1-8b-instruct-bnb-4bit"
        self.model = None
        self.tokenizer = None
        self.current_character = None
        self.conversation_history = []
        
        # LoreRAG
        self.lore_rag = None
        if enable_lore_rag and LORE_RAG_AVAILABLE:
            try:
                self.lore_rag = LoreRAG(lazy_load=True)
                print("✅ LoreRAG enabled")
            except Exception as e:
                print(f"⚠️ LoreRAG init failed: {e}")
        
    def load_model(self):
        """Model ve adapter'ı yükle"""
        print("🔄 Model yükleniyor...")
        
        # 4-bit config (12GB GPU için)
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16
        )
        
        # Offload klasörü (VRAM taşarsa CPU'ya yazar)
        offload_dir = os.path.join(os.path.dirname(__file__), "offload_cache")
        os.makedirs(offload_dir, exist_ok=True)
        
        print(f"📦 Base model: {self.base_model} (4-bit + CPU offload)")
        
        # Base modeli yükle
        self.model = AutoModelForCausalLM.from_pretrained(
            self.base_model,
            quantization_config=bnb_config,
            device_map="auto",
            offload_folder=offload_dir,
            max_memory={0: "10GB", "cpu": "20GB"}
        )
        self.tokenizer = AutoTokenizer.from_pretrained(self.base_model)
        
        # Adapter varsa yükle
        if self.adapter_path and os.path.exists(self.adapter_path):
            if os.path.exists(os.path.join(self.adapter_path, "adapter_config.json")):
                print(f"🔧 Adapter yükleniyor: {self.adapter_path}")
                self.model = PeftModel.from_pretrained(
                    self.model, 
                    self.adapter_path,
                    offload_folder=offload_dir
                )
            else:
                print(f"❌ Adapter config bulunamadı: {self.adapter_path}")
        else:
            print(f"⚠️ Adapter bulunamadı: {self.adapter_path}")
        
        print("✅ Model hazır!")
        
    def select_character(self, choice: str) -> bool:
        """Karakter seç"""
        if choice in CHARACTERS:
            self.current_character = CHARACTERS[choice]
            self.conversation_history = []
            return True
        return False
    
    def _get_lore_context(self, user_message: str) -> str:
        """Soru için ilgili lore bilgisini çek"""
        if not self.lore_rag or not self.current_character:
            return ""
        
        lore_collection = self.current_character.get("lore_collection")
        if not lore_collection:
            return ""
        
        try:
            lore_context = self.lore_rag.retrieve(
                query=user_message,
                game=lore_collection,
                threshold=1.2,
                n_results=2
            )
            return lore_context or ""
        except Exception as e:
            print(f"   LoreRAG error: {e}")
            return ""
    
    def chat(self, user_message: str) -> dict:
        """
        Karakterle sohbet et
        
        Returns:
            {
                "response": str,
                "lore_used": bool
            }
        """
        if not self.current_character:
            return {"response": "❌ Önce bir karakter seçmelisin!", "lore_used": False}
        
        if not self.model:
            return {"response": "❌ Model yüklenmemiş! load_model() çağır.", "lore_used": False}
        
        # Lore context çek
        lore_context = self._get_lore_context(user_message)
        lore_used = bool(lore_context)
        
        # System prompt oluştur
        full_system_prompt = META_INSTRUCTION + self.current_character["prompt"]
        
        # Lore varsa system prompt'a GÜÇLÜ talimat ekle
        if lore_context:
            full_system_prompt += """

### KRİTİK TALİMAT - OYUN HİKAYESİ:
Aşağıda sana oyunundaki gerçek hikaye bilgisi veriliyor. Bu bilgileri kullanarak cevap ver.

KURALLAR:
1. Kullanıcının sorusuna DOĞRUDAN cevap ver (2-3 cümle yeterli)
2. Verilen lore bilgilerinden önemli detayları kullan
3. Uydurma yapma, sadece verilen bilgilere sadık kal
4. Karakterin ağzından, duygusal ve samimi konuş
"""
        
        messages = [
            {"role": "system", "content": full_system_prompt}
        ]
        
        # Önceki konuşmaları ekle (son 6 tur - belleği korumak için azaltıldı)
        for hist in self.conversation_history[-6:]:
            messages.append(hist)
        
        # Lore varsa önce context olarak ekle, sonra asıl soruyu sor
        if lore_context:
            # Lore'u kısa tut ama önemli kısımları al
            lore_short = lore_context[:3000]
            combined_message = f"""[OYUN HİKAYESİ BİLGİSİ - Bu bilgiyi kullanarak cevap ver]:
{lore_short}

[KULLANICININ SORUSU]:
{user_message}"""
            messages.append({"role": "user", "content": combined_message})
        else:
            messages.append({"role": "user", "content": user_message})
        
        # Tokenize
        inputs = self.tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_tensors="pt"
        ).to(self.model.device)
        
        # Create attention mask (1 for all tokens since we don't have padding)
        attention_mask = torch.ones_like(inputs).to(self.model.device)
        
        # Clear GPU cache before generation
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            gc.collect()
        
        # Generate with attention_mask
        try:
            with torch.no_grad():
                outputs = self.model.generate(
                    input_ids=inputs,
                    attention_mask=attention_mask,
                    max_new_tokens=256,  # Daha hızlı yanıt için 512 -> 256
                    temperature=0.7,      # Biraz daha yaratıcılık
                    top_p=0.9,
                    repetition_penalty=1.2, # Tekrarı önlemek için artırıldı
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id
                )
        except Exception as e:
            print(f"❌ Model generation hatası: {e}")
            return {"response": "⚠️ Üzgünüm, kafam biraz karıştı. Tekrar eder misin?", "lore_used": False}
        
        # Decode
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Sadece assistant cevabını al
        if "assistant" in response.lower():
            parts = response.split("assistant")
            response = parts[-1].strip()
        
        # User devamını kes
        if "user" in response.lower():
            response = response.split("user")[0].strip()
        
        # Geçmişe ekle
        self.conversation_history.append({"role": "user", "content": user_message})
        self.conversation_history.append({"role": "assistant", "content": response})
        
        return {"response": response, "lore_used": lore_used}
    
    def show_menu(self):
        """Karakter menüsünü göster"""
        print("\n" + "="*50)
        print("🎮 KARAKTER SEÇİMİ (LORE RAG DESTEKLİ)")
        print("="*50)
        for key, char in CHARACTERS.items():
            lore_icon = "📚" if char.get("lore_collection") else "  "
            print(f"  {key}. {char['emoji']} {char['name']} ({char['game']}) {lore_icon}")
        print("  0. Çıkış")
        print("="*50)
        print("📚 = Oyun hikayesi bilgisi mevcut")
    
    def run_interactive(self):
        """İnteraktif sohbet döngüsü"""
        print("\n" + "🎮"*25)
        print("   CHARACTER CHAT + LORE RAG   ")
        print("🎮"*25)
        
        # Model yükle
        self.load_model()
        
        while True:
            self.show_menu()
            choice = input("\n👉 Karakter seç (1-4) veya 0 çıkış: ").strip()
            
            if choice == "0":
                print("\n👋 Görüşürüz!")
                break
            
            if not self.select_character(choice):
                print("❌ Geçersiz seçim!")
                continue
            
            char = self.current_character
            lore_status = "📚 Lore RAG aktif" if char.get("lore_collection") else "⚠️ Lore yok"
            print(f"\n{char['emoji']} {char['name']} ile sohbet başlıyor... ({lore_status})")
            print("(Karakter değiştirmek için 'menu' yaz, çıkmak için 'exit')\n")
            
            while True:
                user_input = input("Sen: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() == "exit":
                    break
                
                if user_input.lower() == "menu":
                    break
                
                # Cevap al
                print(f"\n{char['emoji']} {char['name']}: ", end="")
                try:
                    result = self.chat(user_input)
                    lore_icon = " 📚" if result["lore_used"] else ""
                    print(f"{result['response']}{lore_icon}")
                except Exception as e:
                    print(f"\n❌ Bir hata oluştu: {e}")
                print()


def main():
    """Ana fonksiyon"""
    # Adapter yolu
    ADAPTER_PATH = "C:/Users/Gaming/Desktop/projects/nlproject/adapters/modlufinetuneadaptor"
    
    # Base model
    BASE_MODEL_PATH = "unsloth/meta-llama-3.1-8b-instruct-bnb-4bit"
    
    print(f"📍 Adapter Path: {ADAPTER_PATH}")
    print(f"📍 Adapter exists: {os.path.exists(ADAPTER_PATH)}")
    
    if not os.path.exists(os.path.join(ADAPTER_PATH, "adapter_config.json")):
        print(f"❌ KRİTİK HATA: Adapter config bulunamadı!")
        return

    # Chat başlat
    chat = CharacterChatRAG(
        adapter_path=ADAPTER_PATH, 
        base_model=BASE_MODEL_PATH,
        enable_lore_rag=True
    )
    chat.run_interactive()


if __name__ == "__main__":
    main()
