# Mimari

## Yerel sürüm

```mermaid
flowchart LR
 UI[React / TypeScript / Vite] --> API[FastAPI / Pydantic]
 API --> AUTH[HttpOnly oturum + organizasyon kapsamı]
 API --> DB[(SQLAlchemy / SQLite)]
 API --> QUEUE[Kalıcı görev kaydı + 2 yerel iş parçacığı]
 QUEUE --> OSM[Overpass adaptörü]
 QUEUE --> AUDIT[DNS/IP sabitlemeli HTML analizi]
 AUDIT --> SCORE[Kanıt + kapsam ağırlıklı puan]
 API --> STUDIO[Kaçış uygulanmış sektör HTML üretimi]
 API --> AI[İsteğe bağlı Gemini / Ollama]
 AI --> VALIDATE[Pydantic + kanıt referansı kontrolü]
 API --> CRM[CRM / taslak / teklif sürümleri]
```

Frontend üretim derlemesi FastAPI tarafından aynı origin'den sunulur. Oturum tokenı localStorage'a konmaz; HttpOnly cookie kullanılır. Tarayıcıya API anahtarı verilmez. AI yalnızca strateji metni üretir; araç çalıştırma, mesaj gönderme ve kod yürütme yetkisi yoktur.

## Teknoloji seçimleri

- **React/Vite yerine Next.js seçilmemesinin nedeni:** Bu iş akışı oturum içi bir uygulama; SEO/SSR gerektirmiyor. Tek Python süreci, statik frontend ve aynı origin; ücretsiz yerel kurulumda iki sunucu işletme gereğini kaldırır. TypeScript korunur. Özel CSS ile ek UI/chart servis bağımlılığı eklenmedi; Leaflet ve Lucide kullanıldı.
- **SQLite varsayılanı:** Mevcut ortamda Docker/PostgreSQL yok. Yerel ücretsiz çalışmayı sağlar. FK, unique constraint, index, transaction ve WAL aktif. SQLAlchemy modelleri için PostgreSQL bağlantısı ve Compose overlay sunulur; PostGIS bu sürümde yok.
- **Redis/Celery yerine yerel kuyruk:** Ek servis gerektirmez. Görev durumu veritabanındadır; uygulama iki iş parçacığıyla yürütür. Tek Uvicorn worker şarttır. Yeniden başlatmada yarıda kalanlar hata durumuna alınır ve açık yeniden denemeye izin verilir. Dağıtık, lease'li ve en az bir kez teslim garantili bir kuyruk değildir.
- **Model kullanımı:** HTML kontrolleri, puanlama, şablon üretimi ve fiyatlar normal kodla hesaplanır. AI sadece isteğe bağlı ve izlenebilir strateji çıktısıdır.

## Veri modeli

`organizations`, `users`, `sessions`, `businesses`, `records`, `tasks`, `automations`, `api_usage` tabloları vardır. Tekrarlayan işletme anahtarı organizasyon + OSM nesne türü/ID veya normalize ad/adres/telefon özetidir. Manuel anahtar benzerlik/fuzzy eşleşme yapmaz.

`records` sürümlü, türlenmiş JSON belgelerini taşır: website_audit, lead_score, ai_strategy, website_version, outreach_message, proposal, note, crm_activity, audit_log, automation_run, daily_report. Bu ilk sürümde briefteki tüm alt kaynaklar için ayrı normalize tablo oluşturulmadı. Her belge organizasyon anahtarı, iş ilişkisi ve ölçüm tarihiyle saklanır. İşletme silinince bağlı belgeler FK cascade ile silinir; silme olayı işletme verisi olmadan organizasyon günlüğünde kalır.

Alan bazlı detaylı doğrulama geçmişi yerine kayıt düzeyinde kaynak/doğrulama/tarih tutulur. Kanıtlar teknik analiz belgelerinde kaynak URL'si ve ölçüm zamanı içerir.

## Puanlama

Varsayılan ağırlıklar: site 25, sosyal 20, hizmet uygunluğu 20, iletişim 15, büyüme 10, rakip 10. Ölçülmeyen bileşen `null` kalır. Puan sadece mevcut bileşenlerin ağırlıklı ortalamasıdır; ayrıca toplam ağırlığın ne kadarının ölçüldüğü gösterilir. Örneğin site ihtiyacı + iletişim verisi varsa kapsam %40 olabilir; 100 puan %100 satın alma olasılığı değildir.

Hizmet uygunluğu, büyüme ve rakip bileşenleri bu sürümde otomatik ölçülmez. Sosyal puan yalnızca kaynaklı manuel paylaşım sıklığı göstergesidir; 12 paylaşım/ay referansıdır, tam sosyal medya performansı değildir. Google puanı hesaplanmaz. HTML puanı Lighthouse/CWV veya görsel tasarım puanı değildir.

## Modül sınırları

| Modül | Girdi / çıktı | Yetki / limit |
|---|---|---|
| Discovery | Doğrulanmış coğrafi kriter → kaynaklı OSM kayıtları | Sunucuda belirlenen uç nokta, 1 sorgu, sınırlı sonuç, günlük limit |
| Website audit | Kamuya açık HTTP(S) → HTML kontrol listesi ve kanıtlar | Port 80/443, public IP, DNS sabitleme, yönlendirme ve boyut sınırı |
| Scoring | Kanıtlı bileşenler → puan, kapsam, öneri | Eksik veriyi olumsuz saymaz |
| Strategy | En fazla 4 kanıt belgesi → JSON stratejisi | Araç yok; günlük girişim sınırı, şema ve kanıt ID kontrolü |
| Studio | Kaynaklı işletme bilgisi + kullanıcı metni → HTML sürümü | Script/form/ödeme yok; noindex; oturumlu sandbox önizleme |
| Outreach | Hizmet önerisi + ajans bilgisi → taslak | Suppression kontrolü; gönderim yetkisi yok |
| Proposal | Kullanıcı fiyat/kapsamı → teklif sürümü | Tahmini kazanç uydurmaz, PDF tarayıcıdan |
| Scheduler | Etkin kural + zaman → keşif görevi veya yerel rapor | Sunucu açık, tek worker; gönderim/yayınlama yok |

Her çalışmada gereksiz ayrı AI ajanları çağrılmaz. Uzmanlık alanları deterministik modüllerle ayrılır. Gelecekte dağıtık işçi, PostGIS, RLS ve tam normalize şema eklenmeden bu yapı yüksek hacimli SaaS olarak ölçeklenmemeli.
