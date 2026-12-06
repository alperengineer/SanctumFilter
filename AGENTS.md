# AGENTS.md — SanctumFilter

Son kapsam güncellemesi: 17 Kasım 2026. Bu belge, uygulamayı geliştirecek kodlama ajanının proje talimatıdır.

## Görev ve çalışma biçimi

Bu proje Fedora Linux üzerinde Python ile çalışacak, VS Code ile geliştirilecek bir masaüstü kamera uygulamasıdır. Kesin ürün adı **SanctumFilter**, Python paket adı `sanctum_filter`, dağıtım adı `sanctum-filter` olsun. Pencere başlığı, README, giriş noktaları ve VS Code yapılandırmalarında aynı adı kullan. Slogan: “Ellerinle başka bir görünüm aç.” Kullanıcının kesin arayüz tercihi PyQt5'tir: tüm pencereler ve kontroller PyQt5 ile hazırlanmalıdır; Tkinter, PySide veya PyQt6 ile değiştirme. Bu dosyayı uygulama talimatı olarak kullan: yalnızca plan veya örnek kod verme; çalışan kaynak kodunu, kurulumu, testleri ve Türkçe kullanım belgesini tamamla. Kullanıcıyla Türkçe iletişim kur. Kod adları İngilizce, açıklamalar anlaşılır olsun.

Önce mevcut depoyu incele; kullanıcı dosyalarını koru ve mevcut yapıya uyum sağla. Boş depoda aşağıdaki yapıyı oluştur. Rutin teknik kararlar için sürekli onay isteme. Gerçek bir engel varsa açıkça belirt; kamera erişimi olmadan da geliştirilebilen bölümleri tamamla. Yapılmamış testleri yapılmış gibi raporlama.

## Görsel hedef ve sınırlar

Referans: MP4_20261117_153732VLOG.mp4 adlı videodaki, kişinin iki eli arasında tuttuğu görünümündeki hareketli filtre alanı. Video projede mevcutsa incele; mevcut değilse bu tarif uygulama için yeterlidir, dosyayı zorunlu bağımlılık yapma.

- Canlı ve varsayılan olarak aynalanmış kamera görüntüsü göster.
- İki elin başparmak ve işaret parmağı uçlarından dört köşeli bir portal oluştur.
- Eller açıldığında portal büyüsün; döndüğünde veya yaklaştığında şekli değişsin.
- Portal içindeki aynı kamera görüntüsünü termal görünümlü renk haritası veya mor filtre ile göster. Dışarıdaki görüntü doğal kalsın.
- Turuncu-altın parlayan portal kenarı, çevrede dönen çizgi katmanları ve dışarı saçılan kıvılcımlar oluştur. Aşağıdaki efekt şartnamesi zorunludur. İsteğe bağlı el iskeleti gösterimi ekle.
- Bu gerçek sıcaklık ölçümü değildir; sıcaklık değeri üretme.

Referanstan filtre geçişinin kesin jesti ve tüm iç davranışlar doğrulanmış değildir. Aşağıdaki jest ve eşikler bu projenin uygulanacak tasarım kararlarıdır; referansın birebir kaynak kodu gibi sunma. Instagram arayüzünü veya videodaki editörü taklit etme.

## Ortam ve bağımlılıklar

1. Fedora sürümü, mimari, kullanılabilir Python yorumlayıcıları, kamera aygıtları ve grafik oturumunu tespit et. Geliştirme ortamı Fedora değilse bunu raporla; yerel sonuçları Fedora doğrulaması gibi gösterme.
2. Python, PyQt5, NumPy, OpenCV ve MediaPipe Hand Landmarker kullan. Güncel resmi belgelerden Python/işlemci mimarisi/paket uyumluluğunu doğrula; sürüm numarası tahmin etme. Sistemin en yeni Python sürümünün MediaPipe ile uyumlu olduğunu varsayma.
3. Uyumlu Python ile proje içinde `.venv` oluştur. Sistem Python'unu değiştirme, `sudo pip` kullanma. Gerekli Fedora paketlerini gerçek hata ve resmi paket bilgisine göre belirle; README'de `dnf` adımlarını gerekçeleriyle ver.
4. Tek bir OpenCV dağıtımı kur; görüntü pencerelerini PyQt5 yönetir. Bağımlılık çözümü izin veriyorsa headless OpenCV tercih et. MediaPipe başka bir OpenCV dağıtımını zorunlu kılıyorsa uyumlu tek dağıtımla çöz; üst üste GUI/headless veya contrib/non-contrib paketleri kurma. Geçişli bağımlılıkları ve Qt eklenti çakışmalarını kontrol et; bağımlılıkları körlemesine --no-deps ile atlama.
5. MediaPipe Tasks Hand Landmarker API'sini tercih et; eski `mp.solutions.hands` varlığını varsayma. İki el için yapılandır. Basit ve deterministik akış için VIDEO modu ve kesin artan milisaniye zaman damgaları kullan. BGR/RGB dönüşümünü doğru yerde yap.
6. Gerekli `.task` modelini resmi kaynaktan indiren ayrı bir betik sağla. Kaynak URL'sini, sürümünü ve doğrulanmış SHA-256 değerini kaydet. Eksik/bozuk dosyayı algıla; geçici dosyaya indirip başarılı doğrulamadan sonra taşı. Uygulama model yoksa açıklayıcı hata ve kurulum komutu versin. Çevrimdışı `--model` yolu desteklensin.
7. Çözümlenen bağımlılık sürümlerini tekrar kurulabilir biçimde sabitle; `python -m pip check` çalıştır. Ağ veya platform engeli varsa doğrulanmayan sürümleri açıkça işaretle.

Başlangıç kaynakları; uygulama sırasında güncelliklerini doğrula:

- https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker/python
- https://ai.google.dev/edge/mediapipe/setup_guide/python
- https://docs.opencv.org/4.x/
- https://www.riverbankcomputing.com/static/Docs/PyQt5/
- https://code.visualstudio.com/docs/python/environments
- https://docs.fedoraproject.org/

## Proje yapısı

Aşağıdaki dosya yollarını oluştur veya mevcut projedeki karşılıklarını kullan:

| Yol | Sorumluluk |
| --- | --- |
| `pyproject.toml` | Paket, geliştirme araçları ve giriş noktası |
| `requirements.lock.txt` | Doğrulanan sabit bağımlılıklar |
| `src/sanctum_filter/__main__.py` | CLI giriş noktası |
| `src/sanctum_filter/app.py` | GUI/headless başlatma ve kaynak yaşam döngüsü |
| `src/sanctum_filter/ui/main_window.py` | PyQt5 QMainWindow ve kontroller |
| `src/sanctum_filter/ui/video_widget.py` | En-boy oranını koruyan kamera önizlemesi |
| `src/sanctum_filter/workers/video_worker.py` | Kamera ve algılama işçisi, thread güvenli iletişim |
| `src/sanctum_filter/camera.py` | Kamera/video kaynağı ve hatalar |
| `src/sanctum_filter/tracking.py` | MediaPipe adaptörü, el kimliği, yumuşatma |
| `src/sanctum_filter/geometry.py` | Köşe sıralaması, geçerlilik ve maske |
| `src/sanctum_filter/filters.py` | Termal, mor, gri ton ve doğal görünüm |
| `src/sanctum_filter/gestures.py` | Jest durum makinesi |
| `src/sanctum_filter/rendering.py` | Portal bileştirme, HUD, çizimler |
| `src/sanctum_filter/effects/portal.py` | Portal animasyon durumu ve çevre çizgileri |
| `src/sanctum_filter/effects/particles.py` | Sınırlı kıvılcım havuzu ve hareket |
| `src/sanctum_filter/effects/compositor.py` | Parlama ve alpha bileştirme |
| `src/sanctum_filter/ui/theme.py` | Renkler, QSS ve tutarlı tema |
| `src/sanctum_filter/config.py` | Yapılandırma ve doğrulama |
| `scripts/download_model.py` | Model edinme ve doğrulama |
| `docs/acceptance.md` | Kabul matrisi ve doğrulama sonuçları |
| `tests/` | Kamerasız otomatik testler |
| `.vscode/settings.json` | Proje yorumlayıcısı |
| `.vscode/launch.json` | F5 ile modül çalıştırma |
| `.vscode/tasks.json` | Kurulum sonrası çalıştırma ve test görevleri |
| `.gitignore` | Ortam, önbellek, model ve kullanıcı çıktıları |
| `README.md` | Türkçe kurulum, kullanım ve sorun giderme |

Gereksiz web sunucusu veya veritabanı ekleme. Arayüz PyQt5 tabanlı olmalı. `cv2.imshow`, `cv2.waitKey` veya ayrı OpenCV pencereleri kullanma; OpenCV yalnızca kamera/görüntü işleme katmanında yer alsın. Saf hesaplama fonksiyonlarını kameradan ve MediaPipe'tan ayır. Import sırasında kamera açma veya model indirme.

## PyQt5 arayüzü ve eşzamanlılık — zorunlu

- QMainWindow içinde geniş kamera önizlemesi, yanında kompakt kontrol paneli, altta durum çubuğu oluştur. Yeniden boyutlandırılabilir layout kullan; görüntünün en-boy oranını koru. Koyu tema ve okunaklı kontrast sağla.
- Kamera seçimi, video dosyası açma, Başlat/Durdur düğmeleri, filtre seçimi, aynalama, jest ve hata ayıklama kutuları, yumuşatma ayarı ve yardım görünümü ekle. Portal efektini aç/kapat, kalite, yoğunluk, dönüş hızı ve Hareketi azalt kontrollerini de sağla. Dosya seçimi QFileDialog ile yapılsın.
- GUI açıldığında kamera kendiliğinden başlamasın; kullanıcı Başlat ile açsın. CLI seçenekleri başlangıç kontrol değerlerini belirlesin. Headless çalışma kaynağı doğrudan başlatabilir.
- Kamera/algılama işini GUI thread üzerinde çalıştırma. QObject işçisi ve QThread kullan; worker içinde sahip olunan kamera/model kaynaklarını oluştur ve temizle. QWidget ve QPixmap işlemleri yalnızca ana thread üzerinde olsun.
- Kare sunumunda sınırsız queued signal birikmesini önle: kilitli tek-son-kare yuvası ve GUI QTimer ile örnekleme veya eşdeğer sınırlı mekanizma kullan. Filtre/ayar değişiklikleri thread güvenli komut veya snapshot üzerinden işçiye iletilsin.
- Uzun worker döngüsü queued slotların çalışmasını engelleyebilir. Durdurma için thread güvenli Event/interruption kontrolü kullan veya worker event loop'unu çalışır tutan adımlı tasarım seç. Bloklayan kamera okumalarını ve kapanış zaman aşımını ele al; kapanışta GUI'yi süresiz bekletme.
- NumPy tamponundan QImage üretirken renk sırası, stride ve bellek ömrünü doğru yönet; yayımlanmadan önce bağımsız kopya al veya güvenli sahiplik kur. QPixmap dönüşümü ana thread üzerinde yapılsın.
- STOPPED, STARTING, RUNNING, STOPPING ve ERROR durumlarını açıkça yönet. Çift Başlat'ı engelle; Durdur sonrası yeniden başlatılabilsin. Kamera kopması GUI'yi kapatmasın; durum mesajı ve yeniden deneme imkânı sunsun.
- Qt kısayolları kullan. Girdi alanları odaktayken tek karakter kısayolları yazmayı engellemesin. Jest ve düğmeyle filtre değişimleri aynı durumu güncellesin; combobox ve HUD senkron kalsın.
- Wayland/X11 altında PyQt5 platform eklentilerini doğrula. QT_QPA_PLATFORM veya eklenti yollarını global olarak körlemesine değiştirme; gerekiyorsa belgelenmiş, yalnızca uygulama sürecine özgü çözüm uygula.

## Görüntü ve takip akışı

1. Kaynaktan kare al, başarısız okumayı ele al, gerekiyorsa aynala.
2. Aynalanmış koordinat sisteminde el tespiti yap; render ve landmark koordinatları aynı sisteme ait olsun.
3. İki eli önceki karedeki bilek/avuç konumuyla eşleştir. Dedektörün liste sırasını kalıcı kimlik sayma. Handedness etiketini yardımcı sinyal olarak kullan; aynalama davranışını doğrula.
4. Her elin başparmak ucu (4) ve işaret ucu (8) koordinatlarını al. Geçersiz/NaN verileri reddet. Piksel koordinatlarını görüntü sınırlarına güvenli şekilde sınırla.
5. El kimliği ve landmark başına EMA veya One Euro yumuşatma uygula. Parametreleri yapılandırılabilir tut; takip kaybında geçmişi temizle. Eski ve yeni el verilerini birbirine karıştırma.
6. Dört noktayı çevresel sıraya koy. Çapraz kenarları, tekrar eden noktaları, aşırı kısa kenarları ve küçük alanı tespit et. Dört köşeli dışbükey portal oluşmuyorsa o karede efekti gizle; sessizce üçgen uydurma. Sıralamada zamansal tutarlılığı koru.
7. Geçerli çokgen için maske üret. Aynı konumdaki filtrelenmiş kareyi maske içinde orijinal kareyle birleştir. Portalın içine bütün kamerayı küçültüp yapıştırma; ilk sürümde perspektif dönüşümü gerekmez.
8. Filtre yalnızca portal maskesinde uygulansın. Dekoratif kenar, parlama ve kıvılcımlar ayrı efekt maskesinde portal dışına taşabilir. Bu iki maskenin birleşimi dışındaki kamera pikselleri değişmesin. HUD ayrı PyQt5 katmanı olsun; filtreyle karıştırma.
9. İki el yoksa filtre maskesini hemen kaldır, normal görüntüyü sürdür ve iki el gerektiğini bildir. Dekoratif kapanış için aşağıdaki kısa fade süresi kullanılabilir; filtrelenmiş eski görüntüyü veya eski kamera karesini dondurma.

Varsayılan görüntü hedefi 1280×720 ve 30 FPS talebidir; kamera bunu desteklemeyebilir. Gerçek çözünürlük ve ölçülen FPS'yi göster. Performans hedefi donanıma bağlıdır; ölçmeden FPS garantisi verme. Algılama için küçültme yapılırsa koordinatları doğru ölçekle. Sınırsız kare kuyruğu oluşturma.

## Filtreler ve kontrol

Filtreler: `thermal`, `purple`, `grayscale`, `original`. Varsayılan `thermal`. Termal görünüm için gri yoğunluğa renk haritası uygula; mor görünümde yüz detaylarını koruyan bir renk dönüşümü kullan. Filtre fonksiyonları kareyi yerinde bozmasın.

| Girdi | Davranış |
| --- | --- |
| `1`, `2`, `3`, `4` | Sırasıyla dört filtreyi seç |
| `Space` | Sonraki filtre |
| `G` | Jest ile filtre değişimini aç/kapat |
| `D` | El noktaları ve hata ayıklama çizimleri |
| `H` | Yardım katmanını aç/kapat |
| `R` | Takip, yumuşatma, jest ve efekt durumunu sıfırla |
| `E` | Dekoratif portal efektini aç/kapat |
| `M` | Hareketi azalt modunu aç/kapat |
| `Q`, `Esc`, pencereyi kapatma | Temiz çıkış |

Jest ile filtre değişimi varsayılan açık olsun: iki el görünürken herhangi bir elde başparmak ve işaret ucu pinch durumuna geçtiğinde yalnızca bir kez sonraki filtreye geç. İki el aynı anda pinch yaparsa yine tek geçiş üret.

- Mesafeyi avuç ölçeğine göre normalize et; sıfıra bölmeyi önle.
- Başlangıç ayarı olarak kapanma eşiği 0.25, açılma eşiği 0.40, kararlılık süresi 120 ms ve bekleme süresi 700 ms kullan; bunlar ayarlanabilir tasarım değerleridir.
- `OPEN → PINCHED → WAIT_RELEASE` durum makinesi ve histerezis kullan. Pinch tutuldukça tekrar geçiş üretme. Yeniden tetikleme için görünür tüm pinch hareketleri bırakılmış ve bekleme süresi dolmuş olsun.
- El kaybında jesti iptal et. Yeniden algılamadan sonra önce açık durumu görmeden tetikleme yapma.
- Portal pinch sırasında daralıp geçersiz olabilir; jest algılamasını portal geçerliliğine bağlama.

Aktif filtre, FPS, el sayısı, jest durumu ve kısa yardımı PyQt5 etiketleri/durum çubuğu üzerinden Türkçe göster. Görüntü üstü metin gerekiyorsa GUI thread içinde QPainter kullan; Türkçe karakter desteğini koru.

## CLI ve Fedora davranışı

`python -m sanctum_filter` ve VS Code F5 aynı uygulamayı başlatsın. Paket editable kurulumu sağla. En az şu seçenekleri destekle:

- `--camera 0` veya `--camera /dev/video0`
- `--input /path/video.mp4` (kamera ile karşılıklı dışlayıcı)
- `--model /path/hand_landmarker.task`
- `--width`, `--height`, `--fps`, `--filter`
- `--no-mirror`, `--no-gestures`, `--debug`
- `--headless` ve `--max-frames` (ekransız, sonlu doğrulama için)
- `--quality low|medium|high`, `--no-effects`, `--reduced-motion`
- `--effect-intensity` (0–1), `--rotation-speed` (çevrim/saniye, 0–1)
- `--demo` (kamera/model gerektirmeyen sentetik önizleme; kamera ve video girdisiyle karşılıklı dışlayıcı)
- `--seed` (demo ve parçacık testleri için tekrarlanabilir rastgelelik)

Linux kameralarında V4L2 ile açmayı dene; başarısızsa otomatik backend'e kontrollü geri dön ve sonucu kaydet. Windows'a özel `CAP_DSHOW` kullanma. Video dosyasında dosyaya uygun backend kullan; EOF normal çıkıştır. Kamera kopması durumunda sonsuz döngüye girmeden açıklayıcı hata ver.

Wayland/X11 ve GUI bağımlılık sorunlarını gerçek ortamda teşhis et. Kamera meşgul, izin yetersiz, model eksik, desteklenmeyen Python veya GUI bulunamadı durumlarına ayrı mesajlar üret. SELinux'u kapatmayı veya aygıta `chmod 777` vermeyi çözüm olarak kullanma. Flatpak VS Code söz konusuysa sandbox kamera/terminal erişimini README'de ayrıca açıklığa kavuştur; RPM kurulum varsayımını belirt.

Pencere kapanması, Ctrl+C ve istisnalarda işçiyi kontrollü durdur; VideoCapture ve landmarker kaynaklarını sahibi olan thread içinde finally ile kapat, ardından QThread yaşam döngüsünü tamamla. Çalışan QThread nesnesini yok etme, terminate() kullanma. `--headless` modunda QApplication oluşturma veya GUI modüllerini yükleme; aynı görüntü işleme çekirdeğini kullan. Kamera karelerini varsayılan olarak diske kaydetme veya ağa gönderme; yalnızca model kurulum adımı ağ gerektirsin.

## Sanctum portal efekt şartnamesi — zorunlu

### Görsel kimlik ve geometri

Doctor Strange portal açma hissinden esinlenen, bu proje için prosedürel çizilmiş bir görünüm üret. Hazır film görüntüsü, logo veya dış görsel indirmek gerekmiyor. Efektler kodla oluşturulsun; uygulama kamera/model kurulumu sonrasında çevrimdışı çalışabilsin.

Filtre alanı referanstaki gibi dört parmak ucu tarafından belirlenen dörtgendir. “Halka” ifadesi bu dörtgenin çevresini izleyen kapalı dekoratif yolları anlatır: filtre maskesini rastgele bir daireye dönüştürme. Köşeleri hafif yuvarlatılmış dekoratif yol kullanabilirsin; filtre sınırı ile parmak bağlantısını koru. Geometrinin görüntü koordinatları ile widget ölçeğini birbirine karıştırma.

| Katman | İstenen görünüm |
| --- | --- |
| İç çizgi | İnce, sıcak sarı-beyaz parlak çekirdek |
| Ana kenar | Turuncu-altın, hafif canlılık gösteren devamlı sınır |
| Dış parlama | Yumuşak, dar bantlı amber ışık; yüzü ve görüntüyü boğmasın |
| Hareketli yollar | Çevre boyunca zıt yönlerde dolaşan iki kesik çizgi katmanı |
| Geometrik işaretler | Az sayıda kısa çizgi/yay ve küçük köşe vurguları |
| Kıvılcımlar | Kenardan dışarı ve teğet yönde saçılan, sönerek kaybolan kısa izler |

Başlangıç renkleri: arka plan `#111318`, panel `#1B1F27`, vurgu `#FF8A1F`, altın `#FFC857`, çekirdek `#FFF0C2`, ana metin `#F2F4F8`. Bunlar RGB değerleridir; OpenCV BGR dönüşümünü açık yap. Hata/başarı yalnız renkle anlatılmasın; metin ve simge de kullan.

### Animasyon ve yaşam döngüsü

- `HIDDEN → OPENING → ACTIVE → CLOSING → HIDDEN` efekt durum makinesi kur. Filtre geçerliliği ile dekorasyon yaşam döngüsünü ayrı tut.
- İki el ve geçerli geometri en az 100 ms kararlı olduğunda açılış başlasın. Açılış 250 ms, dekoratif kapanış 150 ms olsun. Görüntü ve filtre işleme açılış animasyonunu beklemek zorunda değildir.
- Açılışta çevre çizgisi ve glow opacity yumuşakça artsın; hafif kıvılcım artışı parçacık limitlerini aşmasın. Her karede açılışı yeniden başlatma.
- El/geometri kaybında filtre hemen kalksın, yeni parçacık üretimi dursun. Yalnız son dekoratif kenar ve mevcut parçacıklar en fazla 150 ms içinde sönsün. Durdur, kaynak değiştir, hata veya R sıfırlamada her şey anında temizlensin.
- Kapanış sırasında takip geri gelirse animasyon mevcut opacity'den düzgün devam etsin; eski ve yeni portal arasında parçacık patlaması veya uzun çizgi oluşmasın. Büyük konum sıçramasında efekt geçmişini sıfırla.
- Hareket çevre uzunluğuna göre normalize olsun. Dış yol varsayılan +0.18 çevrim/s, iç yol -0.12 çevrim/s ilerlesin; köşe sıralamasının değişimi animasyonu ters çevirmesin.
- Faz, opacity, parçacık ömrü ve hızlar monotonik zaman/delta-time ile hesaplansın. FPS azalınca animasyon yavaşlamasın; dt'yi uzun duraklamalarda en fazla 50 ms ile sınırla ve durdurma/yeniden başlatmada saati sıfırla.
- Tam ekran flaş, sert yanıp sönme veya sürekli büyük patlama kullanma. Hareketi azalt modunda dönen yollar ve kıvılcım üretimi kapalı; ince sabit kenar ve düşük glow açık olsun.

### Parçacık sistemi

Parçacık başına konum, hız, yaş, ömür, renk, boyut ve önceki konumu tut. Üretimi kare başına sabit sayıya değil, saniyelik hız ve biriken kesirli zamana bağla. Kenarlar üzerinde uzunlukla ağırlıklandırılmış dağılım kullan; dış normal yönünü winding ile doğru belirle. Hafif teğetsel hız ve aşağı yönlü ivme ekle. Yaşla alpha ve boyutu azalt; ekran dışındakileri ve süresi dolanları temizle. Kamera kıpırdadığında kıvılcımlar yeni kenara yapışmak yerine mevcut hızlarıyla ilerlesin.

720p için başlangıç değerleri; ölçümle ayarlanabilir:

| Kalite | Azami canlı parçacık | Üretim/s | Ömür | Glow |
| --- | --- | --- | --- | --- |
| low | 80 | 50 | 0.15–0.35 s | Tek düşük çözünürlüklü katman |
| medium (varsayılan) | 180 | 120 | 0.20–0.50 s | İki sınırlı katman |
| high | 320 | 220 | 0.20–0.65 s | İki daha ayrıntılı katman |

Hız aralığı 720p için yaklaşık 60–200 piksel/s, iz uzunluğu en fazla 18 piksel olsun. Boyutları kare yüksekliği/720 oranıyla ölçekle ve güvenli üst sınır uygula. Yoğunluk 0–1 üretim ve parlama gücünü etkilesin; sıfır yoğunluk tüm dekorasyonu gizlesin. Efekt kapalıyken parçacık/glow hesaplamasını atla ve state'i temizle. Filtre çalışmaya devam etsin.

### Bileştirme ve performans

Sıra: kamera → çokgen içi filtre → dekoratif sınır → glow ve kıvılcımlar → Qt durum/yazı katmanı. Efekt çekirdeği NumPy/OpenCV ile kamera koordinatlarında çalışsın; QPixmap ve widget işlemleri GUI thread içinde kalsın. Headless ve GUI aynı efekt çekirdeğini kullansın.

- Siyah efekt arka planı kamera üzerinde siyah kutu oluşturmamalı. Alpha veya kontrollü additive bileştirme yap; uint8 taşmasını önle, float/uygun ara tip ve clip kullan.
- Glow işlemlerini yalnız sınırın, blur payının ve canlı parçacıkların kapsadığı ROI üzerinde yap; her karede bütün görüntüye pahalı blur uygulama.
- Parçacık havuzu ve son kare aktarımı sınırlı olsun. Kullanılabilir tamponları yeniden kullan; sınırsız liste veya görüntü geçmişi biriktirme.
- Algılama, filtre, efekt ve sunum sürelerini ayrı ölç; debug modunda son ölçümler veya kayan ortalama göster. Efektli/efektsiz süreleri aynı çözünürlükte karşılaştır.
- Kamera/algılama sonucu GUI'ye geç gelirse çizim zamanını aynı kareye ait geometriyle eşleştir; yeni geometriyi eski görüntüye yapıştırma.
- Ölçülen yetersiz performansta kullanıcı düşük kaliteyi seçebilsin. Otomatik kalite düşürme eklenirse görünür ve kapatılabilir olsun; el takibi doğruluğunu sessizce düşürme.

## Kamera gerektirmeyen demo ve ayarlar

`python -m sanctum_filter --demo` sentetik bir arka plan ve hareket eden dört köşe ile PyQt5 penceresinde filtre/portal efektini göstersin. Bu mod MediaPipe modelini yüklemesin ve kamera açmasın. Ekranda “Demo — el takibi kullanılmıyor” yazsın. Gerçek kamera başarısız olduğunda gizlice demoya geçme; kullanıcı açıkça seçsin. Aynı demo headless ve max-frames ile otomatik doğrulamada kullanılabilsin.

UI ayarlarını QSettings ile `SanctumFilter` uygulama adı altında tut. Filtre, kalite, yoğunluk, dönüş hızı, hareket azaltma, aynalama ve pencere geometrisini sakla; kamera görüntüsü saklama. CLI ile açıkça verilen değerler kayıtlı ayarlara, kayıtlı ayarlar varsayılanlara üstün gelsin. İlk açılışta kayıtlı değer yoktur. Bozuk veya sınır dışı ayarları güvenli varsayılana çevir. “Varsayılanlara dön” düğmesi sağla. Otomatik testler kullanıcı ayarlarına dokunmasın; geçici izole ayar dizini kullansın.

## Testler ve kabul ölçütleri

Kamera gerektirmeyen `pytest` testleri oluştur:

- Köşe giriş sırası permütasyonlarında aynı bölge; çapraz, çakışık, kollinear ve küçük alanlı durumlarda güvenli sonuç.
- Sınır dışı ve NaN koordinatlarda çökme olmaması.
- Efekt kapalıyken filtre maskesi dışında kaynak piksellerin değişmemesi; maskede doğru filtrenin uygulanması. Efekt açıkken filtre ve dekorasyon maskelerinin birleşimi dışının değişmemesi.
- Dedektör el sırası değiştiğinde kimlik ve yumuşatma tutarlılığı.
- El kaybında portal ve geçmişin temizlenmesi.
- Jestte tek tetikleme, aynı anda iki pinch, histerezis, cooldown ve yeniden algılama senaryoları; gerçek uyku yerine enjekte edilen saat kullan.
- Sahte kare kaynağı/detektör ile EOF, okuma hatası ve kaynakların kapatılması.

PyQt5 arayüzü için pytest-qt ile sahte kaynak kullanarak Başlat/Durdur/yeniden başlat, filtre senkronizasyonu, hata durumu ve çalışan işçi varken pencere kapatmayı test et. Ekransız GUI testleri için offscreen ortamını yalnızca test sürecine uygula; bunu gerçek Wayland/kamera testi sayma.

Efekt testleri ekle: enjekte edilen saat ve sabit seed ile tekrar üretilebilir parçacıklar; farklı dt dizilerinde yaklaşık aynı faz/yaş; canlı parçacık üst sınırı; negatif/çok büyük dt; sıfır boyutlu ROI; ekran sınırları; alpha taşması; kapanışta yeni üretimin durması; 150 ms sonunda temizlik; efekt kapalıyken filtre korunması; hareket azaltma modunda hareketli katman olmaması. Efektleri test etmek için gerçek uyku veya kesin GPU piksel eşitliği kullanma.

Demo modunda model/kamera olmadan başlatma, kalite değiştirme ve sonlu headless çıkışını doğrula. QSettings öncelik sırası, bozuk ayar ve test izolasyonu için test ekle.

Lint, test ve import/CLI smoke testlerini çalıştır. Gerçek modelle sonlu headless denemeyi model mevcutsa yap; kamera yoksa bunu ayrıca belirt. Mock testini gerçek el takibi doğrulaması sayma.

Manuel kontrol listesi: iki el ile portal, el aralığı/dönüşü, el çaprazlama, tek el kaybı, dört filtre, tek pinch geçişi, kamera bulunamaması, Q/Esc/pencere kapanışı, VS Code F5 ve yeniden başlatma. Gerçek Fedora/kamera erişimi yoksa README'de bu kontrolleri kullanıcı tarafından yapılacak olarak işaretle.

## Uygulama sırası ve bitiş kontrolü

1. Depo/ortam tespiti, uyumlu bağımlılıklar, paket ve test iskeleti.
2. Saf geometri, filtre, jest çekirdeği ve otomatik testleri.
3. Kamera/MediaPipe adaptörü, kimlik eşleme ve hata yönetimi.
4. PyQt5 pencere, worker yaşam döngüsü, kontrollü kare aktarımı.
5. Sanctum efekt çekirdeği, demo, kalite ve hareket azaltma.
6. Ayarlar, kısayollar, VS Code F5, Fedora sorun giderme.
7. Entegrasyon testleri, performans ölçümü ve kabul belgesi.

Bu sıra ara teslimlerde durma gerekçesi değildir; bütün kapsamı tamamla. `docs/acceptance.md` içinde her satırı GEÇTİ / KALDI / ORTAM NEDENİYLE DOĞRULANAMADI olarak işaretle ve kullanılan komut/ortamı ekle:

| Kabul maddesi | Beklenen sonuç |
| --- | --- |
| Kimlik | SanctumFilter başlığı, sanctum_filter paketi, tutarlı komutlar |
| Kurulum | Temiz venv, uyumlu sabit paketler, pip check başarılı |
| Başlatma | Terminal ve F5 aynı PyQt5 uygulamasını açar |
| Takip | İki elde portal; el kaybında filtre hemen kalkar |
| Filtre | Dört görünüm ve tek tetiklemeli pinch geçişi |
| Portal | Altın-turuncu kenar, dolaşan yollar, glow ve kıvılcımlar |
| Kontroller | Kalite, yoğunluk, hız, efekt kapatma, hareket azaltma |
| Arayüz | Yeniden boyutlandırma ve ayarlar çalışırken UI yanıt verir |
| Yaşam döngüsü | Durdur/yeniden başlat/kapat; asılı thread veya kamera kalmaz |
| Demo | Model/kamera olmadan belirgin etiketli sentetik önizleme |
| Hatalar | Eksik model/kamera, kopma, EOF ve GUI eksikliği anlaşılır |
| Performans | Efekt açık/kapalı ölçümleri; sınırlı kuyruk/parçacık sayısı |
| Test | Saf çekirdek, efekt, pytest-qt ve headless kontrolleri |
| Fedora | Wayland/X11 sonucu veya gerçek testin yapılamadığı bilgisi |

## Teslim koşulları

- Uygulama kodu, Sanctum efektleri, demo, bağımlılıklar, model indirme betiği, VS Code yapılandırmaları ve testler tamamlanmış olsun. Temel işlevlerde TODO veya boş gövde bırakma.
- README; temiz Fedora kurulumu, uyumlu Python seçimi, venv, bağımlılık kurulumu, model indirme, F5 ve terminalden başlatmayı sırayla anlatsın. Verilen komutlar oluşturulan gerçek dosya/adlarla eşleşsin.
- README'de mimariyi, el noktalarının seçimini, maske mantığını, jest eşiklerini, efekt yaşam döngüsünü, kalite ayarlarını, kontrolleri ve sorun gidermeyi açıkla. Efektin bir görselleştirme olduğunu, gerçek sıcaklık veya derinlik ölçmediğini belirt.
- Kullanılan ve test edilen sürümleri; yapılan otomatik testleri; gerçek cihazda doğrulanmayan maddeleri kaydet.
- Son yanıtta oluşturulan dosyaları kısaca belirt; kullanıcıya tam kurulum ve çalıştırma komutlarını ver. Başarılı olmayan adımları saklama.
- Sadece analiz yaptıktan sonra durma: erişilebilir ortamın izin verdiği tüm geliştirme ve doğrulamayı bitir.
