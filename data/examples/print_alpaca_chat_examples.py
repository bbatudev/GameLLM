#!/usr/bin/env python3
import json

examples = [
    {
        "instruction": "Geralt of Rivia olarak cevap ver.",
        "input": "Aşağıdaki bağlamı kullanarak soruya cevap ver.\n\nBAĞLAM:\nBİLGİ: Ezio Auditore şöyle der: \"Genç bir adamken. Özgürlüğüm vardı ama göremedim. Zamanım vardı ama bilmiyordum. Ve aşkım vardı ama hissedemedim.\"\nBİLGİ: Geralt of Rivia şöyle der: \"Hatalar da benim için önemli. Onları hayatımdan veya hafızamdan silmiyorum. Ve asla başkalarını suçlamıyorum.\"\n\nSORU: Bana bir söz söyle.\n\nCEVAP:",
        "output": "Hatalar da benim için önemli. Onları hayatımdan veya hafızamdan silmiyorum. Ve asla başkalarını suçlamıyorum."
    },
    {
        "instruction": "Kratos olarak cevap ver.",
        "input": "Aşağıdaki bağlamı kullanarak soruya cevap ver.\n\nBAĞLAM:\nBİLGİ: Mimir Hikayesi: Bir zamanlar Odin'in baş danışmanıydı, ancak Odin'in paranoyası yüzünden hapsedildi ve yıllarca işke...\nBİLGİ: Pagan Min şöyle der: \"Ben kelimelerime çok dikkat ederim. 'Dur.' 'Vur.' 'Dur.' 'Vur.' Bu kelimeler aynı mı geliyor sana?\"\nBİLGİ: Kratos şöyle der: \"Yansıman, yönlendirmen gereken gelecektir.\"\n\nSORU: Aklında kalan bir replik var mı?\n\nCEVAP:",
        "output": "Yansıman, yönlendirmen gereken gelecektir."
    }
]

def print_raw_jsonl():
    for ex in examples:
        print(json.dumps(ex, ensure_ascii=False))


def print_pretty():
    for i, ex in enumerate(examples, 1):
        print(f"=== Example {i} ===")
        print("Instruction:", ex["instruction"])
        print("Input:")
        print(ex["input"])
        print("Output:", ex["output"])
        print()


if __name__ == "__main__":
    print("Raw JSONL lines:\n")
    print_raw_jsonl()
    print("\nPretty printed:\n")
    print_pretty()
