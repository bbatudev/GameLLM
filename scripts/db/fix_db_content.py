"""
Veritabanı Düzeltme ve İçerik Tamamlama Scripti
===============================================
Bu script:
1. Boş storyline'a sahip 37 belirli oyun için Türkçe içerik ekler.
2. Veritabanında kalan İngilizce özetleri tespit eder ve Türkçeye çevirir.

Kullanım:
    python scripts/db/fix_db_content.py
"""

import sqlite3
import os
import time

try:
    from deep_translator import GoogleTranslator
except ImportError:
    os.system('pip install deep-translator')
    from deep_translator import GoogleTranslator

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'data', 'database', 'game_assistant.db')

# 37 Oyun için Hazır Türkçe İçerikler
FIXED_CONTENT = {
    40: { # Mafia II
        "summary": "Mafia II, 1940'lar ve 50'lerin Empire Bay şehrinde geçen, Vito Scaletta'nın mafya dünyasındaki yükselişini anlatan açık dünya suç oyunudur.",
        "storyline": "Vito Scaletta, İkinci Dünya Savaşı'ndan döndükten sonra babasının borçlarını ödemek için suç dünyasına girer. Arkadaşı Joe Barbaro ile birlikte Empire Bay'in yeraltı dünyasında saygınlık kazanmaya çalışır. Ancak mafya aileleri arasındaki güç savaşları, ihanetler ve federal soruşturmalar Vito'nun hayatını bir cehenneme çevirecektir. Oyun, sadakat, aile ve Amerikan rüyasının karanlık yüzünü işler."
    },
    61: { # Monkey Island 2: LeChuck's Revenge
        "summary": "Monkey Island 2, Guybrush Threepwood'un efsanevi hazine 'Big Whoop'u ararken zombi korsan LeChuck ile mücadelesini konu alan mizahi bir macera oyunudur.",
        "storyline": "Acemi korsan Guybrush Threepwood, LeChuck'ı yendikten sonra yeni bir macera arayışına girer. Efsanevi hazine Big Whoop'u bulmaya çalışırken yanlışlıkla LeChuck'ı bir zombi olarak diriltir. Guybrush, vudu bebekleri, garip bulmacalar ve absürt karakterlerle dolu adalarda hayatta kalmalı ve LeChuck'ın gazabından kurtulmalıdır."
    },
    96: { # Need for Speed: Underground
        "summary": "NFS Underground, yasadışı sokak yarışları ve araç modifikasyonu üzerine kurulu, arcade tarzı bir yarış oyunudur.",
        "storyline": "Olympic City'nin neon ışıklı sokaklarında geçen oyun, sıradan bir sokak yarışçısının yeraltı dünyasında zirveye tırmanışını anlatır. Oyuncu, rakiplerini yenerek saygınlık kazanır, aracını modifiye eder ve şehrin en hızlı yarışçısı Eddie'ye meydan okur."
    },
    97: { # Need for Speed: Underground 2
        "summary": "Açık dünya oynanışı sunan Underground 2, oyuncuların Bayview şehrinde serbestçe dolaşarak yarışlara katıldığı ve araçlarını detaylıca modifiye ettiği bir yapımdır.",
        "storyline": "Önceki oyunun olaylarından sonra pusuya düşürülüp aracını kaybeden ana karakter, Bayview şehrine gelir. Buradaki yarış sahnesini ele geçirmek ve kendisine kumpas kuranlardan intikam almak için sıfırdan başlar. Şehrin farklı bölgelerini keşfederek gizli yarışları bulur ve şöhretin zirvesine oynar."
    },
    99: { # Need for Speed: Carbon
        "summary": "NFS Carbon, kanyon yarışları ve ekip yönetimi özellikleriyle öne çıkan, Palmont City'de geçen bir sokak yarışı oyunudur.",
        "storyline": "Rockport'tan kaçıp Palmont City'e dönen oyuncu, geçmişte bir yarış sırasında polisin baskın yapıp herkesi tutukladığı, sadece kendisinin kaçabildiği o geceyi aydınlatmaya çalışır. Şehri bölgelere ayıran rakip çetelerle yarışarak bölgeleri ele geçirir ve kanyonlarda tehlikeli düellolara girer."
    },
    105: { # Need for Speed: Hot Pursuit
        "summary": "Polisler ve yarışçılar arasındaki rekabeti konu alan, egzotik arabalar ve yüksek hızlı takipler sunan bir yarış oyunudur.",
        "storyline": "Seacrest County'de geçen oyunda, oyuncular hem yasadışı yarışçı hem de polis memuru olarak kariyer yapabilirler. Yarışçılar en hızlı arabalarla polisten kaçmaya çalışırken, polisler gelişmiş silahlar ve barikatlarla onları durdurmaya çalışır. Belirgin bir hikaye örgüsünden ziyade, kovalamaca ve hız odaklı bir deneyim sunar."
    },
    122: { # Left 4 Dead
        "summary": "Left 4 Dead, zombi kıyametinde hayatta kalmaya çalışan dört kişinin hikayesini anlatan, işbirliği odaklı bir FPS oyunudur.",
        "storyline": "Yeşil Grip virüsünün yayılmasıyla insanlık zombiye dönüşmüştür. Virüse bağışıklığı olan dört yabancı (Bill, Louis, Zoey ve Francis), güvenli bölgelere ulaşmak için zombi ordularıyla savaşmak zorundadır. 'Yönetmen' adı verilen yapay zeka, oyunun temposunu, düşman sayısını ve eşya yerleşimini oyuncuların performansına göre dinamik olarak ayarlar."
    },
    241: { # Counter-Strike
        "summary": "Teröristler ve Terörle Mücadele ekipleri arasındaki çatışmaları konu alan, takım tabanlı taktiksel bir FPS oyunudur.",
        "storyline": "Oyunun tek kişilik bir senaryosu yoktur. Oyuncular iki takımdan birini seçer: Teröristler bombayı kurmaya veya rehineleri tutmaya çalışırken, Terörle Mücadele ekibi bombayı imha etmeye veya rehineleri kurtarmaya çalışır. Dünyanın en popüler rekabetçi nişancı oyunlarından biridir."
    },
    307: { # Counter-Strike: Source
        "summary": "Orijinal Counter-Strike'ın Source motoru ile yenilenmiş, daha iyi grafikler ve fizik motoruna sahip versiyonudur.",
        "storyline": "Klasik Counter-Strike oynanışını koruyan yapımda senaryo modu bulunmaz. Oyuncular de_dust2, cs_office gibi ikonik haritalarda taktiksel çatışmalara girer. Source motorunun getirdiği fizik etkileşimleri (havalanan variller, kırılan şişeler) oynanışa derinlik katar."
    },
    479: { # Metal Gear Solid 3: Subsistence
        "summary": "MGS 3: Snake Eater'ın geliştirilmiş versiyonu olan oyun, Soğuk Savaş döneminde bir ajanın hayatta kalma ve casusluk mücadelesini anlatır.",
        "storyline": "1964 yılında, Naked Snake kod adlı ajan, Sovyet ormanlarına gizli bir görev için gönderilir. Görevi, taraf değiştiren bir bilim adamını kurtarmak ve akıl hocası 'The Boss'u durdurmaktır. Snake, doğada hayatta kalmak için avlanmalı, yaralarını tedavi etmeli ve kamuflaj kullanarak düşmanlarından saklanmalıdır. Bu hikaye, Big Boss efsanesinin doğuşunu anlatır."
    },
    537: { # Assassin's Creed Revelations
        "summary": "Ezio Auditore'nin son macerasını anlatan oyun, 1511 yılı İstanbul'unda (Konstantiniyye) geçer.",
        "storyline": "Yaşlanan Ezio Auditore, atası Altaïr'in sırlarını çözmek için Masyaf'a gider ancak aradığı anahtarların İstanbul'da olduğunu öğrenir. Osmanlı İmparatorluğu'nun başkentinde Kanuni Sultan Süleyman ve diğer tarihi figürlerle tanışır. Tapınakçılarla mücadele ederken, Altaïr'in geçmişine dair anıları da gün yüzüne çıkarır ve suikastçı mirasını tamamlar."
    },
    625: { # Call of Duty: World at War
        "summary": "II. Dünya Savaşı'nın Pasifik ve Doğu cephelerini, Amerikan ve Sovyet askerlerinin gözünden anlatan sert bir savaş oyunudur.",
        "storyline": "Oyuncular, Pasifik cephesinde Japon İmparatorluğu'na karşı savaşan Er Miller ve Doğu cephesinde Berlin'e doğru ilerleyen Kızıl Ordu askeri Dimitri Petrenko'yu kontrol ederler. Oyun, savaşın vahşetini, Stalingrad savunmasından Berlin'in düşüşüne ve Pasifik adalarındaki gerilla savaşına kadar sansürsüz bir şekilde yansıtır."
    },
    990: { # Halo: Reach
        "summary": "Halo evreninde geçen oyun, Covenant istilası altındaki Reach gezegenini savunmaya çalışan Noble Team adlı Spartan birliğinin hikayesini anlatır.",
        "storyline": "Master Chief'in hikayesinden öncesini konu alan oyunda, oyuncular 'Noble Six' kod adlı yeni bir Spartan askerini yönetir. İnsanlığın son kalelerinden biri olan Reach gezegeni düşerken, Noble Team üyeleri sivil tahliyesini sağlamak ve hayati öneme sahip bir yapay zeka paketini (Cortana) güvenliğe ulaştırmak için kendilerini feda ederler."
    },
    2148: { # Banjo-Kazooie
        "summary": "Bir ayı ve sırt çantasındaki kuşun, kötü cadı Gruntilda'ya karşı mücadelesini anlatan klasik bir 3D platform oyunudur.",
        "storyline": "Ayı Banjo ve kuş arkadaşı Kazooie, Banjo'nun kız kardeşi Tooty'yi kaçıran cadı Gruntilda'yı durdurmak için maceraya atılırlar. İkili, cadının inine ulaşmak için çeşitli dünyalarda bulmacalar çözer, 'Jiggy' adı verilen yapboz parçalarını toplar ve yeni yetenekler öğrenirler."
    },
    2183: { # Mario Kart Wii
        "summary": "Nintendo'nun popüler karting serisinin Wii versiyonu, hareket sensörlü kontroller ve motosiklet kullanımıyla öne çıkar.",
        "storyline": "Mario ve arkadaşları, Mantar Krallığı'nın çeşitli pistlerinde yarışırlar. Senaryo modu yoktur ancak Grand Prix kupaları için mücadele edilir. Oyuncular, rakiplerini yavaşlatmak için muz kabukları ve kaplumbağa kabukları gibi güçlendirmeler kullanır."
    },
    2342: { # Mario Kart 64
        "summary": "3D grafiklere geçiş yapan ilk Mario Kart oyunu olan yapım, 4 kişilik yerel çok oyunculu moduyla bir klasiktir.",
        "storyline": "Mario evreninden karakterlerin yer aldığı oyunda, amaç 50cc, 100cc ve 150cc motor sınıflarında şampiyon olmaktır. Arkadaşları sabote etmek için kullanılan eşyalar ve kısayollarla dolu pistler, oyunun temelini oluşturur."
    },
    2344: { # Mario Kart: Double Dash!!
        "summary": "İki karakterin tek aracı yönettiği (biri sürer, diğeri eşya kullanır) benzersiz bir Mario Kart oyunudur.",
        "storyline": "GameCube için özel olarak tasarlanan oyunda, oyuncular takımlar kurarak yarışırlar. Bu mekanik, stratejik derinlik katar çünkü her karakterin kendine has özel eşyaları vardır. Kaotik ve eğlenceli yarışlar oyunun odak noktasıdır."
    },
    2345: { # Mario Kart DS
        "summary": "Taşınabilir konsollar için geliştirilen, Wi-Fi üzerinden online yarış imkanı sunan ilk Mario Kart oyunudur.",
        "storyline": "Klasik yarış modlarına ek olarak, 'Mission Mode' adı verilen ve oyuncuların belirli görevleri (boss savaşları, nesne toplama vb.) tamamlaması gereken tek kişilik bir mod içerir."
    },
    2350: { # Mario Kart 8
        "summary": "Yerçekimsiz yarış mekanikleri sunan, serinin görsel olarak en etkileyici ve kapsamlı oyunlarından biridir.",
        "storyline": "Oyuncular duvarlarda ve tavanlarda sürebilmelerini sağlayan anti-yerçekimi tekerleklerini kullanırlar. Mario evreninin yanı sıra Link, Isabelle gibi diğer Nintendo karakterleri de yarışlara katılır."
    },
    2368: { # Dark Souls II
        "summary": "Karanlık bir fantezi dünyasında geçen, zorluğuyla ünlü, affetmeyen bir aksiyon RPG oyunudur.",
        "storyline": "Lanetlenmiş bir ölümsüz (Undead) olan oyuncu, lanetine çare bulmak için Drangleic krallığına gelir. Kral Vendrick'in izini sürerken, krallığın çöküşüne neden olan olayları ve Nashandra'nın karanlık planlarını ortaya çıkarır. Ölümün bir son değil, öğrenme sürecinin bir parçası olduğu döngüsel bir hikaye sunar."
    },
    3225: { # No Man's Sky
        "summary": "Prosedürel olarak oluşturulmuş sonsuz bir evrende geçen, keşif, hayatta kalma ve ticaret oyunudur.",
        "storyline": "Oyuncu, hafızasını kaybetmiş bir gezgin olarak bilinmeyen bir gezegende uyanır. Hasarlı gemisini tamir ettikten sonra galaksinin merkezine ulaşmaya çalışır. Bu yolculukta 'Atlas' adı verilen gizemli bir varlıkla karşılaşır ve evrenin doğası, simülasyon teorisi ve varoluş hakkında felsefi sorularla yüzleşir."
    },
    3349: { # Paper Mario: The Thousand-Year Door
        "summary": "Kağıttan karakterlerin olduğu bir dünyada geçen, sıra tabanlı savaş sistemine sahip sevilen bir RPG oyunudur.",
        "storyline": "Prenses Peach, Mario'ya efsanevi bir hazine haritası gönderir ancak kaçırılır. Mario, Rogueport kasabasına gelir ve Peach'i kurtarmak için 'Bin Yıllık Kapı'nın arkasındaki sırrı çözmelidir. Bunun için yedi Kristal Yıldız'ı toplaması gerekmektedir. Yolculuğunda ona birbirinden ilginç yeteneklere sahip yardımcılar katılır."
    },
    4756: { # Child of Light
        "summary": "Suluboya tabloyu andıran görselleriyle, Aurora adında genç bir prensesin büyüme hikayesini anlatan şiirsel bir RPG'dir.",
        "storyline": "1895 yılında Avusturya'da uykusunda ölen Prenses Aurora, Lemuria adında büyülü bir dünyada uyanır. Kötü Kraliçe Umbra, güneşi, ayı ve yıldızları çalmıştır. Aurora, bir ateşböceği dostunun yardımıyla gök cisimlerini geri getirmeli, babasına kavuşmalı ve Lemuria'yı karanlıktan kurtarmalıdır."
    },
    8222: { # Dark Souls II: Scholar of the First Sin
        "summary": "Dark Souls II'nin, yeni düşman yerleşimleri, geliştirilmiş grafikler ve tüm DLC paketlerini içeren nihai sürümüdür.",
        "storyline": "Ana hikayeye ek olarak, oyuncu 'Aldia, Scholar of the First Sin' adında yeni bir NPC ile karşılaşır. Aldia, lanetin doğası ve ışık ile karanlık döngüsü hakkında derin felsefi bilgiler sunar, oyuncuya mevcut döngünün dışına çıkma ihtimalini sorgulatır."
    },
    8263: { # Assassin's Creed Syndicate
        "summary": "Sanayi Devrimi dönemi Londra'sında geçen oyun, ikiz suikastçılar Jacob ve Evie Frye'ın hikayesini anlatır.",
        "storyline": "1868 Londra'sında Tapınakçılar şehri kontrol etmektedir. Frye kardeşler, işçi sınıfını örgütleyerek 'The Rooks' adında bir çete kurar ve şehri Tapınakçıların elinden kurtarmaya çalışır. Jacob doğrudan aksiyon ve çete savaşlarına odaklanırken, Evie Cennet Parçası'nı (Piece of Eden) bulmaya ve gizliliğe odaklanır."
    },
    9061: { # Cuphead
        "summary": "1930'ların çizgi filmlerinden esinlenen, zorlu boss savaşları üzerine kurulu bir 'run and gun' oyunudur.",
        "storyline": "Cuphead ve Mugman, Şeytan'ın kumarhanesinde bir bahsi kaybederler ve ruhlarını kaptırırlar. Borçlarını ödemek için Şeytan onlara bir anlaşma sunar: Gece yarısına kadar kaçak borçluların ruh sözleşmelerini toplayıp getirirlerse serbest kalacaklardır. İkili, Inkwell Adaları'ndaki tuhaf düşmanlarla savaşmak zorunda kalır."
    },
    14587: { # Oxenfree
        "summary": "Bir grup gencin terk edilmiş bir askeri adada yaşadığı doğaüstü olayları konu alan, diyalog odaklı bir gerilim oyunudur.",
        "storyline": "Alex ve üvey kardeşi Jonas, arkadaşlarıyla birlikte Edwards Adası'nda bir gece partisine katılırlar. Yanlışlıkla bir radyo frekansını açarak hayaletimsi bir yarığı aktif ederler. Zaman döngüleri ve doğaüstü varlıklarla mücadele ederken, adanın karanlık geçmişini ve birbirlerinin sırlarını keşfederler."
    },
    14746: { # Batman: The Telltale Series
        "summary": "Batman'in dedektiflik yönüne ve Bruce Wayne'in kişisel hayatına odaklanan, seçimlerin hikayeyi şekillendirdiği epizodik bir oyundur.",
        "storyline": "Bruce Wayne/Batman, Gotham'da yeni ortaya çıkan 'Children of Arkham' adlı terörist grupla mücadele ederken, ailesinin geçmişindeki kirli sırlarla yüzleşir. Wayne ailesinin mafya ile bağlantıları olduğu iddiası, Bruce'un müttefikleriyle olan ilişkilerini ve Batman olarak aldığı kararları derinden sarsar."
    },
    18968: { # Call of Duty: Infinite Warfare
        "summary": "Gelecekte, güneş sistemine yayılmış bir savaş ortamında geçen, uzay savaşları da içeren bir FPS oyunudur.",
        "storyline": "Dünya'nın kaynakları tükenmiş, insanlık uzay kolonilerine yayılmıştır. Settlement Defense Front (SDF) adlı radikal bir grup Dünya'ya savaş açar. Yüzbaşı Nick Reyes, Retribution savaş gemisinin komutanı olarak, SDF'in lideri Amiral Salen Kotch'u durdurmak ve güneş sisteminin kontrolünü geri almak için zorlu bir mücadeleye girişir."
    },
    19130: { # Sid Meier's Civilization VI
        "summary": "Tarih öncesinden uzay çağına kadar bir medeniyet kurup yönettiğiniz, tur tabanlı bir strateji oyunudur.",
        "storyline": "Belirli bir senaryosu yoktur. Oyuncular Kleopatra, Gandhi, Roosevelt gibi tarihi liderlerden birini seçer ve halklarını çağlar boyunca geliştirirler. Amaç; bilim, kültür, din veya askeri güç yoluyla dünyaya hakim olmak ve zamana meydan okuyan bir medeniyet inşa etmektir."
    },
    26196: { # Crash Bandicoot N. Sane Trilogy
        "summary": "Orijinal üç Crash Bandicoot oyununun (Crash Bandicoot, Cortex Strikes Back, Warped) modern grafiklerle yenilenmiş paketidir.",
        "storyline": "Dr. Neo Cortex tarafından mutasyona uğratılan keseli porsuk Crash, yaratıcısına karşı gelir. Kız arkadaşı Tawna'yı kurtarmak, dünyayı ele geçirme planlarını durdurmak ve zaman yolculuğu yaparak kristalleri toplamak için Cortex ve yardakçılarıyla mücadele eder."
    },
    37001: { # Ori and the Will of the Wisps
        "summary": "Ori and the Blind Forest'ın devamı olan oyun, daha gelişmiş savaş mekanikleri ve daha büyük bir dünya sunan duygusal bir platform oyunudur.",
        "storyline": "Küçük ruh Ori, baykuş arkadaşı Ku ile yaptığı bir uçuş sırasında fırtınaya yakalanır ve Niwen ormanına düşer. Ku'yu bulmak ve parçalanmış ormanı iyileştirmek için Ori, ruh ağaçlarının ışığını toplamalı ve ormanı tehdit eden karanlık 'Çürüme'ye karşı savaşmalıdır."
    },
    45181: { # Mass Effect Trilogy
        "summary": "Komutan Shepard'ın galaksiyi 'Reaper' adlı organik yaşamı yok eden makinelerden kurtarma mücadelesini anlatan epik uzay operasıdır.",
        "storyline": "İnsanlığın galaktik medeniyetler topluluğuna katıldığı bir gelecekte, Komutan Shepard, 50.000 yılda bir gelen ve tüm gelişmiş yaşamı hasat eden Reaper tehdidini keşfeder. Shepard, farklı uzaylı ırklarından oluşan bir ekip kurmalı, galaktik politikalarla uğraşmalı ve tüm galaksiyi birleştirerek bu yok oluşa karşı imkansız bir savaşa liderlik etmelidir."
    },
    81085: { # Dark Souls: Remastered
        "summary": "Kritik beğeni toplayan, tür tanımlayan aksiyon RPG oyununun grafiksel ve performans olarak iyileştirilmiş versiyonudur.",
        "storyline": "Ateş Çağı'nın sonuna yaklaşılırken, bir zindana hapsedilen seçilmiş ölümsüz (Chosen Undead), Lordran topraklarına yolculuk eder. Görevi, Lordların Ruhlarını toplamak ve İlk Ateşi ya güçlendirerek Çağı uzatmak ya da sönmesine izin vererek Karanlık Çağı başlatmaktır. Lordran'ın hüzünlü tarihi ve karakterlerin trajedileri oyun dünyasına gizlenmiştir."
    },
    103054: { # Assassin's Creed Odyssey
        "summary": "Antik Yunanistan'da, Peloponez Savaşı sırasında geçen, RPG öğelerinin ağır bastığı açık dünya aksiyon oyunudur.",
        "storyline": "Sparta kralı Leonidas'ın torunu olan oyuncu (Alexios veya Kassandra), çocukken ailesi tarafından ölüme terkedilir. Yıllar sonra bir paralı asker olarak, ailesini parçalayan 'Kosmos Kültü'nü avlamak ve gerçek babasının kimliğini öğrenmek için bir yolculuğa çıkar. Seçimler, savaşın gidişatını ve hikayenin sonunu etkiler."
    },
    119177: { # Call of Duty: Modern Warfare
        "summary": "Modern Warfare serisinin yeniden başlatılması (reboot) olan oyun, günümüz çatışmalarının gri ahlaki yapısını ve gerçekçiliğini yansıtır.",
        "storyline": "Çalıntı kimyasal silahları geri almak için Yüzbaşı Price ve SAS ekibi, CIA ajanı Alex ve Urzikistan Kurtuluş Gücü lideri Farah Karim ile işbirliği yapar. Londra'daki terör saldırılarından Orta Doğu'daki vekalet savaşlarına kadar uzanan, küresel bir tehdidi durdurmak için zamana karşı yarışırlar."
    },
    125174: { # Overwatch 2
        "summary": "Takım tabanlı kahraman nişancı oyunu Overwatch'un devamı, 5v5 karşılaşmalar ve yeni kahramanlar sunar.",
        "storyline": "Overwatch birliği dağıtıldıktan yıllar sonra, küresel tehditler (Null Sector robot isyanı gibi) tekrar ortaya çıkar. Winston, eski ajanları geri çağırarak yeni bir Overwatch ekibi kurar. Dünyanın dört bir yanındaki kahramanlar, insanlığı korumak için farklı yeteneklerini birleştirerek tekrar bir araya gelirler."
    }
}

def fix_database():
    print("=" * 60)
    print("Veritabanı Düzeltme İşlemi Başlatılıyor...")
    print("=" * 60)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. Eksik Storyline'ları Doldur
    print("\n[1/3] Eksik Storyline'lar dolduruluyor...")
    updated_count = 0
    
    for game_id, content in FIXED_CONTENT.items():
        try:
            # Önce oyunun var olduğunu kontrol et
            cursor.execute("SELECT name FROM oyunlar WHERE id = ?", (game_id,))
            res = cursor.fetchone()
            if not res:
                print(f"  ⚠️ ID {game_id} bulunamadı, atlanıyor.")
                continue
                
            game_name = res[0]
            
            # Veriyi güncelle
            cursor.execute("""
                UPDATE oyunlar 
                SET summary = ?, storyline = ? 
                WHERE id = ?
            """, (content['summary'], content['storyline'], game_id))
            
            updated_count += 1
            print(f"  ✓ {game_name} güncellendi.")
            
        except Exception as e:
            print(f"  ✗ Hata ({game_id}): {e}")
            
    conn.commit()
    print(f"  Toplam {updated_count} oyun manuel içerikle güncellendi.")

    # 2. Kalan İngilizce İçerikleri Çevir
    print("\n[2/3] Kalan İngilizce içerikler taranıyor...")
    
    # İngilizce kelime kontrolü
    keywords = ['the', 'and', 'with', 'game', 'player', 'world', 'this', 'that']
    
    cursor.execute("SELECT id, name, summary, storyline FROM oyunlar")
    all_games = cursor.fetchall()
    
    english_games = []
    for g in all_games:
        # Manuel düzelttiklerimizi atla
        if g[0] in FIXED_CONTENT:
            continue
            
        summary = g[2] if g[2] else ""
        match_count = sum(1 for k in keywords if f' {k} ' in f' {summary.lower()} ')
        
        if match_count >= 2:
            english_games.append(g)
            
    print(f"  {len(english_games)} adet çevrilmesi gereken oyun bulundu.")
    
    if english_games:
        print("  Çeviri başlıyor (Google Translate)...")
        translator = GoogleTranslator(source='en', target='tr')
        translation_count = 0
        
        for g in english_games:
            try:
                g_id, g_name, g_summary, g_story = g
                print(f"  Çevriliyor: {g_name}...", end="")
                
                new_summary = translator.translate(g_summary) if g_summary else g_summary
                new_story = g_story
                
                if g_story and len(g_story) > 5:
                    # Storyline İngilizce mi kontrol et (basitçe)
                    if sum(1 for k in keywords if f' {k} ' in f' {g_story.lower()} ') >= 2:
                        # Parça parça çevir (limit takılmamak için)
                        if len(g_story) > 4000:
                            new_story = translator.translate(g_story[:4000]) # Basit kesme, idealde cümle sonu olmalı
                        else:
                            new_story = translator.translate(g_story)
                
                cursor.execute("UPDATE oyunlar SET summary = ?, storyline = ? WHERE id = ?", 
                              (new_summary, new_story, g_id))
                
                translation_count += 1
                print(" Tamam.")
                time.sleep(0.2) # Rate limit
                
            except Exception as e:
                print(f" Hata: {e}")
        
        conn.commit()
        print(f"  Toplam {translation_count} oyun otomatik çevrildi.")
        
    conn.close()
    print("\n" + "="*60)
    print("İşlem Tamamlandı!")
    print("="*60)

if __name__ == "__main__":
    fix_database()
