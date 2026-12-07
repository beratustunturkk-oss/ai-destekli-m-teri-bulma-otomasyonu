# Kullanım kılavuzu

**Genel Bakış:** Toplam işletme, bugün eklenen kayıtlar, 70+ öncelik puanı, kullanıcı tarafından sitesi olmadığı doğrulanan işletmeler ve CRM satış bedellerini gösterir. Boş çalışma alanı sıfır görünür.

**Yeni Tarama:** Koordinat, yarıçap, kategoriler ve sonuç limiti seçilir. Önce maliyet/kapsam görülür, sonra ayrı düğmeyle sorgu başlar. Kamuya açık Overpass kullanımını Ayarlar'da yalnızca düşük hacimli yerel çalışma için açın. 502/429 veya zaman aşımı olursa görev hata olarak kalır; tekrar deneme düğmesiyle en fazla üç girişim yapılabilir. Otomatik sağlayıcı değiştirilmez.

**İşletmeler:** Listeyi işletme adına göre arayın. İşletmeyi açarak telefon/site/veri kaynağını düzeltin. Web sitesi yokluğunu kesinleştirmediyseniz `Bilinmiyor` seçin. E-posta adresleri tahmin edilmez; MX doğrulaması yapılmadığından ulaşılabilir olduğu iddia edilmez.

**Analiz:** Site URL'si varsa tek sayfanın HTML'i kontrol edilir. HTTPS, viewport, title, description, H1, JSON-LD, Open Graph, alt ve bazı güvenlik başlıkları incelenir. Core Web Vitals ve görsel kalite ölçülmez. Görev bitince işletmeyi yeniden açarak sonuçları görün.

**Sosyal medya:** Yetkili olarak görebildiğiniz son 30 günlük paylaşım sayısını ve kaynağını girin. Bilinmeyen takipçi, etkileşim veya reklam durumları uydurulmaz. Paylaşım sayısı puanı tam performans analizi değildir.

**Site Stüdyosu:** İşletme detayında başlık, açıklama ve renk seçin. Restoran/kafe, sağlık/güzellik, otomotiv ve genel işletme farklı düzenleri vardır. Her kaydetme yeni HTML sürümüdür. Önizleme aynı oturum gerektirir; müşteriye açık internet bağlantısı değildir. HTML indirilebilir, ancak resmî işletme sitesi gibi yayınlamadan önce yetkilendirme ve gerçek içerik onayı gerekir.

**Mesajlar:** Önce analiz ile kanıtlı hizmet önerisi oluşmalı. Ardından kanal taslağı hazırlanır ve kopyalanabilir. Gönderilmez. `İletişim istemiyor` aşaması suppression kaydeder ve yeni taslakları engeller.

**Teklifler:** Fiyat, aylık bedel, teslim süresi, kapsam ve ödeme planınızı yazın. Versiyon kaydı oluşturulur. Yazdır / PDF düğmesi tarayıcı baskı penceresini açar; PDF kaydetmeyi siz seçersiniz. Fiyatlar otomatik piyasa araştırması değildir.

**CRM:** Kanban kartını açın, CRM ve notlar sekmesinde aşama ve bedel girin. Satış gerçekleşti aşamasındaki kaydedilmiş bedeller dashboard gelirine yansır. Telefon görüşmesi gibi olayları kendi notunuzla kaydedin; sağlayıcıdan doğrulanmış teslim/okundu bilgisi yoktur.

**Otomasyonlar:** İlk sürümde keşif veya günlük rapor seçilir. Kural kapalı oluşturulur; isteyince etkinleştirin. Keşif arayüzü varsayılan Beşiktaş kriterlerini kullanır; özel parametreler OpenAPI üzerinden girilebilir. Herhangi bir kural mesaj göndermez veya dış site yayınlamaz. Sunucunun açık kalması gerekir.

**Ayarlar:** Ürün adı, ajans bilgileri, katalog fiyatları, AI sağlayıcı seçimi ve puan ağırlıkları. Gemini anahtarı arayüze girilmez, yerel `.env` dosyasında tutulur. Gemini ücretsiz erişim ve faturalandırmanın kapalı olması AI Studio'dan kontrol edilir.

**Veri aktarımı:** CSV dosyası Excel ile açılabilir; gerçek XLSX değildir. UTF-8 CSV kullanın. Bilgileri kalıcı silmek için işletme detayındaki Geçmiş sekmesinde silme düğmesini kullanın. Aktif görev varsa önce durdurup bitmesini bekleyin. Silme geri alınamaz; önce dışa aktarma/yedekleme yapın.
