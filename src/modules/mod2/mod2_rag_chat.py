# =============================================================================
# 🎭 MOD 2: RAG-DESTEKLI KARAKTER CHAT
# =============================================================================
# Fine-tuned model + RAG ile zenginleştirilmiş karakter sohbet sistemi
# Character context, family prompts ve few-shot examples dinamik inject edilir
# =============================================================================

import json
import os
import random
from pathlib import Path
from typing import Optional

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

# Lore RAG import
try:
    from lore_rag import LoreRAG
    LORE_RAG_AVAILABLE = True
except ImportError:
    LORE_RAG_AVAILABLE = False
    print("⚠️ LoreRAG not available - run build_lore_index.py first")

# =============================================================================
# PATHS
# =============================================================================
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
MOD2_DATA_DIR = PROJECT_ROOT / "src" / "modules" / "mod2" / "simdilik surada"
MODELS_DIR = PROJECT_ROOT / "models"

CHARACTERS_JSON = MOD2_DATA_DIR / "characters.json"
FAMILIES_JSON = MOD2_DATA_DIR / "families.json"
FAMILY_ID_MAPPING_JSON = MOD2_DATA_DIR / "family_id_mapping.json"

# Family example files pattern
FAMILY_EXAMPLES_PATTERN = "family_examples_{family_id}.json"

# =============================================================================
# MODEL CONFIG
# =============================================================================
BASE_MODEL_NAME = "unsloth/llama-3.2-3b-instruct-unsloth-bnb-4bit"
LORA_PATH = MODELS_DIR / "adapters" / "game_characters_lora"

# Generation config - daha tutarlı çıktılar için optimize edildi
GENERATION_CONFIG = {
    "max_new_tokens": 200,
    "temperature": 0.5,  # Düşürüldü (0.7 -> 0.5)
    "top_p": 0.85,
    "repetition_penalty": 1.3,  # Artırıldı (1.1 -> 1.3)
    "do_sample": True,
}


class CharacterRAG:
    """
    Karakter bilgilerini yükler ve RAG context sağlar.
    ChromaDB yerine basit JSON-based lookup kullanır (hız için).
    """
    
    def __init__(self):
        self.characters: dict = {}
        self.families: dict = {}
        self.family_examples: dict = {}
        self.family_id_mapping: dict = {}  # character family_id -> base family_id
        
        self._load_data()
    
    def _load_data(self):
        """JSON verilerini yükle."""
        # Characters
        if CHARACTERS_JSON.exists():
            with open(CHARACTERS_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
                # character_id -> character mapping
                for char in data.get("characters", []):
                    self.characters[char["character_id"]] = char
                    # name -> character mapping (for lookup by name)
                    self.characters[char["name"].lower()] = char
            print(f"✅ {len(data.get('characters', []))} karakter yüklendi")
        
        # Families
        if FAMILIES_JSON.exists():
            with open(FAMILIES_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
                for family in data.get("families", []):
                    self.families[family["family_id"]] = family
            print(f"✅ {len(self.families)} aile yüklendi")
        
        # Family ID Mapping
        if FAMILY_ID_MAPPING_JSON.exists():
            with open(FAMILY_ID_MAPPING_JSON, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.family_id_mapping = data.get("mappings", {})
            print(f"✅ {len(self.family_id_mapping)} family ID mapping yüklendi")
        
        # Family examples
        for family_id in self.families.keys():
            example_file = MOD2_DATA_DIR / f"family_examples_{family_id}.json"
            if example_file.exists():
                with open(example_file, "r", encoding="utf-8") as f:
                    self.family_examples[family_id] = json.load(f)
        print(f"✅ {len(self.family_examples)} aile için örnek diyaloglar yüklendi")
    
    def find_character(self, name: str) -> Optional[dict]:
        """Karakter adıyla bul."""
        # Exact match (lowercase)
        name_lower = name.lower()
        if name_lower in self.characters:
            return self.characters[name_lower]
        
        # Partial match
        for key, char in self.characters.items():
            if isinstance(char, dict) and name_lower in char.get("name", "").lower():
                return char
        
        return None
    
    def get_family(self, family_id: str) -> Optional[dict]:
        """Family bilgisi al."""
        return self.families.get(family_id)
    
    def get_family_examples(self, family_id: str, count: int = 3) -> list:
        """Family için örnek diyaloglar al."""
        examples_data = self.family_examples.get(family_id, {})
        examples = examples_data.get("examples", [])
        if examples:
            return random.sample(examples, min(count, len(examples)))
        return []
    
    def build_rich_context(self, character_name: str, language: str = "tr") -> dict:
        """
        Karakter için zengin context oluştur.
        Returns: {
            "found": bool,
            "character": dict,
            "family": dict,
            "base_prompt": str,
            "examples": list,
            "full_prompt": str
        }
        """
        result = {
            "found": False,
            "character": None,
            "family": None,
            "base_prompt": "",
            "examples": [],
            "full_prompt": ""
        }
        
        # Find character
        char = self.find_character(character_name)
        if not char:
            return result
        
        result["found"] = True
        result["character"] = char
        
        # Get family
        char_family_id = char.get("family_id", "")
        
        # Use family_id_mapping for correct mapping
        base_family_id = self.family_id_mapping.get(char_family_id, char_family_id)
        
        if base_family_id:
            family = self.get_family(base_family_id)
            if family:
                result["family"] = family
                result["base_prompt"] = family.get("base_prompt", {}).get(language, "")
                result["examples"] = self.get_family_examples(base_family_id, count=3)
        
        # Build full prompt
        result["full_prompt"] = self._build_system_prompt(
            char, result["family"], result["base_prompt"], result["examples"], language
        )
        
        return result
    
    def _build_system_prompt(
        self, 
        character: dict, 
        family: Optional[dict], 
        base_prompt: str, 
        examples: list,
        language: str = "tr"
    ) -> str:
        """Zengin system prompt oluştur."""
        
        parts = []
        
        # Character identity
        char_name = character.get("name", "Bilinmeyen")
        char_game = character.get("game", "")
        char_tags = ", ".join(character.get("tags", []))
        
        if language == "tr":
            parts.append(f"Sen {char_name}, {char_game} oyunundan bir karakter.")
        else:
            parts.append(f"You are {char_name}, a character from {char_game}.")
        
        # Family base prompt
        if base_prompt:
            parts.append(base_prompt)
        
        # Character tags
        if char_tags:
            if language == "tr":
                parts.append(f"Karakteristik özellikler: {char_tags}")
            else:
                parts.append(f"Characteristics: {char_tags}")
        
        # Few-shot examples
        if examples:
            if language == "tr":
                parts.append("\n### Örnek Diyaloglar:")
            else:
                parts.append("\n### Example Dialogues:")
            
            for ex in examples:
                user_msg = ex.get("user", "")
                assistant_msg = ex.get("assistant", "")
                parts.append(f"Kullanıcı: {user_msg}")
                parts.append(f"{char_name}: {assistant_msg}")
        
        # Final instruction
        if language == "tr":
            parts.append(f"\nŞimdi {char_name} olarak cevap ver.")
        else:
            parts.append(f"\nNow respond as {char_name}.")
        
        return "\n".join(parts)


class Mod2RAGChat:
    """
    RAG-destekli karakter chat sistemi.
    Fine-tuned model + dinamik character context + Game Lore RAG.
    """
    
    def __init__(self, load_model: bool = True, enable_lore_rag: bool = True):
        self.rag = CharacterRAG()
        self.model = None
        self.tokenizer = None
        
        # Game Lore RAG
        self.lore_rag = None
        if enable_lore_rag and LORE_RAG_AVAILABLE:
            try:
                self.lore_rag = LoreRAG(lazy_load=True)
                print("✅ LoreRAG enabled")
            except Exception as e:
                print(f"⚠️ LoreRAG init failed: {e}")
        
        if load_model:
            self._load_model()
    
    def _load_model(self):
        """Model ve tokenizer'ı yükle."""
        print("\n📦 Model yükleniyor...")
        print(f"   Base: {BASE_MODEL_NAME}")
        print(f"   LoRA: {LORA_PATH}")
        
        # Base model
        self.base_model = AutoModelForCausalLM.from_pretrained(
            BASE_MODEL_NAME,
            device_map="auto",
            trust_remote_code=True,
        )
        self.tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_NAME)
        
        # LoRA adapter
        if LORA_PATH.exists():
            print("🔧 LoRA adapter yükleniyor...")
            self.model = PeftModel.from_pretrained(self.base_model, str(LORA_PATH))
            self.model.eval()
            print("✅ LoRA adapter yüklendi!")
        else:
            print("⚠️ LoRA adapter bulunamadı, base model kullanılacak")
            self.model = self.base_model
        
        print(f"✅ Model hazır! Device: {self.model.device}")
    
    def chat(
        self, 
        character_name: str, 
        question: str, 
        language: str = "tr",
        lore_threshold: float = 1.2,  # bge-m3 L2 distances need higher threshold
        **generation_kwargs
    ) -> dict:
        """
        Karakterle sohbet et.
        
        Args:
            character_name: Karakter adı
            question: Kullanıcı sorusu
            language: Dil (tr/en)
            lore_threshold: Lore RAG benzerlik eşiği (0-1)
        
        Returns:
            {
                "response": str,
                "character": str,
                "family": str,
                "context_used": bool,
                "lore_used": bool
            }
        """
        # Get rich context (character personality)
        context = self.rag.build_rich_context(character_name, language)
        
        if not context["found"]:
            # Fallback: basit prompt
            system_prompt = f"{character_name} olarak cevap ver."
            context_used = False
            family_name = "unknown"
        else:
            system_prompt = context["full_prompt"]
            context_used = True
            family_name = context.get("family", {}).get("display_name", "unknown")
        
        # Game Lore RAG - Oyun hikayesi bilgisi ekle
        lore_context = None
        lore_used = False
        
        if self.lore_rag:
            try:
                lore_context = self.lore_rag.retrieve_for_character(
                    query=question,
                    character_name=character_name,
                    threshold=lore_threshold,
                    n_results=2
                )
                if lore_context:
                    lore_used = True
                    # Lore bilgisini system prompt'a ekle
                    if language == "tr":
                        system_prompt += f"\n\n### Oyun Hikayesi Bilgisi:\n{lore_context[:1500]}"
                    else:
                        system_prompt += f"\n\n### Game Lore Information:\n{lore_context[:1500]}"
            except Exception as e:
                print(f"   LoreRAG error: {e}")
        
        # Build LLaMA 3 format prompt
        prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>
{system_prompt}<|eot_id|><|start_header_id|>user<|end_header_id|>
{question}<|eot_id|><|start_header_id|>assistant<|end_header_id|>
"""
        
        # Merge generation config
        gen_config = {**GENERATION_CONFIG, **generation_kwargs}
        
        # Generate
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=gen_config["max_new_tokens"],
                temperature=gen_config["temperature"],
                top_p=gen_config["top_p"],
                repetition_penalty=gen_config["repetition_penalty"],
                do_sample=gen_config["do_sample"],
                pad_token_id=self.tokenizer.eos_token_id,
            )
        
        # Decode and clean
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=False)
        
        # Extract assistant response
        if "<|start_header_id|>assistant<|end_header_id|>" in response:
            response = response.split("<|start_header_id|>assistant<|end_header_id|>")[-1]
        
        response = response.replace("<|eot_id|>", "").replace("<|end_of_text|>", "").strip()
        
        return {
            "response": response,
            "character": character_name,
            "family": family_name,
            "context_used": context_used,
            "lore_used": lore_used
        }
    
    def list_characters(self) -> list:
        """Mevcut karakterleri listele."""
        return [
            {"name": char["name"], "game": char["game"], "family": char.get("family_id", "")}
            for char in self.rag.characters.values()
            if isinstance(char, dict) and "name" in char
        ]


# =============================================================================
# INTERACTIVE MODE
# =============================================================================
def main():
    """İnteraktif chat modu."""
    print("=" * 60)
    print("🎭 Mod 2: RAG-Destekli Karakter Chat")
    print("=" * 60)
    
    chat_system = Mod2RAGChat(load_model=True)
    
    # Test
    print("\n" + "=" * 60)
    print("🧪 TEST")
    print("=" * 60)
    
    test_cases = [
        ("Geralt of Rivia", "Sen kimsin?"),
        ("Kratos", "Oğluna ne öğrettin?"),
        ("Johnny Silverhand", "Arasaka hakkında ne düşünüyorsun?"),
    ]
    
    for char, question in test_cases:
        print(f"\n{'='*50}")
        print(f"👤 {char}")
        print(f"❓ {question}")
        result = chat_system.chat(char, question)
        lore_icon = '📚' if result.get('lore_used') else '❌'
        print(f"📁 Family: {result['family']} | Context: {'✅' if result['context_used'] else '❌'} | Lore: {lore_icon}")
        print(f"💬 {result['response']}")
    
    # Interactive
    print("\n" + "=" * 60)
    print("💬 İNTERAKTİF MOD")
    print("=" * 60)
    print("Komutlar:")
    print("  c:KarakterAdı  - Karakter değiştir")
    print("  list           - Karakterleri listele")
    print("  q              - Çık")
    
    current_char = "Geralt of Rivia"
    
    while True:
        try:
            user_input = input(f"\n[{current_char}] > ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() == "q":
                print("👋 Görüşürüz!")
                break
            
            if user_input.lower() == "list":
                chars = chat_system.list_characters()
                print("\n📋 Karakterler:")
                for i, c in enumerate(chars[:20], 1):
                    print(f"  {i}. {c['name']} ({c['game']})")
                if len(chars) > 20:
                    print(f"  ... ve {len(chars) - 20} karakter daha")
                continue
            
            if user_input.lower().startswith("c:"):
                current_char = user_input[2:].strip()
                print(f"✅ Karakter: {current_char}")
                continue
            
            result = chat_system.chat(current_char, user_input)
            print(f"\n💬 {current_char}: {result['response']}")
            
        except KeyboardInterrupt:
            print("\n👋 Görüşürüz!")
            break


if __name__ == "__main__":
    main()
