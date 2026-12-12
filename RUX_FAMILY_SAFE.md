# Rux Family Safe web alanı — 3 Aralık 2026

3 Aralık düzenleme: asıl silme yolu Ayarlar → Profil → Hesabı sil olarak öne
alındı. Web alanı kuralları açıklar; uygulamaya erişemeyenlerin başvuru yolu
alternatif olarak korunur. Google Play yalnız uygulamaya geri yönlendiren bir
web sayfasını yeterli görmez; destek e-postası kabul edilen yollardandır:
https://support.google.com/googleplay/android-developer/answer/13327111

Mevcut Rumep Django/Railway yayınına `rux_family_safe` adlı bağımsız public
uygulama eklendi. Model, migration, veritabanı bağlantısı, Redis, worker,
harita SDK'sı, analytics, ek sunucu veya ücretli kaynak eklenmedi.
Rumep Spor sayfaları ve görselleri korunur; ana sayfadaki sıradaki proje alanı
Rux'a bağlantı verir. Rux logosu/uygulama görselleri kullanıcı kararıyla sonra.

## Adresler

- `/rux-family-safe/`
- `/rux-family-safe/privacy-policy/`
- `/rux-family-safe/terms-of-use/`
- `/rux-family-safe/subscriptions/`
- `/rux-family-safe/data-deletion/`
- `/rux-family-safe/support/`

Her sayfa `?lang=en` ile İngilizcedir; varsayılan Türkçe. Canonical, hreflang,
sayfa açıklaması, erişilebilir başlıklar, atlama bağlantısı ve ortak gezinme var.
Yeni alanın JS, dış font veya görsel/harita indirmesi yok; ikonlar ortak SVG
tanımlarıdır. Salt bilgi sayfalarında 5 dakika HTTP önbelleği, silme sayfasında
kişisel içerik karışmaması için private/no-store kullanılır.

## Hesap silme başvurusu

Uygulama erişimi olmayan kullanıcı da başvuru yapabilir. Mevcut sitede kullanılan
`info@rumep.net` destek adresine konu/gövdesi hazırlanmış e-posta bağlantısı var.
Bu bağlantı kullanıcının e-posta uygulamasını açar; gönderim veya hesap silme
olmuş gibi sonuç göstermez. Destek kimliği doğrulamadan hesabı silmez; aktif
çağrı/grup onay kuralları webden atlanamaz. Parola, OTP, konum veya kimlik belgesi
istenmez. Talep bu web uygulamasından Firebase/Rux veritabanına yazılmaz.

Mevcut Railway site ortamında EMAIL_HOST_USER/EMAIL_HOST_PASSWORD bulunmadığı
doğrulandı. SMTP yapılandırılmadan çalışmayan form gösterilmez. Bu iki mevcut
SMTP ayarı eklendiğinde form otomatik görünür; ek servis veya tablo gerekmez.
Gönderim mevcut site iletişim akışı gibi EMAIL_HOST_USER adresine yapılır;
yanıt adresi doğrulanmış form e-postasıdır. Kimlik/aktif çağrı denetimi destek
incelemesidir; otomatik silme veya yanıt süresi vaat edilmez.

Form CSRF, doğrulanmış alanlar, 1500 karakter açıklama, 8 KB gövde sınırı,
honeypot, worker içi hesap/istemci/toplam hız sınırı ve imzalı kısa sonuç çerezi
kullanır. LocMem sınırı dağıtık güvenlik duvarı değildir; çoklu worker arasında
ortak kota garantisi vermez. SMTP hatasında başarı yazılmaz, başvuru metni ve
adresler loga basılmaz. Gerçek destek e-postası gönderilerek test yapılmadı.

## Doğrulama ve yayın

`python scripts/test_rux_public_site.py`: 14 test (12 dil/sayfa bileşimi, DB
erişim yasağı, CSRF, SMTP hata/başarı, kapalı SMTP yolu, hız sınırı, alan/gövde
sınırı, XSS kaçışı, sahte başarı reddi, iç bağlantılar ve Spor koruması).
`python scripts/test_public_site.py`: mevcut 3 public regresyon testi.
`manage.py check` temiz; collectstatic dry-run başarılı.
Chrome masaüstü + 320/390/768 px incelemesinde yatay taşma yok.
Test e-postaları yalnız bellek backend'ine gitti; gerçek hesap/veri silinmedi.

Yayın mevcut `ademrecber/rumep` master dalı / Railway rumep servisi üzerinden.
Yeni Railway projesi oluşturulmaz. Yerel db.sqlite3, pyc ve staticfiles çıktıları
bu değişikliğin commit'ine alınmaz; eski public/legacy ayrımı korunur.

## Satış öncesi açık işler

Bu web yayını uygulamayı veya abonelik satışını açmaz. Mağaza URL alanlarının
güncellenmesi, gerçek satın alma testi, kesin işletmeci/uygulanabilir hukuki
bilgilerin kontrolü ve Rux yedek saklama süresinin kesinleştirilmesi ayrı kalır.
Mevcut metinlerde uygulanmamış yedek silme süresi, iOS yayını, mutlak güvenlik
veya kesintisiz GPS garantisi uydurulmadı. İletişim ve yayıncı adları mevcut
Rumep sitesi/Rux kaydından alındı; yeni bir tüzel kişi bilgisi varsayılmadı.

## 12 Aralık 2026 — Ana sayfa ürün kartı

Rux placeholder alanı Rumep Spor ile aynı featured-app / app-info yapısına
geçti. İki ürün eşit kolon ve ortak alt eylem hizası kullanır; 850 px altında
tek kolona iner. Mevcut onaylı Rux logosu ve demo ana ekranı WebP olarak eklendi
(toplam yaklaşık 30 KB). Su yeşili arka plan, gerçek ekran, özellik etiketleri,
kapalı Android test durumu ve ortak test portalına doğrudan bağlantı var.
Spor görselleri/mağaza adresi korunur. Uygulama yayında gibi etiketlenmez.

Yeni harita/API/DB/JS veya ücretli kaynak yok. İki yeni görsel lazy-load edilir,
boyutları tanımlıdır. 24 web testi geçti; eski placeholder beklentisi yeni
logo/ekran/test bağlantısı davranışına güncellendi. 320/390/768/1440 px gerçek
headless Chrome önizlemesinde görseller yüklendi ve yatay taşma bulunmadı.

## 12 Aralık 2026 — Rux tanıtım sayfası

/rux-family-safe/ ve ?lang=en ürün sayfaları onaylı logo, iki telefonlu hero,
ikonlu işleyiş özeti, uygulama ekran galerisi ve ücretsiz test çağrısıyla yenilendi.
İngilizce sürüm İngilizce demo ekranları kullanır. Mobil galeri yatay kaydırılır;
yasal/destek bağlantıları ile hizmet sınırları korunur. Ortak base şablonunun
başlık ve footer logosu diğer Rux belgelerinde de görünür; belge metinleri değişmedi.

Mevcut onaylı görseller optimize WebP, ekran altı görseller lazy-load; yeni font,
JS, harita/API, DB veya ücretli kaynak yok. Tek landing_copy sözlüğü iki dili,
mevcut context ise ortak ekran yollarını belirler. Tüm kaynaklar 300 satır altında.
24 web testi geçti. Her iki dilde 320/390/768/1440 px gerçek headless Chrome
kontrollerinde eksik görsel/ikon veya yatay sayfa taşması yok.
