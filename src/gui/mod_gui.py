"""
Mod GUI Arayüzü - Ana Uygulama
Oyun öneri sistemi için tkinter tabanlı grafiksel kullanıcı arayüzü
Tüm üç modu (Mod1, Mod2, Mod3) destekler
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import json
import os
import sys
import threading
import logging
from typing import Optional, Dict, Any, List
from pathlib import Path
from datetime import datetime

# Project root yolu
PROJECT_ROOT = Path(__file__).parent.parent.parent
SRC_DIR = PROJECT_ROOT / "src"

# sys.path'e project root ve src dizinini ekle
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

USER_DATA_DIR = PROJECT_ROOT / "data" / "user_data"
USER_DATA_DIR.mkdir(parents=True, exist_ok=True)

# Debug logging ayarları
DEBUG_FILE = PROJECT_ROOT / "logs" / "gui_debug.log"
DEBUG_FILE.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(DEBUG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Türkçe Etiketler
LABELS = {
    'app_title': 'Oyun Asistanı',  # Sadeleştirildi
    'mod1_title': 'Oyun Tavsiyesi',
    'mod2_title': 'Karakter Sohbeti',
    'mod3_title': 'Kişilik Analizi',
    'game_info_title': 'Oyun Detayı',
    'mode_selection_title': 'Mod Seçimi',
    'customization_title': 'Ayarlar',
    'start_button': 'Başla',
    'search_button': 'Ara',
    'send_button': 'Gönder',
    'save_button': 'Kaydet',
    'load_button': 'Yükle',
    'restart_button': 'Yeniden Başlat',
    'query_label': 'Ne tür bir deneyim arıyorsunuz?',
    'character_label': 'Karakter:',
    'message_label': 'Mesajınız:',
    'results_label': 'Sonuçlar',
    'filters_label': 'Filtreler',
    'chat_history_label': 'Sohbet',
    'character_info_label': 'Karakter Detayı',
    'progress_label': 'İlerleme',
    'question_label': 'Soru',
    'results_title': 'Analiz Sonucu',
    'no_results': 'Sonuç bulunamadı.',
    'error_database': 'Veritabanı bağlantı hatası.',
    'error_model': 'Model yükleme hatası.',
    'error_query': 'Lütfen bir arama terimi girin.',
    'error_character': 'Lütfen bir karakter seçin.',
    'error_message': 'Lütfen mesajınızı yazın.',
    'save_success': 'Kayıt başarılı.',
    'load_success': 'Yükleme başarılı.',
    'save_error': 'Kayıt hatası.',
    'load_error': 'Yükleme hatası.',
    'context_used': 'Bağlam',
    'lore_used': 'Hikaye Bilgisi',
    'match_score': 'Uyumluluk',
    'other_matches': 'Diğer Alternatifler',
    'loading': 'İşleniyor...',
    'question_of': 'Soru',
    'welcome': 'OYUN ASİSTANI',
    'welcome_desc': 'Yapay zeka destekli oyun öneri ve karakter etkileşim platformu.',
    'mod1_desc': 'Detaylı oyun önerileri ve anlamsal arama',
    'mod2_desc': 'Oyun karakterleriyle gerçekçi sohbet deneyimi',
    'mod3_desc': 'Kişilik tipinize uygun oyun karakteri eşleşmesi',
}


# Renk paleti - Modern Dark (Zinc & Indigo)
# Renk paleti - Modern Gri (Kömür/Antrasit)
COLORS = {
    'bg_primary': '#27272a',      # Zinc-800 / Kömür - Daha soft bir koyu gri
    'bg_secondary': '#3f3f46',    # Zinc-700 - Paneller
    'bg_card': '#52525b',         # Zinc-600 - Kartlar
    'bg_accent': '#6366f1',       # Indigo-500
    'bg_accent_hover': '#818cf8', # Indigo-400 (Daha parlak)
    'bg_hover': '#818cf8',        # Genel hover
    'bg_success': '#10b981',      # Emerald-500
    'bg_warning': '#f59e0b',      # Amber-500
    'bg_danger': '#ef4444',       # Red-500
    'text_primary': '#f4f4f5',    # Zinc-100 - Beyazımsı
    'text_secondary': '#d4d4d8',  # Zinc-300 - Açık gri
    'text_accent': '#818cf8',     # Indigo-400
    'border': '#71717a',          # Zinc-500 - Çerçeveler
}

# Font Ailesi
FONTS = {
    'h1': ('Segoe UI', 24, 'bold'),
    'h2': ('Segoe UI', 16, 'bold'),
    'h3': ('Segoe UI', 12, 'bold'),
    'body': ('Segoe UI', 10),
    'body_bold': ('Segoe UI', 10, 'bold'),
    'mono': ('Consolas', 10),
    'emoji': ('Segoe UI Emoji', 24),
}

class StyledButton(tk.Button):
    """Özel stilli buton sınıfı"""
    def __init__(self, parent, **kwargs):
        # Override edilebilir varsayılanlar
        font = kwargs.pop('font', FONTS['body_bold'])
        bg = kwargs.pop('bg', COLORS['bg_card']) # Kart rengi varsayılan oldu
        fg = kwargs.pop('fg', COLORS['text_primary'])
        
        # Border simülasyonu
        kwargs.setdefault('activebackground', COLORS['bg_accent']) # Tıklanınca mor
        kwargs.setdefault('activeforeground', '#ffffff')
        kwargs.setdefault('relief', tk.FLAT)
        kwargs.setdefault('cursor', 'hand2')
        kwargs.setdefault('bd', 0)
        
        # Highlight (Border) ayarları
        kwargs.setdefault('highlightthickness', 1)
        kwargs.setdefault('highlightbackground', COLORS['border'])
        kwargs.setdefault('highlightcolor', COLORS['bg_accent'])
        
        super().__init__(
            parent,
            bg=bg,
            fg=fg,
            font=font,
            **kwargs
        )
        self._default_bg = bg
        self.bind('<Enter>', self._on_enter)
        self.bind('<Leave>', self._on_leave)
        
    def _on_enter(self, e):
        if self['state'] != tk.DISABLED:
            # Hover'da biraz daha açık renk
            self.config(bg=COLORS['bg_accent_hover'])
            
    def _on_leave(self, e):
        if self['state'] != tk.DISABLED:
            self.config(bg=self._default_bg)

class StyledLabel(tk.Label):
    """Özel stilli etiket sınıfı"""
    def __init__(self, parent, **kwargs):
        # Override edilebilir varsayılanlar
        font = kwargs.pop('font', FONTS['body'])
        bg = kwargs.pop('bg', COLORS['bg_primary'])
        fg = kwargs.pop('fg', COLORS['text_primary'])
        super().__init__(
            parent,
            bg=bg,
            fg=fg,
            font=font,
            **kwargs
        )

class StyledFrame(tk.Frame):
    """Özel stilli çerçeve sınıfı"""
    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            bg=COLORS['bg_primary'],
            **kwargs
        )

class ModGUI:
    """Ana GUI Uygulaması"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(LABELS['app_title'])
        self.root.geometry("1100x750")
        self.root.configure(bg=COLORS['bg_primary'])
        
        # Modül örnekleri (lazy loading)
        self.mod1_advisor = None
        self.mod2_chat = None
        self.mod3_test = None
        
        # Kullanıcı özelleştirmeleri
        self.user_customizations = {
            'mod1_filters': {},
            'mod2_chat_history': [],
            'mod3_test_results': []
        }
        
        # Mod2 için sohbet durumu
        self.mod2_current_character = None
        self.mod2_chat_history = []
        
        # Mod3 için test durumu
        self.mod3_current_question = 0
        self.mod3_answers = []
        self.mod3_results = None
        
        # Ekran durumu
        self.current_screen = 'info'  # info, modes
        
        logger.info("GUI uygulaması başlatılıyor...")
        self._setup_ui()
        self._load_user_customizations()
        logger.info("GUI uygulaması hazır")
        
    def _setup_ui(self):
        """Ana arayüzü kurar"""
        # Ana çerçeve
        self.main_frame = StyledFrame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Grid yapılandırması
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.rowconfigure(0, weight=1)
        
        # Ekranları oluştur
        self._create_info_screen()
        self._create_modes_screen()
        self._create_mod1_tab()
        self._create_mod2_tab()
        self._create_mod3_tab()
        
        # İlk ekranı göster
        self._show_info_screen()
    
    def _create_nav_header(self, parent, title, show_back=True, back_command=None):
        """Navigasyon header'ı oluşturur"""
        header = tk.Frame(parent, bg=COLORS['bg_secondary'], height=50)
        header.pack(fill=tk.X, pady=(0, 15))
        header.pack_propagate(False)
        
        # Sol: Geri butonu
        if show_back and back_command:
            back_btn = StyledButton(
                header,
                text="⬅️ Geri",
                command=back_command,
                font=('Helvetica', 10),
                bg=COLORS['bg_card']
            )
            back_btn.pack(side=tk.LEFT, padx=10, pady=8)
        
        # Orta: Başlık
        title_lbl = StyledLabel(
            header,
            text=title,
            font=FONTS['h2'],
            fg=COLORS['text_accent'],
            bg=COLORS['bg_secondary']
        )
        title_lbl.pack(side=tk.LEFT, padx=20, pady=8)
        
        # Sağ: Ana Menü
        home_btn = StyledButton(
            header,
            text="🏠 Ana Menü",
            command=self._show_modes_screen,
            font=('Helvetica', 10),
            bg=COLORS['bg_accent']
        )
        home_btn.pack(side=tk.RIGHT, padx=10, pady=8)
        
        return header
        
    def _create_info_screen(self):
        """Oyun bilgisi ekranını oluşturur - Gaming Theme"""
        self.info_frame = StyledFrame(self.main_frame)
        
        # Üst boşluk
        spacer = tk.Frame(self.info_frame, bg=COLORS['bg_primary'], height=30)
        spacer.pack(fill=tk.X)
        
        # Logo/Başlık alanı
        logo_frame = tk.Frame(self.info_frame, bg=COLORS['bg_card'], padx=40, pady=30)
        logo_frame.pack(fill=tk.X, padx=50, pady=20)
        
        # Emoji logo
        emoji_label = tk.Label(
            logo_frame,
            text="🎮",
            font=('Segoe UI Emoji', 48),
            bg=COLORS['bg_card'],
            fg=COLORS['text_primary']
        )
        emoji_label.pack()
        
        # Ana başlık
        title_label = StyledLabel(
            logo_frame,
            text="GAME ASSISTANT",
            font=FONTS['h1'],
            fg=COLORS['bg_accent'],
            bg=COLORS['bg_card']
        )
        title_label.pack(pady=(10, 5))
        
        # Alt başlık
        subtitle = StyledLabel(
            logo_frame,
            text="AI-Powered Gaming Companion",
            font=FONTS['h3'],
            fg=COLORS['text_accent'],
            bg=COLORS['bg_card']
        )
        subtitle.pack()
        
        # Mod kartları container
        cards_frame = tk.Frame(self.info_frame, bg=COLORS['bg_primary'])
        cards_frame.pack(fill=tk.BOTH, expand=True, pady=20, padx=50)
        
        # 3 mod kartı yan yana
        mods = [
            ("📊", "Oyun Danışmanı", "Akıllı oyun önerileri", COLORS['text_accent']),
            ("💬", "Karakter Sohbeti", "LLM + RAG ile sohbet", COLORS['bg_success']),
            ("🧠", "Kişilik Testi", "Hangi karaktersin?", COLORS['bg_warning']),
        ]
        
        for emoji, title, desc, color in mods:
            card = tk.Frame(cards_frame, bg=COLORS['bg_card'], padx=20, pady=20)
            card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10)
            
            tk.Label(card, text=emoji, font=FONTS['emoji'], bg=COLORS['bg_card']).pack(pady=(0, 10))
            tk.Label(card, text=title, font=FONTS['h3'], fg=color, bg=COLORS['bg_card']).pack()
            tk.Label(card, text=desc, font=FONTS['body'], fg=COLORS['text_secondary'], bg=COLORS['bg_card']).pack(pady=(5, 0))
        
        # Başla butonu
        start_button = StyledButton(
            self.info_frame,
            text="🚀 BAŞLA",
            command=self._show_modes_screen,
            font=FONTS['h2'],
            bg=COLORS['bg_accent']
        )
        start_button.pack(pady=30, ipadx=30, ipady=10)
        
    def _create_modes_screen(self):
        """Mod seçimi ekranını oluşturur"""
        self.modes_frame = StyledFrame(self.main_frame)
        
        # Başlık
        title_label = StyledLabel(
            self.modes_frame,
            text=LABELS['mode_selection_title'],
            font=FONTS['h1'],
            fg=COLORS['bg_accent']
        )
        title_label.pack(pady=25)
        
        # Mod seçimi butonları
        buttons_frame = StyledFrame(self.modes_frame)
        buttons_frame.pack(pady=40)
        
        mod1_button = StyledButton(
            buttons_frame,
            text=f"📊 {LABELS['mod1_title']}",
            command=lambda: self._show_mod1_tab(),
            width=35,
            font=('Helvetica', 11, 'bold'),
            pady=12
        )
        mod1_button.pack(pady=12)
        
        mod2_button = StyledButton(
            buttons_frame,
            text=f"💬 {LABELS['mod2_title']}",
            command=lambda: self._show_mod2_tab(),
            width=35,
            font=('Helvetica', 11, 'bold'),
            pady=12
        )
        mod2_button.pack(pady=12)
        
        mod3_button = StyledButton(
            buttons_frame,
            text=f"🧠 {LABELS['mod3_title']}",
            command=lambda: self._show_mod3_tab(),
            width=35,
            font=('Helvetica', 11, 'bold'),
            pady=12
        )
        mod3_button.pack(pady=12)
        
        # Geri butonu
        back_button = StyledButton(
            self.modes_frame,
            text="⬅️ Geri",
            command=self._show_info_screen,
            width=18,
            bg=COLORS['bg_secondary'],
            pady=8
        )
        back_button.pack(pady=25)
        
    def _create_mod1_tab(self):
        """Mod1 sekmesini oluşturur - Gaming Theme"""
        logger.debug("Mod1 sekmesi oluşturuluyor...")
        self.mod1_frame = StyledFrame(self.main_frame)
        
        # Navigasyon header
        self._create_nav_header(
            self.mod1_frame,
            f"📊 {LABELS['mod1_title']}",
            show_back=True,
            back_command=self._show_modes_screen
        )
        
        # Ana içerik container
        content_frame = tk.Frame(self.mod1_frame, bg=COLORS['bg_primary'])
        content_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)
        
        # Sol panel - Arama ve Filtreler
        left_panel = tk.Frame(content_frame, bg=COLORS['bg_card'], padx=20, pady=20)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        # Arama başlığı
        tk.Label(
            left_panel,
            text="🔍 Oyun Ara",
            font=FONTS['h2'],
            fg=COLORS['text_accent'],
            bg=COLORS['bg_card']
        ).pack(anchor=tk.W, pady=(0, 15))
        
        # Sorgu giriş alanı
        tk.Label(
            left_panel,
            text="Ne tür bir oyun arıyorsun?",
            font=FONTS['body'],
            fg=COLORS['text_secondary'],
            bg=COLORS['bg_card']
        ).pack(anchor=tk.W, pady=(0, 5))
        
        self.mod1_query_entry = tk.Entry(
            left_panel,
            width=35,
            font=FONTS['h3'],
            bg=COLORS['bg_secondary'],
            fg=COLORS['text_primary'],
            insertbackground=COLORS['text_primary'],
            relief=tk.FLAT
        )
        self.mod1_query_entry.pack(fill=tk.X, pady=(0, 10), ipady=8)
        self.mod1_query_entry.bind('<Return>', lambda e: self._on_mod1_search())
        
        # Arama butonu
        self.mod1_search_button = StyledButton(
            left_panel,
            text="🚀 ARA",
            command=self._on_mod1_search,
            font=('Helvetica', 11, 'bold')
        )
        self.mod1_search_button.pack(fill=tk.X, pady=(0, 15), ipady=5)
        
        # Aktif filtreler
        tk.Label(
            left_panel,
            text="Aktif Filtreler:",
            font=FONTS['body_bold'],
            fg=COLORS['text_primary'],
            bg=COLORS['bg_card']
        ).pack(anchor=tk.W, pady=(10, 5))
        
        self.mod1_filters_label = tk.Label(
            left_panel,
            text="-",
            font=('Helvetica', 9),
            fg=COLORS['bg_success'],
            bg=COLORS['bg_card'],
            wraplength=250,
            justify=tk.LEFT
        )
        self.mod1_filters_label.pack(anchor=tk.W)
        
        # Örnek sorgular
        tk.Label(
            left_panel,
            text="💡 Örnek Sorgular:",
            font=('Helvetica', 10, 'bold'),
            fg=COLORS['text_primary'],
            bg=COLORS['bg_card']
        ).pack(anchor=tk.W, pady=(20, 5))
        
        examples = [
            "• aksiyon rpg oyunları",
            "• 90 üzeri puanlı strateji",
            "• çocuklar için macera",
            "• korku hariç indie oyunlar"
        ]
        for ex in examples:
            tk.Label(
                left_panel,
                text=ex,
                font=('Helvetica', 9),
                fg=COLORS['text_secondary'],
                bg=COLORS['bg_card']
            ).pack(anchor=tk.W)
        
        # Sağ panel - Sonuçlar
        right_panel = tk.Frame(content_frame, bg=COLORS['bg_card'], padx=20, pady=20)
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Sonuçlar başlığı
        tk.Label(
            right_panel,
            text="🎮 Önerilen Oyunlar",
            font=FONTS['h2'],
            fg=COLORS['text_accent'],
            bg=COLORS['bg_card']
        ).pack(anchor=tk.W, pady=(0, 15))
        
        # Sonuçlar text alanı
        self.mod1_results_text = scrolledtext.ScrolledText(
            right_panel,
            wrap=tk.WORD,
            font=FONTS['mono'],
            bg=COLORS['bg_secondary'],
            fg=COLORS['text_primary'],
            insertbackground=COLORS['text_primary'],
            relief=tk.FLAT,
            padx=10,
            pady=10
        )
        self.mod1_results_text.pack(fill=tk.BOTH, expand=True)
        self.mod1_results_text.insert(tk.END, "Sonuçlar burada görünecek...\n\nÖrnek: \"açık dünya RPG oyunları\" yazıp ara!")
        
        logger.debug("Mod1 sekmesi oluşturuldu")
        
    def _create_mod2_tab(self):
        """Mod2 sekmesini oluşturur - ChatGPT Style"""
        logger.debug("Mod2 sekmesi oluşturuluyor (ChatGPT Style)...")
        self.mod2_frame = StyledFrame(self.main_frame)
        
        # Grid layout: Header (sabit), Chat (esnek), Input (sabit)
        self.mod2_frame.columnconfigure(0, weight=1)
        self.mod2_frame.rowconfigure(1, weight=1) # Chat alanı
        
        # 1. HEADER (Navigasyon + Kontroller)
        header_frame = tk.Frame(self.mod2_frame, bg=COLORS['bg_secondary'], height=60, padx=10)
        header_frame.grid(row=0, column=0, sticky="ew")
        header_frame.pack_propagate(False) # Yüksekliği koru
        
        # Geri Butonu
        StyledButton(
            header_frame, text="⬅️", command=self._show_modes_screen,
            font=FONTS['h3'], width=4, bg=COLORS['bg_card']
        ).pack(side=tk.LEFT, padx=(0, 10), pady=10)
        
        # Başlık ve Karakter Seçimi
        StyledLabel(header_frame, text="Sohbet:", font=FONTS['body_bold']).pack(side=tk.LEFT)
        
        self.mod2_character_combo = ttk.Combobox(header_frame, width=25, state="readonly", font=FONTS['body'])
        self.mod2_character_combo.pack(side=tk.LEFT, padx=5)
        
        # Model Yükle Butonu (Küçük ikon)
        self.mod2_load_char_button = StyledButton(
            header_frame, text="⚡ Yükle", command=self._on_mod2_load_character,
            font=FONTS['body_bold'], bg=COLORS['bg_accent']
        )
        self.mod2_load_char_button.pack(side=tk.LEFT, padx=5)
        
        # Sağ Taraf: Araçlar (Save/Load/Clear)
        StyledButton(
            header_frame, text="💾", command=self._on_mod2_save_chat,
            font=FONTS['body'], width=3, bg=COLORS['bg_card']
        ).pack(side=tk.RIGHT, padx=2)
        
        StyledButton(
            header_frame, text="📂", command=self._on_mod2_load_chat,
            font=FONTS['body'], width=3, bg=COLORS['bg_card']
        ).pack(side=tk.RIGHT, padx=2)
        
        # Karakter Durum Bilgisi (Header altında ince bir şerit)
        # self.mod2_char_info_text yerine tek satırlık bir label kullanacağız
        self.mod2_status_bar = tk.Frame(self.mod2_frame, bg=COLORS['bg_card'], height=25)
        self.mod2_status_bar.grid(row=0, column=0, sticky="ew", pady=(60,0)) # Header'ın hemen altına bindiriyoruz veya grid ile ayarlarız.
        # Daha temiz olması için Header içine değil, grid row 1'in başına sıkıştırabiliriz.
        # Ama basitleştirelim: Header zaten row 0. 
        
        # 2. CHAT ALANI
        chat_container = tk.Frame(self.mod2_frame, bg=COLORS['bg_primary'], padx=20, pady=10)
        chat_container.grid(row=1, column=0, sticky="nsew")
        
        self.mod2_chat_text = scrolledtext.ScrolledText(
            chat_container,
            wrap=tk.WORD,
            font=('Segoe UI', 11), # Daha okunaklı chat fontu
            bg=COLORS['bg_primary'],
            fg=COLORS['text_primary'],
            insertbackground=COLORS['text_primary'],
            relief=tk.FLAT,
            padx=10,
            pady=10
        )
        self.mod2_chat_text.pack(fill=tk.BOTH, expand=True)
        # Chat alanı sadece okunabilir olacak (kodla yazacağız)
        self.mod2_chat_text.config(state=tk.DISABLED)
        
        # Tag Configs (Baloncuk Stili)
        # Kullanıcı: Sağda, vurgulu renk, beyaz yazı
        self.mod2_chat_text.tag_config("user_msg", 
            justify=tk.RIGHT, 
            rmargin=10, 
            lmargin1=200, # Sol taraftan boşluk bırak
            lmargin2=200,
            foreground="#ffffff",
            background=COLORS['bg_accent'], # Vurgu rengi arkaplan
            font=('Segoe UI', 11, 'bold'),
            spacing1=10, spacing3=10 # Paragraf boşlukları
        )
        # Asistan: Solda, kart rengi, normal yazı
        self.mod2_chat_text.tag_config("ai_msg", 
            justify=tk.LEFT, 
            lmargin1=10, 
            lmargin2=10, 
            rmargin=200, # Sağ taraftan boşluk
            foreground=COLORS['text_primary'],
            background=COLORS['bg_card'],
            font=('Segoe UI', 11),
            spacing1=10, spacing3=10
        )
        
        # 3. INPUT ALANI (Alt)
        input_container = tk.Frame(self.mod2_frame, bg=COLORS['bg_primary'], pady=20, padx=20)
        input_container.grid(row=2, column=0, sticky="ew")
        
        # Giriş Kutusunu sarmalayan frame (border efekti için)
        entry_wrapper = tk.Frame(input_container, bg=COLORS['bg_card'], padx=2, pady=2)
        entry_wrapper.pack(fill=tk.X, expand=True, side=tk.LEFT)
        
        self.mod2_message_entry = tk.Entry(
            entry_wrapper,
            font=('Segoe UI', 12),
            bg=COLORS['bg_card'], # Kutuyla aynı renk, sınır yokmuş gibi
            fg=COLORS['text_primary'],
            insertbackground=COLORS['text_primary'],
            relief=tk.FLAT
        )
        self.mod2_message_entry.pack(fill=tk.X, padx=10, pady=8)
        self.mod2_message_entry.bind('<Return>', lambda e: self._on_mod2_send())
        
        # Gönder Butonu
        self.mod2_send_button = StyledButton(
            input_container,
            text="➤",
            command=self._on_mod2_send,
            font=('Segoe UI Emoji', 16),
            width=3,
            bg=COLORS['bg_primary'], # Transparan gibi dursun
            fg=COLORS['text_secondary'],
            activeforeground=COLORS['text_primary']
        )
        self.mod2_send_button.pack(side=tk.RIGHT, padx=(10, 0))
        
        # Karakter Info Text (Gizli ama kodda referans var, hata vermesin diye dummy oluşturuyoruz)
        # Eski kodda buna yazı yazılıyor. Hata almamak için görünmez bir text widget tutalım.
        self.mod2_char_info_text = tk.Text(self.mod2_frame, height=0, width=0) 
        # Pack etmiyoruz, görünmez.
        
        logger.debug("Mod2 sekmesi oluşturuldu (ChatGPT Style)")
        
    def _create_mod3_tab(self):
        """Mod3 sekmesini oluşturur - Tam Ekran Quiz Tasarımı"""
        logger.debug("Mod3 sekmesi oluşturuluyor (Yeni Tasarım)...")
        self.mod3_frame = StyledFrame(self.main_frame)
        self.mod3_frame.columnconfigure(0, weight=1)
        self.mod3_frame.rowconfigure(1, weight=1) # Header altındaki alan
        
        # Navigasyon header (Sabit)
        self._create_nav_header(
            self.mod3_frame,
            f"🧠 {LABELS['mod3_title']}",
            show_back=True,
            back_command=self._show_modes_screen
        )
        # Header pack ile eklendiği için row 0 gibi davranır ama frame içinde pack/grid karışımı risklidir.
        # Header zaten self._create_nav_header içinde pack ediliyor. 
        # Geri kalan her şeyi bir ana container içine koyup onu pack edeceğiz.
        
        self.mod3_main_container = tk.Frame(self.mod3_frame, bg=COLORS['bg_primary'])
        self.mod3_main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 1. QUIZ EKRANI CONTAINER
        self.mod3_quiz_container = tk.Frame(self.mod3_main_container, bg=COLORS['bg_primary'])
        # Grid layout for quiz container
        self.mod3_quiz_container.columnconfigure(0, weight=1)
        self.mod3_quiz_container.rowconfigure(1, weight=1) # Seçenekler alanı esneyecek
        
        # Soru Alanı (Üst Kısım)
        question_header_frame = tk.Frame(self.mod3_quiz_container, bg=COLORS['bg_primary'], pady=10)
        question_header_frame.grid(row=0, column=0, sticky="ew")
        
        self.mod3_progress_label = StyledLabel(
            question_header_frame, 
            text="Soru 1/20", 
            font=FONTS['body_bold'],
            fg=COLORS['text_secondary']
        )
        self.mod3_progress_label.pack()
        
        self.mod3_question_label = tk.Label(
            question_header_frame,
            text="Soru metni buraya gelecek...",
            font=('Segoe UI', 18, 'bold'), # Biraz daha büyük ve dikkat çekici
            bg=COLORS['bg_primary'],
            fg=COLORS['text_primary'],
            wraplength=800,
            justify=tk.CENTER
        )
        self.mod3_question_label.pack(pady=(15, 20))
        
        # Seçenekler Alanı (Grid Layout 2x3)
        self.mod3_options_frame = tk.Frame(self.mod3_quiz_container, bg=COLORS['bg_primary'])
        self.mod3_options_frame.grid(row=1, column=0, sticky="nsew")
        
        # Grid ağırlıkları (Eşit dağılım)
        self.mod3_options_frame.columnconfigure(0, weight=1, uniform="opt")
        self.mod3_options_frame.columnconfigure(1, weight=1, uniform="opt")
        self.mod3_options_frame.rowconfigure(0, weight=1, uniform="opt")
        self.mod3_options_frame.rowconfigure(1, weight=1, uniform="opt")
        self.mod3_options_frame.rowconfigure(2, weight=1, uniform="opt")
        
        self.mod3_option_buttons = []
        for i in range(6):
            btn = StyledButton(
                self.mod3_options_frame,
                text=f"Seçenek {i+1}",
                command=lambda idx=i: self._on_mod3_answer(idx),
                font=('Segoe UI', 12),
                bg=COLORS['bg_card'],
                activebackground=COLORS['bg_accent']
            )
            # Grid yerleşimi: 0,1,2 satır, 0,1 sütun
            r = i // 2
            c = i % 2
            btn.grid(row=r, column=c, sticky="nsew", padx=10, pady=10)
            self.mod3_option_buttons.append(btn)
            
        
        # 2. SONUÇ EKRANI CONTAINER (Başlangıçta gizli)
        self.mod3_result_container = tk.Frame(self.mod3_main_container, bg=COLORS['bg_primary'])
        self.mod3_result_container.columnconfigure(0, weight=1)
        self.mod3_result_container.rowconfigure(1, weight=1) # Sonuç metni
        
        StyledLabel(
            self.mod3_result_container,
            text=LABELS['results_title'],
            font=FONTS['h1'],
            fg=COLORS['bg_success']
        ).pack(pady=(0, 20))
        
        self.mod3_results_text = scrolledtext.ScrolledText(
            self.mod3_result_container,
            wrap=tk.WORD,
            font=FONTS['mono'],
            bg=COLORS['bg_secondary'],
            fg=COLORS['text_primary'],
            insertbackground=COLORS['text_primary'],
            relief=tk.FLAT,
            padx=20,
            pady=20,
            height=15
        )
        self.mod3_results_text.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Aksiyon Butonları
        actions_frame = tk.Frame(self.mod3_result_container, bg=COLORS['bg_primary'])
        actions_frame.pack(pady=20)
        
        StyledButton(
            actions_frame,
            text=f"� {LABELS['restart_button']}",
            command=self._on_mod3_restart,
            width=20,
            font=FONTS['h3'],
            bg=COLORS['bg_accent']
        ).pack(side=tk.LEFT, padx=10)
        
        StyledButton(
            actions_frame,
            text=f"� {LABELS['save_button']}",
            command=self._on_mod3_save_results,
            width=15,
            font=FONTS['h3'],
            bg=COLORS['bg_secondary']
        ).pack(side=tk.LEFT, padx=10)
        
        # Başlangıçta Quiz ekranını göster
        self.mod3_quiz_container.pack(fill=tk.BOTH, expand=True)
        
        # Mod3 arkaplan yükleme
        self.mod3_test = None
        self._mod3_init_test()
        logger.debug("Mod3 sekmesi oluşturuldu (Yeni Tasarım)")
        
    def _show_info_screen(self):
        """Bilgi ekranını gösterir"""
        self._hide_all_screens()
        self.info_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.current_screen = 'info'
        
    def _show_modes_screen(self):
        """Mod seçimi ekranını gösterir"""
        self._hide_all_screens()
        self.modes_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.current_screen = 'modes'
        
    def _show_mod1_tab(self):
        """Mod1 sekmesini gösterir"""
        self._hide_all_screens()
        self.mod1_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.current_screen = 'mod1'
        self._lazy_load_mod1()
        
    def _show_mod2_tab(self):
        """Mod2 sekmesini gösterir"""
        self._hide_all_screens()
        self.mod2_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.current_screen = 'mod2'
        self._lazy_load_mod2()
        
    def _show_mod3_tab(self):
        """Mod3 sekmesini gösterir"""
        self._hide_all_screens()
        self.mod3_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.current_screen = 'mod3'
        self._lazy_load_mod3()
        # Re-init test after lazy load to show questions
        self._mod3_init_test()
        
    def _hide_all_screens(self):
        """Tüm ekranları gizler"""
        self.info_frame.grid_remove()
        self.modes_frame.grid_remove()
        self.mod1_frame.grid_remove()
        self.mod2_frame.grid_remove()
        self.mod3_frame.grid_remove()
        
    # Mod1 Methods
    def _lazy_load_mod1(self):
        """Mod1 modülünü lazy load eder"""
        if self.mod1_advisor is None:
            try:
                from modules.mod1.mod1_new import SmartGameAdvisor
                self.mod1_advisor = SmartGameAdvisor()
                print("Mod1 modülü yüklendi")
            except Exception as e:
                messagebox.showerror("Hata", f"{LABELS['error_database']}\n{str(e)}")
                self.mod1_advisor = False
                
    def _on_mod1_search(self):
        """Mod1 aramasını gerçekleştirir"""
        query = self.mod1_query_entry.get().strip()
        if not query:
            messagebox.showwarning("Uyarı", LABELS['error_query'])
            return
            
        if self.mod1_advisor is None or self.mod1_advisor is False:
            messagebox.showerror("Hata", LABELS['error_database'])
            return
            
        # Aramayı thread'de çalıştır
        self.mod1_search_button.config(state=tk.DISABLED, text=LABELS['loading'])
        threading.Thread(target=self._mod1_search_thread, args=(query,), daemon=True).start()
        
    def _mod1_search_thread(self, query):
        """Mod1 aramasını thread içinde gerçekleştirir"""
        try:
            result = self.mod1_advisor.recommend(query)
            self.root.after(0, lambda: self._display_mod1_results(result))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Hata", str(e)))
        finally:
            self.root.after(0, lambda: self.mod1_search_button.config(state=tk.NORMAL, text=LABELS['search_button']))
            
    def _display_mod1_results(self, result):
        """Mod1 sonuçlarını görüntüler"""
        self.mod1_results_text.delete(1.0, tk.END)
        
        # Filtreleri göster
        filters = result.get('filters', {})
        logic = filters.get('logic', [])
        if logic:
            self.mod1_filters_label.config(text=f"{LABELS['filters_label']}: {', '.join(logic)}")
        else:
            self.mod1_filters_label.config(text=f"{LABELS['filters_label']}: -")
        
        # Sonuçları göster
        results = result.get('results', [])
        if not results:
            self.mod1_results_text.insert(tk.END, LABELS['no_results'])
            return
            
        for i, game in enumerate(results, 1):
            self.mod1_results_text.insert(tk.END, f"\n{i}. {game['name']}\n", "bold")
            self.mod1_results_text.insert(tk.END, f"   Puan: {game.get('rating', 0)} | ")
            self.mod1_results_text.insert(tk.END, f"Benzerlik: {game.get('similarity', 0):.2f}\n")
            self.mod1_results_text.insert(tk.END, f"   {game.get('summary', '')[:150]}...\n")
            self.mod1_results_text.insert(tk.END, "-" * 60 + "\n")
            
        self.mod1_results_text.tag_config("bold", font=('Consolas', 10, 'bold'))
        
    def _on_mod1_save_filters(self):
        """Mod1 filtrelerini kaydeder"""
        try:
            query = self.mod1_query_entry.get()
            self.user_customizations['mod1_filters'] = {
                'last_query': query,
                'timestamp': str(Path(__file__).stat().st_mtime)
            }
            self._save_user_customizations()
            messagebox.showinfo("Başarılı", LABELS['save_success'])
        except Exception as e:
            messagebox.showerror("Hata", f"{LABELS['save_error']}\n{str(e)}")
            
    def _on_mod1_load_filters(self):
        """Mod1 filtrelerini yükler"""
        try:
            filters = self.user_customizations.get('mod1_filters', {})
            if 'last_query' in filters:
                self.mod1_query_entry.delete(0, tk.END)
                self.mod1_query_entry.insert(0, filters['last_query'])
                messagebox.showinfo("Başarılı", LABELS['load_success'])
        except Exception as e:
            messagebox.showerror("Hata", f"{LABELS['load_error']}\n{str(e)}")
            
    # Mod2 Methods
    def _lazy_load_mod2(self):
        """Mod2 modülünü lazy load eder"""
        if self.mod2_chat is None:
            try:
                from modules.mod_chat.character_chat_rag import CharacterChatRAG, CHARACTERS
                
                # Adapter yolunu belirle
                ADAPTER_PATH = "C:/Users/Gaming/Desktop/projects/nlproject/adapters/modlufinetuneadaptor"
                
                # Model yükleme zaman alabilir, thread'de yap
                self.mod2_chat = CharacterChatRAG(adapter_path=ADAPTER_PATH)
                
                # Model yükleme işlemini başlat
                threading.Thread(target=self._mod2_load_model_thread, daemon=True).start()
                
                # Karakter isimlerini göster (emoji + isim)
                # CHARACTERS = {"1": {"name": "Kratos", ...}, "2": {"name": "Geralt", ...}}
                self.mod2_char_map = {}  # Display name -> key mapping
                display_names = []
                for key, char in CHARACTERS.items():
                    display_name = f"{char.get('emoji', '🎮')} {char['name']} ({char['game']})"
                    display_names.append(display_name)
                    self.mod2_char_map[display_name] = key
                
                self.mod2_character_combo['values'] = display_names
                if display_names:
                    self.mod2_character_combo.current(0)
                print("Mod2 modülü yüklendi - CharacterChatRAG")
            except Exception as e:
                messagebox.showerror("Hata", f"{LABELS['error_model']}\n{str(e)}")
                self.mod2_chat = False
                
    def _mod2_load_model_thread(self):
        """Mod2 modelini thread içinde yükler"""
        try:
            # GUI'de kullanıcıya bilgi verilebilir (opsiyonel, şu an print ile)
            print("Mod2: Model yükleniyor...")
            self.mod2_chat.load_model()
            print("Mod2: Model yüklendi ve hazır!")
        except Exception as e:
            print(f"Mod2 model yükleme hatası: {e}")
            
    def _on_mod2_load_character(self):
        """Karakter yükler"""
        display_name = self.mod2_character_combo.get()
        if not display_name:
            messagebox.showwarning("Uyarı", LABELS['error_character'])
            return
        
        # Display name'den character key'e dönüştür
        char_key = getattr(self, 'mod2_char_map', {}).get(display_name, display_name)
        self.mod2_current_character = char_key
        
        # Karakteri seç
        if self.mod2_chat:
            self.mod2_chat.select_character(char_key)
            char_info = self.mod2_chat.current_character
            
            if char_info:
                lore_status = "📚 Lore RAG: Aktif" if char_info.get('lore_collection') else "⚠️ Lore RAG: Yok"
                info = f"İsim: {char_info.get('name', char_key)}\n"
                info += f"Oyun: {char_info.get('game', 'Bilinmiyor')}\n"
                info += lore_status
                
                self.mod2_char_info_text.config(state=tk.NORMAL)
                self.mod2_char_info_text.delete(1.0, tk.END)
                self.mod2_char_info_text.insert(tk.END, info)
                self.mod2_char_info_text.config(state=tk.DISABLED)
            
        # Sohbet geçmişini temizle
        self.mod2_chat_history = []
        self._display_mod2_chat_history()
            
    def _on_mod2_send(self):
        """Mod2 mesajını gönderir"""
        message = self.mod2_message_entry.get().strip()
        char_name = self.mod2_character_combo.get()
        
        if not char_name:
            messagebox.showwarning("Uyarı", LABELS['error_character'])
            return
        if not message:
            messagebox.showwarning("Uyarı", LABELS['error_message'])
            return
            
        if self.mod2_chat is None or self.mod2_chat is False:
            messagebox.showerror("Hata", LABELS['error_model'])
            return
            
        # Mesajı gönder (thread'de)
        self.mod2_send_button.config(state=tk.DISABLED, text=LABELS['loading'])
        self.mod2_message_entry.delete(0, tk.END)
        
        # Kullanıcı mesajını ekle
        self.mod2_chat_history.append({'role': 'user', 'content': message})
        self._display_mod2_chat_history()
        threading.Thread(target=self._mod2_chat_thread, args=(message,), daemon=True).start()
        
    def _mod2_chat_thread(self, message):
        """Mod2 sohbetini thread içinde gerçekleştirir"""
        try:
            # CharacterChatRAG.chat() direkt string döner
            response = self.mod2_chat.chat(message)
            self.root.after(0, lambda: self._display_mod2_response(response))
        except Exception as e:
            error_msg = f"Hata: {str(e)}"
            self.root.after(0, lambda: self.mod2_chat_history.append({'role': 'assistant', 'content': error_msg}))
            self.root.after(0, self._display_mod2_chat_history)
        finally:
            self.root.after(0, lambda: self.mod2_send_button.config(state=tk.NORMAL, text=LABELS['send_button']))
            
    def _display_mod2_response(self, response):
        """Mod2 yanıtını görüntüler - Baloncuk Stili"""
        # CharacterChatRAG doğrudan string döner, 📚 varsa lore kullanılmış demektir
        lore_used = "📚" in response
        
        # Gösterge ekle
        display_response = response
        if lore_used:
             # Lore ikonunu mesajın başına veya sonuna ekleyebiliriz
             pass 

        self.mod2_chat_history.append({'role': 'assistant', 'content': display_response, 'lore': lore_used})
        self._display_mod2_chat_history()
        
    def _display_mod2_chat_history(self):
        """Sohbet geçmişini görüntüler - Baloncuk Stili"""
        self.mod2_chat_text.config(state=tk.NORMAL)
        self.mod2_chat_text.delete(1.0, tk.END)
        
        for msg in self.mod2_chat_history:
            content = msg['content']
            role = msg['role']
            
            # Baloncuk içine boşluk ekleyerek padding simülasyonu
            bubble_text = f" {content} "
            
            if role == 'user':
                self.mod2_chat_text.insert(tk.END, bubble_text + "\n", "user_msg")
            else:
                if msg.get('lore', False):
                    bubble_text = "📚 " + bubble_text
                self.mod2_chat_text.insert(tk.END, bubble_text + "\n", "ai_msg")
                
            # Mesajlar arası boşluk
            self.mod2_chat_text.insert(tk.END, "\n")
            
        self.mod2_chat_text.see(tk.END)
        self.mod2_chat_text.config(state=tk.DISABLED)
        
    def _on_mod2_save_chat(self):
        """Mod2 sohbet geçmişini kaydeder"""
        try:
            self.user_customizations['mod2_chat_history'] = self.mod2_chat_history.copy()
            self.user_customizations['mod2_current_character'] = self.mod2_current_character
            self._save_user_customizations()
            messagebox.showinfo("Başarılı", LABELS['save_success'])
        except Exception as e:
            messagebox.showerror("Hata", f"{LABELS['save_error']}\n{str(e)}")
            
    def _on_mod2_load_chat(self):
        """Mod2 sohbet geçmişini yükler"""
        try:
            self.mod2_chat_history = self.user_customizations.get('mod2_chat_history', [])
            self.mod2_current_character = self.user_customizations.get('mod2_current_character')
            
            if self.mod2_current_character:
                self.mod2_character_combo.set(self.mod2_current_character)
                self._on_mod2_load_character()
                
            self._display_mod2_chat_history()
            messagebox.showinfo("Başarılı", LABELS['load_success'])
        except Exception as e:
            messagebox.showerror("Hata", f"{LABELS['load_error']}\n{str(e)}")
            
    # Mod3 Methods
    def _lazy_load_mod3(self):
        """Mod3 modülünü lazy load eder"""
        if self.mod3_test is None:
            try:
                from modules.mod3.character_test_v2 import PersonalityTest
                self.mod3_test = PersonalityTest()
                print("Mod3 modülü yüklendi (v2 - 20 soru)")
            except Exception as e:
                messagebox.showerror("Hata", f"{LABELS['error_model']}\n{str(e)}")
                self.mod3_test = False
                
    def _mod3_init_test(self):
        """Mod3 testini başlatır"""
        self.mod3_current_question = 0
        self.mod3_answers = []
        self.mod3_anti_traits = [] # Negatif filtreler
        self.mod3_results = None
        self._display_mod3_question()
        
    def _display_mod3_question(self):
        """Mod3 sorusunu görüntüler"""
        if self.mod3_test is None or self.mod3_test is False:
            return
            
        questions = self.mod3_test.questions
        
        if self.mod3_current_question >= len(questions):
            self._display_mod3_results()
            return
            
        q = questions[self.mod3_current_question]
        
        # İlerleme
        self.mod3_progress_label.config(
            text=f"{LABELS['question_of']} {self.mod3_current_question + 1}"
        )
        
        # Soru
        self.mod3_question_text.config(state=tk.NORMAL)
        self.mod3_question_text.delete(1.0, tk.END)
        self.mod3_question_text.insert(tk.END, q['text'])
        self.mod3_question_text.config(state=tk.DISABLED)
        
    def _display_mod3_question(self):
        """Mod3 sorusunu görüntüler"""
        if self.mod3_test is None or self.mod3_test is False:
            return
            
        questions = self.mod3_test.questions
        
        if self.mod3_current_question >= len(questions):
            self._display_mod3_results()
            return

        # Quiz ekranını göster, sonucu gizle
        self.mod3_result_container.pack_forget()
        self.mod3_quiz_container.pack(fill=tk.BOTH, expand=True)

        q = questions[self.mod3_current_question]
        
        # İlerleme (Soru N/Toplam)
        self.mod3_progress_label.config(
            text=f"{LABELS['question_of']} {self.mod3_current_question + 1} / {len(questions)}"
        )
        
        # Soru Metni
        self.mod3_question_label.config(text=q['text'])
        
        # Seçenekleri Güncelle
        for i, opt in enumerate(q['options']):
            if i < len(self.mod3_option_buttons):
                self.mod3_option_buttons[i].config(text=opt['text'])
            
    def _on_mod3_answer(self, option_index):
        """Mod3 cevabını işler"""
        if self.mod3_test is None or self.mod3_test is False:
            return
            
        questions = self.mod3_test.questions
        
        if self.mod3_current_question < len(questions):
            q = questions[self.mod3_current_question]
            selected_opt = q['options'][option_index]
            
            # Traits (Pozitif)
            self.mod3_answers.append(selected_opt['trait'])
            
            # Anti-Traits (Negatif)
            if 'anti_trait' in selected_opt:
                self.mod3_anti_traits.append(selected_opt['anti_trait'])
                
            self.mod3_current_question += 1
            self._display_mod3_question()
            
    def _display_mod3_results(self):
        """Mod3 sonuçlarını görüntüler"""
        logger.debug("Mod3 sonuçları görüntüleniyor...")
        if self.mod3_test is None or self.mod3_test is False:
            return
            
        # Quiz ekranını gizle, sonucu göster
        self.mod3_quiz_container.pack_forget()
        self.mod3_result_container.pack(fill=tk.BOTH, expand=True)
        
        # Sonuçları hesapla
        try:
            self.mod3_results_text.delete(1.0, tk.END)
            self.mod3_results_text.insert(tk.END, f"{LABELS['loading']}\n")
            self.mod3_results_text.update() # Loading göster
            
            logger.info(f"Mod3 kişilik analizi yapılıyor: {len(self.mod3_answers)} cevap")
            
            # Filtrelenecek Karakterler (Villain, Sidekick, Parodi vb.)
            EXCLUDED_CHARS = [
                "char_69", "char_68", "char_07", "char_08", "char_15", "char_23",
                "char_24", "char_27", "char_32", "char_33", "char_35", "char_40", 
                "char_41", "char_49", "char_51", "char_52", "char_54", "char_58",
                "char_55", "char_53",
                # Eklenenler (Kullanıcı talebi / Villain)
                "char_29", "char_30", "char_39",
                # Eklenenler (Kullanıcı talebi 2)
                "char_59", "char_34", "char_44", "char_56", "char_57",
                "char_50", "char_26" # Ada Wong, Harry Du Bois
            ]
            
            # analyze_results() metodu artık veri döndürmüyor (print yapıyor), 
            # bu yüzden doğrudan vector_db kullanıyoruz ama excluded_ids parametresi ile.
            # NOT: character_test_v2.py içindeki analyze_results metodu sadece terminale basıyor.
            # GUI için manuel search yapmamız doğru.
            
            # 1. Geniş Arama Yap (Anti-Trait filtrelemesi için havuz lazım)
            results = self.mod3_test.vector_db.search_characters(
                ' '.join(self.mod3_answers),
                n_results=10, # 10 aday çekip eleyeceğiz
                excluded_ids=EXCLUDED_CHARS
            )
            
            self.mod3_results_text.delete(1.0, tk.END)
            
            if not results['ids'][0]:
                self.mod3_results_text.insert(tk.END, LABELS['no_results'])
                logger.warning("Mod3: Sonuç bulunamadı")
                return
                
            # 2. Anti-Trait Filtreleme ve Puanlama
            # Adayları (Meta, Distance) ikilisi olarak listeye al
            candidates = []
            for i in range(len(results['ids'][0])):
                meta = results['metadatas'][0][i]
                dist = results['distances'][0][i]
                candidates.append({'meta': meta, 'dist': dist})
                
            # Anti-trait kontrolü
            if self.mod3_anti_traits:
                negative_keywords = ' '.join(self.mod3_anti_traits).lower().split(', ')
                # Örn: ['büyü', 'teknoloji', 'silah']
                
                for cand in candidates:
                    # Karakterin metadatasını (personality + backstory) kontrol et
                    # Güvenlik önlemi: Metadata alanları None olabilir
                    pers = cand['meta'].get('personality', '') or ''
                    back = cand['meta'].get('backstory', '') or ''
                    char_text = (pers + " " + back).lower()
                    
                    penalty_count = 0
                    for neg_word in negative_keywords:
                        neg_word = neg_word.strip()
                        if len(neg_word) > 2 and neg_word in char_text: # 2 harften uzun kelimeleri ara
                            penalty_count += 1
                            
                    # Ceza uygula: Her eşleşen negatif kelime için distance'ı artır (score düşer)
                    if penalty_count > 0:
                        cand['dist'] += (penalty_count * 0.07) # %7 Ceza (Daha dengeli filtreleme)

            # 3. Yeniden Sırala
            candidates.sort(key=lambda x: x['dist'])
            
            # En iyi 3'ü seç (veya 5)
            top_candidates = candidates[:5] 
            
            # En iyi eşleşme
            best_cand = top_candidates[0]
            best_meta = best_cand['meta']
            score = int((1 - best_cand['dist']) * 100)
            
            self.mod3_results_text.insert(tk.END, f"TEBRİKLER! SEN: {best_meta['name'].upper()}\n", "bold")
            self.mod3_results_text.insert(tk.END, f"({LABELS['match_score']}: %{score})\n\n")
            
            # Diğer eşleşmeler
            self.mod3_results_text.insert(tk.END, f"{LABELS['other_matches']}:\n")
            for i in range(1, len(top_candidates)):
                cand = top_candidates[i]
                s = int((1 - cand['dist']) * 100)
                self.mod3_results_text.insert(tk.END, f"   {i}. {cand['meta']['name']} (%{s})\n")
                
            self.mod3_results_text.tag_config("bold", font=FONTS['mono'], foreground=COLORS['bg_warning'])
            
            # Sonuçları kaydet
            self.mod3_results = {
                'best_match': best_meta['name'],
                'score': score,
                'other_matches': [
                    {'name': results['metadatas'][0][i]['name'],
                     'score': int((1 - results['distances'][0][i]) * 100)}
                    for i in range(1, len(results['ids'][0]))
                ],
                'answers': self.mod3_answers
            }
            logger.info(f"Mod3: Sonuçlar görüntülendi - En iyi: {best_meta['name']} (%{score})")
            
        except Exception as e:
            logger.error(f"Mod3 sonuç hatası: {e}")
            self.mod3_results_text.insert(tk.END, f"Hata: {str(e)}")
            
    def _on_mod3_save_results(self):
        """Mod3 sonuçlarını kaydeder"""
        try:
            if self.mod3_results:
                self.user_customizations['mod3_test_results'].append(self.mod3_results)
                self._save_user_customizations()
                messagebox.showinfo("Başarılı", LABELS['save_success'])
            else:
                messagebox.showwarning("Uyarı", "Kaydedilecek sonuç yok.")
        except Exception as e:
            messagebox.showerror("Hata", f"{LABELS['save_error']}\n{str(e)}")
            
    def _on_mod3_load_results(self):
        """Mod3 sonuçlarını yükler"""
        try:
            results = self.user_customizations.get('mod3_test_results', [])
            if not results:
                messagebox.showinfo("Bilgi", "Kaydedilmiş sonuç yok.")
                return
                
            # Sonuç ekranına geç
            self.mod3_quiz_container.pack_forget()
            self.mod3_result_container.pack(fill=tk.BOTH, expand=True)
                
            # Son sonucu göster
            last_result = results[-1]
            self.mod3_results_text.delete(1.0, tk.END)
            self.mod3_results_text.insert(tk.END, f"Son Kaydedilen Sonuç:\n\n", "bold")
            self.mod3_results_text.insert(tk.END, f"Karakter: {last_result['best_match']}\n")
            self.mod3_results_text.insert(tk.END, f"{LABELS['match_score']}: %{last_result['score']}\n\n")
            self.mod3_results_text.insert(tk.END, f"{LABELS['other_matches']}:\n")
            for m in last_result['other_matches']:
                self.mod3_results_text.insert(tk.END, f"   {m['name']} (%{m['score']})\n")
            self.mod3_results_text.tag_config("bold", font=FONTS['mono'])
            
            messagebox.showinfo("Başarılı", LABELS['load_success'])
        except Exception as e:
            messagebox.showerror("Hata", f"{LABELS['load_error']}\n{str(e)}")
            
    def _on_mod3_restart(self):
        """Mod3 testini yeniden başlatır"""
        self._mod3_init_test()
        # Container geçişi _display_mod3_question içinde yapılıyor
        
    # User Customization Methods
    def _load_user_customizations(self):
        """Kullanıcı özelleştirmelerini yükler"""
        try:
            file_path = USER_DATA_DIR / "user_customizations.json"
            if file_path.exists():
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.user_customizations = json.load(f)
        except Exception as e:
            print(f"Kullanıcı özelleştirmeleri yüklenemedi: {e}")
            
    def _save_user_customizations(self):
        """Kullanıcı özelleştirmelerini kaydeder"""
        try:
            file_path = USER_DATA_DIR / "user_customizations.json"
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.user_customizations, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Kullanıcı özelleştirmeleri kaydedilemedi: {e}")
            
    def run(self):
        """Uygulamayı başlatır"""
        self.root.mainloop()


def main():
    """Ana giriş noktası"""
    try:
        app = ModGUI()
        app.run()
    except Exception as e:
        messagebox.showerror("Hata", f"Uygulama başlatılamadı:\n{str(e)}")


if __name__ == "__main__":
    main()
