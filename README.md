# EmbedPulse — Sıfırdan Zirveye Gömülü Sistemler & Yazılım Mühendisliği Platformu

Gömülü sistemler ana ağırlıklı (%35-40) olmak üzere; Backend/Web mimarisi, Yapay Zeka/LLM, Siber Güvenlik/Linux ve Türkiye Yazılım & Savunma gündemini tek ekranda sunan, **sıfırdan öğretici ders kartlarına** ve **telif-güvenli herkese açık web sitesi mimarisine** sahip mühendislik platformu.

---

## 🌐 1. İnternete Ücretsiz Web Sitesi Olarak Yayınlama (0 TL — GitHub Pages)

Bu proje `site/` klasörü ve `.github/workflows/deploy_pages.yml` iş akışı ile **bilgisayarın kapalıyken bile her 6 saatte bir bulutta kendi kendini güncelleyen** bir web sitesi olarak çalışır:

1. GitHub'da yeni bir **Public** depo aç (örneğin: `embedpulse`).
2. Şu komutu çalıştırarak projeyi depona gönder:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\yayinla_github.ps1 -RepoUrl "https://github.com/KULLANICI_ADIN/embedpulse.git"
   ```
3. GitHub deponda **Settings -> Pages -> Build and deployment -> Source** menüsünden **`GitHub Actions`** seçeneğini işaretle.
4. ~1 dakika içinde siten `https://KULLANICI_ADIN.github.io/embedpulse/` adresinde yayına girer! (Telefondan girip **"Ana Ekrana Ekle"** diyerek mobil uygulama gibi de kullanabilirsin.)

### ⚖️ Telif Güvenliği Mimarisi (`build_site.py`)
- Kaynak sitelerin **tam makale metinleri** veya **fotoğrafları** kesinlikle kopyalanmaz ve `site/data/feed.json` içine dahil edilmez.
- Yalnızca başlık, kaynak adı/alan adı, en fazla 240 karakterlik kısa tanıtım, bizim sıfırdan ürettiğimiz **"Temelden Öğrenelim"** eğitim rehberi ve orijinal yayıncıya doğrudan trafik bağlantısı sunulur.

---

## 💻 2. Kendi Bilgisayarında Masaüstü Uygulaması Olarak Kullanım

Masaüstündeki **`EmbedPulse Mühendislik Bülteni`** kısayoluna çift tıklayarak veya:
```powershell
python main.py serve
```
komutuyla yerel sunucuda (`http://127.0.0.1:8765`) da kullanmaya devam edebilirsin.
