# Doğrulama kaydı

Son kontrol: 8 Aralık 2026, Europe/Istanbul. Windows / Python 3.13 / Node.js 24.

GitHub teslimi için sırlardan ve kurulu bağımlılıklardan arındırılmış ayrı bir kaynak kopyasında `python scripts/setup_local.py` sıfırdan çalıştırıldı: yeni `.venv`, Python gereksinimleri, `npm ci`, TypeScript/Vite derlemesi ve boş anahtarlı `.env` oluşturma başarılı. Aynı kopyada testler, kurallı mod, API sağlık yanıtı ve React statik arayüz yanıtı ayrıca kontrol edildi. Windows ve Ubuntu için GitHub Actions matrisi tanımlıdır; uzaktaki çalıştırma sonucu Actions ekranından izlenir.

| Kontrol | Sonuç |
|---|---|
| Pytest | **43 geçti**, hata yok. TestClient/httpx kullanımında bir deprecation uyarısı var; test başarısızlığı değil. Kurulumun İngilizce Windows terminalinde Türkçe çıktı verebilmesi regresyon testiyle korunur. |
| Python Ruff | backend, tests, scripts: geçti |
| Python compileall | backend ve scripts: geçti |
| TypeScript | `tsc --noEmit`: üretim build adımında geçti |
| ESLint | geçti |
| Vite production build | geçti |
| npm audit --omit=dev | Üretim bağımlılıklarında 0 bildirilen açık. Bu, bağımsız güvenlik denetimi değildir. |
| Gerçek yerel sunucu | 127.0.0.1:8000 üzerinde açıldı; sağlık ve statik arayüz erişimi doğrulandı |
| Tarayıcı hesabı / dashboard | Yerel `TEST` organizasyonuyla oluşturma ve boş dashboard doğrulandı |
| Tarayıcı kayıt akışı | `TEST` etiketli işletme oluşturuldu; doğrulanmış site yokluğu kaydedildi |
| Tarayıcı analiz | Görev sonucu 100/100 öncelik; %40 kapsam. Gerçek bir işletmenin skoru değildir. |
| Tarayıcı site üretimi | Gerçek HTML sürümü, oturumlu önizleme ve demo uyarısı görüntülendi |
| Tarayıcı mesaj | E-posta taslağı üretildi; hiçbir ileti gönderilmedi |
| Tarayıcı teklif | Kapsam/fiyat ile v1 teklif kaydedildi. OS baskı/PDF dosyasının kaydı otomatik yapılmadı. |
| Tema | Açık ve koyu görünüm kontrol edildi; koyu tema bilgilendirme kontrastı iyileştirildi |
| Tarayıcı konsolu | İncelenen akışta error/warn kaydı yok |
| Mobil | Responsive CSS uygulanıyor. Tarayıcı aracı 390px viewport talebini uygulamadı; ölçülen viewport 1280px kaldı. Gerçek mobil breakpoint görsel doğrulaması **tamamlanmadı**. |
| Canlı Overpass | Tek küçük sorgu HTTP 502 döndürdü. Başarılı keşif sayılmadı. |
| Canlı Gemini | `gemini-3.5-flash-lite` ile JSON bağlantı testi başarılı (43 token); uygulamanın `ai_strategy` adaptöründe sentetik kanıtla gerçek model çağrısı başarılı (175 token). Şema ve kanıt referansları doğrulandı. |
| Canlı Ollama | Yerel model yok; canlı çağrı yapılmadı. Kontrollü HTTP adaptör testi geçti. |
| Docker / PostgreSQL | Ortamda yok; konfigürasyonlar çalıştırılarak sınanmadı |
| Dış deployment | Yapılmadı; hosting erişimi/alan adı kullanılmadı |

Test kapsamı: parola/oturum, kullanıcı yetkileri, tenant izolasyonu, CSRF/origin/host, mükerrer kayıt, eksik veri/kapsam puanlama, yerel satış akışı, iletişim reddi, CSV transaction/formül kaçışı, cascade silme, HTML ölçümü, SSRF private IP/mixed DNS/redirect/IP pinning/boyut sınırı, güvenli sorgu doğrulama, OSM yanıt işleme, günlük limit, iptal/yeniden deneme, otomasyon zamanlaması, Gemini şema/kanıt/kota/anahtar/success ve Ollama yanıtları, farklı site düzenleri, CRM aşaması koruması ve UTC zaman etiketleri.

Gerçek müşteri verisi test amacıyla toplanmadı veya üçüncü kişilere gönderilmedi. Tarayıcı doğrulamasında kullanılan test hesabı/işletmesi dağıtım kaynağına dahil edilmez. Uygulamanın çalışma DB'si, `.env`, sanal ortamı ve node_modules kaynak arşivine alınmaz.
