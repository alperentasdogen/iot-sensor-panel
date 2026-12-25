# Kod Kalitesi Analizi

Bu belge, projenin kod kalitesinin hangi araçlarla ölçüldüğünü, ölçüm sonuçlarını ve analiz
sonucunda yapılan iyileştirmeleri anlatır. Ölçümler uygulama kodu üzerinde yapılmıştır;
`tests/` klasörü hariçtir.

## Kullanılan Araçlar

| Araç | Ne ölçer | Nerede çalışır | Başarısızlık koşulu |
|---|---|---|---|
| `ruff check` | Stil (PEP 8), olası hatalar, import sırası, eski sözdizimi, fonksiyon karmaşıklığı | CI, her PR | Herhangi bir kural ihlali |
| `ruff format --check` | Kod biçimi | CI, her PR | Biçimlendirilmemiş dosya |
| `pytest --cov` | Testler ve test kapsamı (satır + dal) | CI, her PR | Başarısız test veya kapsam %80'in altında |
| `bandit` | Kodda güvenlik açığı kalıpları | CI, her PR | Herhangi bir bulgu |
| `pip-audit` | Bağımlılıklarda bilinen açıklar (CVE) | CI, her PR | Açığı olan paket |
| SonarQube Cloud | Bulgular (bug, code smell), güvenlik açıkları ve hotspot'lar, kod tekrarı, kapsam; A–E notları | CI, her PR ve `main` | Quality Gate'in geçmemesi |
| `radon` | Karmaşıklık ve bakım kolaylığı endeksi | Elle, analiz için | – (yalnızca ölçüm) |

## Ölçüm Sonuçları

| Ölçüt | Sonuç |
|---|---|
| Test sayısı | 143 (141 birim/API/dashboard + 2 MQTT entegrasyon) |
| Test kapsamı | %94 (satır + dal), alt sınır %80 |
| Ruff lint ve biçim | Hata yok |
| Bandit | Bulgu yok (4 satır gerekçesiyle `# nosec B311`, bkz. `docs/zorluklar.md` madde 9) |
| pip-audit | Düzeltmesi henüz olmayan 1 açık (Pillow) gerekçesiyle muaf, başka bulgu yok (bkz. `docs/zorluklar.md` madde 13) |
| Ortalama döngüsel karmaşıklık | 2,54 (A); 71 fonksiyon/metot |
| En karmaşık fonksiyon | `render_dashboard`: 10 (B) |
| Bakım kolaylığı endeksi (MI) | Bütün dosyalar A; en düşük `config.py`: 43 |
| Uygulama kodu | 848 satır (boş satır ve yorum hariç) |

### Kavramlar

- **Döngüsel karmaşıklık (cyclomatic complexity, McCabe):** Bir fonksiyonun içinden geçen
  bağımsız yol sayısıdır. Her `if`, `for`, `while`, `except`, `and`/`or` bir yol ekler.
  Değer büyüdükçe fonksiyonu anlamak ve her yolunu test etmek zorlaşır.
  Radon notları: A = 1–5, B = 6–10, C = 11–20, D ve üstü = 21+.
- **Bakım kolaylığı endeksi (Maintainability Index):** Karmaşıklık, satır sayısı ve kodun
  "hacminden" hesaplanan 0–100 arası bir puandır. 20'nin üstü A kabul edilir.
- **Test kapsamı (coverage):** Testler çalışırken kodun hangi satırlarının ve hangi `if`
  dallarının çalıştığını ölçer. Kapsam, test edilmemiş kodu bulmaya yarar. Yüksek olması
  testlerin doğru şeyi kontrol ettiğini tek başına kanıtlamaz.

### Kapsamı düşük kalan yerler

| Dosya | Kapsam | Neden |
|---|---|---|
| `simulator/publisher.py` | %71 | Test edilmeyen kısım `run()` içindeki sonsuz döngü ve Ctrl+C ile kapanma. Tek mesaj gönderen `publish_once` tamamen test edilir. |
| `collector/subscriber.py` | %87 | Benzer şekilde `run()` içindeki `loop_forever` ve kapanma kodu. Mesaj işleme ve doğrulama tamamen test edilir. |

Bu döngüler gerçek bir broker'la entegrasyon testlerinde ve elle çalıştırmada denenmiştir.

## Analiz Sonucu Yapılan İyileştirmeler

### 1. Karmaşık iki fonksiyon bölündü

İlk ölçümde iki fonksiyon C notu aldı:

| Fonksiyon | Önce | Sonra |
|---|---|---|
| `collector/subscriber.py` → `parse_reading` | 14 (C) | 3 (A) |
| `config.py` → `load_settings` | 12 (C) | 7 (B) |
| Ortalama karmaşıklık | 2,65 | 2,54 |

- `parse_reading` tek fonksiyonda JSON'u, cihaz kimliğini, zaman damgasını ve dört ölçümü
  doğruluyordu. Her alanın doğrulaması kendi küçük fonksiyonuna taşındı: `_parse_device_id`,
  `_parse_timestamp`, `_parse_measurement`. `parse_reading` artık yalnızca bunları sırayla
  çağırır ve okunduğunda ne yaptığı bir bakışta görülür.
- `load_settings` içinden cihaz listesini ayrıştırma (`_parse_device_ids`) ve API adresini
  doğrulama (`_parse_api_url`) ayrıldı. Her ayarın doğrulaması, ayarın okunduğu satırın hemen
  altına alındı.
- Davranış değişmedi: hata mesajları aynıdır ve mevcut 141 test değiştirilmeden geçti.
  Yeniden düzenlemeden (refactoring) önce testlerin olması, bunu güvenle yapmayı sağladı.

### 2. Karmaşıklık sınırı kural haline getirildi

`pyproject.toml` içinde Ruff'un `C90` kuralı açıldı ve `max-complexity = 10` verildi.
Karmaşıklığı 10'u geçen yeni bir fonksiyon yazılırsa `ruff check`, dolayısıyla CI başarısız
olur. Ölçüm bir kerelik bir rapor olmaktan çıkıp sürekli uygulanan bir kurala dönüştü.
Bunun için yeni bir bağımlılık gerekmedi, çünkü Ruff zaten kullanılıyordu.

### 3. Entegrasyon testleri CI'da çalışmaya başladı

Önceden CI'da MQTT broker olmadığı için iki entegrasyon testi her zaman atlanıyordu
("skipped"). Yani publisher → broker → subscriber → SQLite zinciri yalnızca geliştiricinin
bilgisayarında test ediliyordu. Artık CI, testlerden önce Mosquitto'yu kurar. Broker
15 saniye içinde açılmazsa job hata verir; böylece testler sessizce atlanamaz.

## SonarQube Cloud

Kod kalitesi, ders rehberinde örnek verilen ölçüm aracı SonarQube Cloud ile de ölçülür.
Analiz CI'da `pysonar` ile çalışır ve pytest'in ürettiği `coverage.xml` dosyasını da alır.
Ayarlar `pyproject.toml` içindeki `[tool.sonar]` bölümündedir.

| Ölçüt | Sonuç |
|---|---|
| Quality Gate | Geçti |
| Bulgular (issues) | 0 |
| Güvenlik bulguları ve hotspot'lar | 0 |
| Kod tekrarı | %0,0 |
| Test kapsamı | %93,6 |
| Güvenilirlik, güvenlik ve bakım kolaylığı notları | A |
| Analiz edilen kod | 890 satır |

SonarQube'un ilk analizi, CI'ın bağımlılıkları kilitlemeden kurmasını iki bulgu olarak
raporladı (`githubactions:S8544`, `githubactions:S8541`). Bütün bağımlılıklar hash'leriyle
kilitlendi ve CI yalnızca hash'i doğrulanmış hazır paketleri kuracak şekilde değiştirildi
(PR #12).

Güncel rapor: https://sonarcloud.io/summary/overall?id=alperentasdogen_iot-sensor-panel

## Yerelde Çalıştırma

Proje klasöründe, sanal ortam açıkken:

```powershell
ruff check .
```
```powershell
ruff format --check .
```
```powershell
pytest --cov=. --cov-report=term
```

Karmaşıklık ve bakım endeksini ayrıntılı görmek için (radon projeye bağımlılık olarak
eklenmedi, yalnızca analizde kullanılır):

```powershell
pip install radon
```
```powershell
radon cc -s -a --exclude "tests/*" .
```
```powershell
radon mi -s --exclude "tests/*" .
```
