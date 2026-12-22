# Karşılaşılan Zorluklar ve Çözümler

Geliştirme sırasında karşılaşılan sorunlar, nedenleri ve nasıl çözüldükleri. Her madde,
ilgili commit ile birlikte verilmiştir.

## 1. Broker'ı ikinci kez başlatmaya çalışan çalıştırma talimatı

- **Sorun:** README'deki çalıştırma adımlarında `mosquitto -p 1883` komutu vardı. Mosquitto
  Windows'ta kurulumla birlikte servis olarak 1883 portunda zaten çalıştığı için bu komut
  "address in use" hatasıyla duruyordu.
- **Çözüm:** Komut kaldırıldı, yerine servisin durumunu gösteren `Get-Service mosquitto`
  eklendi. Talimatlar, hangi komutun ayrı terminal gerektirdiği açık olacak şekilde bölündü.
- **Commit:** `26d2536 docs: fix broker step in README run instructions`

## 2. Aynı istemci kimliğiyle bağlanan istemcilerin birbirini düşürmesi

- **Sorun:** Publisher ve subscriber'ın MQTT istemci kimliği koda sabit yazılmıştı. MQTT
  protokolünde broker, aynı kimlikle yeni bir istemci bağlandığında eskisinin bağlantısını
  kapatır. Entegrasyon testi çalışan bir subscriber'ın yanında aynı kimlikle bağlansaydı,
  çalışan subscriber kopacaktı.
- **Çözüm:** `create_client` fonksiyonlarına isteğe bağlı `client_id` parametresi eklendi;
  varsayılan değerler korunarak mevcut kullanım bozulmadı. Testler her çalıştırmada benzersiz
  kimlik kullanır.
- **Commit:** `66c0f86 feat: allow overriding the MQTT client id`

## 3. SQLite bağlantısının başka bir thread'den kullanılamaması

- **Sorun:** Entegrasyon testinde subscriber arka plan thread'inde çalışmalıydı. Python'un
  `sqlite3` modülü varsayılan olarak bir bağlantının yalnızca onu oluşturan thread'de
  kullanılmasına izin verir; ana thread'de açılan bağlantıyla kayıt yapılamazdı.
- **Çözüm:** Bağlantı, subscriber'ın çalıştığı thread'in içinde açıldı. Bu, gerçek
  `subscriber.run()` fonksiyonunun yaptığıyla aynıdır (`loop_forever` mesajları aynı thread'de
  işler). Test, veritabanını kendi ayrı bağlantısıyla okur.
- **Commit:** `748d350 test: add end-to-end MQTT integration tests`

## 4. Entegrasyon testinin gerçek ortamı etkilemesi ve kararsızlık riski

- **Sorun:** Test, geliştirme sırasında da kullanılan aynı broker'a bağlanır. Aynı topic'leri
  kullansaydı çalışan publisher'ın mesajlarını kaydeder, sayımlar tutmazdı. Ayrıca mesajın
  gelmesini sabit süre (`sleep`) beklemek yavaş makinede testi rastgele başarısız yapabilirdi.
- **Çözüm:**
  - Her test kendi topic önekini (`test-<rastgele>`) ve geçici veritabanını kullanır.
  - Sabit bekleme yerine koşul en fazla 5 saniye boyunca tekrar tekrar kontrol edilir.
  - Test 20 kez üst üste çalıştırıldı, hiç başarısız olmadı.
  - Broker yoksa (örneğin CI ortamında) testler hata vermek yerine atlanır.
- **Commit:** `748d350 test: add end-to-end MQTT integration tests`

## 5. Geçersiz veya sahte mesajların veritabanına girmesi

- **Sorun:** Broker'a bağlanabilen herkes herhangi bir topic'e mesaj yazabilir. Doğrulama
  yapılmazsa bozuk JSON subscriber'ı durdurabilir ya da yanlış veri kaydedilebilir.
  Python'a özgü iki tuzak da vardı:
  - `json.loads` standart dışı `NaN` ve `Infinity` değerlerini kabul eder.
  - `bool`, `int`'in alt sınıfıdır; `"temperature": true` sayı kontrolünden geçer.
- **Çözüm:** `parse_reading` fonksiyonu mesajı kaydetmeden önce doğrular:
  - Cihaz kimliği topic ile eşleşmeli; bir cihaz başka cihaz adına veri yazamaz.
  - Zaman damgasında saat dilimi olmalı.
  - Ölçümler sonlu sayı olmalı; `bool` açıkça reddedilir.

  Geçersiz mesaj loglanıp atlanır, subscriber çalışmaya devam eder.
- **Commit:** `3ddcdeb feat: add MQTT subscriber that stores readings in SQLite`

## 6. Broker güvenliği: parola gerekli mi?

- **Soru:** Plan, Mosquitto'da anonim erişimi kapatıp parola tanımlamayı içeriyordu.
- **İnceleme:** Mosquitto ayar dosyasında `listener` tanımı yoktu. 1883 portunun yalnızca
  `127.0.0.1` ve `::1` adreslerinde dinlediği `Get-NetTCPConnection` ile doğrulandı.
  Mosquitto 2.x bu durumda ağdan gelen bağlantıları kabul etmez.
- **Karar:** Broker yalnızca yerel makineden erişilebilir olduğu için parola eklenmedi. Kod
  `MQTT_USERNAME` / `MQTT_PASSWORD` ayarlarıyla kimlik doğrulamaya hazırdır; broker ağa
  açılırsa yalnızca `.env` doldurulur.

## 7. FastAPI'nin thread'leri ile SQLite bağlantısı

- **Sorun:** FastAPI senkron endpoint'leri ve bağımlılıkları (dependency) bir thread havuzunda
  çalıştırır; bağlantıyı açan bağımlılık ile onu kullanan endpoint farklı thread'lerde
  çalışabilir. `sqlite3`'ün varsayılan kuralı (madde 3) bu durumda hata verir.
- **Çözüm:** Her istek kendi bağlantısını açar ve istek bitince kapatır. Bağlantı
  `check_same_thread=False` ile açılır; istekler arasında paylaşılmadığı için hiçbir zaman iki
  thread aynı anda kullanmaz. Bu ayarın neyi değiştirdiği ayrı bir testle gösterilmiştir.
- **Commit:** `edc136b feat: add device, time range and statistics queries to storage`

## 8. Yalnızca gerçek veriyle görülen ortalama gürültüsü

- **Sorun:** Testlerdeki "yuvarlak" değerlerde sorun yoktu, ancak gerçek simülatör verisiyle
  yapılan denemede `/stats` ortalamaları `4.546250000000001` gibi kayan nokta gürültüsü
  içeriyordu.
- **Çözüm:** Ölçümler zaten iki ondalıklı olduğu için ortalamalar SQL'de `ROUND(AVG(...), 2)`
  ile yuvarlandı ve bunu koruyan bir test eklendi. Bu durum, testlere ek olarak gerçek
  ortamda uçtan uca deneme yapmanın neden gerekli olduğunu gösterdi.
- **Commit:** `3647d3c fix: round statistics averages to two decimals`

## 9. Bandit'in simülatördeki `random` kullanımını işaretlemesi

- **Sorun:** `bandit` ilk kez çalıştırıldığında uygulama kodunda 4 bulgu verdi; hepsi
  `simulator/sensor.py` içindeki `random.uniform` çağrılarıydı (B311: standart rastgele sayı
  üreteci şifreleme için güvenli değildir). Testlerde de çok sayıda `assert` (B101) ve sahte
  parola (B105) uyarısı vardı.
- **İnceleme:** Simülatördeki değerler yalnızca sensör gürültüsünü taklit eder; parola, token
  veya anahtar üretmek için kullanılmaz. Bu yüzden B311 burada gerçek bir açık değildir.
  `secrets` modülüne geçmek hiçbir şeyi daha güvenli yapmayacak, sadece kodu yanıltıcı
  hale getirecekti.
- **Çözüm:** Uyarı tamamen kapatılmadı; yalnızca bu 4 satır `# nosec B311` ile işaretlendi ve
  gerekçe kodun içine yazıldı. Başka bir dosyada `random` güvenlik amacıyla kullanılırsa
  Bandit yine uyarır. Testler `pyproject.toml` içindeki `[tool.bandit]` ayarıyla taramadan
  çıkarıldı. Bandit ve `pip-audit` artık her PR'da CI'da çalışır.
- **Commit:** `fix: mark simulated sensor noise as non-security random use`

## 10. Testlerin hiç çalışmadığı CI ve fazla karmaşık iki fonksiyon

- **Sorun:** Kod kalitesi analizinde iki şey görüldü:
  - CI'da MQTT broker olmadığı için iki entegrasyon testi her çalıştırmada atlanıyordu.
    CI yeşil görünse de MQTT zinciri orada hiç test edilmiyordu.
  - `radon` ile ölçülen karmaşıklıkta `parse_reading` 14, `load_settings` 12 çıktı (C notu).
    Bu fonksiyonlar her yeni doğrulama kuralıyla büyüyordu.
- **Çözüm:**
  - CI testlerden önce Mosquitto'yu kurar ve 1883 portu açılana kadar en fazla 15 saniye
    bekler; açılmazsa job hata verir. Testler sessizce atlanamaz.
  - Her alanın doğrulaması ayrı bir fonksiyona taşındı (`parse_reading` 14 → 3,
    `load_settings` 12 → 7). Mevcut testler değiştirilmeden geçti, yani davranış aynı kaldı.
  - Ruff'ta `C90` kuralı `max-complexity = 10` ile açıldı; sınırı aşan yeni kod CI'dan geçmez.
- **Commit'ler:** `refactor: split message validation into one helper per field`,
  `refactor: move device list and API URL parsing out of load_settings`,
  `chore: fail lint when a function's complexity exceeds 10`,
  `ci: run the MQTT integration tests against Mosquitto`

## 11. Temiz kurulumda bulunan iki sorun

- **Sorun:** Sürüm öncesinde proje GitHub'dan boş bir klasöre yeniden indirildi, yeni bir sanal
  ortamda kuruldu ve bütün bileşenler çalıştırıldı. Kurulum ve 143 test sorunsuzdu; ancak iki
  şey görüldü:
  - Aynı bilgisayarda projenin ikinci bir kopyası çalışırken iki kopyanın subscriber ve
    publisher'ı birbirini sürekli düşürdü (`Disconnected from broker`). Aynı istemci kimliği
    (`client_id`) ile bağlanan ikinci istemci ilkini düşürür (madde 2).
  - Streamlit açılırken "Network URL" ve "External URL" adreslerini de yazdı: panel, broker ve
    API'nin aksine, yalnızca bu bilgisayarı değil ağdaki bütün arayüzleri dinliyordu.
- **Çözüm:**
  - İlk durum bir hata değil, beklenen davranıştır: aynı anda tek kopya çalıştırılmalıdır. Kopya
    kapatılınca zincir sorunsuz çalıştı.
  - `.streamlit/config.toml` dosyasına `server.address = "127.0.0.1"` eklendi. Artık bütün
    bileşenler yalnızca yerel makineden erişilebilir.
- **Commit:** `fix: make the dashboard listen on localhost only`

## 12. Dependabot PR'larının çakışmaları ve bozulan `requirements.in`

- **Sorun:** Beş Dependabot PR'ı aynı bağımlılık dosyalarını değiştiriyordu; biri birleştirilince
  diğerleri çakıştı. Çakışmalar GitHub'ın web editöründe çözülürken yalnızca `<<<<<<<`,
  `=======`, `>>>>>>>` işaretleri silindi, iki tarafın satırları da bırakıldı. `requirements.in`
  dosyasında aynı paket farklı sürümlerle birden çok kez yazıldı ve dal adları
  (`main`, `dependabot/pip/...`) paket satırı olarak kaldı. `main` satırını pip "main adlı
  paketi kur" diye okur; bu, bilinmeyen bir paketin kurulmasına yol açabilirdi.
- **İnceleme:** CI ve kurulum `requirements.in` dosyasını değil, hash'li kilit dosyalarını
  (`requirements.txt`, `requirements-dev.txt`) kullandığı için çalışan sistem etkilenmedi.
  Kilit dosyalarında yalnızca sürüm ve hash satırları değişmişti, tekrar eden paket yoktu.
  Ancak Dependabot'un `main` üzerindeki güncelleme çalışmaları bu dosya yüzünden başarısız oldu.
- **Çözüm:** `requirements.in` her paket bir kez ve kilit dosyalarındaki sürümle yeniden
  yazıldı; yeni sürümlerle 143 test geçti. Bundan sonra bağımlılık PR'larındaki çakışmalar
  web editöründe çözülmez: PR'a `@dependabot recreate` yorumu yazılır, Dependabot PR'ı güncel
  `main` üzerinden yeniden oluşturur.
- **Commit:** `fix: remove conflict leftovers from requirements.in`

## 13. Düzeltmesi olmayan bir bağımlılık açığı (Pillow)

- **Sorun:** 22 Aralık 2026'da CI'daki `pip-audit` adımı başarısız oldu: Pillow 13.0.0'da
  `CVE-2026-137940` (`GHSA-rr9w-vmjp-9cg9`) açığı yayımlanmıştı. Açık, `ImageMath` modülündeki
  tam sayı bölme ve mod işlemleri özel hazırlanmış bir TIFF görüntüsüyle çalıştırıldığında
  programın çökmesine yol açıyor (önem derecesi: orta). Açığın düzeltildiği bir Pillow sürümü
  henüz yayımlanmamıştı; 13.0.0 en güncel sürümdü.
- **İnceleme:**
  - Pillow'u proje doğrudan kullanmıyor; yalnızca Streamlit'in bağımlılığı olarak kuruluyor.
  - Projenin kodunda ve kurulu kütüphanelerde `ImageMath` çağıran bir yer yok.
  - Panel kullanıcıdan görüntü dosyası almıyor ve yalnızca `127.0.0.1` adresini dinliyor.
- **Çözüm:** Açık, yalnızca bu kimlikle ve gerekçesi CI dosyasına yazılarak `pip-audit`
  denetiminden muaf tutuldu (`--ignore-vuln`). Başka bir paketteki ya da Pillow'daki başka bir
  açık CI'ı yine başarısız yapar. Düzeltilmiş Pillow sürümü çıkınca Dependabot güncelleme PR'ı
  açacak; o PR ile birlikte muafiyet kaldırılacak.
- **Commit:** `ci: allow the unfixed Pillow ImageMath advisory in pip-audit`
