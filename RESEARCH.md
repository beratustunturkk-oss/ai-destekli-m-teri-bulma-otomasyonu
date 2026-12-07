# Ücretsiz altyapı araştırması

Araştırma tarihi: 7 Aralık 2026. Birincil kaynaklar ve GitHub depoları incelendi. Bir depodaki kodu topluca alıp yeniden markalamak yerine ihtiyaca uygun küçük bir uygulama yazıldı; aşağıdaki projeler bağımlılık veya mimari referans olarak değerlendirildi.

| İhtiyaç | İncelenen kaynak | Karar ve sınır |
|---|---|---|
| API ve güvenli veri doğrulama | [FastAPI](https://github.com/fastapi/fastapi), [resmî full-stack şablon](https://github.com/fastapi/full-stack-fastapi-template) | FastAPI + Pydantic + SQLAlchemy. Şablonun tamamı kopyalanmadı. React/Vite ve tek origin yaklaşımı yerel kurulumu sadeleştiriyor. |
| Coğrafi işletme keşfi | [Overpass API GitHub](https://github.com/drolbr/Overpass-API), [OSM Wiki](https://wiki.openstreetmap.org/wiki/Overpass_API) | Anahtarsız OSM sorguları. Kapsam katılımcı verilerine bağlıdır; tüm işletmelerin listesi değildir. |
| Paylaşımlı Overpass kullanımı | [Resmî kullanım açıklaması](https://dev.overpass-api.de/overpass-doc/en/preface/commons.html) | Paylaşımlı sunucuyu sürekli ticari uygulamanın garantili backend'i olarak kabul etmek yanlış. Bu yüzden varsayılan kapalı; yerel düşük hacimli opt-in veya kendi sunucusu. Sunucu yoğunluğunda durur, uç noktalar arasında kota kaçırma yapılmaz. |
| Harita | [Leaflet GitHub](https://github.com/Leaflet/Leaflet), [OSM karo politikası](https://operations.osmfoundation.org/policies/tiles/) | Leaflet; görünür OSM atfı, normal tarayıcı önbelleği. Karo ön indirme ve toplu indirme yok. Yoğun kullanımda alternatif/kendi karo sunucusu gerekir. |
| Bulut AI | [Gemini fiyatlandırması](https://ai.google.dev/gemini-api/docs/pricing), [kotalar](https://ai.google.dev/gemini-api/docs/rate-limits) | Bazı modellerde ücretsiz girdi/çıktı var. Proje ve modele göre erişim/kota değişir. Kesin RPM/RPD rakamı kod içine gömülmedi; aktif limit AI Studio'dan görülmeli. |
| AI şema doğrulama | [Gemini structured output](https://ai.google.dev/gemini-api/docs/structured-output), [anahtar rehberi](https://ai.google.dev/gemini-api/docs/api-key) | JSON Schema ve Pydantic doğrulaması; tanınmayan kanıt ID'si reddedilir. Model ve anahtar sunucu ortamından okunur. |
| Yerel AI | [Ollama](https://github.com/ollama/ollama), [llama.cpp](https://github.com/ggml-org/llama.cpp) | Ollama adaptörü hazır. Yerel çıkarımda üçüncü taraf API faturası yok; donanım/model seçimi ve ticari lisans ayrıca değerlendirilmeli. llama.cpp bu sürümün bağımlılığı değildir. |
| Veritabanı | Python SQLite + SQLAlchemy; isteğe bağlı PostgreSQL | Yerel kullanımda ayrı servis/abonelik yok. Büyük ve eşzamanlı kullanım için PostgreSQL dağıtım seçeneği; bu ortamda canlı sınanmadı. |

## En mantıklı kullanım düzeni

1. Önce kendi bilgisayarında çalıştır; hosting/domain alma.
2. CSV veya az sayıda OSM sorgusu ile işletme listesi topla. Kaynağı ve bilinmeyen alanları koru.
3. Ölçümleri deterministik kodla yap. Yalnızca kanıt bulunan alanlara puan ver.
4. HTML site, mesaj taslağı ve teklifi model kullanmadan üret.
5. Yalnızca seçtiğin işletmenin strateji metni için ücretsiz Gemini'yi kullan. Faturalandırma kapalı projeyi seç; yerel girişim limitini düşük tut.
6. Donanım uygunsa Ollama kullanarak bulut AI bağımlılığını kaldır.

## Neden Google Maps / Instagram kazıyıcılarını seçmedik?

GitHub'da scraper bulunması çalışmasının, veri lisansının veya sürdürülebilirliğinin garantisi değildir. CAPTCHA, oturum veya erişim sınırlarını aşan bir veri toplama sistemi geliştirilmedi. OSM; Google puanları, yorumları veya Instagram etkileşimleri sağlamaz. Bu alanlar erişilemedi olarak kalır. Yetkili entegrasyonlar ayrı geliştirme ve sağlayıcı koşulları gerektirir.

## Gerçek erişim denemesi

7 Aralık 2026 oturumunda Overpass'a tek küçük 1 km / en fazla 3 kafe sorgusu gönderildi. Uç nokta HTTP **502 Bad Gateway** döndürdü. Bu nedenle bu kurulum için canlı keşif başarılı olarak işaretlenmedi. Yanıt işleme, filtreleme, bilinmeyen web sitesi durumu ve mükerrer önleme kontrollü sağlayıcı yanıtlarıyla test edildi. CSV ve manuel kayıt bağımsız olarak çalışır.

Gemini anahtarı ve Ollama modeli bulunmadığından canlı AI çağrısı yapılmadı. Gemini kota ve JSON şema testleri kontrollü HTTP yanıtları ile yürütüldü.

**8 Aralık 2026 güncellemesi:** Kullanıcı anahtar kullanımını yetkilendirdikten sonra AI Studio'dan tam değer alınarak yerel `.env` dosyasına kaydedildi. Eski 2.5 Flash modeli yeni hesaba kapalı olduğundan [ücretsiz katmanı bulunan 3.5 Flash-Lite](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite#pricing) seçildi. Bağlantı ve uygulamanın gerçek strateji adaptörü sentetik kanıtla başarıyla sınandı. Projede faturalandırmanın kurulu olmadığı AI Studio Spend ekranında görüldü. Ollama durumu değişmedi.

## Maliyet tablosu

| Bileşen | Bu yerel kullanımda ek API ücreti | Kapasite sınırı |
|---|---:|---|
| CRM, veri tabanı, kurallı analiz, site/mesaj/teklif üretimi | $0 | Yerel makine kapasitesi |
| CSV içe/dışa aktarma | $0 | İçe aktarımda dosya başına 500 kayıt |
| OSM/Overpass | Sorgu başına fatura yok | Sunucu politikası, kapasite, günlük yerel 10 girişim varsayılanı |
| Gemini | Yalnızca uygun ücretsiz proje/modelde $0 | Değişken sağlayıcı kotaları + yerel 20 girişim/gün |
| Ollama | Yerel çıkarımda API başına fatura yok | RAM/VRAM, model lisansı, elektrik |
| Ticari hosting/domain/yüksek hacimli keşif | Garanti edilemez | Seçilecek altyapı ve trafik |

Ücretsiz haklar değişebilir. Hesapları/anahtarları döndürerek kota aşma, ücretsiz deneme istismarı veya izinsiz API kullanımı uygulanmaz.
