# Endüstriyel IoT Sensör İzleme Paneli

## Proje Hakkında
Bu proje, endüstriyel ortamlardaki sensör verilerinin MQTT protokolü üzerinden gerçek zamanlı izlenmesini amaçlayan bir IoT uygulamasıdır.

## Projenin Amacı
Sıcaklık, nem, titreşim ve motor akımı gibi sensör verilerini simüle ederek merkezi bir kontrol panelinde görüntülemek, geçmiş ölçümleri kaydetmek ve belirlenen eşik değerleri aşıldığında alarm oluşturmaktır.

## Kullanılan Teknolojiler
- Python 3.13
- MQTT / Mosquitto
- FastAPI
- SQLite
- Streamlit
- Plotly
- Pytest
- Git ve GitHub

## Özellikler
- Python ile sensör verisi simülasyonu
- MQTT üzerinden gerçek zamanlı veri iletimi
- Canlı sensör grafikleri
- SQLite veritabanına veri kaydı
- Alarm ve eşik değeri kontrolü
- Geçmiş sensör verilerinin görüntülenmesi

## Tamamlanan Çalışmalar
- Python geliştirme ortamı oluşturuldu.
- Gerekli Python paketleri yüklendi.
- Sensör simülatörü geliştirildi (cihaz kimliği ayarlanabilir).
- `.env` tabanlı, doğrulamalı ayar modülü eklendi (`config.py`).
- Birden fazla cihaz için MQTT publisher geliştirildi (`simulator/publisher.py`).
- MQTT subscriber geliştirildi: `factory/+/telemetry` dinlenir, gelen mesajlar doğrulanır ve SQLite'a kaydedilir (`collector/subscriber.py`, `storage/database.py`).
- Salt okunur REST API geliştirildi: `/health`, `/devices`, `/readings/latest`, `/readings`, `/stats` (`api/`).
- Streamlit + Plotly dashboard geliştirildi: cihaz kartları, canlı grafikler, otomatik yenileme, ayarlanabilir alarm eşikleri ve veri göndermeyi bırakan cihazların tespiti (`dashboard/`).
- 143 otomatik test yazıldı (birim, API, dashboard ve MQTT entegrasyon testleri); GitHub Actions her PR'da lint, format ve testleri çalıştırır. CI, Mosquitto'yu kurduğu için entegrasyon testleri de CI'da çalışır.
- Güvenlik kontrolleri eklendi: Bandit (kod taraması) ve pip-audit (bağımlılık açıkları) her PR'da CI'da çalışır; Dependabot bağımlılık güncellemeleri için haftalık PR açar.
- Kod kalitesi analizi yapıldı: test kapsamı %94, ortalama karmaşıklık 2,54 (A). Karmaşıklığı yüksek iki fonksiyon bölündü; karmaşıklığı 10'u geçen fonksiyon artık CI'da hata verir (`docs/kod-kalitesi.md`).
- Mimari, karşılaşılan zorluklar, kod kalitesi ve yapay zeka kullanımı `docs/` klasöründe belgelendi.

## Çalıştırma
Mosquitto, Windows kurulumunda servis olarak 1883 portunda otomatik çalışır; ayrıca başlatılmasına gerek yoktur. Servisin durumunu kontrol etmek için:
```powershell
Get-Service mosquitto
```
Ayar dosyasını oluşturun:
```powershell
copy .env.example .env
```
Ardından subscriber ve publisher'ı iki ayrı terminalde çalıştırın:
```powershell
python -m collector.subscriber
```
```powershell
python -m simulator.publisher
```
Ölçümler varsayılan olarak `data/sensors.db` dosyasına yazılır (`DATABASE_PATH` ile değiştirilebilir).

REST API'yi üçüncü bir terminalde başlatın:
```powershell
python -m api.main
```
API yalnızca bu bilgisayardan erişilebilir: `http://127.0.0.1:8000`. Etkileşimli belge ve deneme sayfası: `http://127.0.0.1:8000/docs`. Endpoint'lerin listesi `docs/mimari.md` içindedir.

Dashboard'u dördüncü bir terminalde, proje klasöründen başlatın:
```powershell
python -m streamlit run dashboard/app.py
```
Panel `http://localhost:8501` adresinde açılır. Veriler API üzerinden okunur; API'nin adresi `.env` içindeki `API_URL` ile değiştirilebilir.

## Güvenlik Kontrolleri
CI'da da çalışan kontrolleri yerelde çalıştırmak için (proje klasöründe, sanal ortam açıkken):
```powershell
bandit -c pyproject.toml -r .
```
```powershell
pip-audit -r requirements-dev.txt
```
Bandit ayarları `pyproject.toml` içindeki `[tool.bandit]` bölümündedir. Bilerek kabul edilen bulgular ve gerekçeleri `docs/zorluklar.md` içinde yazılıdır.

## Yapay Zeka Kullanımı
Projenin geliştirilmesinde Claude'dan yazılım mimarisi, Python kodları, hata ayıklama ve test geliştirme konularında destek alınmaktadır.

AI tarafından önerilen kodlar çalıştırılarak test edilmektedir.

## Proje Durumu
Planlanan bütün modüller tamamlandı.

| Modül | Durum | Ayrıntı |
|---|---|---|
| 1. MQTT haberleşmesi | Tamamlandı | `simulator/`, `collector/` |
| 2. Veritabanı ve API | Tamamlandı | `storage/`, `api/` |
| 3. Gerçek zamanlı dashboard | Tamamlandı | `dashboard/` |
| 4. Alarm sistemi | Tamamlandı | `dashboard/alarms.py` |
| 5. Entegrasyon testleri | Tamamlandı | `tests/test_mqtt_integration.py`, CI'da gerçek Mosquitto ile |
| 6. Kod kalitesi analizi | Tamamlandı | `docs/kod-kalitesi.md` |

## Belgeler
- `docs/mimari.md`: bileşenler, veri akışı, API, veritabanı şeması ve tasarım kararları
- `docs/kod-kalitesi.md`: kalite ölçümleri ve yapılan iyileştirmeler
- `docs/zorluklar.md`: karşılaşılan sorunlar ve çözümleri
- `docs/ai-kullanim.md`: yapay zekanın nasıl kullanıldığı ve çıktıların nasıl doğrulandığı
