# API referansı

OpenAPI şeması `/openapi.json`, etkileşimli dokümantasyon `/docs`. Kimlik doğrulamalı endpointler HttpOnly `session` cookie kullanır. Cookie'li yazma isteklerinde `X-Requested-With: LeadHunter` başlığı zorunlu. Tarayıcıda aynı origin dışında CORS erişimi yoktur.

| İşlem | Yol | Davranış |
|---|---|---|
| POST | /api/auth/register, /api/auth/login | Organizasyon hesabı oluştur / oturum aç |
| POST | /api/auth/logout | Oturumu iptal et |
| GET | /api/auth/me, /api/meta, /api/health | Kullanıcı, alan seçenekleri, sağlık |
| GET/POST | /api/businesses | Son 500 kayıt / işletme oluştur |
| GET/PUT/DELETE | /api/businesses/{id} | Detay/geçmiş, düzenle, bağlı verilerle sil |
| POST | /api/businesses/{id}/stage | CRM aşaması, değer ve görüşme notu |
| POST | /api/businesses/{id}/notes | Not ekle |
| POST | /api/businesses/{id}/audit | Kuyrukta HTML/kanıt/puan analizi |
| POST | /api/businesses/{id}/strategy | Seçilen Gemini/Ollama ile strateji |
| POST | /api/businesses/{id}/demos | HTML sürümü üret |
| GET | /preview/{record_id} | Oturum gerektiren izole demo |
| POST | /api/businesses/{id}/messages | Kanal bazlı taslak; gönderim yok |
| POST | /api/businesses/{id}/proposals | Teklif sürümü oluştur |
| POST | /api/discovery/estimate | $0 sorgu tahmini ve kapsam uyarısı |
| POST | /api/discovery | OSM keşif görevi |
| GET | /api/jobs | Son 100 görev ve sonuçları |
| POST | /api/jobs/{id}/cancel veya retry | Kooperatif iptal / en çok 3 deneme |
| GET | /api/dashboard | Organizasyon toplamları ve kullanım |
| PUT | /api/settings | Yönetici ajans/sağlayıcı/ağırlık ayarları |
| GET | /api/integrations | Gerçek kod/yapılandırma/eksik durumları |
| GET | /api/records?kind=... | Son 200 türlenmiş belge |
| GET/POST | /api/automations | Kuralları listele/oluştur |
| POST | /api/automations/{id}/enable, disable, run | Etkinlik / manuel çalışma |
| GET | /api/export/csv veya json | Organizasyon kayıtlarını indir |
| POST | /api/import | csv_text alanından doğrulanmış içe aktarım |

Keşif örneği:

```json
{"latitude":41.043,"longitude":29.009,"radius_km":3,"categories":["Restoran","Kafe"],"limit":30,"keyword":"","website_filter":"all"}
```

Otomasyon için `action` yalnızca `discovery` veya `daily_report`; `interval_hours` 1–720. `discovery` alanında yukarıdaki kriterler verilebilir. Çalışma zamanı UTC saklanır, ilk çalışma aralık sonunda başlar. Sunucu kapalıyken görev çalışmaz; yeniden açıldığında zamanı geçmiş etkin kural bir kez çalışır.

Hatalar: 401 oturum gerekli, 403 yetki/CSRF/origin, 404 tenant kapsamında bulunamadı, 409 çakışma/iş kuralı, 422 doğrulama, 429 yerel HTTP hız sınırı. Görev içindeki dış servis hataları `status=failed` ve `result.error` olarak döner. İptal ağ isteğini anında kesmeyebilir; istek zaman aşımından sonra sonuç kaydı iptal kontrolü yapılır.
