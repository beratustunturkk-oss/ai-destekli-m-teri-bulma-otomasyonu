# Kurulum ve dağıtım

## Yerel ücretsiz kullanım

`start.ps1` Python bağımlılıklarını kurar, `npm ci` ve derleme yapar, tek Uvicorn worker başlatır. İlk kurulumda internet; sonrasında kurallı/manuel akışlar için internet gerekmez. Harita karoları, dış site denetimi, keşif ve bulut AI için internet gerekir.

Sonraki çalıştırmalarda tam kurulum yerine:

```powershell
.\.venv\Scripts\python.exe scripts\run.py
```

Uygulama yalnızca `127.0.0.1:8000` dinler. Başka makinelerden erişim varsayılan kapalıdır. `scripts/run.py` `.env` dosyasını yükler; var olan ortam değişkenlerini ezmez. Asla gerçek `.env` dosyasını commit etmeyin.

## Docker

```sh
docker compose up --build
```

SQLite dosyası `hunter_data` named volume içindedir. Konteyner silinince volume kendiliğinden silinmez. `docker compose down -v` verileri sileceğinden normal durdurma için kullanmayın.

PostgreSQL kullanmak için `.env` içine güçlü, URL içinde kullanılabilir `POSTGRES_PASSWORD` değeri tanımlayın. Ardından:

```sh
docker compose -f docker-compose.yml -f docker-compose.postgres.yml up --build
```

PostgreSQL portu host'a açılmaz; sağlık kontrolünden sonra uygulama başlar. Mevcut SQLite kayıtları otomatik PostgreSQL'e taşınmaz. Önce yedek alın; export/import yalnızca işletme kayıtlarını taşır, bütün geçmişi taşımaz. PostGIS/uzamsal sorgular bu sürümde uygulanmadı.

Bu ortamda Docker/PostgreSQL bulunmadığından bu dağıtımlar çalıştırılarak doğrulanmadı.

## Üretim gereksinimleri

Bu sürümü doğrudan herkese açık üretim SaaS olarak kullanmayın. [SECURITY.md](SECURITY.md) içindeki eksikleri tamamlayın. TLS ters proxy, `COOKIE_SECURE=true`, gerçek hostname için `TRUSTED_HOSTS`, merkezi secret store, Postgres/RLS, erişim kontrollü hesap kaydı, dağıtık kuyruk ve yedek/izleme gerekir. Ters proxy HTTPS sonlandırıyorsa proxy header güven sınırlarını açıkça tanımlayın; güvenilmeyen istemci başlıklarını kabul etmeyin.

Şu anda **tek Uvicorn worker** gerekir. Çoklu worker bütçe kilidi, scheduler ve kuyruk sahipliğini paylaşmaz. Bu nedenle `--workers 4` gibi ölçeklendirmeyi mevcut kodla yapmayın.

Ücretsiz hosting planlarının SLA, uyku, depolama ve ticari kullanım sınırları değişebilir. Yerel kullanım dışında sabit sıfır maliyet vaat edilmez. Dış deployment yapılmadı; GitHub veya hosting hesabına kaynak gönderilmedi.

## Yedekleme

SQLite için uygulamayı durdurup bütün `data` klasörünü güvenli bir konuma kopyalayın veya SQLite Online Backup API kullanın. Çalışırken yalnızca `.db` dosyasını kopyalamak WAL nedeniyle tutarsız yedek üretebilir. Yedeklere işletme verisi içerdiği için erişim kontrolü/şifreleme uygulayın.

PostgreSQL için `pg_dump` ile düzenli yedek ve ayrı ortamda geri yükleme tatbikatı planlayın. Yedek alma/geri yükleme bu oturumda çalıştırılmadı.

## Şema ve migration

İlk şema uygulama açılışında `Base.metadata.create_all` ile oluşturulur. `migrations/001_initial_*.sql` dosyaları aynı SQLAlchemy modellerinden üretilmiş başlangıç DDL'idir; boş veritabanı için referanstır. Mevcut tablo kolonlarını yükseltmez. Üretim şema değişikliklerinden önce Alembic migration zinciri ve geri dönüş adımları eklenmelidir.

## Maliyet

Kurallı mod, yerel DB, HTML üretimi, CSV ve CRM için dış API faturası yok. Gemini için ücretsiz model/proje gerekir; faturalandırma açık projelerde uygulamadaki onay kutusu Google faturasını engellemez. En güvenli kullanım faturalandırma kapalı proje veya yerel Ollama'dır. Donanım, elektrik, internet, disk ve kendi Overpass sunucusu maliyeti kullanıcıya aittir.
