# Yapay Zeka Kullanım Günlüğü

Bu günlük, projede yapay zekanın nerede kullanıldığını, çıktılarından neyin kabul edilip neyin
reddedildiğini ve bunun nasıl doğrulandığını kayıt altına alır. Dersin
[günlük şablonuna](https://github.com/buraksenyurt/ai-based-development-lecture/blob/main/templates/ai-usage-log.md)
göre hazırlanmıştır.

> **Kayıtların kaynağı:** Şablon derse 22 Aralık 2026'da eklendi. Bu yüzden aşağıdaki kayıtlar
> 25 Aralık 2026'da, commit geçmişinden, pull request'lerden, `docs/zorluklar.md` belgesinden ve
> yapay zeka sohbet geçmişinden **sonradan derlendi**. Derlemede yine yapay zekadan yararlanıldı.
> Tarihler işin yapıldığı günü gösterir. Kullanım ilkeleri ve çalışma kuralları
> [`ai-kullanim.md`](ai-kullanim.md) içindedir.

## Proje Özeti

| **Araç** | **Model** | **Kullanım amacı** | **Kullanan üyeler** |
| --- | --- | --- | --- |
| Claude (claude.ai sohbeti) | Claude Opus | Planlama, adım adım kod önerisi, hata teşhisi, repo incelemesi | Alperen |
| Claude Code | Claude Opus | Proje klasöründe kod, test ve doküman yazma, araçları çalıştırma, commit hazırlama | Alperen |

**Projede bir yapay zeka entegrasyonu var mı?** Hayır. Uygulama bir dil modeli kullanmaz; yapay
zeka yalnızca geliştirme aracı olarak kullanılmıştır.

## Kayıtlar

### AI-001 · Ayar modülü ve testleri

- **Tarih ve yazan:** 2026-11-25 · Alperen
- **Araç / model:** Claude (claude.ai) · Opus
- **Amaç:** Broker adresi, topic ve cihaz listesi gibi ayarları koddan ayırmak
- **Prompt özeti:** MQTT geliştirmesine adım adım devam et; her dosyayı tam hâliyle ver ve kararları açıkla.
- **Sonuç:** Kısmen kabul
- **Gerekçe:** `config.py` ve doğrulama kuralları kabul edildi. İlk test dosyası eksikti: bütün
  testler hazır bir sözlük veriyordu, ayarların gerçek ortam değişkenlerinden okunduğu yol hiç
  çalışmıyordu.
- **Doğrulama:** Eksik, kapsam raporunda görüldü (`config.py` %92, 30-31. satırlar). `monkeypatch`
  kullanan bir test eklendi ve kapsam %100 oldu.
- **İlgili PR / commit:** #1 · `573c7c7`

### AI-002 · MQTT publisher

- **Tarih ve yazan:** 2026-11-26 · Alperen
- **Araç / model:** Claude (claude.ai) · Opus
- **Amaç:** Üç cihazın ölçümlerini düzenli aralıklarla MQTT ile yayınlamak
- **Prompt özeti:** Publisher'ı paho-mqtt 2.x'e göre yaz, mevcut sensör testlerini bozma.
- **Sonuç:** Kabul
- **Gerekçe:** QoS 1 ve arka plan ağ döngüsü ihtiyaca uygundu. `device_id` parametresine varsayılan
  değer verildiği için eski testler değişmeden geçti. Kapsam raporunda görülen iki eksik yol
  (bağlantı kopması ve kullanıcı adı/parola) için test eklendi.
- **Doğrulama:** Sahte MQTT istemcili birim testleri. Ayrıca iki terminalle elle deneme: publisher
  çalışırken `mosquitto_sub` ile üç cihazın mesajları görüldü.
- **İlgili PR / commit:** #1 · `b71f7ba`, `4d90413`

### AI-003 · Subscriber ve SQLite kaydı

- **Tarih ve yazan:** 2026-11-27 · Alperen
- **Araç / model:** Claude Code · Opus
- **Amaç:** Gelen mesajları doğrulayıp veritabanına kaydetmek
- **Prompt özeti:** MQTT mesajlarını dinleyen, doğrulayan ve SQLite'a yazan subscriber'ı geliştir.
- **Sonuç:** Kısmen kabul
- **Gerekçe:** Kod kabul edildi: SQL sorguları parametreli, bozuk mesaj programı durdurmuyor. Çalışma
  biçimi kabul edilmedi: subscriber, veritabanı ve ayar değişikliği 507 satırlık tek commit olarak
  geldi. Sonraki oturumlarda her mantıksal değişikliğin ayrı commit olması istendi.
- **Doğrulama:** Birim testleri; sonradan gerçek broker ile entegrasyon testleri (AI-006).
- **İlgili PR / commit:** #1 · `3ddcdeb`

### AI-004 · Aralık dışı ölçümlerin reddedilmesi önerisi

- **Tarih ve yazan:** 2026-11-28 · Alperen
- **Araç / model:** Claude (claude.ai) · Opus
- **Amaç:** Hangi mesajların geçersiz sayılacağına karar vermek
- **Prompt özeti:** Repodaki son çalışmaları plana göre değerlendir.
- **Sonuç:** Ret
- **Gerekçe:** Yapay zekanın ilk planında subscriber, beklenen aralığın (örneğin 25-85 °C) dışındaki
  ölçümleri reddediyordu. Bu uygulanmadı: aşırı ısınan bir motorun ölçümü atılsaydı alarm sistemi
  yakalaması gereken arızayı göremezdi. Bu değerler kaydedilir ve panelde alarm olarak gösterilir.
- **Doğrulama:** Alarm eşikleri `tests/test_alarms.py` ile test edildi.
- **İlgili PR / commit:** #4 · `8913803`

### AI-005 · README'deki broker başlatma komutu

- **Tarih ve yazan:** 2026-11-28 · Alperen
- **Araç / model:** Komutu yazan Claude Code, hatayı bulan Claude (claude.ai) · Opus
- **Amaç:** Çalıştırma adımlarını belgelemek
- **Prompt özeti:** README'ye çalıştırma talimatlarını ekle.
- **Sonuç:** Ret
- **Gerekçe:** Önerilen `mosquitto -p 1883` komutu, Mosquitto Windows servisi olarak zaten çalıştığı
  için "address in use" hatası verir. Hata, repo ayrı bir sohbette ikinci kez incelettirilince
  bulundu. Komut kaldırıldı, yerine servis durumunu gösteren `Get-Service mosquitto` eklendi.
- **Doğrulama:** Mosquitto'nun servis olarak çalıştığı kurulumda `Get-Service` ile görülmüştü.
- **İlgili PR / commit:** #2 · `26d2536`

### AI-006 · Uçtan uca MQTT testleri

- **Tarih ve yazan:** 2026-11-28 · Alperen
- **Araç / model:** Claude Code · Opus
- **Amaç:** Publisher → broker → subscriber → SQLite zincirini gerçek broker ile test etmek
- **Prompt özeti:** Broker yoksa atlanan bir MQTT entegrasyon testi yaz.
- **Sonuç:** Kabul
- **Gerekçe:** Test planlanırken mevcut kodda bir sorun bulundu: sabit istemci kimliği, aynı kimlikle
  bağlanan ikinci istemcide ilkini düşürüyordu. Kimlik önce ayrı bir commit ile parametre yapıldı.
- **Doğrulama:** Kararsızlık olmadığını görmek için test 20 kez üst üste çalıştırıldı.
- **İlgili PR / commit:** #2 · `66c0f86`, `748d350`

### AI-007 · Broker'a parola eklenmesi önerisi

- **Tarih ve yazan:** 2026-11-28 · Alperen
- **Araç / model:** Öneri Claude (claude.ai), inceleme Claude Code · Opus
- **Amaç:** Broker güvenliği
- **Prompt özeti:** Mosquitto'da anonim erişimi kapat, kullanıcı ve parola tanımla.
- **Sonuç:** Ret
- **Gerekçe:** Broker yalnızca yerel makineyi dinliyor, ağdan erişilemiyor. Bu kullanımda parola
  kurulumu zorlaştıracaktı. Kod kullanıcı adı ve parolaya hazır; broker ağa açılırsa parola
  zorunlu hâle gelir.
- **Doğrulama:** 1883 portunun yalnızca `127.0.0.1` ve `::1` adreslerini dinlediği
  `Get-NetTCPConnection` ile görüldü.
- **İlgili PR / commit:** #2 · [`zorluklar.md`](zorluklar.md), madde 6

### AI-008 · REST API

- **Tarih ve yazan:** 2026-11-28 · Alperen
- **Araç / model:** Claude Code · Opus
- **Amaç:** Ölçümleri panele HTTP ile sunmak
- **Prompt özeti:** Girdi doğrulaması ve testleri olan salt okunur FastAPI uç noktalarını yaz.
- **Sonuç:** Kısmen kabul
- **Gerekçe:** Uç noktalar kabul edildi. `/stats` ortalamaları gerçek veriyle `4.546250000000001` gibi
  değerler döndürüyordu; testlerdeki yuvarlak sayılar bunu göstermemişti. Ortalamalar iki
  ondalığa yuvarlandı.
- **Doğrulama:** API testleri (`422` ve `503` durumları dahil), gerçek simülatör verisiyle deneme ve
  yuvarlama için yeni bir test.
- **İlgili PR / commit:** #3 · `9d9754d`, `3647d3c`

### AI-009 · Streamlit paneli

- **Tarih ve yazan:** 2026-12-01 · Alperen
- **Araç / model:** Claude Code · Opus
- **Amaç:** Canlı grafikler, cihaz kartları ve alarm tablosu
- **Prompt özeti:** Veriyi API'den okuyan, otomatik yenilenen ve alarm gösteren bir panel yaz.
- **Sonuç:** Kısmen kabul
- **Gerekçe:** Yapı kabul edildi, iki sorun sonradan düzeltildi:
  - Kartlarda değerler kesiliyor, saat ekseni İngilizce tarih gösteriyordu.
  - Panel, broker ve API'nin aksine bütün ağ arayüzlerini dinliyordu; `127.0.0.1` ile sınırlandı.
- **Doğrulama:** İlk sorun sayfa tarayıcıda açılınca, ikincisi 18 Aralık'taki temiz kurulum testinde
  bulundu. İkisini de otomatik testler yakalamamıştı.
- **İlgili PR / commit:** #4 · `e05f811`, `ac62331`; #14 · `37b0a8d`

### AI-010 · Güvenlik taramaları ve erken yazılmış bir iddia

- **Tarih ve yazan:** 2026-12-09 · Alperen
- **Araç / model:** Claude Code; tutarsızlığı bulan Claude (claude.ai) · Opus
- **Amaç:** Kod ve bağımlılık taramasını CI'a eklemek
- **Prompt özeti:** Repoyu build, kod kalitesi ve güvenlik kriterlerine göre incele, eksikleri gider.
- **Sonuç:** Kısmen kabul
- **Gerekçe:** Yapay zeka 28 Kasım'da yazdığı `ai-kullanim.md` belgesinde Bandit'i doğrulama yöntemi
  olarak göstermişti. 4 Aralık'taki incelemede repoda ve CI'da Bandit'in çalıştığına dair hiçbir iz
  bulunamadı. Tarama 9 Aralık'ta CI'a eklenerek belge doğru hâle getirildi. Bandit'in simülatördeki
  `random` uyarıları güvenlikle ilgili olmadığı için gerekçesiyle kabul edildi.
- **Doğrulama:** Bandit ve pip-audit her PR'da CI'da çalışıyor.
- **İlgili PR / commit:** #5 · `109a9da`, `5db7db5`, `fca064d`

### AI-011 · Karmaşık fonksiyonların bölünmesi

- **Tarih ve yazan:** 2026-12-10 · Alperen
- **Araç / model:** Claude Code · Opus
- **Amaç:** Kod kalitesini ölçmek ve iyileştirmek
- **Prompt özeti:** Kod kalitesini analiz et, sorunlu yerleri davranışı değiştirmeden düzelt.
- **Sonuç:** Kabul
- **Gerekçe:** `parse_reading` karmaşıklığı 14'ten 3'e, `load_settings` 12'den 7'ye indi. Analiz ayrıca
  entegrasyon testlerinin CI'da her seferinde atlandığını gösterdi; CI'a Mosquitto eklendi.
- **Doğrulama:** Mevcut testler değiştirilmeden geçti. Ruff'a karmaşıklık sınırı (10) eklendi.
- **İlgili PR / commit:** #11 · `3416667`, `4abd175`, `8788d03`, `13d4a43`

### AI-012 · SonarQube Cloud bağlantısı

- **Tarih ve yazan:** 2026-12-15 · Alperen
- **Araç / model:** Dosyalar Claude Code, kurulum yönlendirmesi Claude (claude.ai) · Opus
- **Amaç:** Kod kalitesini SonarQube Cloud ile ve test kapsamıyla birlikte ölçmek
- **Prompt özeti:** SonarQube analizini CI'a ekle; hesap ayarlarında adım adım yönlendir.
- **Sonuç:** Kısmen kabul
- **Gerekçe:** CI yapılandırması kabul edildi. Yönlendirme eksikti: ekranda kapalı görünen otomatik
  analiz ayarı organizasyona aitti, yapay zeka bunu projenin ayarı da kapalıymış gibi değerlendirip
  sonraki adıma geçti. PR'daki ilk SonarQube adımı başarısız oldu. Proje düzeyindeki ayara
  yönlendirildikten sonra yeniden çalıştırılan CI geçti.
- **Doğrulama:** CI'ın yeşile dönmesi ve SonarQube raporu: Quality Gate geçti, 0 bulgu, kapsam %93,6.
- **İlgili PR / commit:** #12 · `c8c8e87`, `8b79d13`, `e3f6250`

### AI-013 · README'ye SonarQube ekran görüntüsü önerisi

- **Tarih ve yazan:** 2026-12-16 · Alperen
- **Araç / model:** Claude (claude.ai) · Opus
- **Amaç:** Kalite sonuçlarını belgelemek
- **Prompt özeti:** SonarQube sonuçlarını README'ye ve kalite raporuna ekle.
- **Sonuç:** Kısmen kabul
- **Gerekçe:** Rozetler ve sonuç tablosu kabul edildi. Ekran görüntüsünün gerekli olup olmadığı
  sorgulandı ve eklenmedi: görüntü zamanla eskir, rozetler ise her analizde güncellenir.
- **Doğrulama:** Değişiklikler commit'ten önce `main` ile karşılaştırıldı.
- **İlgili PR / commit:** #13 · `31242bd`, `45cd3e2`

### AI-014 · Dependabot çakışmalarının onarılması

- **Tarih ve yazan:** 2026-12-19 · Alperen
- **Araç / model:** Claude Code · Opus
- **Amaç:** Bağımlılık PR'ları birleştirildikten sonra bozulan `requirements.in` dosyasını düzeltmek
- **Prompt özeti:** Dependabot güncellemelerinden sonra oluşan sorunu incele ve düzelt.
- **Sonuç:** Kabul
- **Gerekçe:** Hata yapay zekadan değil, çakışmaların GitHub editöründe elle çözülmesinden kaynaklandı:
  iki tarafın satırları ve dal adları dosyada kalmıştı. Dosya, kilit dosyalarındaki sürümlerle
  yeniden yazıldı.
- **Doğrulama:** Sürümler kilit dosyalarıyla karşılaştırıldı, 143 test geçti.
- **İlgili PR / commit:** #15 · `3f7a562`

### AI-015 · Düzeltmesi olmayan Pillow açığı

- **Tarih ve yazan:** 2026-12-22 · Alperen
- **Araç / model:** Claude Code · Opus
- **Amaç:** CI'ı durduran `CVE-2026-137940` bulgusunu değerlendirmek
- **Prompt özeti:** pip-audit hatasının nedenini ve projeye etkisini incele.
- **Sonuç:** Kabul
- **Gerekçe:** Açığın düzeltildiği bir sürüm yoktu. Pillow yalnızca Streamlit ile geliyor ve açık olan
  `ImageMath` modülü kullanılmıyor. Denetim kapatılmadı, yalnızca bu açık muaf tutuldu.
- **Doğrulama:** Kodda ve kurulu kütüphanelerde `ImageMath` kullanımı arandı, bulunmadı.
- **İlgili PR / commit:** #15 · `5bf1650`

## Dönem Sonu Değerlendirmesi

**Yapay zeka nerede yanıldı?**

1. **Ortamı hesaba katmadı (AI-005):** Broker zaten servis olarak çalışırken README'ye onu ikinci kez
   başlatan bir komut yazdı.
2. **Yapılmamış bir kontrolü yapılmış gibi belgeledi (AI-010):** Bandit'i, repoda çalıştığına dair bir
   iz yokken doğrulama yöntemi olarak yazdı.
3. **Eksik bilgiyle ilerledi (AI-012):** Organizasyon ayarını proje ayarı sandı ve CI'daki ilk SonarQube
   analizi başarısız oldu.
4. **Testleri gerçek kullanımı kapsamadı (AI-001, AI-008, AI-009):** Testler geçtiği hâlde ortam
   değişkeni yolu denenmemişti, ortalamalar hatalı görünüyordu ve panel ağa açıktı.

**Yapay zeka en çok nerede işe yaradı?**

Test yazımında ve kod incelemesinde. Projedeki 143 testin çoğu yapay zekayla yazıldı. Bir oturumda
üretilen kodu başka bir oturumda inceletmek, AI-005 ve AI-010'daki hataları ortaya çıkardı.

**Bir sonraki projede yapay zekayı farklı olarak nasıl kullanırdınız?**

- Günlüğü sonradan derlemek yerine her PR ile birlikte yazardım.
- Küçük commit kuralını ilk oturumdan itibaren verirdim (AI-003).
- Her özelliği, testler geçse bile birleştirmeden önce gerçek ortamda çalıştırırdım (AI-008, AI-009).
