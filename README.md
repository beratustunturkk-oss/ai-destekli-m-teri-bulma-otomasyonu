# AI Lead Hunter

Türkçe işletme keşfi, temel dijital analiz ve ajans satış çalışma alanı. Ücretli API zorunluluğu olmadan yerelde çalışabilen ilk sürüm.

**GitHub'dan ilk kez indiriyorsanız:** Baştan sona Windows/macOS/Linux kurulumu ve sorun çözümleri için [INSTALL.md](INSTALL.md) dosyasını kullanın. Ana uygulama **React 19 + TypeScript + Vite**, backend **Python FastAPI**'dır. İşletmelere özel oluşturulan demo siteler, taşınabilirlik için HTML/CSS olarak dışa aktarılır; yönetim paneli React'tir.

**Durum:** İşleyen yerel çekirdek geliştirildi. Başlangıç briefindeki bütün ticari SaaS özellikleri tamamlanmış değildir. Ayrıntılı ve dürüst durum matrisi: [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md).

## Başlatma

Python 3.12+ ve Node.js 22.12+ (veya 24 LTS) gerekir. Proje klasöründe PowerShell açın:

```powershell
.\start.ps1
```

Bağımlılıklar indirilir, arayüz derlenir, veritabanı oluşturulur ve sunucu başlar. İlk kurulum için internet gerekir. Açılacak adres: **http://127.0.0.1:8000**. İlk hesabınızı kendiniz oluşturun. Uygulama boş başlar; uydurma işletmeler yüklenmez. Durdurma: `Ctrl+C`.

Alternatif:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Set-Location frontend
npm.cmd ci
npm.cmd run build
Set-Location ..
.\.venv\Scripts\python.exe scripts\run.py
```

Docker kuruluysa `docker compose up --build`. Bu bilgisayarda Docker bulunmadığı için imaj derlemesi doğrulanmadı. PostgreSQL seçeneği [DEPLOYMENT.md](DEPLOYMENT.md) içinde.

## İlk gerçek iş akışı

1. Kendi organizasyon hesabınızı oluşturun.
2. Ayarlar bölümüne ajans adınızı ve teklif fiyatlarınızı yazın. Katalog fiyatları örnek başlangıç değerleridir; piyasa verisi değildir.
3. İşletmeleri CSV'den alın veya elle ekleyin. Örnek sütunlar: `name,category,address,website,website_status,email,phone,source`.
4. Keşif için Ayarlar'daki Overpass yerel kullanım açıklamasını okuyun. Yalnızca düşük hacimli yerel kullanımda paylaşımlı sunucuyu açın; sürekli SaaS işletimi için kendi uç noktanızı yapılandırın.
5. Yeni Tarama ekranında merkez koordinat, 1–100 km yarıçap, kategoriler, limit ve ad filtresi belirleyin. Maliyet/kapsam önizlemesinden sonra başlatın.
6. İşletme detayında kaynakları ve web sitesi durumunu doğrulayın. OSM'de site olmaması, sitenin bulunmadığını kanıtlamaz.
7. Analiz et ve puanla: site bağlantısı varsa güvenli HTML denetimi yapılır; kanıtlı öneriler oluşturulur. Eksik veri puanı düşürmez, kapsam yüzdesi gösterilir.
8. Site Stüdyosu'ndan renk, başlık ve açıklamayı düzenleyip çalışan HTML üretin. Oturum gerektiren yerel önizlemeyi açın veya kaynak dosyasını indirin.
9. İzinli iletişim için mesaj **taslağı** oluşturun. Sistem hiçbir e-posta veya DM göndermez.
10. Paket, kapsam, kurulum/aylık ücret ve teslim süresini girerek teklif sürümü kaydedin. Yazdır / PDF olarak kaydet düğmesi tarayıcının PDF işlevini açar.
11. CRM aşamasını, notları, satış bedelini ve takip tarihini güncelleyin.

## Ücretsiz AI seçenekleri

8 Aralık 2026 geliştirme ortamında Gemini bağlantısı ve uygulama adaptörü `gemini-3.5-flash-lite` ile gerçek API üzerinden doğrulandı. **Repo ve indirilebilir kaynak arşivi anahtar içermez.** Yeni kurulumlar kendi `.env` dosyasını oluşturur ve kurallı modda başlar; Gemini için kendi anahtarınızı ekleyin. Yeni organizasyonlarda sağlayıcı varsayılanı `.env` içindeki `AI_PROVIDER` ile seçilebilir; mevcut organizasyonlar Ayarlar bölümündeki seçimini korur.

Varsayılan **kurallı analiz** dış modele ihtiyaç duymaz. Puanlama, HTML kontrolleri, site üretimi, mesaj şablonu ve fiyatlandırma deterministik çalışır.

**Gemini:** [AI Studio](https://aistudio.google.com/apikey) üzerinden kendi hesabınızda anahtar oluşturun. Anahtarı sohbete yazmayın. `.env.example` dosyasını `.env` olarak kopyalayıp yalnızca yerel dosyada `GEMINI_API_KEY` alanına girin. `GEMINI_MODEL`, projenizin güncel ücretsiz model adı olmalı. Örnek model değeri erişim garantisi değildir. Sunucuyu yeniden başlatın; Ayarlar'da Gemini'yi seçin. Projede faturalandırma kapalı ve model ücretsiz olmalı; uygulama bunu Google hesabınızdan otomatik doğrulayamaz. Yerel sınır varsayılan 20 AI girişimi/UTC gün. 429 durumunda durur, başka/ücretli sağlayıcıya otomatik geçmez. RPM/TPM kotalarında daha erken durabilir.

Gemini'nin ücretsiz katmanında girdi/çıktıların ürün geliştirmede kullanılması söz konusu olabilir. İşletme verisi aktarımına karar vermeden [sağlayıcı açıklamasını](https://ai.google.dev/gemini-api/docs/pricing) okuyun. AI çağrısına kişi adı, e-posta/telefon veya tam sayfa HTML'i değil, en fazla dört teknik analiz/kanıt kaydı gönderilir. Kanıt kayıtlarında site URL'si olabilir. Çıktılar insan incelemesi gerektirir.

**Ollama:** [Resmî Ollama](https://github.com/ollama/ollama) kurulumu ve donanımınıza uygun modeli kendiniz seçin. Model indirildikten sonra API başına ücret olmadan yerel çıkarım kullanılabilir. Donanım, elektrik ve model lisansı ayrıdır. `OLLAMA_URL` ve `OLLAMA_MODEL` değerlerini `.env` dosyasında ayarlayın; Ayarlar'da Ollama'yı seçin. Bu ortamda model indirilmedi; canlı çıkarım doğrulanmadı. Docker'da `127.0.0.1` uygulama konteynerini ifade eder; modele erişim için güvenilir ağ adresi yapılandırın.

## Doğrulama

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check backend tests scripts
Set-Location frontend
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
```

Testlerdeki kayıtlar `TEST` ile etiketlidir; geçici ayrı SQLite veritabanı kullanılır. Gerçek API çağrıları mocklanır. İsteğe bağlı etiketli test organizasyonu için `python scripts/seed.py`; parola terminalde gizli istenir. Test hesabı gerçek kullanıcı hesabı yerine kullanılmamalı.

API: `/docs` (Swagger), `/openapi.json` (şema). Swagger arayüzünün CDN varlıkları için internet gerekir. Geliştirici API referansı: [API.md](API.md).

## Kaynaklar ve sınırlar

- Araştırma ve ücretsiz seçenekler: [RESEARCH.md](RESEARCH.md)
- Mimari ve teknoloji kararları: [ARCHITECTURE.md](ARCHITECTURE.md)
- Güvenlik ve üretim öncesi eksikler: [SECURITY.md](SECURITY.md)
- Kurulum / dağıtım / yedekleme: [DEPLOYMENT.md](DEPLOYMENT.md)
- Kullanım kılavuzu: [USER_GUIDE.md](USER_GUIDE.md)

Yerel yazılımın API gideri kurallı modda $0 olabilir. Bilgisayar, elektrik, internet, sunucu, alan adı ve büyük ölçekli veri altyapısı için sıfır maliyet garantisi yoktur. Ücretsiz katmanlar sürekli veya sınırsız kullanım taahhüdü değildir.
