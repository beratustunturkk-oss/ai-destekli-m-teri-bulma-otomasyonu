# GitHub'dan indirip kurma

Bu rehber projeyi ilk kez kuracak kişi içindir. Proje anahtarsız **kurallı modda** çalışabilir. Gemini kullanmak isterseniz kendi ücretsiz API anahtarınızı yerel `.env` dosyanıza eklersiniz. Repo içinde geliştiricinin anahtarı, kullanıcı hesabı veya işletme veritabanı bulunmaz.

## 1. Gerekenler

- Python **3.12+**. Windows'ta kurarken `Add Python to PATH` seçeneğini açın.
- Node.js **22.12+** veya **24 LTS**; npm birlikte kurulur.
- İlk kurulum için internet. Git ile indirecekseniz Git; ZIP indiriyorsanız Git gerekmez.
- Docker zorunlu değildir. Ayrı PostgreSQL veya Redis kurulumu gerekmez.

Terminalde `python --version`, `node --version`, `npm --version` ile kontrol edebilirsiniz. Windows'ta npm çalıştırma politikası uyarısı çıkarsa `npm.cmd --version` kullanın.

## 2. Projeyi indirin

Repo sayfasındaki **Code → Download ZIP** seçeneğiyle indirin ve ZIP'in tamamını bir klasöre çıkarın. Terminali `README.md`, `frontend`, `backend` ve `scripts` klasörlerinin bulunduğu **proje kökünde** açın. ZIP içinden doğrudan çalıştırmayın.

Git kullanıyorsanız:

```sh
git clone https://github.com/beratustunturkk-oss/ai-destekli-m-teri-bulma-otomasyonu.git
cd ai-destekli-m-teri-bulma-otomasyonu
```

Private repo ise sahibinin sizi collaborator olarak eklemiş olması gerekir; kaynak kodu indirebilmek için kendi GitHub hesabınızla giriş yapın.

## 3. Windows kurulumu

PowerShell'de proje kökünde:

```powershell
python scripts\setup_local.py
.\.venv\Scripts\python.exe scripts\run.py
```

İlk komut proje içindeki Python ortamını oluşturur, bağımlılıkları kurar, React arayüzünü derler ve yoksa `.env` dosyasını anahtarsız örnekten oluşturur. İkinci komut uygulamayı başlatır. PowerShell script çalıştırma iznine ihtiyaç duymaz; `.venv` aktivasyonu gerekmez.

İsterseniz iki işlemi birlikte yapan `start.ps1` de kullanılabilir. Sistem script çalıştırmayı engelliyorsa güvenlik ayarlarını değiştirmek yerine yukarıdaki iki komutu kullanın.

## 4. macOS / Linux kurulumu

```sh
python3 scripts/setup_local.py
.venv/bin/python scripts/run.py
```

Alternatif: `sh start.sh`.

Debian/Ubuntu üzerinde `venv` veya `ensurepip` eksikliği çıkarsa dağıtımınızın Python sürümüne uygun `python3-venv` paketini kurun. Mevcut Python sürümü 3.12'den eskiyse önce desteklenen Python sürümüne geçin. Windows kurulumu temiz kaynak kopyasında çalıştırılarak sınanmıştır; macOS/Linux kurulum scripti CI üzerinden ayrıca kontrol edilir.

## 5. Uygulamayı açın

Tarayıcıda **http://127.0.0.1:8000** adresine gidin. Kendi ajans adınız, e-posta adresiniz ve en az 12 karakterlik parolanızla ilk hesabınızı oluşturun. Varsayılan hesap veya parola yoktur. Terminal açık kalmalı; durdurmak için `Ctrl+C`.

Sonraki açılışlarda kurulum komutunu tekrar çalıştırmanız gerekmez; doğrudan `scripts/run.py` komutunu kullanın. SQLite veri dosyası yerel `data/` klasörüne kaydedilir.

## 6. Gemini isteğe bağlıdır

1. Kendi Google AI Studio hesabınızdan ücretsiz proje ve API anahtarı oluşturun. Faturalandırmayı açmayın.
2. Proje kökündeki `.env` dosyasını bilgisayarınızdaki bir metin editörüyle açın.
3. `GEMINI_API_KEY=` satırına kendi anahtarınızı ekleyin. Anahtarı README'ye, koda, ekran görüntüsüne veya GitHub'a koymayın.
4. `GEMINI_MODEL=gemini-3.5-flash-lite` örnek ayarı bu projenin son canlı testinde çalıştı. Model erişimi değişirse AI Studio'nuzdaki güncel ücretsiz modelle değiştirin.
5. Sunucuyu durdurup yeniden başlatın. Uygulamada **Ayarlar → AI sağlayıcısı → Gemini** seçin; ücretsiz proje doğrulama kutusunu kendi projenizi kontrol ettikten sonra işaretleyip kaydedin.

Önce işletme kaydedin ve **Analiz et ve puanla** ile kanıt oluşturun. Sonra işletme detayında **Satış fırsatları → AI stratejisi üret** çalışır. Kurallı modda bu düğme kapalıdır; normal analiz ve site/mesaj/teklif üretimi çalışmaya devam eder.

## 7. İlk deneme

Gerçek işletme bilgisi ekleyebilir veya `python scripts/seed.py` komutunu proje `.venv` Python'u ile çalıştırarak ayrı, açıkça etiketlenmiş TEST organizasyonu oluşturabilirsiniz. CSV içe aktarımında en az `name,category` sütunları gerekir. Site adresi bulunmuyorsa durumu `Bilinmiyor` bırakın; site yokluğunu doğrulamadıysanız `yok` seçmeyin.

OSM keşfi için Ayarlar'daki yerel düşük hacimli Overpass seçeneğini okuyarak açın. Paylaşımlı sunucu bazen 429/502/504 döndürebilir; bu durumda manuel/CSV yolunu kullanabilirsiniz. Google puanı veya Instagram istatistiği bu veri kaynağından gelmez.

## 8. Sorun giderme

| Hata | Çözüm |
|---|---|
| `python` veya `node` bulunamadı | Programı kurun ve terminali kapatıp yeniden açın. Windows Python App Execution Alias uyarısında gerçek Python kurulumunu seçin. |
| Python/Node sürümü eski | Python 3.12+, Node 22.12+ veya 24 LTS kullanın. |
| `.venv` oluşturulamıyor | Projeyi yazma yetkiniz olan bir klasöre çıkarın; Linux'ta venv paketini kontrol edin. |
| Bağımlılık indirilemiyor | Ağ/proxy erişimini kontrol edin; kurulum komutunu tekrar çalıştırın. Mevcut `.env` korunur. |
| Port 8000 kullanımda | `.env` içine `PORT=8001` yazıp yeniden başlatın; bu kez http://127.0.0.1:8001 kullanın. |
| Arayüz 404 dönüyor | Proje kökünde `frontend/dist` oluştuğunu kontrol edin; `setup_local.py` ile derlemeyi yeniden çalıştırın. |
| Gemini 401/403 | Tam anahtarı `.env` içinde kontrol edin; sunucuyu yeniden başlatın. Anahtarı sohbet veya issue'ya yapıştırmayın. |
| Gemini 404 | Örnek modelin hesabınıza açık olduğunu kontrol edin; güncel ücretsiz modele geçin. |
| Gemini 429 | Kota dolmuş olabilir. Bekleyin veya kurallı modu kullanın; ücretli modele otomatik geçiş yoktur. |
| AI strateji düğmesi kapalı | Sağlayıcıyı Ayarlar'dan Gemini seçin, gerekli onayı verin ve önce analiz çalıştırın. |

Bu ilk sürümün çalışmayan/eksik özellikleri [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md), üretim güvenlik sınırları [SECURITY.md](SECURITY.md) içinde açıkça listelenmiştir.
