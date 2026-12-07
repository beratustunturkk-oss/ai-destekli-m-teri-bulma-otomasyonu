# Uygulama durumu

Güncelleme: 8 Aralık 2026. Sürüm 0.1. Yerelde çalışan ilk sürüm; başlangıç briefinin tamamı bitmiş değildir.

## Tamamlanan ve otomatik test edilen

- Organizasyon ve hesap oluşturma, giriş/çıkış, parola hash, cookie oturumu, owner/member yetki kontrolü.
- Organizasyon bazlı işletme listesi/detayı/düzenleme/silme; FK cascade, mükerrer önleme, kaynak/tarih/doğrulama alanları.
- CSV toplu içe aktarımı (tam dosya ön doğrulama, transaction, mükerrer filtreleme), CSV/JSON dışa aktarımı.
- OSM sorgu üretimi, güvenli kategori/koordinat/limit doğrulaması, sonuç işleme ve bilinmeyen site durumu.
- Kalıcı görev geçmişi, ilerleme, kooperatif iptal, sınırlı açık yeniden deneme, yeniden başlatma hata durumu.
- HTML kontrol listesi ve kanıtlar; SSRF/IP sabitleme, yönlendirme ve boyut kontrolü.
- Eksik veri/kapsam duyarlı lead scoring; özelleştirilebilir ağırlıklar; kanıtlı site ve içerik sıklığı önerileri.
- Dört farklı sektör düzeni ailesiyle gerçek HTML demo üretimi, kaçış, noindex, CSP sandbox, sürümleme ve kaynak indirme.
- Kanıta dayalı e-posta/WhatsApp/Instagram/telefon mesaj taslağı; iletişim reddi engeli. Gönderim yapılmaz.
- CRM aşaması, görüşme/not geçmişi, fiyat ve gelir kaydı; iletişim reddi sonrası aşama kısıtları.
- Teklif sürümleri, paket, kapsam, fiyat, süre, geçerlilik; tarayıcı yazdırma/PDF akışı.
- Zamanlanmış keşif ve günlük rapor kuralları; aç/kapat, manuel çalıştırma, rapor kaydı. Tek süreçte çalışır.
- Gemini adaptöründe JSON şeması, kanıt ID doğrulaması, kota dolunca durma; canlı model olmadan kontrollü HTTP testleri.
- Yerel işlem girişim sınırı ve API/token kullanım günlüğü. Gerçek fatura API'si bağlı değildir.

## Derlenen / yerel tarayıcıda kontrol edilen arayüz

React + TypeScript; Türkçe responsive dashboard, boş durum, menü, tema, kayıt formları, tablo, Leaflet haritası, Kanban, tarama/görev ekranı, işletme detay sekmeleri, site stüdyosu, taslaklar, teklifler, otomasyonlar, raporlar, ayarlar ve entegrasyon durumları. Arayüz sahte müşteri/istatistikle doldurulmadı.

## Canlı erişim veya ortam bekleyen

| Bileşen | Gerçek durum |
|---|---|
| Overpass | Adaptör ve kontrollü testler hazır. Tek canlı deneme HTTP 502 verdi; canlı keşif bu ortamda doğrulanmadı. |
| Gemini | Kullanıcının yetkilendirdiği anahtar yerel, Git dışındaki `.env` dosyasına kaydedildi. `gemini-3.5-flash-lite` ile küçük JSON bağlantı testi (43 token) ve gerçek uygulama adaptörü testi (175 token) başarılı. Faturalandırmanın kapalı olduğu AI Studio'da görüldü. Anahtar arşive dahil edilmez. |
| Ollama | Adaptör var; yerel servis/model kurulu değil. Canlı çıkarım doğrulanmadı. |
| PostgreSQL | SQLAlchemy bağlantısı ve Compose overlay hazır; bu ortamda servis yok, canlı test yapılmadı. |
| Docker | Dockerfile ve Compose hazır; Docker kurulu değil, imaj testi yapılmadı. |
| Hosting / alan adı | Dış dağıtım yapılmadı. Kaynak ve yerel önizleme mevcut. |

## Henüz uygulanmayan veya kapsamı sınırlı

| Brief alanı | Eksik / sınırlama |
|---|---|
| Google Places / Maps profili | Entegrasyon yok; Google puanı, yorumları, çalışma saatleri analizi yapılmaz. |
| Sosyal medya | Yetkili Meta/Instagram/TikTok API yok. Kaynaklı manuel 30 günlük paylaşım sayısı ve içerik sıklığı puanı var; tam sosyal medya kalite/etkileşim analizi yok. |
| Web analizi | Lighthouse, PageSpeed, Playwright ekran görüntüsü, CWV, görsel AI değerlendirmesi, sitemap/robots/kırık link taraması yok. Sadece tek sayfa HTML kontrol listesi. |
| Veri zenginleştirme | Site HTML'inden mailto/tel/sosyal link listesi çıkarılır; MX doğrulaması, hesap eşleşme doğrulaması ve her alan için ayrı provenance tablosu yok. |
| Rakip / sektör benchmark | Yakın rakip keşfi ve benchmark motoru henüz yok. |
| Site editörü | Başlık, açıklama, renk ve sürüm üretimi var. Tam sürükle-bırak bölüm editörü, 22 ayrı profesyonel sektör şablonu, hosting/deploy adaptörü yok. |
| Teklif PDF | Tarayıcıdan yazdır/PDF var. Sunucuda özel tasarımlı, görselli PDF rapor üretimi yok. |
| İletişim | Gmail/Calendar, yanıt eşleştirme/sınıflama, gönderim ve doğrulanmış teslim/okundu yok. |
| Otomasyon | Keşif veya rapor, saat bazlı aralık var. Tam koşul/aksiyon editörü, otomatik demo eşik akışı, timezone/cron, dağıtık scheduler yok. |
| Asistan / öğrenme | Doğal dil araç kullanan asistan ve dönüşüm kalibrasyonu yok. |
| Entegrasyonlar | n8n/webhook, GitHub/Vercel, harici CRM adaptörleri ve gerçek XLSX içe/dışa aktarımı yok. |
| Güvenlik / SaaS | Tam üretim sertleştirmesi, MFA/reset, kullanıcı daveti, RLS, distributed rate limit, full normalize 40+ tablo, ileri migration zinciri yok. SECURITY.md ayrıntıları içerir. |
| Ölçek | Arayüz listesi son 500 işletmeyle sınırlı, görev geçmişi son 100. Dashboard toplamı tüm organizasyon kayıtlarından hesaplanır. Grid/hex tarama, kümeleme/ısı haritası ve server-side pagination yok. |

## Faz değerlendirmesi

Faz 1'in yerel çekirdeği geliştirildi. Faz 2–6 için belirli işleyen akışlar var; fazların tamamı bitmiş sayılmıyor. Faz 7 üretim hazırlığı tamamlanmış değildir. Ticari SaaS olarak yayına alınmadan güvenlik, eksik entegrasyon ve ölçek çalışmaları gerekir.

## Test kaydı

Son doğrulamada 43 pytest testi geçti. Frontend TypeScript üretim derlemesi ve ESLint geçti; Python Ruff geçti. Güncel son kontrol, doğrulama sınırları ve tarayıcı sonuçları [VERIFICATION.md](VERIFICATION.md) dosyasında tutulur.

API uçtan uca yerel satış akışı; manuel/test girdisi → kayıt → analiz → puan/kapsam → demo → mesaj taslağı → versiyonlu teklif → CRM satış kaydı doğrulandı. Bu, gerçek OSM/Gemini uçtan uca doğrulaması değildir.
