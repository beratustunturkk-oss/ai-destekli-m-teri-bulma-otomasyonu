# Güvenlik durumu

Bu sürüm yerel çalışma için geliştirilmiş ve test edilmiş bir çekirdektir; bağımsız penetrasyon testi veya üretim güvenliği sertifikası değildir.

## Uygulanan kontroller

- Scrypt ile tuzlu parola özeti; en az 12 karakter, sabit zamanlı karşılaştırma.
- Rastgele oturum tokenı; DB'de SHA-256 özeti. HttpOnly / SameSite=Strict; 12 saat süre, logout ile iptal. HTTPS kurulumunda `COOKIE_SECURE=true` zorunlu.
- API sorgularında organizasyon kapsamı; yabancı organizasyon kaydı için 404. Yönetici gerektiren ayar, silme ve otomasyon işlemleri. `owner` / `member` kontrolü vardır; kullanıcı davet arayüzü yoktur.
- Aynı origin ve özel istek başlığı üzerinden CSRF denetimi; CORS açık değildir. TrustedHost, uygulama ve giriş istek sınırları. Ters proxyde ek gövde boyutu / hız sınırı gerekir.
- ORM parametre bağlama; keyfi SQL girdisi kabul edilmez. Pydantic boyut/tür/değer doğrulaması. CSV formül enjeksiyonuna karşı dışa aktarımda kaçış.
- React metin kaçışı; site HTML'inde kullanıcı metinleri HTML escape edilir. Üretilmiş script veya model kodu çalıştırılmaz. Önizlemede sıkı CSP sandbox, noindex; form veya gerçek randevu/ödeme yoktur.
- Web denetiminde yalnızca HTTP(S), 80/443; özel, loopback, link-local, metadata ve ayrılmış IP engeli. Tüm DNS yanıtları kontrol edilir. İstek doğrulanan IP'ye sabitlenir; Host/TLS SNI korunur. Her yönlendirme yeniden denetlenir; en fazla dört adım, zaman aşımı ve açılmış içerikte 1.5 MB sınırı. Ortam proxyleri kullanılmaz.
- Dış servis hatalarında anahtar içerebilecek URL/yanıt gövdeleri kullanıcıya/loga yazılmaz. Gemini anahtarı HTTP header ile gider; URL'ye konmaz. Uygulama DB'sine API anahtarı kaydedilmez. `.env`, çalışma DB'si ve bağımlılıklar Git dışında tutulur.
- İletişim reddi kayıtlı işletmede mesaj taslağı engeli. Uygulama hiçbir gerçek e-posta/DM göndermez. Teslim/okundu durumu uydurulmaz.
- AI'ya araç yetkisi verilmez; dış içerikteki talimatlar veri olarak ele alınır. JSON Schema + Pydantic + kanıt ID kontrolü. Buna rağmen önerilerin anlamsal doğruluğu insan tarafından incelenmelidir.
- FK, unique constraint, indeksler ve transaction; bağlı işletme kayıtlarının kontrollü silinmesi. CSV/JSON dışa aktarma. Audit ve CRM olayları saklanır.
- Docker'da root olmayan kullanıcı, salt okunur dosya sistemi, yetki düşürme ve yalnızca loopback'e port açma.

## Üretimden önce gerekli olanlar

TLS/ters proxy, merkezi oran sınırlama, tam gövde limiti (chunked istekler dahil), kayıt politikasının davet/onayla sınırlandırılması, e-posta doğrulama, parola sıfırlama/MFA, oturum yönetimi, PostgreSQL RLS, Alembic ileri migration zinciri, merkezi sır yönetimi, dış trafik firewall/egress allowlist, dağıtık kuyruk ve iş sahipliği/lease, yedek geri yükleme tatbikatı, izleme/uyarı ve bağımsız güvenlik testi.

Yerel günlük bütçe kilidi tek uygulama süreci içindir; çoklu worker ile dağıtık atomik bütçe garantisi yoktur. Varsayılan paylaşımlı Overpass erişimi kapalıdır. Anahtarların dosyada kalması OS/disk erişimine karşı şifreleme sağlamaz; üretimde secret store kullanın. Şu anda dosya yükleme sunucusu yoktur; CSV tarayıcıda okunarak kısıtlı metin içe aktarımına çevrilir.

Sosyal medya erişim engelleri/CAPTCHA aşılmaz. Kişisel yorumcuların profilleri toplanmaz. KVKK uyumuna destek olan veri silme/aktarma araçları vardır; sistem tek başına hukuki uyum garantisi vermez. Gerçek kullanımda veri sorumlusu kendi hukuki dayanağını, saklama süresini ve iletişim izinlerini belirlemelidir.

## Güvenlik testleri

`tests/test_platform.py`: tenant izolasyonu, rol kontrolü, CSRF/origin/host, parola hash, özel IP/DNS rebinding/yönlendirme sabitleme, boyut sınırı, XSS kaçışı, demo CSP sandbox, CSV enjeksiyonu, suppression, kota ve veri bütünlüğü testleri.

Önizleme CSP'sinin genel middleware tarafından ezilmesi testte yakalanıp giderildi. Doğrudan internete açmadan önce yukarıdaki üretim gereksinimlerini tamamlayın.
