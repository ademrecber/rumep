# Rumep ortak test başvuruları — 12 Aralık 2026

Kullanıcı kararı: tek `/test-katilim/` adresi gelecekte başka uygulamaları da
seçilebilir olarak sunar. Şimdilik yalnız Rux Family Safe kayıtlıdır.
Rux seçili bağlantı: https://rumep.net/test-katilim/?app=rux-family-safe
Yönetim kısayolu: https://rumep.net/test-katilim/yonetim/

`tester_portal`, public modda DB'siz Django uygulamasıdır. Mevcut Rumep Spor
modeline/verisine, Cloudflare CMS'ye veya eski Neon veritabanına yazmaz.
Sunucudan mevcut Rux API'ye TLS ve Railway secret `TESTER_INTAKE_KEY` ile gider.
Secret yalnız iki mevcut serviste tutulur; tarayıcıya ve Git'e yazılmaz.
Yeni kaynak, veri deposu, SMTP veya ücretli servis açılmadı.

API'nin `TESTER_APPS_JSON` kaydı id/name/packageName alanlarıyla uygulamaları
belirler. Site tek kaydı kısa süre önbellekler. Kayıtlar uygulama/e-posta bazında
tektir. Gmail eşdeğerleri birleştirilir; diğer geçerli Play hesapları da kabul
edilir. Başvuru pending olur; mevcut Rux panelinde Test başvuruları bölümünden
uygulamaya göre filtrelenir ve ilgili uygulamanın bekleyen adresleri kopyalanır.

Operatör önce Play Console'a elle ekler ve orada kaydeder; ardından panelde
güncel Google doğrulaması, gerekçe ve hedef teyidiyle “Teste eklendi” yapar.
Aynı e-postayı yeniden gönderen kişi ilgili uygulamanın sabit test bağlantısına
303 ile gider. Sayfada ayrıca “Google Play testini aç” bağlantısı her zaman vardır.
Play Console'a otomatik ekleme veya otomatik e-posta gönderimi yapılmaz.

Rux'ta 15 gün ücretsiz Premium, onaylı e-postayla ilk doğrulanmış Google uygulama
oturumunda başlar. Tekrar başvuru/giriş süreyi sıfırlamaz. Başka uygulamanın
başvurusu Rux hakkı vermez. Kart/ödeme yoktur. Diğer uygulamalar için Premium
vaadi verilmeden önce o uygulamanın kendi sunucusuna entegrasyon gerekir.

Form TR/EN, CSRF, honeypot, 4 KB gövde sınırı, imzalı sonuç çerezi, no-store,
no-referrer ve güvenli yönlendirme kontrolü kullanır. HMAC istemci tanıtıcısı
üzerinde ortak PostgreSQL hız sınırı uygulanır; ham IP saklanmaz. E-posta URL'ye
ve özel uygulama loguna yazılmaz. Sunucu başarısızsa başarı mesajı gösterilmez.
E-posta/app/dil/onay/zaman/durum ve etkinleşirse hesap/süre bilgisi saklanır.
Silme talebi info@rumep.net; yedeklerde önceki kayıtlar bulunabilir. Otomatik
başvuru saklama süresi vaat edilmedi; erişim listesi yalnız yetkili paneldedir.

Doğrulama: 5 portal + 15 Rux public + 3 mevcut public test geçti. Canlı CSRF'li
sentetik başvuru kaydoldu, signed pending sonucu geldi; yalnız o sentetik kayıt
kaldırıldı. 320/390/768/1440 genişlikte taşma yok. Spor/Rux sayfaları ve yeni
statikler HTTP 200. Gerçek Google yetkili panel onayı ve yeni test kullanıcısının
cihaz Premium etkinleştirmesi henüz manuel kabul bekler. Mock arayüz testi bunun
yerine geçmez.

Web dağıtımı `ba1f170f-2667-4260-b1c5-0646fbe8be71` SUCCESS.
Rux API dağıtımı `beacb0d3-359c-4827-862e-c211be35e512` SUCCESS; migration 025.
Rux deposu `docs/TESTER_PORTAL.md` ayrıntıları ve video dosyalarını içerir.

Proxy compatibility: rate identity uses a seven-day signed, HttpOnly browser
cookie, HMACed server-side, not REMOTE_ADDR (which Railway may share). Raw IP is
not collected for this intake. This is a browser throttle, not proof of identity;
new cookies can reset it, so the persistent global quota and honeypot remain.
6 portal + 15 Rux + 3 public tests passed, including two clients behind the same
proxy and rejection of a tampered cookie. Public TR/EN notices explain the cookie
and pseudonymous counter. Other apps and legacy data remain separate.

## 12 December — Browser CSRF correction

A real Chrome form POST reproduced403: the old no-referrer policy made Origin
null and removed Referer. Prior requests-based checks explicitly supplied a
Referer, so they did not prove native browser submission. The page now uses
same-origin: source data stays on same-origin form submissions, while external
links still use noreferrer and receive no referrer. CSRF is NOT disabled.

A portal-only CSRF failure view rotates the token and renders a fresh form with
escaped submitted email/app/consent. It returns403 and never calls the intake
service. The user can review and explicitly retry without losing their fields;
other site's CSRF failures retain Django's default handling. Foreign origins,
missing/wrong tokens and stale null origins remain unable to write.

27 website tests passed: three new real-middleware HTTPS regressions plus the
existing24. Native browser success after deployment is checked separately using
only a synthetic application, which is then removed by exact identifier.
Reference: https://docs.djangoproject.com/en/5.2/ref/csrf/#removing-the-referer-header

## 12 December — Separate application receipt and returning applicant panels

Desktop now shows first-time application and returning-applicant status/download
panels side by side; mobile stacks them. A successful submission replaces the
registration form with a large receipt/next-steps explanation and scrolls to the
status panel. The signed app-only receipt persists seven days for this browser;
it is presentation state, never authorization. An explicit different-email link
can reopen the registration form. Text asks users to check occasionally, explains
manual addition/no automatic email, and labels the external CTA “Play Store’da indir”.
Google's test page still requires joining the test before installation.

Returning status checks call the existing scoped intake via a new /check method.
They never enroll an unknown email or reset consent, application timestamps or
Premium expiry. Pending and not-found outcomes are explicit; added redirects303
to that app's allowlisted test URL. A missing lookup clears a stale receipt.
Shared app/email fields avoid duplicate form code. The same CSRF, signed browser
identity, quota, registry and privacy safeguards remain. No polling or new service.

30 website tests passed, including success hiding the form, retained receipt,
checking without consent/reapplication, missing lookup and approved redirect.
Localized320/390/768/1440 browser fixture layouts/submit/pending checks passed;
transport in that fixture is mocked and creates no real applicants.

13 December: download CTA and approved-application redirects use the registered storeUrl (Google Play store/apps/details?id=net.rumep.ruxfamilysafe), per user decision. Test opt-in metadata stays separate; both languages explain direct installation. Store URL is server-validated. 31 website tests passed.
