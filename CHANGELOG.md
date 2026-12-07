# Değişiklik günlüğü

## 0.1.0 son kontroller — 2026-12-08

- GitHub'ın Windows runner'ında yakalanan cp1252/Türkçe çıktı hatası giderildi; kurulum scripti stdout/stderr için UTF-8 kullanır. Regresyon testi eklendi.

- GitHub üzerinden arkadaş kurulumu için ayrıntılı INSTALL.md, taşınabilir Python kurulum scripti ve macOS/Linux başlatıcısı eklendi; PowerShell script izni gerektirmeyen Windows yolu belgelendi.
- Kurulum mevcut `.env` dosyasını korur; yeni kurulumda anahtarsız kurallı mod hazırlar. Windows temiz kaynak kurulumunda pip/npm ve React derlemesi doğrulandı.
- CI için Windows/Ubuntu matrisi eklendi; API anahtarı, veritabanı, node_modules, sanal ortam ve derleme çıktıları kaynak paylaşımının dışında tutulur.

- Gemini ücretsiz proje anahtarı kullanıcı onayıyla yerel `.env` dosyasına alındı; tam değer çıktıya veya dağıtım arşivine yazılmadı.
- Yeni hesaplara kapalı eski 2.5 Flash örneği yerine güncel `gemini-3.5-flash-lite` varsayılanı eklendi. Model kendiliğinden ücretli bir alternatife geçirilmez.
- Gerçek Gemini JSON bağlantısı ve satış stratejisi adaptörü sentetik veriyle sınandı; ikisi de başarılı. 42 regresyon testi tekrar geçti.
- Yeni çalışma alanları için AI sağlayıcısı/ücretsiz proje doğrulaması ortamdan yapılandırılabilir hale getirildi.

- CRM'in ileri satış aşamalarının yeniden analiz/demo üretiminde geriye alınması engellendi.
- İşletme detayları görev durumu değişince otomatik yenilenir.
- İstanbul saatiyle bugün sayacı ve teklif geçerlilik tarihi; UTC zaman damgaları düzeltildi.
- Koyu tema kontrastı ve arayüz yazı boyutları iyileştirildi.
- Test sayısı 42'ye yükseldi; canlı keşif HTTP 502 ve mobil viewport doğrulama sınırı kayda alındı.

## 0.1.0 — 2026-12-07

- Sıfırdan React/TypeScript + FastAPI/SQLAlchemy yerel çalışma alanı oluşturuldu.
- Türkçe dashboard, hesaplar, tenant izolasyonu, işletme yönetimi ve CRM eklendi.
- OSM/Overpass keşif, kalıcı görev geçmişi, iptal ve açık yeniden deneme eklendi.
- Ölçülen HTML kontrolleri, kaynaklı kanıtlar, veri kapsamı ve ayarlanabilir lead scoring geliştirildi.
- Yerel HTML site üretimi, oturumlu izole önizleme, sürümler ve kaynak indirme eklendi.
- İletişim reddi denetimli kanal taslakları, teklif sürümleri ve tarayıcı PDF akışı eklendi.
- Gemini structured-output ve Ollama adaptörleri eklendi; gerçek model çağrısı yapılmadı.
- Zamanlanmış keşif/günlük rapor, kullanım günlükleri, CSV/JSON aktarımı eklendi.
- SSRF/IP sabitleme, CSRF, rol/tenant, XSS/CSV enjeksiyonu, kota, mükerrer ve uçtan uca çekirdek akış testleri eklendi.
- Telefonun boş gelmesindeki kayıt hatası ve demo CSP politikasının middleware tarafından ezilmesi giderildi.
- Ücretsiz altyapı araştırması, kapsam matrisi, kurulum, güvenlik ve API belgeleri oluşturuldu.
