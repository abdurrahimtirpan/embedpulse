"""Temelden Zirveye Mühendislik Müfredatı: Analoji + Açıklamalı Kod + Mini Test Sorulu Sözlük."""

from __future__ import annotations

import re
from typing import Dict, List, Set

from app.models import TechnicalTerm


def slugify_term(text: str) -> str:
    tr_map = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    ascii_text = text.translate(tr_map).lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return slug[:48] or "term"


BUILTIN_ENGINEERING_TERMS: List[TechnicalTerm] = [
    # =========================================================================
    # AŞAMA 1: SIFIRDAN GÖMÜLÜ SİSTEMLER VE DONANIM TEMELLERİ
    # =========================================================================
    TechnicalTerm(
        term_key="mcu-vs-mpu",
        title="Mikrodenetleyici (MCU) vs Mikroişlemci (CPU/MPU)",
        category="Gömülü Sistemler",
        difficulty="1. Adım: Temel",
        step_order=1,
        analogy="Mikroişlemci (bilgisayarındaki Intel/AMD) tek başına sadece bir 'beyindir'; çalışmak için dışarıdan ayrı RAM çubuklarına ve SSD diske muhtaçtır. Mikrodenetleyici (STM32, ESP32, Arduino'daki çip) ise tek bir minik karavan gibidir: işlemci, RAM, hafıza (Flash) ve pinler tek bir siyah çipin içindedir!",
        short_def="Tek bir yonga içinde işlemci çekirdeği, RAM, program hafızası (Flash) ve çevrebirimleri barındıran küçük bilgisayara Mikrodenetleyici (MCU) denir.",
        deep_dive="Çamaşır makinesi, drone uçuş kartı, araba ABS fren beyni ve akıllı saat gibi tek bir görevi az enerjiyle ve anında yapması gereken her yerde MCU kullanılır.",
        code_snippet="// Bilgisayar (MPU): GB'larca RAM, GHz hız, Windows/Linux koşar\n// Mikrodenetleyici (MCU): Örn. STM32 -> 128 KB RAM, 512 KB Flash, pil ile aylarca çalışır!",
        quiz_question="Bir akıllı termostat veya drone motor sürücüsü tasarlarken neden bilgisayar işlemcisi yerine MCU seçeriz?",
        quiz_answer="Çünkü MCU tek çipte RAM ve Flash barındırır, çok ucuzdur, çok az pil harcar ve dış dünyadaki sensör/motor pinlerini doğrudan gecikmesiz kontrol eder.",
        keywords=["microcontroller", "mikrodenetleyici", "mcu", "stm32", "esp32", "cortex-m", "rp2350"],
    ),
    TechnicalTerm(
        term_key="flash-sram-register",
        title="Bellek Temeli: Flash, RAM (SRAM) ve Register",
        category="Gömülü Sistemler",
        difficulty="1. Adım: Temel",
        step_order=2,
        analogy="Flash bellek 'tarif defteridir' (elektrik kesilse bile yazdığın kod silinmez). RAM 'mutfak tezgahıdır' (çalışırken malzemeleri/değişkenleri oraya koyarsın ama fişi çekince tezgah boşalır). Register (Yazmaç) ise aşçının 'elinin içi'dir; işlemcinin o saniye işlem yaptığı en hızlı hücredir.",
        short_def="Gömülü cihazda yazdığın program kodu kalıcı olarak Flash bellekte durur; çalışma sırasındaki geçici değişkenler SRAM'de tutulur; işlemci ise işlemleri Register'lar üzerinden yapar.",
        deep_dive="Bilgisayarda 16 GB RAM varken bir mikrodenetleyicide bazen sadece 32 KB SRAM olur! Bu yüzden iyi bir mühendis hangi değişkenin RAM'de, hangi sabitin (`const`) Flash'ta durduğunu bilir.",
        code_snippet="const int tablo[100] = {...}; // 'const' olduğu için RAM harcamaz, Flash'ta durur!\nint sayac = 0;                // Değişebildiği için SRAM (RAM) üzerinde yer kaplar.",
        quiz_question="Cihazın elektriği kesildiğinde SRAM'deki ve Flash'taki verilere ne olur?",
        quiz_answer="SRAM (RAM) uçucudur, içindeki tüm değişkenler silinir. Flash kalıcıdır, yüklediğin yazılım kodu içinde durmaya devam eder.",
        keywords=["sram", "flash memory", "flash bellek", "register", "yazmaç"],
    ),
    TechnicalTerm(
        term_key="mmio-volatile",
        title="Donanım Pinini Kodla Sürmek: MMIO ve Volatile",
        category="Gömülü Sistemler",
        difficulty="1. Adım: Temel",
        step_order=3,
        analogy="Evin duvarındaki lamba anahtarlarının her birine bir 'oda numarası' (bellek adresi) verildiğini düşün. `0x40020014` numaralı kutuya `1` yazdığında çipin içindeki gerçek bir transistör kapanır ve dışarıdaki bacağa 3.3 Volt elektrik gider! `volatile` ise derleyiciye 'sakın bu kutuya bakmayı ihmal etme, dışarıdan bir düğme bu kutuyu her an değiştirebilir' demektir.",
        short_def="Donanım pinlerinin ve ayarlarının normal birer bellek adresi gibi kontrol edilmesine Memory-Mapped I/O (MMIO), derleyicinin bu adresleri yanlışlıkla sadeleştirmesini önleyen kelimeye `volatile` denir.",
        deep_dive="Yazılımın fiziksel dünyaya (ışığa, sese, harekete) dokunduğu tam sınır çizgisi burasıdır! Tüm HAL kütüphanelerinin altında aslında bu adres yazma işlemi yatar.",
        code_snippet="// 0x40020014 adresi STM32'de A portunun çıkış pinlerine bağlıdır:\n#define GPIOA_CIKIS  (*(volatile unsigned int *)0x40020014)\nGPIOA_CIKIS = 1; // Çipin 1. bacağına gerçek 3.3V elektrik verir (LED yanar!)",
        quiz_question="Bir sensör veya buton durumunu okuduğumuz değişkene `volatile` yazmazsak ne tehlike oluşur?",
        quiz_answer="Derleyici 'kodun içinde bu değişkeni değiştiren satır yok' sanarak okuma işlemini siler ve program buton basılsa bile eski değeri görmeye devam eder.",
        keywords=["mmio", "memory-mapped", "volatile", "gpio"],
    ),
    TechnicalTerm(
        term_key="polling-vs-interrupt",
        title="Polling (Sürekli Sorma) vs Interrupt (Kesme / ISR)",
        category="Gömülü Sistemler",
        difficulty="1. Adım: Temel",
        step_order=4,
        analogy="Kargo beklerken ders çalışmak yerine her 2 saniyede bir kapıyı açıp 'geldi mi?' diye bakmak Polling'dir (çok yorucudur, başka iş yapamazsın). Kapı zili takıp dersine odaklanmak, sadece zil çaldığında kapıya gidip paketi alıp derse dönmek ise Interrupt (Kesme) mantığıdır!",
        short_def="İşlemcinin bir olayı sürekli döngüde kontrol etmesine Polling; donanım olayı gerçekleştiğinde işlemciyi otomatik uyarıp kısa bir acil fonksiyon (ISR) çalıştırmasına Interrupt denir.",
        deep_dive="Acil fren butonu veya gelen haberleşme verisi Polling ile beklenirse kaçırılabilir; Interrupt ile mikrosaniyeler içinde yakalanır. Altın kural: Zil çalınca kapıda sohbet edilmez (ISR fonksiyonu çok kısa tutulur!).",
        code_snippet="// YANLIŞ (Polling): İşlemci sürekli meşgul\nwhile (buton_basildi_mi() == 0) { /* boş bekle */ }\n\n// DOĞRU (Interrupt - Kesme Fonksiyonu): Sadece butona basıldığı an otomatik çağrılır!\nvoid EXTI0_IRQHandler(void) { acil_durdur_bayragi = 1; }",
        quiz_question="Kesme fonksiyonu (ISR) içinde neden 5 saniyelik uzun bir işlem veya `delay()` yazılmaz?",
        quiz_answer="Çünkü ISR çalışırken sistemdeki diğer işler ve başka kesmeler bekletilir; ISR yalnızca haberi/veriyi not alıp hemen çıkmalıdır.",
        keywords=["interrupt", "isr", "polling", "kesme", "hardfault"],
    ),
    TechnicalTerm(
        term_key="uart-i2c-spi",
        title="Çiplerin Konuşma Dilleri: UART, I2C ve SPI",
        category="Gömülü Sistemler",
        difficulty="1. Adım: Temel",
        step_order=5,
        analogy="UART iki kişinin karşılıklı telsizle konuşmasıdır (2 kablo: Gönder/Al). I2C bir sınıfta öğretmenin '42 numara konuşsun' diyerek tek hat üzerinden 20 farklı sensörle sırayla konuşmasıdır (2 kablo, adresli). SPI ise iki çip arasına çekilmiş 4 şeritli otobandır (çok hızlıdır; ekran ve SD kartlarda kullanılır).",
        short_def="Kart üzerindeki işlemcinin sensör, ekran ve GPS modülleriyle bit-bit veri alışverişi yaptığı üç temel kablolu haberleşme protokolüdür.",
        deep_dive="Hangi sensörü alırsan al (sıcaklık, jiroskop, kamera) veri sayfasını (datasheet) açtığında bu üçünden biriyle konuştuğunu görürsün.",
        code_snippet="UART -> 2 tel (TX, RX) · GPS, Bluetooth modülü ve PC'ye yazı yazdırmak için\nI2C  -> 2 tel (SDA, SCL) · Aynı kabloya çok sayıda küçük sensör bağlamak için\nSPI  -> 4 tel (MOSI, MISO, SCK, CS) · Yüksek hız gereken ekran ve hafıza çipleri için",
        quiz_question="Kartında sadece 2 boş pin kaldı ama 5 farklı sıcaklık ve basınç sensörü bağlaman gerekiyor. Hangisini seçersin?",
        quiz_answer="I2C protokolünü! Çünkü I2C adresleme kullandığı için aynı 2 kabloya birden fazla farklı sensör paralel bağlanabilir.",
        keywords=["uart", "i2c", "spi"],
    ),
    TechnicalTerm(
        term_key="dma",
        title="DMA (Direct Memory Access — İşlemcisiz Veri Taşıma)",
        category="Gömülü Sistemler",
        difficulty="1. Adım: Temel",
        step_order=6,
        analogy="Şirket müdürünün (CPU) depoya gelen 10.000 koliyi tek tek kendi sırtında rafa (RAM) taşıması büyük zaman kaybıdır. Müdür forklift operatörüne (DMA) 'gelen 10.000 koliyi B rafına diz, sadece hepsi bitince kapımı çal' der ve kendi mühendislik hesaplarına devam eder.",
        short_def="Sensör veya haberleşme birimlerinden gelen verileri CPU'yu hiç yormadan arka planda doğrudan RAM belleğe kopyalayan özel donanım yardımcısıdır.",
        deep_dive="Saniyede yüz binlerce ses/radar örneği okurken CPU kullanırsan işlemci kilitlenir; DMA kullanırsan CPU %0 yükle veriyi RAM'de hazır bulur.",
        code_snippet="// STM32: 'UART'tan gelen 256 baytı işlemciyi hiç uyandırmadan rx_kutusu dizisine diz'\nHAL_UART_Receive_DMA(&huart1, rx_kutusu, 256);\n// Bu sırada CPU görüntü işleme veya motor kontrol hesabına kesintisiz devam eder!",
        quiz_question="DMA kullanmanın en büyük kazancı nedir?",
        quiz_answer="Büyük veya hızlı veri aktarımları sırasında ana işlemciyi (CPU) kopyalama angaryasından kurtarıp asıl hesaplamalara boş vakit bırakmasıdır.",
        keywords=["dma", "direct memory access"],
    ),
    TechnicalTerm(
        term_key="rtos",
        title="Bare-Metal'den RTOS'a (Gerçek Zamanlı İşletim Sistemi)",
        category="Gömülü Sistemler",
        difficulty="2. Adım: Orta",
        step_order=7,
        analogy="Tek bir `while(1)` döngüsünde kod yazmak (Bare-Metal), tek bir aşçının sırayla çorbayı karıştırıp, salatayı doğrayıp, kasaya bakmasıdır; kasada müşteri uzarsa çorba yanar! RTOS ise mutfağa şef koymaktır: 'Fren/Denge görevi her 1 milisaniyede kesin çalışacak, ekran çizimi sadece boş vakitte çalışacak' diyerek öncelik sırası ve süre garantisi verir.",
        short_def="Birden fazla görevi (Task) önem sırasına göre milisaniye/mikrosaniye hassasiyetinde zamanlayan, gecikme süresi garanti edilmiş hafif işletim sistemidir (FreeRTOS, Zephyr).",
        deep_dive="Windows veya normal Linux 'en hızlı ortalama hızı' hedefler ama anlık 50 ms takılabilir. Bir İHA veya kalp pilinde 50 ms takılma felakettir; RTOS 'kesin zamanında tepkiyi' (determinizm) garanti eder.",
        code_snippet="// Görev 1 (Yüksek Öncelik): Her 1 ms'de kesin çalışır (Motor Denge)\nvoid MotorTask() { while(1) { denge_hesapla(); vTaskDelay(1); } }\n// Görev 2 (Düşük Öncelik): Motor görevi uyurken kalan boşlukta ekranı günceller\nvoid EkranTask() { while(1) { ekrani_ciz(); vTaskDelay(50); } }",
        quiz_question="RTOS'u Windows veya masaüstü işletim sistemlerinden ayıran en temel özellik 'çok hızlı olması' mıdır?",
        quiz_answer="Hayır! En temel özelliği ham hız değil, 'öngörülebilirlik' (determinizm) yani kritik görevin tam söz verilen milisaniyede kesin olarak çalışacağını garanti etmesidir.",
        keywords=["rtos", "freertos", "real-time", "gerçek zamanlı", "bare-metal"],
    ),
    TechnicalTerm(
        term_key="zephyr-device-tree",
        title="Zephyr RTOS ve Device Tree (Donanım Haritası)",
        category="Gömülü Sistemler",
        difficulty="2. Adım: Orta",
        step_order=8,
        analogy="Eskiden C kodunun her yerine 'LED 5. pinde, sensör 12. pinde' diye sabit rakamlar yazılırdı; kart değişince tüm kod baştan yazılırdı. Device Tree ise koddan ayrı bir 'bina tesisat planı' dosyasıdır: C kodu sadece 'ana_isik yan' der; o ışığın hangi çipin kaçıncı pininde olduğunu tesisat planı (Device Tree) söyler.",
        short_def="Zephyr RTOS modern gömülü işletim sistemidir; Device Tree (.dts) ise kart üzerindeki donanım bağlantılarını C koduna gömmeden ayrı bir harita dosyasında tanımlama tekniğidir.",
        deep_dive="Hem Embedded Linux hem Zephyr dünyasında standarttır. Aynı yazılımı tek satır C kodu değiştirmeden hem STM32 hem RISC-V hem ESP32 kartta çalıştırmanı sağlar.",
        code_snippet="// Tesisat Haritası (board.dts): Sensör SPI1 hattına bağlı\n&spi1 { sicaklik_sensoru: bme280@0 { reg = <0>; }; };\n\n// C Kodu: Hangi pin olduğunu bilmesine bile gerek yok!\nconst struct device *dev = DEVICE_DT_GET(DT_NODELABEL(sicaklik_sensoru));",
        quiz_question="Device Tree kullanmak PCB (elektronik kart) tasarımı değiştiğinde yazılımcıya ne kazandırır?",
        quiz_answer="Ana C/C++ uygulama ve sürücü kodlarına dokunmadan sadece `.dts` harita dosyasındaki pin numaralarını güncelleyerek yeni kartı çalıştırmayı sağlar.",
        keywords=["zephyr", "device tree", "devicetree", "dts", "u-boot", "yocto"],
    ),
    TechnicalTerm(
        term_key="watchdog-canbus",
        title="Watchdog Timer (Nöbetçi) & CAN Bus (Araç İçi Ağ)",
        category="Gömülü Sistemler",
        difficulty="1. Adım: Temel",
        step_order=9,
        analogy="Watchdog, nöbet kulübesindeki ölü-adam butonudur: makinist her 1 saniyede butona basmazsa tren yazılımın donduğunu anlayıp sistemi güvenli şekilde resetler. CAN Bus ise arabanın içindeki 50 farklı beynin (fren, motor, klima) tek bir sağlam çift kablo üzerinden konuştuğu, 'fren konuşurken klima sussun' diyen gürültüye dayanıklı ağdır.",
        short_def="Watchdog kilitlenen işlemciyi otomatik kurtaran donanım sayacıdır; CAN Bus ise otomotiv, İHA ve sanayide kullanılan öncelik tabanlı haberleşme hattıdır.",
        deep_dive="Sahaya gönderilen hiçbir ciddi endüstriyel veya savunma cihazı Watchdog açılmadan teslim edilmez.",
        code_snippet="// Ana döngü sağlıklı döndüğü sürece her turda nöbetçiye 'hayattayım' der:\nwhile (1) {\n  sensorleri_oku();\n  IWDG_Besle(); // Eğer üstteki fonksiyon donarsa sayaç dolar ve çip kendini resetler!\n}",
        quiz_question="CAN Bus hattında aynı anda hem 'Klima Sıcaklığı' hem 'Acil Fren' mesajı gönderilirse ne olur?",
        quiz_answer="Mesajlar bozulmaz! CAN Bus donanımsal öncelik (tahkim) yaptığı için düşük ID numaralı 'Acil Fren' mesajı hattı sıfır gecikmeyle kazanır, klima bekler.",
        keywords=["watchdog", "can bus", "can-fd", "canbus"],
    ),
    TechnicalTerm(
        term_key="risc-v-fpga",
        title="RISC-V (Açık İşlemci Mimarisi) & FPGA",
        category="Bilgisayar Mimarisi",
        difficulty="2. Adım: Orta",
        step_order=10,
        analogy="ARM veya Intel işlemci üretmek istersen milyonlarca dolar lisans parası ödersin ve içini değiştiremezsin. RISC-V ise 'işlemci dünyasının Linux'u' gibidir: tamamen ücretsiz ve açıktır, isteyen kendi yerli çipini tasarlayabilir! FPGA ise içinde sabit devre olmayan 'elektronik Lego' çipidir; Verilog kodu yazarak çipin içindeki kabloları yeniden örüp kendi işlemcini bile FPGA içine kurabilirsin!",
        short_def="RISC-V açık kaynaklı işlemci komut kümesi standardıdır (ISA); FPGA ise üretimden sonra bile içindeki sayısal mantık kapıları yeniden şekillendirilebilen donanım çipidir.",
        deep_dive="Türkiye'de TÜBİTAK BİLGEM ve savunma şirketleri dışa bağımlı olmamak için RISC-V tabanlı milli işlemciler geliştiriyor ve bunları önce FPGA üzerinde test ediyor.",
        code_snippet="// Normal CPU: Komutları tek tek sırayla işler.\n// FPGA (Verilog): Yazdığın devre gerçek donanım kapısına dönüşür, her şey aynı anda paralel çalışır!\nalways @(posedge saat_sinyali) sayac <= sayac + 1;",
        quiz_question="Kendi tasarladığın yeni bir RISC-V işlemcisini fabrikada milyon dolara bastırmadan önce gerçek donanımda nasıl test edersin?",
        quiz_answer="Tasarımı Verilog/VHDL ile yazıp bir FPGA geliştirme kartına yükleyerek gerçek bir işlemci çipi gibi çalıştırıp test edersin.",
        keywords=["risc-v", "riscv", "fpga", "verilog", "vhdl"],
    ),
    TechnicalTerm(
        term_key="priority-inversion-misra",
        title="RTOS Kilitleri (Mutex), Priority Inversion & MISRA C",
        category="Savunma & Standartlar",
        difficulty="3. Adım: İleri",
        step_order=11,
        analogy="Dar bir tek kişilik tuvalete (paylaşılan kaynağa) en kıdemsiz stajyer girip kapıyı kilitliyor (Mutex). Tam o sırada Genel Müdür (en yüksek öncelikli görev) kapıya geliyor ve bekliyor. Ama orta kademe bir şef stajyere başka iş kitlediği için stajyer içeriden hiç çıkamıyor ve Genel Müdür kapıda kalıyor! İşte buna Priority Inversion (Öncelik Terslenmesi) denir.",
        short_def="Paylaşılan veriyi koruyan kilide Mutex; düşük öncelikli görevin dolaylı olarak yüksek öncelikli görevi bekletmesine Priority Inversion; havacılık/savunmada tehlikeli C kodlarını yasaklayan kurallara MISRA C / DO-178C denir.",
        deep_dive="ASELSAN, TUSAŞ, ROKETSAN mülakatlarının klasik sorusudur. Çözümü: içerideki stajyere kapıdan çıkana kadar geçici olarak Genel Müdür rütbesi (Priority Inheritance) vermektir!",
        code_snippet="// MISRA C Altın Kuralı: Uçuş sırasında bellek biter veya parçalanır diye malloc() YASAKTIR!\nstatic uint8_t ucus_verisi[512]; // Derleme anında yeri belli, %100 güvenli statik bellek",
        quiz_question="Savunma ve aviyonik gömülü yazılımlarda neden `malloc()` (dinamik bellek) kullanmaktan kaçınılır?",
        quiz_answer="Çünkü çalışma sırasında RAM parçalanabilir (fragmentation) veya tükenebilir; uçuş sırasında bellek ayırmanın başarısız olması felakete yol açacağı için her bellek önceden sabit ayrılır.",
        keywords=["priority inversion", "mutex", "misra", "do-178c", "aviyonik", "renode", "jtag"],
    ),
    # =========================================================================
    # AŞAMA 2: SIFIRDAN YAZILIM MÜHENDİSLİĞİ, BACKEND, VERİTABANI, AI & GÜVENLİK
    # =========================================================================
    TechnicalTerm(
        term_key="http-rest-api",
        title="Yazılımın Temeli: Client-Server, HTTP ve REST API",
        category="Yazılım & Backend",
        difficulty="1. Adım: Temel",
        step_order=12,
        analogy="Restoranda sen (Client - Telefon/Tarayıcı) mutfağa doğrudan giremezsin. Masadaki menüye bakıp garsona (API) 'Bana 1 porsiyon İskender getir' (`GET /yemek/iskender`) dersin. Garson siparişi mutfağa (Backend Sunucu) iletir ve yemeği standart bir tabakta (JSON formatında) masana getirir.",
        short_def="İki yazılımın internet üzerinden konuşma kuralına HTTP; bir sunucunun dış dünyaya sunduğu düzenli komut kapılarına REST API; gönderilen ortak veri metnine JSON denir.",
        deep_dive="Mobil uygulama, web sitesi veya internete bağlı bir ESP32 sensör kartı yaparken hepsi sunucuyla aynı REST API ve JSON diliyle konuşur!",
        code_snippet="// İstek (Request):  GET https://api.site.com/sensor/42\n// Sunucunun JSON Cevabı (200 OK):\n{ \"sensor_id\": 42, \"sicaklik\": 24.6, \"durum\": \"aktif\" }",
        quiz_question="Aynı Backend REST API'sini hem bir iPhone uygulaması hem web sitesi hem de bir ESP32 kartı aynı anda kullanabilir mi?",
        quiz_answer="Evet! API arayüzü standart HTTP + JSON konuştuğu için karşısındaki cihazın telefon mu yoksa mikrodenetleyici mi olduğuyla ilgilenmez.",
        keywords=["api", "rest api", "http", "json", "backend", "frontend"],
    ),
    TechnicalTerm(
        term_key="sql-acid-index",
        title="Veritabanı Temeli: SQL, İndeksleme ve ACID",
        category="Veritabanı Mimarisi",
        difficulty="1. Adım: Temel",
        step_order=13,
        analogy="1000 sayfalık bir kalın kitapta 'DMA' kelimesini 1. sayfadan başlayıp satır satır aramak İndekssiz sorgudur (çok yavaştır). Kitabın en arkasındaki alfabetik içindekiler tablosundan 'DMA -> Sayfa 314' diye şak diye açmak Veritabanı İndeksi (B-Tree) kullanmaktır! ACID ise banka havalesinde 'senden para düştü ama elektrik gitti, karşıya geçmedi' rezaletini engelleyen 'ya hep ya hiç' garantisidir.",
        short_def="Verileri düzenli tablolarda tutan ve sorgulayan dile SQL (PostgreSQL, SQLite); aramayı binlerce kat hızlandıran yapıya İndeks; işlem bütünlüğü garantisine ACID denir.",
        deep_dive="Yavaş çalışan backend projelerinin %80'inde sorun sunucu işlemcisi değil, sık aranan sütuna tek satırlık `CREATE INDEX` koyulmamış olmasıdır!",
        code_snippet="-- 10 milyon kullanıcı içinde e-postayı milisaniyede bulmak için indeks:\nCREATE INDEX idx_kullanici_email ON kullanicilar(email);\n\n-- ACID Transaction: İki satırdan biri bile hata verirse parayı geri iade eder (ROLLBACK)!",
        quiz_question="Banka para transferinde iki SQL sorgusunu tek bir `TRANSACTION` içine almazsak ne risk oluşur?",
        quiz_answer="İlk sorgu göndericiden parayı düşer, ikinci sorgu sırasında sunucu çökerse alıcıya para geçmez ve para havada kaybolur.",
        keywords=["sql", "postgresql", "database", "veritabanı", "acid", "mvcc", "sqlite"],
    ),
    TechnicalTerm(
        term_key="git-cicd",
        title="Git Versiyon Kontrolü ve CI/CD Otomasyon Hattı",
        category="Yazılım & DevOps",
        difficulty="1. Adım: Temel",
        step_order=14,
        analogy="Projeyi `odev_son.zip`, `odev_vallahi_son2.zip` diye kaydetmek yerine her adımı zaman makinesi gibi kaydedip ekipçe aynı dosyada çakışmadan çalışmaya Git denir. CI/CD ise fabrikadaki otomatik kalite kontrol bandıdır: sen kodu Git'e gönderdiğin saniye robotlar kodu derler, testleri çalıştırır; testten geçemeyen bozuk kodun canlı sunucuya çıkmasını otomatik engeller!",
        short_def="Kod geçmişini ve dallarını (branch) yöneten sisteme Git; her kod değişikliğinde otomatik test, derleme ve sunucuya yükleme yapan boru hattına CI/CD denir.",
        deep_dive="Üst düzey bir mühendis adayı daha öğrenciyken her projesini Git ile yönetir ve GitHub Actions ile otomatik test (CI) kurar.",
        code_snippet="Kodu Yaz -> git commit -> git push -> [CI Robotu: Testleri Koş & Derle] -> Başarılıysa Yayınla!",
        quiz_question="CI (Continuous Integration - Sürekli Entegrasyon) hattı bir ekipte neyi önler?",
        quiz_answer="Bir geliştiricinin yaptığı değişikliğin projenin başka bir yerini bozduğunu haftalar sonra değil, kodu gönderdiği ilk dakikada otomatik yakalar.",
        keywords=["git", "github", "ci/cd", "github actions", "devops"],
    ),
    TechnicalTerm(
        term_key="docker-container",
        title="Docker ve Konteyner Mantığı ('Benim Bilgisayarımda Çalışıyordu!')",
        category="Yazılım & DevOps",
        difficulty="1. Adım: Temel",
        step_order=15,
        analogy="Yazdığın programı arkadaşına atarsın ama onda Python sürümü farklıdır, kütüphane eksiktir, çalışmaz. Docker, yemeği sadece tarifiyle değil; tenceresi, baharatı ve ocağıyla birlikte kapalı bir sefer tasına (Container) koyup göndermektir! Hangi bilgisayara veya bulut sunucuya koyarsan koy saniyeler içinde birebir aynı çalışır.",
        short_def="Uygulamayı ihtiyaç duyduğu tüm kütüphane ve ayarlarla birlikte hafif, izole bir paket (Container) haline getirip her ortamda aynı şekilde çalıştıran teknolojidir.",
        deep_dive="Ağır Sanal Makineler (VM) gibi başlı başına ayrı bir işletim sistemi kurmaz; ana Linux çekirdeğini paylaştığı için birkaç megabayttır ve 1 saniyede açılır.",
        code_snippet="# Dockerfile: Uygulamayı paketleme reçetesi\nFROM python:3.11-slim\nCOPY . /app\nRUN pip install -r /app/requirements.txt\nCMD [\"python\", \"/app/main.py\"]",
        quiz_question="Docker Container ile klasik Sanal Makine (Virtual Machine) arasındaki en önemli fark nedir?",
        quiz_answer="Sanal makine her uygulama için sıfırdan ağır bir işletim sistemi başlatırken, Docker ana bilgisayarın çekirdeğini paylaşarak çok daha az RAM ile saniyede açılır.",
        keywords=["docker", "container", "dockerfile", "kubernetes", "k8s"],
    ),
    TechnicalTerm(
        term_key="redis-cache",
        title="Önbellekleme (Caching & Redis) Nasıl Hız Kazandırır?",
        category="Yazılım & Backend",
        difficulty="2. Adım: Orta",
        step_order=16,
        analogy="Sık aradığın 5 telefon numarasını her seferinde kütüphanedeki kalın telefon rehberine (Disk Veritabanı) yürüyüp bakmak yerine çalışma masanın üstündeki küçük post-it kağıdına (RAM / Redis) yazmaktır. Rehbere gitmek 10 dakika sürerse, masadaki kağıda bakmak 1 saniye sürer!",
        short_def="Çok sık okunan ama nadir değişen verileri yavaş disk veritabanı yerine ultra hızlı RAM bellekte (Redis vb.) hazır tutma tekniğidir.",
        deep_dive="Ana sayfa haber listesi veya popüler ürün fiyatları dakikada 100.000 kez soruluyorsa veritabanını çökertmemek için araya Redis önbelleği konur.",
        code_snippet="// Önce hızlı RAM önbelleğine (Redis) bak:\nsonuc = redis.getir(\"gunun_manseti\");\nif (sonuc == YOK) {\n  sonuc = veritabanindan_oku(); // Yavaş diskten 1 kere oku\n  redis.kaydet(\"gunun_manseti\", sonuc, 300_saniye); // 5 dakikalığına RAM'e yaz!\n}",
        quiz_question="Önbellekteki (Cache) veriyle asıl veritabanındaki veri ne zaman birbirinden farklı düşebilir?",
        quiz_answer="Asıl veritabanındaki veri güncellendiğinde önbellekteki eski kopyayı silmeyi/güncellemeyi (Cache Invalidation) unutursak kullanıcılar eski veriyi görür.",
        keywords=["redis", "cache", "caching"],
    ),
    TechnicalTerm(
        term_key="rust-memory-safety",
        title="C/C++ Bellek Hataları ve Rust Dilinin Sahiplik (Ownership) Devrimi",
        category="Sistem Programlama",
        difficulty="2. Adım: Orta",
        step_order=17,
        analogy="C/C++ keskin ama korumasız bir testere gibidir: çok hızlıdır ama dalgınlıkla kendi parmağını kesebilirsin (silinmiş belleği okuma, dizinin dışına taşma). Java/Python koruyucu eldiven takar ama arkada sürekli ortalığı süpüren bir temizlikçi (Garbage Collector) çalıştığı için anlık yavaşlar. Rust ise testereye 'parmağın yaklaşırsa hiç çalışmayan akıllı sensör' takar: temizlikçi yükü olmadan C hızında çalışır, bellek hatası varsa kodu daha derlerken reddeder!",
        short_def="Çöp toplayıcı (Garbage Collector) yavaşlığı olmadan, bellek sızıntılarını ve güvenlik açıklarını derleme aşamasında kurallarla (Ownership / Borrow Checker) engelleyen modern sistem dilidir.",
        deep_dive="Hem Linux çekirdeğinde, hem yüksek performanslı backend/GPU yazılımlarında hem de mikrodenetleyicilerde (`no_std`) C/C++'ın en güçlü tamamlayıcısı haline geldi.",
        code_snippet="fn main() {\n    let veri = String::from(\"Merhaba\");\n    let yeni_sahip = veri; // Sahiplik devredildi!\n    // println!(\"{}\", veri); -> DERLEYİCİ HATASI! Eski değişkenle yanlış erişimi anında yakalar.\n}",
        quiz_question="Dünyadaki büyük siber güvenlik açıklarının yaklaşık %70'inin Rust gibi bellek güvenli dillerle önlenebileceği söylenir. Bu açıkların kaynağı nedir?",
        quiz_answer="Buffer Overflow (bellek taşması) ve Use-After-Free (iade edilmiş belleği tekrar kullanma) gibi C/C++ bellek yönetimi hatalarıdır.",
        keywords=["rust", "no_std", "memory safety", "c++"],
    ),
    TechnicalTerm(
        term_key="gpu-cuda-parallel",
        title="CPU vs GPU (Ekran Kartı) ve CUDA Paralel Hesaplama",
        category="Bilgisayar Mimarisi",
        difficulty="2. Adım: Orta",
        step_order=18,
        analogy="CPU (İşlemci) 8 tane dahi profesör gibidir: karmaşık mantık sorularını çok hızlı çözerler. GPU (Ekran kartı) ise aynı anda toplama-çarpma yapabilen 10.000 ilkokul öğrencisi gibidir! Bir tarladaki 10 milyon elmayı tek tek boyamak gerektiğinde (görüntü işleme ve Yapay Zeka matris çarpımı) 10.000 öğrenci 8 profesörü yüzlerce kat geride bırakır. CUDA ise bu 10.000 öğrenciye iş dağıtan programlama dilidir.",
        short_def="Binlerce küçük çekirdekle aynı işlemi milyonlarca veriye aynı anda uygulayan donanıma GPU; Nvidia GPU'ları yapay zeka ve bilimsel hesaplama için kodlama altyapısına CUDA denir.",
        deep_dive="Modern yapay zeka devriminin (ChatGPT, görüntü tanıma) patlama sebebi algoritmaların CPU yerine GPU/NPU matris çekirdeklerinde paralel koşturulmasıdır.",
        code_snippet="// CPU: 1 milyon sayıyı sırayla tek tek toplar (1.000.000 adım)\nfor (int i=0; i<1000000; i++) c[i] = a[i] + b[i];\n\n// GPU (CUDA Kernel): Binlerce çekirdek her i indeksini AYNI ANDA toplar!\nint i = blockIdx.x * blockDim.x + threadIdx.x;\nc[i] = a[i] + b[i];",
        quiz_question="İşletim sistemi yönetimi ve karmaşık `if-else` kararları için GPU mu daha iyidir yoksa CPU mu?",
        quiz_answer="CPU çok daha iyidir! GPU sadece aynı matematiksel işlemin binlerce veriye aynı anda (paralel) uygulandığı durumlarda üstündür.",
        keywords=["gpu", "cuda", "nvidia", "npu", "simd", "pytorch"],
    ),
    TechnicalTerm(
        term_key="llm-rag-agent",
        title="LLM, RAG ve Otonom Yapay Zeka Agent'ı Nasıl Çalışır?",
        category="Yapay Zeka & LLM",
        difficulty="2. Adım: Orta",
        step_order=19,
        analogy="Tek başına bir Büyük Dil Modeli (LLM), kütüphaneden mezun olmuş ama dış dünyayla bağlantısı olmayan bilgili bir öğrencidir; bugünkü haberi veya senin özel ders notunu bilmez, sorarsan uydurabilir (halüsinasyon). RAG, soru sormadan önce öğrencinin masasına ilgili kitabı açık koymaktır! AI Agent ise bu öğrenciye bir de bilgisayar/telefon (Araçlar - Tools) verip 'araştır, kodu çalıştır, hata çıkarsa düzelt ve sonucu getir' yetkisi vermektir.",
        short_def="LLM metin/kod üreten yapay zeka modelidir; RAG modele dış belgelerden gerçek bilgi besleme tekniğidir; AI Agent ise hedefe ulaşmak için kendi başına araç/API çağırıp karar alan döngüsel yazılımdır.",
        deep_dive="Şu an kullandığın bu mühendislik uygulaması da bir Agent örneğidir: kaynakları tarar, puanlar, çevirir ve öğrenme hafızana göre karar verir!",
        code_snippet="1. Kullanıcı Hedef Verir\n2. Agent Düşünür -> Hangi Aracı Çağırayım? (Web Arama / Veritabanı / Kod Çalıştır)\n3. Aracın Sonucunu Okur -> Eksik varsa tekrar dener -> Doğrulanmış Çıktıyı Sunar",
        quiz_question="Bir şirketin özel PDF kılavuzlarına göre doğru cevap veren bir yapay zeka yapmak için modeli sıfırdan eğitmek yerine ilk ne kullanılır?",
        quiz_answer="RAG (Retrieval-Augmented Generation) kullanılır; PDF'ler aranabilir parçalara bölünür ve soruyla ilgili sayfa modele bağlam olarak verilir.",
        keywords=["llm", "rag", "agent", "agentic", "yapay zeka", "quantization", "tinyml"],
    ),
    TechnicalTerm(
        term_key="cyber-cve-rce",
        title="Siber Güvenlik Temeli: CVE, Zero-Day ve RCE Nedir?",
        category="Siber Güvenlik",
        difficulty="1. Adım: Temel",
        step_order=20,
        analogy="Evin arka penceresinin kilidinin fabrikasyon bozuk olduğunu üretici dahil kimse bilmiyorsa ve hırsız bunu ilk kez keşfedip girdiyse buna Zero-Day (yama için üreticinin 0 günü oldu!) denir. Keşfedilen bu bozuk kilide polis kayıtlarında verilen resmi dosya numarasına `CVE-2026-...` denir. Hırsız sadece içeri bakmakla kalmayıp evdeki televizyonu ve ocağı uzaktan çalıştırabiliyorsa buna RCE (Remote Code Execution - Uzaktan Kod Çalıştırma) denir ki en tehlikeli açıktır!",
        short_def="Zero-Day henüz yaması olmayan güvenlik açığıdır; CVE açıkların küresel kimlik numarasıdır; RCE ise saldırganın hedef sunucu veya cihazda uzaktan kendi komutlarını çalıştırabilmesi zafiyetidir.",
        deep_dive="İyi bir yazılım veya gömülü sistem mühendisi kullanıcıdan gelen hiçbir veriye körü körüne güvenmez (boyut ve yetki kontrolü yapar) ve kullandığı kütüphanelerin CVE güncellemelerini takip eder.",
        code_snippet="// TEHLİKELİ: Kullanıcının girdiği metni doğrudan sistem komutuna yapıştırmak (Command Injection / RCE!)\nsystem(\"ping \" + kullanici_girdisi); // Kullanıcı '8.8.8.8; rm -rf /' yazarsa felaket olur!",
        quiz_question="Bir haberde 'Docker imajında Kimlik Doğrulama Öncesi (Pre-Auth) Kritik RCE açığı bulundu' yazıyorsa bu ne anlama gelir?",
        quiz_answer="Saldırganın hiçbir şifre veya kullanıcı adı bilmesine gerek kalmadan internet üzerinden o sunucuya bağlanıp kendi zararlı kodunu çalıştırabileceği anlamına gelir.",
        keywords=["cve-", "zero-day", "rce", "vulnerability", "siber güvenlik", "cybersecurity", "oauth", "jwt"],
    ),
    TechnicalTerm(
        term_key="kafka-grpc-wasm-ebpf",
        title="Modern Sistem Mimarisi: Kafka, gRPC, WASM ve eBPF",
        category="Sistem & Backend",
        difficulty="3. Adım: İleri",
        step_order=21,
        analogy="gRPC servislerin ağır JSON mektupları yerine sıkıştırılmış telgrafla çok hızlı konuşmasıdır. Kafka servislerin birbirini telefonda beklemek yerine dev bir mesaj panosuna sırayla not bırakmasıdır. WASM C++/Rust kodunun tarayıcı içinde güvenli kutuda ışık hızında koşmasıdır. eBPF ise Linux çekirdeğini ameliyat etmeden içine güvenli mikro-kamera yerleştirmektir.",
        short_def="Büyük ölçekli dağıtık sistemlerde ve bulut altyapılarında yüksek hız, düşük gecikme ve çekirdek seviyesi gözlem sağlayan dört modern mühendislik yapıtaşıdır.",
        deep_dive="Temelleri (HTTP, SQL, Linux, C/Rust) oturttuktan sonra büyük teknoloji şirketlerinin sistem tasarımı yazılarında en çok karşılaşacağın ileri seviye araçlardır.",
        code_snippet="Mikroservis A ──[gRPC / Protobuf (Hızlı İkili Çağrı)]──▶ Mikroservis B\nSensör Akışı  ──[Apache Kafka (Milyon/sn Olay Kuyruğu)]──▶ Analiz Motoru",
        quiz_question="Saniyede 500.000 IoT sensör verisi gelirken veritabanı o hızda yazamıyorsa verileri kaybetmemek için araya hangi mimari bileşen konur?",
        quiz_answer="Apache Kafka gibi bir mesaj/olay kuyruğu konur; veriler kuyrukta güvenle tamponlanır ve veritabanı kendi hızında sırayla işler.",
        keywords=["kafka", "grpc", "protobuf", "wasm", "webassembly", "ebpf", "zero-copy"],
    ),
]


def _build_keyword_patterns() -> Dict[str, List[re.Pattern[str]]]:
    compiled: Dict[str, List[re.Pattern[str]]] = {}
    boundary_left = r"(?<![a-zA-Z0-9çğıöşüÇĞİÖŞÜ_])"
    boundary_right = r"(?![a-zA-Z0-9çğıöşüÇĞİÖŞÜ_])"
    for term in BUILTIN_ENGINEERING_TERMS:
        compiled[term.term_key] = [
            re.compile(boundary_left + re.escape(kw) + boundary_right, re.IGNORECASE)
            for kw in term.keywords
            if kw.strip()
        ]
    return compiled


COMPILED_TERM_PATTERNS = _build_keyword_patterns()


def detect_unlearned_terms_in_text(
    text: str,
    all_terms: List[TechnicalTerm],
    learned_keys: Set[str],
) -> List[str]:
    if not text:
        return []
    matched: List[str] = []
    boundary_left = r"(?<![a-zA-Z0-9çğıöşüÇĞİÖŞÜ_])"
    boundary_right = r"(?![a-zA-Z0-9çğıöşüÇĞİÖŞÜ_])"

    for term in all_terms:
        if term.term_key in learned_keys or term.is_learned:
            continue
        patterns = COMPILED_TERM_PATTERNS.get(term.term_key)
        if patterns is None:
            patterns = [
                re.compile(boundary_left + re.escape(kw) + boundary_right, re.IGNORECASE)
                for kw in (term.keywords or [term.title.split("(")[0].strip()])
                if kw.strip()
            ]
        if any(p.search(text) for p in patterns):
            matched.append(term.term_key)
    return matched
