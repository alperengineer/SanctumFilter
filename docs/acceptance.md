# SanctumFilter kabul ve doğrulama kaydı

## 12 Aralık 2026 — Kadrajdan çıkmadan görünmezlik

Ubuntu 26.04.1 LTS, Python 3.14.4, MediaPipe 1.2.3. Komutlar proje içindeki
`.venv` ile çalıştırıldı.

| Kabul maddesi | Sonuç | Kanıt ve sınır |
| --- | --- | --- |
| Kişi modeli | GEÇTİ | `python scripts/download_model.py --selfie` resmi float16/1 dosyasını indirip doğruladı. İkinci çağrı yerel kopyayı doğruladı. |
| Canlı arka plan | GEÇTİ | `tests/test_scene.py` kapalı bölge tahminini, yana geçince gerçek desen öğrenimini, dışarıdaki hareketi, el ve kıyafet maskesini, takip kaybını ve sıfırlamayı sınadı. |
| Şıklatma ve PyQt5 | GEÇTİ | Sahte kamera ve el noktalarıyla boş kadraj almadan iki şıklatma, offscreen arayüzde I, V, ayar kaydı ve kapatma denendi. |
| İki gerçek model | GEÇTİ | [Google örnek fotoğrafı](https://storage.googleapis.com/mediapipe-assets/woman_hands.jpg) 640×960 boyutunda aynalı ve düz olarak CPU üzerinde Processor ile tekrar işlendi. İlk denemede aynalanmış görüntüde kıyafet maskesi eksik kaldı. Maskedeki boşluklar kapatıldıktan sonra her iki yönde de V ile kaybolurken iki el izlenmeye devam etti. Koyu arka planın üst 20 satırı değişmedi. Doğal filtre ve kapalı efektlerle dönüşte tüm pikseller kaynakla aynıydı. |
| Otomatik testler | GEÇTİ | `SANCTUM_GPU_TESTS=1 python scripts/run_tests.py -q --tb=short` ile 128 test geçti. `python -m sanctum_filter --demo-snap --invisible --headless --max-frames 180 --width 640 --height 360` tamamlandı. Demo kişi modeli kullanmaz. |
| Canlı kamera | ORTAM NEDENİYLE DOĞRULANAMADI | Kamera açılmadı. Sabit kamerada I ile modu açıp B kullanmadan iki şıklatma, saç ve el kenarları, gölgeler ve arkadaki hareketli nesneler elle sınanmalı. |

## 12 Aralık 2026 — Şıklat ve kaybol

Ubuntu 26.04.1 LTS, Python 3.14.4. Bu bölümdeki denemelerde kamera açılmadı.

| Kabul maddesi | Sonuç | Kanıt ve sınır |
| --- | --- | --- |
| Şıklatma | GEÇTİ | `tests/test_snap.py` sentetik noktalarda temas, hızlı ayrılma, yavaş bırakma, el kaybı, kimlik değişimi ve işaret parmağıyla pinch ayrımını sınadı. |
| Tam kaybolma ve dönüş | GEÇTİ | Sahte kaynakta gizli kare boş arka planla birebir aynı kaldı. El noktaları ve portal gizlendi. İkinci şıklatmayla canlı kareye dönüldü. R komutu ve boyut değişimi arka planı temizledi. |
| Arayüz | GEÇTİ | `tests/test_ui.py` geçici ayarlarla offscreen ortamında B, V, geri dönüş düğmesi, R, durdurma ve demo seçimini sınadı. |
| Demo | GEÇTİ | `python -m sanctum_filter --demo-snap --headless --max-frames 180` 1080p'de, ayrıca 720p'de `--reduced-motion` ve `--no-effects` ile tamamlandı. [Önizleme](kaybolma.webp) yalnız sentetik kareler içerir. |
| Testler | GEÇTİ | `SANCTUM_GPU_TESTS=1 python scripts/run_tests.py -q` ile 122 test geçti. |
| Gerçek parmak şıklatması | ORTAM NEDENİYLE DOĞRULANAMADI | Canlı kamerada hareket bulanıklığı, elin yönü ve algılama hızının etkisi denenmedi. Sabit kamera ve boş kadrajla B, iki şıklatma, V ve R elle kontrol edilmeli. |

## 12 Aralık 2026 — Kore kalbi ve portal geçişleri

Ubuntu 26.04.1 LTS x86_64 ve proje ortamındaki Python 3.14.4 kullanıldı.
Aşağıdaki denemeler kamera açmadan yapıldı.

| Kabul maddesi | Sonuç | Kanıt ve sınır |
| --- | --- | --- |
| Tek el, çapraz uçlar ve iki ele dönüş | GEÇTİ | `tests/test_heart.py` sentetik noktalarda dönüşü, aynalamayı, kararlılığı, yanlış pozları, kimlik değişimini, el kaybını ve pinch'e dönüşü sınadı. |
| Kalp animasyonu | GEÇTİ | Aşamalı çizim, sabit görünüm, maske dışı pikseller, sınırlar ve sıfırlama test edildi. [Demo karesi](kore-kalbi.png) görsel olarak incelendi. |
| PyQt5 ve CLI | GEÇTİ | Offscreen pencerede Kalp demosu, K, ayar kaydı ve kapanış test edildi. `python -m sanctum_filter --demo-heart --headless --max-frames 60` 720p'de tamamlandı. |
| Test ve bağımlılıklar | GEÇTİ | `SANCTUM_GPU_TESTS=1 python scripts/run_tests.py -q` donanım erişimiyle 109 test geçti. Kısıtlı ortamda OpenCL aygıtı görünmedi. `ruff check src scripts tests`, `ruff format --check src scripts tests` ve `python -m pip check` başarılı. |
| El yönü | GEÇTİ | CPU Hand Landmarker ile [el sırtı](https://storage.googleapis.com/mediapipe-assets/right_hands.jpg) ve [avuç içi](https://storage.googleapis.com/mediapipe-assets/woman_hands.jpg) örneklerinde yön işareti kontrol edildi. [Finger heart 2024](https://commons.wikimedia.org/wiki/File:Finger_heart_2024.jpg) ve [Jari Ati](https://commons.wikimedia.org/wiki/File:Jari_Ati.jpg) fotoğraflarında kalp tetiklenmedi. Her fotoğraf 600 piksel yükseklikte, düz ve aynalanmış olarak denendi. |
| Geniş X biçiminde Kore kalbi | GEÇTİ | [Gerçek el fotoğrafı](https://www.brandmall.in/cdn/shop/collections/pexels-kevin-malik-9017747.jpg?v=1753100523) ile CPU Hand Landmarker ve Processor denendi. 480, 720 ve 1080 piksel yükseklikte, aynalı ve düz, özgün ve 16:9'a kenar eklenmiş kadrajlarda 12 deneme yapıldı. Her birinde aynı fotoğraf 30 FPS zaman adımıyla 22 kez işlendi. İlk dört kareden sonra kalp açıldı ve kalan 18 karede açık kaldı. Önceki algılayıcı aynı fotoğrafın özgün kadrajıyla altı denemenin hiçbirinde açılmadı. |
| Canlı Kore kalbi | ORTAM NEDENİYLE DOĞRULANAMADI | Bu sonuçlar tek bir sabit poz içindir. Canlı kullanıcı pozu ve kamera denenmedi. [Daha eğik örnekte](https://cadenaser.com/ser/2020/07/14/gente/1594718308_775092.html) bazı kadrajlarda model el bulamadı veya yön kararsız kaldı. |
| Portal geçişleri | GEÇTİ | `tests/test_effects.py` uçlardan ilerleme, tek patlama, zıt dönüş, dışa dağılma, 150 ms sonunda temizlik, kısa kayıp ve demo döngüsünü sınadı. `python -m sanctum_filter --demo --headless --max-frames 180` geçti. [Hareketli önizleme](portal.webp) yüksek kaliteli sentetik demodan üretildi. |
| CPU demo ölçümü | GEÇTİ | `python scripts/benchmark.py` 720p, 100 kare, ilk 10 kare ısınma. Efekt süresi kapalıyken 0,055 ms, düşük kalitede 4,552 ms, orta kalitede 7,851 ms ve yüksek kalitede 9,958 ms oldu. En fazla 23, 61 ve 112 canlı parçacık görüldü. Bu ölçüm el takibini içermez. |

Manuel kontrolde avuç içiniz size dönükken sağ ve sol elinizi sırayla deneyin.
Kalp açıkken avucunuzu kameraya çevirip efektin kaybolduğunu kontrol edin.
Aynalamayı değiştirip aynı adımları tekrarlayın. Kalbin parmakları izlemesini,
bırakınca kaybolmasını ve iki elde portal ile pinch'in çalışmasını kontrol edin.

## Önceki Fedora doğrulaması

Tarih: **17 Kasım 2026**. Geliştirme ortamı gerçek Fedora Linux 45 Workstation,
x86_64, kernel 7.3.3-300.fc45, glibc 2.44; oturum Wayland, DISPLAY=:0.
Sistem Python 3.15.2 değiştirilmedi. Proje `.venv`: CPython 3.12.16.
Başlangıçta yalnız AGENTS.md vardı; kullanıcı dosyası değiştirilmedi.
Referans MP4 mevcut değildi; AGENTS.md tarifi uygulandı.
`/dev/video*` aygıtı bulunmadı.

## Kabul matrisi

Bir maddede gerçek cihaz/F5 doğrulaması eksikse, geçen otomatik alt kontroller
olsa bile tam kabul sonucu ORTAM NEDENİYLE DOĞRULANAMADI olarak işaretlendi.

| Kabul maddesi | Sonuç | Kanıt ve sınır |
| --- | --- | --- |
| Kimlik | GEÇTİ | SanctumFilter pencere/CLI/F5 adı; sanctum_filter paketi; sanctum-filter dağıtımı; gerçek pencere smoke |
| Kurulum | GEÇTİ | Temiz .venv, normal pip bağımlılık çözümü, requirements.lock.txt; pip check: No broken requirements found; tek OpenCV dağıtımı |
| Başlatma | ORTAM NEDENİYLE DOĞRULANAMADI | Modül/entrypoint/gerçek PyQt5 penceresi çalıştı; launch.json aynı modülü seçiyor. IDE içinden F5 tuşu manuel denenmedi |
| Takip | ORTAM NEDENİYLE DOĞRULANAMADI | Kimlik, yumuşatma, el kaybı/maskenin kalkması fake detector ile geçti. Gerçek model 8 sentetik video karesinde çalıştı. Fiziksel iki el/kamera yok |
| Filtre | ORTAM NEDENİYLE DOĞRULANAMADI | Dört filtre, maske, pinch/histerezis/cooldown ve eşzamanlı pinch testleri geçti; fiziksel pinch denenmedi |
| Portal | GEÇTİ | Demo, ROI bileştirme, altın kenar, iki yönlü kesik yollar, glow, parçacıklar; sabit seed ve yaşam döngüsü testleri; sentetik önizleme görsel olarak incelendi |
| Kontroller | GEÇTİ | PyQt5 kalite/yoğunluk/hız/efekt/hareket azaltma; demo kalite/filtre değişimi; ayar ve efekt testleri |
| Arayüz | GEÇTİ | Aspect-ratio önizleme, kaydırılabilir panel, tek kare yuvası, GUI thread sunumu; gerçek Wayland ve xcb demo penceresi |
| Yaşam döngüsü | ORTAM NEDENİYLE DOĞRULANAMADI | Demo/fake kaynakta Başlat/Durdur/yeniden başlat/aktifken kapatma geçti; worker kaynak sahipliği testi geçti. Fiziksel kamera sürücüsü/kopma denenmedi |
| Demo | GEÇTİ | Model/kamera oluşturmadan GUI ve 60 kare sonlu headless; görünür “Demo — el takibi kullanılmıyor” etiketi |
| Hatalar | GEÇTİ | Eksik/bozuk model, boş video seçimi, EOF/okuma hatası ve kapanış testleri; gerçek eksik model/kamera ve sandbox display hatası anlaşılır mesaj. Fiziksel izin/meşgul hata yolları yalnız fake |
| Performans | GEÇTİ | Aynı 1280×720 akışta açık/kapalı ölçüm docs/benchmark.json; tek kare sunum yuvası, süreç kanalında en fazla 2 kare, sınırlı parçacıklar. Gerçek kamera FPS garantisi yok |
| Test | GEÇTİ | 41 pytest testi; ruff lint/format, CLI/import, sonlu demo, gerçek modelle sonlu video; komutlar aşağıda |
| Fedora | GEÇTİ | Fedora 45 üzerinde gerçek Wayland ve xcb/XWayland smoke başarılı. Bu, ayrı bir yerel X11 oturumu testi değildir |

## Komutlar ve sonuçlar

```bash
.venv/bin/python --version
# Python 3.12.16
.venv/bin/python -m pip check
# No broken requirements found.
.venv/bin/ruff check src scripts tests
# All checks passed!
.venv/bin/ruff format --check src scripts tests
# 30 files already formatted
.venv/bin/python scripts/run_tests.py -q
# 41 passed
.venv/bin/python -m sanctum_filter --help
# Tüm gerekli CLI seçenekleri listelendi, çıkış 0
.venv/bin/python -m sanctum_filter --demo --headless --max-frames 60 --quality low
# 60 kare, çıkış 0; yaklaşık 1.67 s (ölçüm donanım/yüke bağlı)
.venv/bin/python scripts/download_model.py
# Mevcut resmi float16/1 modelinin SHA-256 doğrulaması başarılı
.venv/bin/python -m sanctum_filter --headless --model /tmp/sanctum-missing.task --max-frames 1
# Çıkış 1, model yolu/kurulum komutu içeren açıklayıcı hata
QT_QPA_PLATFORM=offscreen .venv/bin/python scripts/smoke_gui.py
# start, render, stop, restart, close; hata yok
QT_QPA_PLATFORM=wayland .venv/bin/python scripts/smoke_gui.py
# Gerçek masaüstünde, sandbox dışında: start, render, stop, restart, close; hata yok
QT_QPA_PLATFORM=xcb .venv/bin/python scripts/smoke_gui.py
# Gerçek XWayland üzerinde, sandbox dışında: aynı adımlar, hata yok
.venv/bin/python scripts/benchmark.py
# docs/benchmark.json'daki 100 karelik açık/kapalı, 3 kalite ölçümü
```

Kamera aygıtı görünmediğinden gerçek modelle çalışma için OpenCV VideoWriter/MJPG
ile `/tmp/sanctum-synthetic.avi` (320×240, 8 kare) üretildi, ardından:

```bash
.venv/bin/python -m sanctum_filter --input /tmp/sanctum-synthetic.avi --headless --max-frames 20
```

8 kare işlendi, çıkış 0, backend FFMPEG; MediaPipe Tasks VIDEO, CPU/XNNPACK gerçekten
çalıştı ve kapandı. Yaklaşık 0.99 s toplam, 29.0 ms/kare okuma+algılama ölçüldü
(ilk kaynak kurulum süresi ortalamaya dahil değildir). Sentetik video el içermez;
bu ölçüm el algılama doğruluğunu doğrulamaz. Dosya geçici test girdisidir, projeye
kamera kaydı eklenmedi. RGB sırası ve kesin artan zaman damgaları ayrıca sahte
landmarker ile test edilir.

## Performans

İlk 10 ısınma karesi hariç, 100 karelik 720p demo ölçümü:

| Efekt / kalite | Filtre ms | Efekt ms | En fazla gözlenen parçacık |
| --- | --- | --- | --- |
| Kapalı | 9.115 | 0.029 | 0 |
| Açık / low | 9.149 | 17.995 | 11 |
| Açık / medium | 9.254 | 23.250 | 35 |
| Açık / high | 9.282 | 27.130 | 73 |

Tam sonuç ve ortam `benchmark.json` içindedir. Sentetik görüntü hazırlama yaklaşık
0.4–0.6 ms; **gerçek algılama değildir**. Parçacık sert sınırları low=80,
medium=180, high=320; otomatik testte üst sınır ayrıca kontrol edilir. GUI QImage
hazırlama süresi debug durumunda ayrı gösterilir; tam ekran compositor gecikmesi
ve fiziksel kamera gecikmesi ölçülmedi. 30 FPS talebi garanti değildir.

## Ortam kısıtları ve gözlenen uyarılar

- Sandbox içinde ağ ve grafik oturumu erişimi engellendi. Paket/model indirme ve
  gerçek display smoke işlemleri kullanıcı izniyle sandbox dışında yapıldı.
- Qt platform eklentileri mevcuttu. İlk sandbox içi Wayland/xcb denemeleri display
  bağlantısı nedeniyle başarısız oldu; eksik paket diye raporlanmadı. Gerçek erişimde
  iki smoke testi de geçti. Wayland'da QSocketNotifier uyarısı gözlendi, işlevi engellemedi.
- Model ilk import'unda sandbox'ın salt okunur kullanıcı matplotlib dizini için
  geçici cache uyarısı alındı; model çalıştı. Testler izole MPLCONFIGDIR kullanır.
- `.venv` normal bağımlılıklarla kuruldu; ikinci bir OpenCV veya Qt binding kurulmadı.
- Fedora Python 3.12 `dnf` yolu resmi katalogdan kontrol edildi; sistem paket kurma
  işlemi yapılmadı. Geliştirme Python'u proje içindeki bağımsız CPython dağıtımıdır.
- Gerçek kameranın izin, meşgul, kopma ve yeniden başlatma senaryoları test edilemedi.
- VS Code F5, fiziksel Q/Esc ve pencere kapatma kullanıcı etkileşimiyle denenmedi;
  otomatik QWidget/Qt yaşam döngüsü ve metin alanı kısayol testi geçti.

## Kullanıcının cihazında manuel kontrol

Aşağıdaki maddelerin hepsi **ORTAM NEDENİYLE DOĞRULANAMADI**:

- İki elin 4/8 noktalarıyla portal; açılma, dönüş, yaklaşma ve el çaprazlama.
- Aynalama altında fiziksel el kimliği/handedness davranışı.
- Tek el kaybında doğal güncel görüntüye anında dönüş; dekorasyonun ≤150 ms sönmesi.
- Dört filtre ve tutulan/eşzamanlı pinch'te tek geçiş, bırakıp tekrar tetikleme.
- Kamera meşgul/izin/kopma; Durdur sonrası aynı aygıtı yeniden açma.
- Q, Esc, pencere kapatma ve Ctrl+C ile fiziksel kamera kaynağının bırakılması.
- VS Code F5 ile açma ve ikinci kez çalıştırma.

Fedora genel belge sitesi doğrulama isteği Anubis erişim engeline takıldı; resmi paket kataloğu erişilebildi.

Son ek kontrol: sentetik video `--max-frames 20` ile 8 karede EOF üzerinden çıkış 0 verdi. Gerçek model algılamasından sonra da PyQt5 ve sanctum_filter.ui modülleri yüklenmemişti. Eksik `/dev/video0` için gerçek süreçten “Kamera bulunamadı” mesajı ve çıkış 1 doğrulandı.

## Ek filtre güncellemesi

Kullanıcı isteğiyle blur, pixelate, sepia, negative, edges, sketch, cartoon,
sharpen, emboss ve rainbow eklendi; toplam 14 filtre. GUI Türkçe açıklaması,
CLI, QSettings ve pinch/Space sırası ortak katalogdan besleniyor.
`python scripts/run_tests.py -q`: **68 GEÇTİ**. Ruff lint/format: **GEÇTİ**.
`python -m sanctum_filter --demo --filter blur --headless --max-frames 10 --width 320 --height 180`:
10 kare, çıkış 0, **GEÇTİ**. Tüm filtrelerde maske dışı piksel korunması ve 1×1
kare uyumluluğu test edildi. Bu güncellemede fiziksel kamera doğrulaması yapılmadı.

## 1080p / GPU / gecikme güncellemesi — 17 Kasım 2026

Donanım doğrulaması sandbox dışında yapıldı: NVIDIA GeForce RTX 3050 Ti Laptop GPU,
4 GB, NVIDIA sürücüsü 620.70.06; OpenCL aygıtı NVIDIA GPU olarak seçildi.
Sandbox içindeki ilk nvidia-smi hatası sürücü arızası değil aygıt erişim kısıtıydı.

| Kontrol | Sonuç | Kanıt |
| --- | --- | --- |
| NVIDIA OpenCL filtreleri | GEÇTİ | Gerçek GPU maskeli CPU karşılaştırmaları ve glow testi; model/kamera gerektirmeyen sentetik girdiler |
| GPU belleği / kapanış | GEÇTİ | En fazla 3 tampon şekli; close sonrası havuz boş; worker yaşam döngüsü |
| CPU / GPU görünür seçimi | GEÇTİ | GUI çözünürlük + processing_backend + tracking_backend; QSettings; CLI seçenekleri |
| 1080p sentetik işlem | GEÇTİ | scripts/benchmark_gpu.py; aktarım dahil ölçüm docs/benchmark-gpu.json |
| Gerçek Wayland GPU GUI | GEÇTİ | scripts/smoke_gui.py, start/render/stop/restart/close; hata yok |
| CPU takip + GPU işleme kaynak akışı | GEÇTİ | Sentetik video 8 kare, FFMPEG EOF, çıkış 0; el içermediği için doğruluk testi sayılmaz |
| MediaPipe GPU el takibi | KALDI | GPU model açılışı başarılı ve RTX/Vulkan seçildi; ilk detect_for_video çağrısında Failed to create custom tensor buffer. NVIDIA PRIME ile de aynı hata. Varsayılan/öneri cpu |
| DroidCam sanal sürücü 1080p | GEÇTİ | /sys/module/v4l2loopback_dc/parameters/width=1920, height=1080 |
| Telefonda gerçek 1080p aktarım | ORTAM NEDENİYLE DOĞRULANAMADI | İlk probe_camera.py denemesinde 5 s kare okuma zaman aşımı; telefon USB akışı yeniden başlatılmayı bekliyor. Sürücü boyutu doğal telefon çözünürlüğünü kanıtlamaz |
| Pinch görsel yumuşatma ayrımı | GEÇTİ | raw landmark testi; jest raw, portal EMA; 120 ms kararlılık ve 700 ms cooldown korundu |
| Fiziksel pinch gecikme iyileşmesi | ORTAM NEDENİYLE DOĞRULANAMADI | Gerçek el hareketi/gecikmesi ölçülmedi |

Son kaynak değişikliklerinde NumPy bool maske kopyası cv2.copyTo'ya, dekorasyon
ışık maskesi cv2.inRange'e geçirildi. Canlı kamera üreticisinde dolu kuyruktaki eski
kare düşürülür; video dosyasında sıralama korunur. GPU modülünde ağır renk
filtreleri ve maskeli bileştirme tek OpenCL çekirdeğinde, blur iki geçişli
çekirdekte çalışır. Zorunlu opencl modunda ROI glow blur da GPU'da; auto modunda
CPU daha hızlı olan işlemler korunur. Auto seçimi bu makinedeki ölçümlere dayanan
sabit filtre politikasıdır; her açılışta otomatik benchmark yapılmaz.

Aktarım dahil 1920×1080 medyan filtre ölçümleri (ilk 5 ısınma hariç 30 tekrar):

| Filtre | CPU ms | GPU ms |
| --- | ---: | ---: |
| Mor | 66.445 | 2.360 |
| Blur | 21.004 | 9.207 |
| Sepya | 15.166 | 2.250 |
| Gri | 6.039 | 2.285 |
| Termal | 1.359 | 2.320 |

Tam termal demo (gerçek el takibi içermez): CPU 25.436 ms, opencl 29.085 ms,
auto 25.797 ms. Bu nedenle GPU'nun bütün filtreleri hızlandırdığı iddia edilmez.
`docs/benchmark_gpu.json` önceki optimizasyon öncesi tarihsel ölçümdür;
`docs/benchmark-gpu.json` son güncel ölçümdür.

```bash
.venv/bin/python -m pip check
# No broken requirements found.
.venv/bin/ruff check src scripts tests
# All checks passed!
.venv/bin/ruff format --check src scripts tests
# 34 files already formatted
SANCTUM_GPU_TESTS=1 .venv/bin/python scripts/run_tests.py -q
# Gerçek GPU aygıtına erişilen ortamda çalıştırıldı; son sonuç aşağıda.
.venv/bin/python scripts/benchmark_gpu.py
.venv/bin/python -m sanctum_filter --input /tmp/sanctum-synthetic.avi --headless --max-frames 20 --tracking-backend cpu --processing-backend opencl
# 8 kare, EOF, çıkış 0.
```

Test ortamında MediaPipe gerçek modülü import edilirken ses bağımlılığı
sounddevice/PortAudio'nun sandbox'ta takılabildiği faulthandler ile saptandı.
Adaptör birim testi artık sahte MediaPipe modülü kullanır; gerçek model denemesi
ayrı, aygıt erişimi olan ortamda yapılır. Test durdurmaları başarı diye sayılmadı.

Son tam GPU test sonucu: **81 GEÇTİ** (1.86 s). GPU erişimi olmayan varsayılan testte donanım testleri atlanır; bu, GPU doğrulaması sayılmaz.

1080p betik düzeltmesi: Kullanıcı yeniden çalıştırmada “Module v4l2loopback_dc is in use” bildirdi.
Kontrolde sürücünün zaten 1920×1080 olduğu ve aygıtın DroidCam/ADB tarafından açık
tutulduğu görüldü. Betik artık mevcut ayar aynıysa modülü kaldırmadan başarılı
çıkar; gerçek unload hatasında süreçleri listeler. `bash -n` ve mevcut canlı
modül üzerinde yinelenen çalıştırma GEÇTİ; sudo/modül kaldırma yapılmadı.


### Canlı DroidCam doğrulaması — güncellenmiş sonuç

Kullanıcı USB akışını yeniden başlattığını bildirdikten sonra
`python scripts/probe_camera.py --frames 30` **GEÇTİ**: V4L2 `/dev/video2`,
1920×1080, 30 kare, 25.665 FPS okuma. Önceki zaman aşımı bekleyen USB akışına
aitti; bu sonuç onun yerine geçer. Okunan çıktı boyutu doğrulandı; telefon
sensörünün doğal kaynak boyutu/istemci ölçeklemesi ayrıca incelenmedi.

Canlı uygulama denemesi:
`python -m sanctum_filter --camera /dev/video2 --width 1920 --height 1080 --processing-backend auto --tracking-backend cpu --filter purple --headless --max-frames 30`
**GEÇTİ**, 30 kare, çıkış 0. Başlangıç dahil 2.167 s; ortalama okuma+algılama
42.24 ms, filtre 3.03 ms, efekt 0.25 ms. GPU cihazı RTX 3050 Ti, el takibi CPU.
Bu, fiziksel pinch/iki el doğruluğu veya bütün karelerde geçerli portal bulunduğu
anlamına gelmez. Kamera FPS'si ile uygulama işleme FPS'si ayrı değerlendirilir.
Kare kaydedilmedi. Sayısal kayıt `docs/camera-1080p.json` dosyasındadır.
