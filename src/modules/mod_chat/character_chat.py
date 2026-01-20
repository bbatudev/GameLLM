"""
🎮 Character Chat Module - Serbest Sohbet
Fine-tuned Llama-3.2-3B ile 4 oyun karakteri
"""

import torch
from transformers import AutoTokenizer
from peft import PeftModel, AutoPeftModelForCausalLM
import sys
import os

# Proje kökünü path'e ekle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from system_prompts import KRATOS_PROMPT, GERALT_PROMPT, ARTHUR_PROMPT, V_PROMPT

# Meta talimat - tüm karakterlere eklenir
META_INSTRUCTION = """ÖNEMLİ TALİMATLAR:
1. Sen aşağıda tanımlanan KARAKTERSİN. Her cevabında bu karakterin kişiliğine, konuşma tarzına ve kelime dağarcığına sadık kal.
2. SADECE TÜRKÇE konuş. Almanca, İngilizce veya başka dil karıştırma.
3. Karakterin özel kelimelerini ve hitap şekillerini MUTLAKA kullan.
4. Cevapların tutarlı, anlamlı ve karaktere uygun olsun.
5. Başka karakterlerin (farklı oyunlardan) özelliklerini KULLANMA.

KARAKTERİN:
"""

# Karakter bilgileri
CHARACTERS = {
    "1": {
        "name": "Kratos",
        "game": "God of War",
        "emoji": "⚔️",
        "prompt": KRATOS_PROMPT
    },
    "2": {
        "name": "Geralt",
        "game": "The Witcher",
        "emoji": "🐺",
        "prompt": GERALT_PROMPT
    },
    "3": {
        "name": "Arthur Morgan",
        "game": "Red Dead Redemption 2",
        "emoji": "🤠",
        "prompt": ARTHUR_PROMPT
    },
    "4": {
        "name": "V",
        "game": "Cyberpunk 2077",
        "emoji": "🌆",
        "prompt": V_PROMPT
    }
}

class CharacterChat:
    def __init__(self, adapter_path: str = None, base_model: str = None):
        """
        Karakter sohbet modülünü başlat
        
        Args:
            adapter_path: LoRA adapter klasörü
            base_model: Base model yolu (yerel veya HuggingFace)
        """
        self.adapter_path = adapter_path
        self.base_model = base_model or "TURKCELL/Turkcell-LLM-7b-v1"
        self.model = None
        self.tokenizer = None
        self.current_character = None
        self.conversation_history = []
        
    def load_model(self):
        """Model ve adapter'ı yükle"""
        print("🔄 Model yükleniyor...")
        
        from transformers import AutoModelForCausalLM, BitsAndBytesConfig
        
        # 4-bit config (12GB GPU için)
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16
        )
        
        # Offload klasörü (VRAM taşarsa CPU'ya yazar)
        offload_dir = os.path.join(os.path.dirname(__file__), "offload_cache")
        os.makedirs(offload_dir, exist_ok=True)
        
        if self.adapter_path and os.path.exists(self.adapter_path):
            # Base model + Adapter
            print(f"📦 Base model: {self.base_model} (4-bit + CPU offload)")
            base_model = AutoModelForCausalLM.from_pretrained(
                self.base_model,
                quantization_config=bnb_config,
                device_map="auto",
                offload_folder=offload_dir,
                max_memory={0: "10GB", "cpu": "20GB"}  # GPU: 10GB, RAM: 20GB
            )
            self.tokenizer = AutoTokenizer.from_pretrained(self.base_model)
            
            print(f"🔧 Adapter: {self.adapter_path}")
            from peft import PeftModel
            self.model = PeftModel.from_pretrained(
                base_model, 
                self.adapter_path,
                offload_folder=offload_dir
            )
        else:
            # Sadece base model
            print(f"⚠️ Adapter yok, base model (4-bit + CPU offload)")
            self.model = AutoModelForCausalLM.from_pretrained(
                self.base_model,
                quantization_config=bnb_config,
                device_map="auto",
                offload_folder=offload_dir,
                max_memory={0: "10GB", "cpu": "20GB"}
            )
            self.tokenizer = AutoTokenizer.from_pretrained(self.base_model)
        
        print("✅ Model hazır!")
        
    def select_character(self, choice: str) -> bool:
        """Karakter seç"""
        if choice in CHARACTERS:
            self.current_character = CHARACTERS[choice]
            self.conversation_history = []  # Yeni karakter, yeni sohbet
            return True
        return False
    
    def chat(self, user_message: str) -> str:
        """Karakterle sohbet et"""
        if not self.current_character:
            return "❌ Önce bir karakter seçmelisin!"
        
        if not self.model:
            return "❌ Model yüklenmemiş! load_model() çağır."
        
        # Mesaj geçmişini oluştur - META talimat + karakter promptu
        full_system_prompt = META_INSTRUCTION + self.current_character["prompt"]
        messages = [
            {"role": "system", "content": full_system_prompt}
        ]
        
        # Önceki konuşmaları ekle (son 5 tur)
        for hist in self.conversation_history[-10:]:
            messages.append(hist)
        
        # Yeni kullanıcı mesajı
        messages.append({"role": "user", "content": user_message})
        
        # Tokenize
        inputs = self.tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_tensors="pt"
        ).to(self.model.device)
        
        # Generate
        with torch.no_grad():
            outputs = self.model.generate(
                input_ids=inputs,
                max_new_tokens=512,
                temperature=0.5,
                top_p=0.9,
                repetition_penalty=1.3,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )
        
        # Decode
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Sadece assistant cevabını al
        if "assistant" in response.lower():
            response = response.split("assistant")[-1].strip()
        
        # Geçmişe ekle
        self.conversation_history.append({"role": "user", "content": user_message})
        self.conversation_history.append({"role": "assistant", "content": response})
        
        return response
    
    def show_menu(self):
        """Karakter menüsünü göster"""
        print("\n" + "="*50)
        print("🎮 KARAKTER SEÇİMİ")
        print("="*50)
        for key, char in CHARACTERS.items():
            print(f"  {key}. {char['emoji']} {char['name']} ({char['game']})")
        print("  0. Çıkış")
        print("="*50)
    
    def run_interactive(self):
        """İnteraktif sohbet döngüsü"""
        print("\n" + "🎮"*25)
     
        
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
            print(f"\n{char['emoji']} {char['name']} ile sohbet başlıyor...")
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
                response = self.chat(user_input)
                print(response)
                print()


def main():
    """Ana fonksiyon"""
    # Turkcell Base Model ve Adapter yolları
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    
    # Base model (HuggingFace cache'den - zaten indirildi)
    BASE_MODEL_PATH = "TURKCELL/Turkcell-LLM-7b-v1"
    
    # Adapter klasörü
    ADAPTER_PATH = os.path.join(PROJECT_ROOT, "turkcell_adapter")
    
    # Kontrol
    if not os.path.exists(os.path.join(ADAPTER_PATH, "adapter_config.json")):
        print(f"⚠️ Adapter config bulunamadı: {ADAPTER_PATH}")
        ADAPTER_PATH = None
    else:
        print(f"✅ Adapter bulundu: {ADAPTER_PATH}")
    
    print(f"✅ Base model: {BASE_MODEL_PATH} (HuggingFace cache)")
    
    # Chat başlat
    chat = CharacterChat(adapter_path=ADAPTER_PATH, base_model=BASE_MODEL_PATH)
    chat.run_interactive()


if __name__ == "__main__":
    main()
