# Endüstriyel IoT Sensör İzleme Paneli

[![CI](https://github.com/alperentasdogen/iot-sensor-panel/actions/workflows/ci.yml/badge.svg)](https://github.com/alperentasdogen/iot-sensor-panel/actions/workflows/ci.yml)
[![Quality Gate Status](https://sonarcloud.io/api/project_badges/measure?project=alperentasdogen_iot-sensor-panel&metric=alert_status)](https://sonarcloud.io/summary/overall?id=alperentasdogen_iot-sensor-panel)
[![Coverage](https://sonarcloud.io/api/project_badges/measure?project=alperentasdogen_iot-sensor-panel&metric=coverage)](https://sonarcloud.io/summary/overall?id=alperentasdogen_iot-sensor-panel)
[![Maintainability Rating](https://sonarcloud.io/api/project_badges/measure?project=alperentasdogen_iot-sensor-panel&metric=sqale_rating)](https://sonarcloud.io/summary/overall?id=alperentasdogen_iot-sensor-panel)
[![Security Rating](https://sonarcloud.io/api/project_badges/measure?project=alperentasdogen_iot-sensor-panel&metric=security_rating)](https://sonarcloud.io/summary/overall?id=alperentasdogen_iot-sensor-panel)
[![Reliability Rating](https://sonarcloud.io/api/project_badges/measure?project=alperentasdogen_iot-sensor-panel&metric=reliability_rating)](https://sonarcloud.io/summary/overall?id=alperentasdogen_iot-sensor-panel)

Endüstriyel ortamlardaki sensör verilerini MQTT üzerinden gerçek zamanlı izleyen bir IoT
uygulaması. Sıcaklık, nem, titreşim ve motor akımı ölçümleri simüle edilir, mesaj kuyruğu
(MQTT) üzerinden toplanır, SQLite veritabanına kaydedilir, bir REST API ile sunulur ve canlı bir
panelde gösterilir. Eşik değerleri aşıldığında panel alarm verir.

Proje, dersin proje önerilerindeki **P0016 – IoT Sensör Paneli** fikrine dayanır.

![IoT Sensör Paneli: cihaz kartları, canlı grafikler ve alarm tablosu](docs/images/dashboard.png)

*Panel çalışırken: üç motorun son ölçümleri, eşik çizgili canlı grafikler ve eşiği aşan ölçümlerin
listesi. Simülatör değerleri rastgele ürettiği için alarm sayısı yüksektir.*

## İçindekiler
- [Özellikler](#özellikler)
- [Mimari](#mimari)
- [Kullanılan Teknolojiler](#kullanılan-teknolojiler)
- [Veritabanı](#veritabanı)
- [Kurulum ve Çalıştırma](#kurulum-ve-çalıştırma)
- [Testler](#testler)
- [Kod Kalitesi ve Güvenlik](#kod-kalitesi-ve-güvenlik)
- [Yapay Zeka Kullanımı](#yapay-zeka-kullanımı)
- [Karşılaşılan Zorluklar ve Çözümler](#karşılaşılan-zorluklar-ve-çözümler)
- [Geliştirme Süreci](#geliştirme-süreci)
- [Proje Durumu](#proje-durumu)
- [Belgeler](#belgeler)

## Özellikler
- Birden fazla cihaz için sensör verisi simülasyonu (cihaz listesi ve gönderim aralığı ayarlanabilir)
- MQTT üzerinden gerçek zamanlı veri iletimi (Mosquitto, QoS 1)
- Gelen her mesajın doğrulanması; bozuk veya sahte mesajlar veritabanına girmez
- SQLite veritabanına kalıcı kayıt
- Salt okunur REST API: cihaz listesi, son ölçümler, zaman aralığına göre ölçümler, istatistikler
- Streamlit + Plotly panel: cihaz kartları, canlı grafikler, otomatik yenileme
- Alarm sistemi: panelden canlı değiştirilebilen eşikler ve veri göndermeyi bırakan cihazların tespiti
- Birim, API, dashboard ve uçtan uca MQTT entegrasyon testleri
- Her PR'da çalışan CI: lint, biçim, güvenlik taraması, bağımlılık denetimi, testler ve kapsam

## Mimari

Sistem birbirinden bağımsız çalışan küçük süreçlerden oluşur. Bileşenler birbirini doğrudan
çağırmaz; aralarında yalnızca MQTT mesajları, veritabanı ve HTTP vardır.

```mermaid
flowchart LR
    SIM["Sensör simülatörü<br/>simulator/publisher.py"] -- "MQTT publish<br/>factory/&lt;cihaz&gt;/telemetry" --> BRK[("Mosquitto<br/>MQTT broker")]
    BRK -- "MQTT subscribe<br/>factory/+/telemetry" --> SUB["Subscriber<br/>collector/subscriber.py"]
    SUB -- "doğrula + kaydet" --> DB[("SQLite<br/>data/sensors.db")]
    DB -- "okuma" --> API["REST API<br/>api/app.py"]
    API -- "HTTP / JSON" --> UI["Dashboard<br/>dashboard/app.py"]
```

| Bileşen | Klasör | Sorumluluk |
|---|---|---|
| Ayarlar | `config.py` | `.env` dosyasından ayarları okur ve doğrular |
| Sensör simülatörü ve publisher | `simulator/` | Her cihaz için ölçüm üretir ve MQTT'ye gönderir |
| Subscriber | `collector/` | MQTT mesajlarını dinler, doğrular, veritabanına yazar |
| Depolama | `storage/` | Tablo şeması ve tüm SQL sorguları |
| REST API | `api/` | Ölçümleri HTTP/JSON olarak sunar (FastAPI) |
| Dashboard | `dashboard/` | Grafikler, alarm eşikleri, cihaz durumu (Streamlit) |

**Başlıca tasarım kararları:**
- **MQTT ile gevşek bağlılık:** Sensörler ve panel birbirini tanımaz; yeni cihaz eklemek için kod değişmez.
- **Tek yazar:** Veritabanına yalnızca subscriber yazar; API ve dashboard yalnızca okur.
- **Katmanlar:** SQL yalnızca `storage/` içindedir; API yalnızca HTTP ile, dashboard yalnızca görünümle ilgilenir. Böylece her katman ayrı test edilir.
- **SQL injection'a kapalı sorgular:** SQL metinleri sabittir, kullanıcı girdisi yalnızca parametre olarak gönderilir.
- **Yalnızca yerel erişim:** Broker, API ve dashboard yalnızca `127.0.0.1` adresini dinler.

Veri akışı, mesaj biçimi, API uç noktaları ve bütün tasarım kararları gerekçeleriyle
[`docs/mimari.md`](docs/mimari.md) içindedir.

## Kullanılan Teknolojiler

| Teknoloji | Kullanım amacı |
|---|---|
| Python 3.13 | Bütün bileşenler |
| Mosquitto + paho-mqtt | MQTT broker ve istemci kütüphanesi |
| SQLite | Ölçümlerin kalıcı olarak saklanması |
| FastAPI + Uvicorn | REST API |
| Streamlit + Plotly + pandas | Dashboard ve grafikler |
| httpx | Dashboard'un API'ye istek göndermesi |
| pytest + pytest-cov | Testler ve test kapsamı |
| Ruff | Lint, kod biçimi ve karmaşıklık sınırı |
| Bandit + pip-audit | Kod güvenlik taraması ve bağımlılık açığı denetimi |
| GitHub Actions + Dependabot | CI ve bağımlılık güncellemeleri |
| Claude Code | Yapay zeka destekli geliştirme aracı ([ayrıntılar](#yapay-zeka-kullanımı)) |

## Veritabanı

Veritabanı olarak **SQLite** kullanılır. Ölçümler `data/sensors.db` dosyasındaki `readings`
tablosunda tutulur. Tablo ilk çalıştırmada otomatik oluşturulur.

| Sütun | Tür | Açıklama |
|---|---|---|
| `id` | INTEGER | Otomatik artan anahtar |
| `device_id` | TEXT | Cihaz kimliği, örneğin `MOTOR-001` |
| `timestamp` | TEXT | Ölçüm zamanı (UTC, ISO 8601) |
| `temperature`, `humidity`, `vibration`, `current` | REAL | Ölçüm değerleri |
| `received_at` | TEXT | Subscriber'ın mesajı aldığı zaman |

`(device_id, timestamp)` indeksi, panelin en sık yaptığı "bir cihazın son ölçümleri" sorgusunu
hızlandırır. Veritabanı dosyası `.gitignore` ile repoya eklenmez.

## Kurulum ve Çalıştırma

Gereksinimler:
- [Python 3.13](https://www.python.org/downloads/)
- [Mosquitto](https://mosquitto.org/download/) (Windows için 64-bit kurulum dosyası; kurulumda
  **Service** seçeneği işaretli olmalıdır)

Mosquitto, Windows'ta servis olarak 1883 portunda otomatik çalışır. Servisin durumunu kontrol
etmek için (`Running` görünmelidir):
```powershell
Get-Service mosquitto
```

Projeyi indirip klasörüne girin:
```powershell
git clone https://github.com/alperentasdogen/iot-sensor-panel
```
```powershell
cd iot-sensor-panel
```

Sanal ortamı oluşturup bağımlılıkları kurun. `Set-ExecutionPolicy`, PowerShell'in sanal ortamı
açan betiği çalıştırmasına izin verir ve yalnızca açık olan terminal penceresini etkiler:
```powershell
python -m venv .venv
```
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```
```powershell
.venv\Scripts\Activate.ps1
```
```powershell
pip install -r requirements-dev.txt
```

Ayar dosyasını oluşturun (ayarların açıklamaları dosyanın içindedir):
```powershell
copy .env.example .env
```

Her bileşeni ayrı bir terminalde, proje klasöründen başlatın. Her yeni terminalde önce sanal
ortamı açın (yukarıdaki `Set-ExecutionPolicy` ve `Activate.ps1` komutları):

1. Subscriber (ölçümleri veritabanına yazar):
   ```powershell
   python -m collector.subscriber
   ```
2. Publisher (sensör simülatörü):
   ```powershell
   python -m simulator.publisher
   ```
3. REST API: `http://127.0.0.1:8000`, deneme sayfası `http://127.0.0.1:8000/docs`
   ```powershell
   python -m api.main
   ```
4. Dashboard: `http://127.0.0.1:8501`
   ```powershell
   python -m streamlit run dashboard/app.py
   ```

Projenin aynı anda yalnızca bir kopyası çalıştırılmalıdır. İki kopyanın subscriber ve publisher'ı
aynı MQTT istemci kimliğini kullandığı için broker birini sürekli düşürür.

## Testler

```powershell
pytest
```

| Tür | Dosyalar | Ne test edilir |
|---|---|---|
| Birim | `test_config`, `test_sensor`, `test_publisher`, `test_subscriber`, `test_database`, `test_alarms`, `test_views` | Broker gerektirmez; MQTT istemcisi yerine sahte nesneler kullanılır |
| API | `test_api`, `test_api_client` | Gerçek HTTP istekleri, hata durumları (`422`, `503`) |
| Dashboard | `test_dashboard_app` | Cihaz kartları ve alarmlar, veri göndermeyen cihaz, eşik değişikliği, boş veritabanı, API'ye ulaşılamaması |
| Entegrasyon | `test_mqtt_integration` | Uçtan uca zincir: publisher → Mosquitto → subscriber → SQLite |

Toplam **143 test** vardır. Test kapsamı **%94**'tür (satır + dal); CI kapsam %80'in altına
düşerse başarısız olur. Entegrasyon testleri çalışan bir broker ister; broker yoksa otomatik
atlanır.

## Kod Kalitesi ve Güvenlik

Aşağıdaki kontroller her pull request'te ve `main`'e her push'ta GitHub Actions'ta çalışır.
Biri başarısız olursa CI kırmızı olur.

| Kontrol | Araç | Sonuç |
|---|---|---|
| Lint (PEP 8, olası hatalar, import sırası) | `ruff check` | Hata yok |
| Kod biçimi | `ruff format --check` | Hata yok |
| Kod güvenlik taraması | `bandit` | Bulgu yok |
| Bağımlılık açıkları (CVE) | `pip-audit` | Düzeltmesi henüz olmayan 1 açık incelenip gerekçesiyle muaf tutuldu ([zorluklar, madde 13](docs/zorluklar.md)) |
| Testler ve kapsam | `pytest --cov` | 143 test, kapsam %94 |
| Kalite ölçümü (bulgu, tekrar, güvenlik, kapsam) | SonarQube Cloud | Quality Gate geçti, 0 bulgu, %0 tekrar, notlar A |

SonarQube Cloud analizi CI'da testlerden sonra çalışır ve test kapsamını da alır. Ayrıntılar:
[`docs/kod-kalitesi.md`](docs/kod-kalitesi.md#sonarqube-cloud).

Dependabot, bağımlılıkların ve GitHub Actions'ın yeni sürümleri için haftalık PR açar.

Kontrolleri yerelde çalıştırmak için (sanal ortam açıkken):
```powershell
ruff check .
```
```powershell
bandit -c pyproject.toml -r .
```
```powershell
pip-audit -r requirements-dev.txt
```

Bandit'in simülatördeki `random` kullanımı için verdiği 4 bulgu incelenmiş ve gerekçesiyle kabul
edilmiştir (bkz. [zorluklar, madde 9](docs/zorluklar.md)).

## Yapay Zeka Kullanımı

Bu projede yapay zeka, ürünün içinde bir özellik olarak değil, **geliştirme aracı** olarak
kullanılmıştır. Yaklaşım "vibe coding" değil, **agentic engineering**'dir: yapay zeka kod,
test ve doküman yazar; her çıktı geliştirici tarafından incelenir, testlerle doğrulanır ve
gerektiğinde düzeltilir veya reddedilir. Kararları geliştirici verir.

### Kullanılan araç

| Araç | Model | Nasıl kullanıldı |
|---|---|---|
| Claude Code (Claude masaüstü uygulaması ve claude.ai) | Claude Opus | Proje klasöründe çalışan bir ajan olarak: dosyaları okuma, kod ve test yazma, testleri ve analiz araçlarını çalıştırma, commit hazırlama |

### Nerelerde kullanıldı

| Alan | Yapay zekanın yaptığı | Geliştiricinin yaptığı |
|---|---|---|
| Tasarım ve mimari | Modül yapısını, veritabanı şemasını, MQTT topic düzenini ve mesaj doğrulama kurallarını önerdi | Teknolojileri ve mimariyi seçti, önerileri onayladı veya değiştirdi |
| MQTT (simülatör, publisher, subscriber) | Kodu ve sahte MQTT istemcili birim testlerini yazdı | Mosquitto'yu kurdu, sistemi gerçek broker ile uçtan uca çalıştırdı |
| Veritabanı ve REST API | Depolama katmanını, SQL sorgularını, FastAPI uç noktalarını ve testlerini yazdı | API'yi gerçek veriyle denedi; testlerin göremediği bir hata böyle bulundu (zorluklar, madde 8) |
| Dashboard ve alarmlar | Streamlit sayfasını, grafikleri, alarm eşiklerini ve testlerini yazdı | Paneli tarayıcıda çalıştırıp kontrol etti |
| Testler | Birim, API, dashboard ve entegrasyon testlerini yazdı; kararsızlık için testleri tekrar tekrar çalıştırdı | Test sonuçlarını kontrol etti |
| Güvenlik | Bandit ve pip-audit'i çalıştırdı, bulguları analiz etti, CI adımlarını ve Dependabot'u ekledi | Bulguların kabul gerekçesini onayladı |
| Hata ayıklama | Mosquitto ayarlarını, dinlenen portları ve thread sorunlarını inceledi | Hata çıktılarını paylaştı, düzeltmeleri deneyip doğruladı |
| Dokümantasyon | README'yi ve `docs/` altındaki belgeleri yazdı | İçeriği okudu ve düzeltti |

### Çalışma kuralları

Yapay zekaya oturum başında şu kurallar verildi:

1. Adım adım ilerlemek; her adımı Türkçe açıklamak.
2. Kod yazmadan önce mevcut dosyaları incelemek; önemli kararları gerekçesiyle açıklamak.
3. Her mantıksal değişikliği ayrı bir commit yapmak (Conventional Commits).
4. Commit öncesi `ruff check`, `ruff format --check` ve `pytest` çalıştırmak.
5. `.env` dosyasını asla commit'lememek.

### Çıktılar nasıl doğrulandı
- **Testler:** Yazılan her özellik birim ve entegrasyon testleriyle doğrulandı.
- **Araçlar:** Ruff, Bandit ve pip-audit her PR'da CI'da çalıştı.
- **Gerçek ortamda deneme:** Sistem Mosquitto ile uçtan uca çalıştırıldı. Testlerin göremediği hatalar böyle bulundu.
- **Diff incelemesi:** Her commit'ten önce değişiklik okundu.

### Yapay zeka çıktısının düzeltildiği örnekler
- Yapay zekanın README'ye yazdığı `mosquitto -p 1883` komutu, broker zaten servis olarak çalıştığı için hata veriyordu. Hata, repo ayrı bir yapay zeka oturumunda yeniden incelettirilince bulundu ve düzeltildi.
- Planda broker'a parola eklemek vardı. Geliştirici gerek olmadığına karar verdi ve bu adım çıkarıldı. Önce broker'ın yalnızca yerel makineyi dinlediği doğrulandı.
- İlk çalışmada subscriber tek büyük commit olarak eklendi. Geliştirici her mantıksal değişikliğin ayrı commit olmasını kural haline getirdi.
- Yapay zekanın yazdığı test dosyaları birkaç kez biçim kontrolünden geçemedi ve commit'ten önce düzeltildi.

Ayrıntılar ve ilgili commit'ler için [`docs/ai-kullanim.md`](docs/ai-kullanim.md) belgesine bakın.

## Karşılaşılan Zorluklar ve Çözümler

| # | Zorluk | Çözüm |
|---|---|---|
| 1 | README'deki komut, zaten çalışan broker'ı ikinci kez başlatmaya çalışıyordu | Komut kaldırıldı, yerine servis durumunu gösteren komut eklendi |
| 2 | Aynı MQTT istemci kimliğiyle bağlanan istemciler birbirini düşürüyordu | İstemci kimliği parametre yapıldı; testler benzersiz kimlik kullanır |
| 3 | SQLite bağlantısı başka bir thread'den kullanılamıyordu | Bağlantı, subscriber'ın çalıştığı thread'de açıldı |
| 4 | Entegrasyon testi gerçek ortamı etkileyebilir ve rastgele başarısız olabilirdi | Her test kendi topic'ini ve geçici veritabanını kullanır; sabit bekleme yerine koşul kontrolü yapılır |
| 5 | Geçersiz veya sahte mesajlar veritabanına girebilirdi (`NaN`, `true` gibi değerler dahil) | Mesajlar kaydedilmeden önce alan alan doğrulanır |
| 6 | Broker'a parola gerekip gerekmediği | Broker'ın yalnızca yerel makineyi dinlediği doğrulandı; kod parolaya hazır bırakıldı |
| 7 | FastAPI'nin farklı thread'leri ile SQLite bağlantısı | Her istek kendi bağlantısını açar ve kapatır |
| 8 | İstatistik ortalamalarında kayan nokta gürültüsü (yalnızca gerçek veriyle görüldü) | Ortalamalar SQL'de iki ondalığa yuvarlandı |
| 9 | Bandit'in simülatördeki `random` kullanımını açık olarak işaretlemesi | Bulgular incelendi; güvenlik amaçlı olmadığı için gerekçesiyle işaretlendi |
| 10 | CI'da broker olmadığı için entegrasyon testleri hiç çalışmıyordu; iki fonksiyon fazla karmaşıktı | CI'a Mosquitto eklendi; fonksiyonlar bölündü, karmaşıklık sınırı 10 yapıldı |
| 11 | Temiz kurulum testinde dashboard'un ağdaki bütün arayüzleri dinlediği görüldü | Streamlit `127.0.0.1` adresine sınırlandı |
| 12 | Dependabot PR'larının çakışmaları çözülürken `requirements.in` bozuldu | Dosya kilit dosyalarındaki sürümlerle yeniden yazıldı; sonraki çakışmalar için `@dependabot recreate` kullanılır |
| 13 | Pillow'da düzeltmesi henüz olmayan bir açık CI'ı durdurdu | Projeyi etkilemediği incelendi; yalnızca bu açık gerekçesiyle muaf tutuldu |

Her zorluğun nedeni, incelemesi ve ilgili commit'i [`docs/zorluklar.md`](docs/zorluklar.md) içindedir.

## Geliştirme Süreci

- Proje GitHub üzerinde geliştirildi. Her özellik ayrı bir dalda yapılıp pull request ile `main`'e birleştirildi.
- Commit mesajları [Conventional Commits](https://www.conventionalcommits.org/) biçimindedir (`feat:`, `fix:`, `test:`, `docs:`, `ci:`, `chore:`).
- Her PR'da CI çalışır; PR'lar CI başarılı olduktan sonra birleştirildi.

| PR | Dal | İçerik |
|---|---|---|
| #1 | `feature/mqtt-integration` | Ayar modülü, MQTT publisher ve subscriber, SQLite kaydı, araç yapılandırması |
| #2 | `feature/mqtt-security` | İstemci kimliği düzeltmesi, entegrasyon testleri, CI, mimari, zorluklar ve yapay zeka belgeleri |
| #3 | `feature/api` | REST API ve sorgular |
| #4 | `feature/dashboard` | Streamlit dashboard, canlı grafikler ve alarmlar |
| #5 | `chore/security` | Bandit, pip-audit ve Dependabot |
| #11 | `claude/admiring-fermat-cvi6c4` | Karmaşıklığın azaltılması, CI'da MQTT entegrasyon testleri, kod kalitesi raporu |
| #12 | `chore/sonarcloud` | Hash'li bağımlılık kilidi ve SonarQube Cloud analizi |
| #13 | `docs/sonar-badges` | SonarQube rozetleri ve sonuçları |
| #14 | `chore/release-1.0.0` | Temiz kurulum testi, dashboard'un yerel erişime sınırlanması, ekran görüntüsü, v1.0.0 |
| #15 | `fix/requirements-in` | `requirements.in` düzeltmesi, Pillow açığının değerlendirilmesi |

#6–#10 ve #16–#19 numaralı PR'ları Dependabot açmıştır (paket sürüm güncellemeleri).

## Proje Durumu

Güncel sürüm: **v1.0.0**. Planlanan bütün modüller tamamlandı.

| Modül | Durum | Ayrıntı |
|---|---|---|
| MQTT haberleşmesi | Tamamlandı | `simulator/`, `collector/` |
| Veritabanı ve REST API | Tamamlandı | `storage/`, `api/` |
| Gerçek zamanlı dashboard | Tamamlandı | `dashboard/` |
| Alarm sistemi | Tamamlandı | `dashboard/alarms.py` |
| Entegrasyon testleri | Tamamlandı | `tests/test_mqtt_integration.py`, CI'da gerçek Mosquitto ile |
| Güvenlik kontrolleri | Tamamlandı | Bandit, pip-audit, Dependabot |
| Kod kalitesi analizi | Tamamlandı | [`docs/kod-kalitesi.md`](docs/kod-kalitesi.md) |
| SonarQube Cloud | Tamamlandı | [Rapor](https://sonarcloud.io/summary/overall?id=alperentasdogen_iot-sensor-panel) |

## Belgeler
- [`docs/mimari.md`](docs/mimari.md): bileşenler, veri akışı, mesaj biçimi, API, veritabanı şeması ve tasarım kararları
- [`docs/kod-kalitesi.md`](docs/kod-kalitesi.md): kalite ölçümleri ve yapılan iyileştirmeler
- [`docs/zorluklar.md`](docs/zorluklar.md): karşılaşılan sorunlar, nedenleri ve çözümleri
- [`docs/ai-kullanim.md`](docs/ai-kullanim.md): yapay zekanın nasıl kullanıldığı ve çıktıların nasıl doğrulandığı
- [`docs/ai-usage-log.md`](docs/ai-usage-log.md): yapay zeka kullanım günlüğü; kabul ve ret kararları, yapay zekanın yanıldığı yerler
