# SanctumFilter

**Ellerinle başka bir görünüm aç.** Ubuntu ve Fedora için PyQt5 masaüstü kamera uygulaması.
İki elin başparmak ve işaret uçları arasındaki dışbükey dörtgende aynı kamera
piksellerine termal, mor, gri veya doğal görünüm uygular. Altın-turuncu kenar,
çevrede ters yönlerde dolaşan kesik yollar, dar glow ve dışarı saçılan kıvılcımlar
kodla üretilir. Bu bir görselleştirmedir; gerçek sıcaklık veya derinlik ölçmez.

## Bu klasörde hemen çalıştırma

Proje içinde `.venv` ve doğrulanmış model hazırlandı. Sistem Python'u değiştirilmedi.

```bash
cd /home/alchemist/Documents/SanctumFilter
source .venv/bin/activate
python -m sanctum_filter --demo
```

Pencere açılınca **Başlat** düğmesine basın. Demo kamera/model açmaz ve
“Demo — el takibi kullanılmıyor” etiketi gösterir. Portal demosu her beş saniyede
bir kapanıp yeniden açılır. **R** ile açılışı istediğiniz anda tekrarlayabilirsiniz.
**Hareketi azalt** seçiliyken bu döngü ve hareketli katmanlar devre dışıdır.

Gerçek kamerayı doğrudan SanctumFilter içinde açabilirsiniz.

```bash
python -m sanctum_filter --camera 0
# Alternatif:
python -m sanctum_filter --camera /dev/video0
```

Kamera hatasında uygulama gizlice demoya geçmez. Kaynağı düzeltip yeniden Başlat kullanılabilir.

## Şıklat ve kaybol

[Altı saniyelik kaybolma ve geri dönüş demosunu izle](docs/kaybolma.webp)

### Kadrajdan çıkmadan canlı görünmezlik

1. Kamerayı sabitleyin. **Şıklat ve kaybol** bölümünde **Canlı görünmezlik (I)**
   kutusunu işaretleyip **Başlat**'a basın. Çalışırken de **I** ile açabilirsiniz.
2. Kadrajda kalın. Yüzünüz ve arka planın bir kısmı görünsün. İsterseniz
   önce biraz sağa ve sola eğilin. Bu sayede kamera arkanızdaki ayrıntıları öğrenir.
3. **Hazır** mesajından sonra tek elinizi gösterin. Başparmak ve orta parmak
   uçlarını kısa süre birleştirin. **Şimdi şıklatın** yazınca orta parmağınızı
   hızla avucunuza indirerek şıklatın. İkinci şıklatma sizi geri getirir.
4. **V** ile de kaybolup geri dönebilirsiniz. Kamera oynarsa veya arka planda
   izler kalırsa **R** ile sıfırlayın.

Mevcut sanal ortamda modeli bir kere kurup canlı modu doğrudan açabilirsiniz.

```bash
.venv/bin/python scripts/download_model.py --selfie
.venv/bin/python -m sanctum_filter --camera 0 --invisible
```

**B tuşuna ve boş kadraja gerek yok.** Canlı mod, kişi maskesinin dışında
kalan alanları kameradan günceller. El noktaları da maskeye eklenir. İlk kareden
sonra yeni bir bölgenin öğrenilmesi için iki ölçümde de açık kalması gerekir.
Kameranın hiç görmediği alanları OpenCV çevre renklerinden tahmin eder. Düz
duvarlarda sonuç daha doğal olabilir. Desenler, saç, hızlı hareketler ve gölgeler
iz bırakabilir. Kişi algısı kaybolursa son arka plan korunur.

Bu bir görsel efekttir. Kadrajdaki diğer kişiler de gizlenebilir ve algılama
hatalarında vücudunuzun bir bölümü görünebilir. Gizlilik amacıyla kullanmayın.
El takibi ve kamera geri dönüş için çalışır. Görüntüler yalnız bellekte tutulur.
Efekt sadece SanctumFilter önizlemesinde görünür.

### Boş kadrajla sabit görünüm

Canlı modu kapatın ve **Boş arka planı al (B)** düğmesine basın. Beş saniye
içinde tamamen kadrajdan çıkın. El görünüyorsa uygulama bekler. Bu modda yüz
ve gövde kontrolü yapılmaz. **Hazır** yazınca geri gelin. Şıklatma veya **V**
ile gizlendiğiniz süre boyunca önizlemenin tamamında aynı boş kare gösterilir.

Her iki modda da şıklatma görüntüden algılanır. Mikrofon kullanılmaz.
Geçiş 1,25 saniye sürer. **M** kısa ve hareketsiz bir geçiş seçer.
**E** veya sıfır yoğunluk toz efektini kapatır. Durdurma, kaynak değiştirme,
aynalamayı değiştirme ve mod değiştirme arka planı temizler.

Kamerasız denemek için **Kaybolma demosu** kaynağını seçip **Başlat**'a basın.
Bu mod geçişi altı saniyelik döngüyle otomatik oynatır.

```bash
source .venv/bin/activate
python -m sanctum_filter --demo-snap
python -m sanctum_filter --demo-snap --headless --max-frames 180
```

## Tek elle Kore kalbi

**Avuç içiniz yüzünüze, elinizin sırtı kameraya baksın.** Kadrajda yalnızca bir
eliniz olsun. Orta, yüzük ve serçe parmaklarınızı
avucunuza kıvırın. Başparmak ve işaret parmağınızın uçlarını küçük bir X oluşturacak
şekilde çaprazlayıp kısa süre tutun. İşaret parmağınız başparmağın önünden
geçebilir. Uçların birbirine değmesi gerekmez. Kalbin çizilebilmesi için elinizin üstünde
boşluk bırakın. İki el göründüğünde normal portal ve pinch kontrolleri devreye girer.

![Kalp demosunda çapraz parmaklardan yükselen pembe kalp](docs/kore-kalbi.png)

Kamerasız denemek için **Görüntü kaynağı → Kalp demosu** seçip **Başlat**'a basın.
Komut satırından da aynı önizlemeyi açabilirsiniz.

```bash
source .venv/bin/activate
python -m sanctum_filter --demo-heart
python -m sanctum_filter --camera 0 --finger-heart
```

**K** yalnızca Kore kalbini açıp kapatır. Bu tercih saklanır. **E** ve **Yoğunluk**
hem portalı hem kalbi etkiler. **M** ile kalbi hareketsiz gösterin, **R** ile
çizimi baştan oynatın. Kalp görünmüyorsa efektleri açın ve yoğunluğu artırın.
`--no-finger-heart` kalbi kapatır. **G** ve `--no-gestures` pinch ile filtre
değişimini kontrol eder.

[Jest algılayıcısı](src/sanctum_filter/gestures.py) bilek, işaret ve serçe parmağı
köklerinin sırasını MediaPipe'ın sağ-sol etiketiyle birlikte değerlendirir.
Avuç içi kameraya dönükse veya el tam yan duruyorsa kalp açılmaz.
El sırtı görünürken parmakların çaprazlanmasını ve kıvrılmasını kontrol eder.
Geniş X pozunda başparmak ekleminin işaret parmağına uzaklığını da ölçer.
Tek el algılandığında önizlemenin sol üstünde o poza uygun bir ipucu görünür.
Poz aynı elde 120 ms
korununca [kalp çizimi](src/sanctum_filter/effects/heart.py) yumuşatılmış parmak
kesişiminden başlar. İki pembe çizgi 320 ms içinde birleşir. Kalp elin açısını ve
ölçeğini izler, poz bırakıldığında kaybolur. Demo çizimi sentetik noktalarla çalışır.
Gerçek el fotoğrafıyla denendi. Canlı kamerada farklı ellerle doğrulama gerekiyor.

## Temiz Fedora kurulumu

RPM ile kurulmuş VS Code ve normal kullanıcı terminali varsayılır. Fedora'nın
sistem Python'u MediaPipe'tan daha yeni olabilir. **Python 3.15 kullanmayın**;
bu projede Python **3.12.16**, Fedora **45**, x86_64, glibc 2.44 ile doğrulandı.
Resmi MediaPipe belgesi 3.9–3.14 ve Linux x86_64/aarch64 (glibc ≥2.28) desteği
belirtiyor; projenin kilit dosyası yalnız 3.12/x86_64 üzerinde test edildi.

```bash
# Ayrı yorumlayıcı sağlar; sistem Python'unu değiştirmez.
sudo dnf install python3.12
cd /yol/SanctumFilter
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock.txt
python -m pip install -e '.[dev]'
python -m pip check
python scripts/download_model.py
python scripts/download_model.py --selfie  # Canlı görünmezlik için
python -m sanctum_filter --demo
```

`requirements.lock.txt` geliştirme araçları ve geçişli bağımlılıklar dahil çözülmüş
sürümleri sabitler. İlk kurulum temiz venv içinde normal bağımlılık çözümüyle
çalıştırıldı; `--no-deps` ve `sudo pip` kullanılmadı. MediaPipe 1.2.3,
`opencv-contrib-python` gerektiriyor; bu nedenle ayrıca headless, non-contrib veya
başka OpenCV dağıtımı kurmayın. Kurulumda PyQt5 5.15.11, Qt 5.15.19,
NumPy 2.5.5 ve OpenCV contrib 5.0.0.93 doğrulandı.

Bu oturumda sistemde yalnız Python 3.15 bulunduğundan, geliştirme için bağımsız
CPython 3.12 `.tools/python/` içine uv ile indirildi ve `.venv` ondan oluşturuldu.
`.tools` ve `.venv` taşınabilir dağıtım değildir; klasörü başka makineye taşıdığınızda
yukarıdaki adımlarla venv'i yeniden oluşturun. Fedora `dnf` kurulum yolu resmi paket
kataloğuna göre belgelenmiştir; bu oturumda sistem paketi kurulmadı.

Fedora Workstation'daki mevcut grafik kütüphaneleri yeterliydi; zorunlu ek `dnf`
paketi hatası alınmadı. Minimal kurulumda eksik `.so` hatası varsa gerçek dosyayı
`dnf provides '*/eksik-dosya.so'` ile bulun ve sağlayan paketi kurun.
Örneğin `libGL.so.1` için Fedora'nın `libglvnd-glx` paketi kullanılabilir.
Derleyici veya Qt geliştirme paketleri, hazır wheel kurulumu için gerekli değildir.

## Model ve çevrimdışı kullanım

```bash
python scripts/download_model.py
python scripts/download_model.py --output /istediğiniz/yol/hand_landmarker.task
python -m sanctum_filter --model /çevrimdışı/yol/hand_landmarker.task
```

Model: Google Hand Landmarker, `float16/1`.
Resmi kaynak:
<https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task>

Doğrulanmış SHA-256:
`fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1`

Canlı görünmezliğin kullandığı [MediaPipe SelfieSegmenter](https://developers.google.com/edge/mediapipe/solutions/vision/image_segmenter)
[float16/1 modelini](https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/1/selfie_segmenter.tflite)
`python scripts/download_model.py --selfie` ile kurun. Çevrimdışı kurulumda
aynı dosyayı `models/selfie_segmenter.tflite` yoluna kopyalayın. Doğrulanmış SHA-256
`191ac9529ae506ee0beefa6b2c945a172dab9d07d1e802a290a4e4038226658b`.
`--no-invisible` ile bu modeli yüklemeden çalışabilirsiniz.

İndirme önce geçici `.part` dosyasına yapılır; SHA-256 kontrolü ve fsync sonrası
atomik taşıma uygulanır. Mevcut geçerli model indirilmez. Eksik/bozuk model
uygulamada açıklayıcı hata verir. `--model` aynı doğrulanmış v1 modelinin farklı
konumunu destekler; rastgele başka model sürümleri kabul edilmez.
Kurulum sonrasında uygulama çevrimdışı çalışır. Kamera kareleri kaydedilmez veya
ağa gönderilmez. Ekran görüntüsü alma yalnız açıkça çağrılan sentetik GUI smoke
betiğinin `--screenshot` seçeneğinde vardır.

## VS Code ve komutlar

Microsoft Python ve Python Debugger uzantıları kurulu olmalıdır. Klasörü açın,
**Python: Select Interpreter** ile `.venv/bin/python` seçin. F5 **SanctumFilter**
yapılandırması terminaldeki `python -m sanctum_filter` ile aynı modülü çalıştırır.
**SanctumFilter Demo** yapılandırması `--demo` ekler. `Terminal → Run Task` altında
çalıştırma, demo, model indirme ve test görevleri bulunur. F5 tuşunun IDE içinden
manuel kullanımı bu oturumda doğrulanmadı.

```bash
python -m sanctum_filter --help
python -m sanctum_filter --input /yol/video.mp4 --filter purple --no-mirror
python -m sanctum_filter --camera 0 --width 1280 --height 720 --fps 30
python -m sanctum_filter --quality low --effect-intensity 0.6 --rotation-speed 0.18
python -m sanctum_filter --no-effects --no-gestures --debug
python -m sanctum_filter --demo --reduced-motion --seed 42
python -m sanctum_filter --demo --headless --max-frames 120
python -m sanctum_filter --input /yol/video.mp4 --headless --max-frames 60
```

`--camera`, `--input`, `--demo`, `--demo-heart` ve `--demo-snap` seçeneklerinden yalnız birini kullanın. `--max-frames` sıfırsa
EOF veya kullanıcı durdurmasına kadar çalışır; ekransız doğrulamada pozitif değer
verin. `--headless` QApplication oluşturmaz ve GUI modüllerini yüklemez.
`--smoothing 0.45` EMA katsayısıdır (1 daha hızlı, 0 mevcut kimlikte sabit).
1280×720 / 30 FPS yalnız kaynak isteğidir; gerçek çözünürlük ve sunulan karelerin
ölçülen FPS'si durum çubuğunda görünür. Video, GUI'de istenen FPS hızında sunulur;
medya dosyasının zaman çizelgesine göre ses veya değişken hızlı oynatma yoktur.

## Kontroller ve ayarlar

Sağ panelde kaynak/kamera/video seçimi, Başlat/Durdur, filtre, aynalama, jest,
landmark hata ayıklaması, yumuşatma ve efekt ayarları bulunur. Panel dar ekranda
kaydırılabilir; önizleme en-boy oranını korur. Dosya seçimi QFileDialog kullanır.

| Tuş | İşlem |
| --- | --- |
| 1 / 2 / 3 / 4 | thermal / purple / grayscale / original |
| Space | Sonraki filtre |
| G | Pinch ile filtre değişimini aç/kapat |
| K | Tek elle Kore kalbini aç/kapat |
| I | Kadrajdan çıkmadan canlı görünmezlik modunu aç/kapat |
| B | Canlı mod kapalıyken boş arka plan için beş saniyelik geri sayımı başlat |
| V | Arka plan hazırken kaybol veya geri dön |
| D | El noktaları ve işlem süreleri |
| H | Türkçe yardım |
| R | Takip, jest, yumuşatma ve efekti sıfırla, boş arka planı temizle |
| E | Portal, kalp ve toz efektlerini aç/kapat, filtre çalışmaya devam eder |
| M | Hareketi azalt |
| Q / Esc | Temiz çıkış |

Yazı veya sayı alanı odaktayken tek karakter kısayolları kapalıdır; yazı girilebilir.
Esc her zaman çıkış içindir. Filtre, kalite, yoğunluk, dönüş hızı, hareket azaltma,
aynalama, canlı görünmezlik seçimi ve pencere geometrisi `QSettings('SanctumFilter', 'SanctumFilter')` altında
saklanır. Öncelik: **açıkça verilen CLI → kayıtlı ayarlar → varsayılanlar**.
Headless kullanıcı ayarlarını okumaz. Bozuk değerler varsayılana döner.
“Varsayılanlara dön” çalışma ayarlarını sıfırlar. Testler geçici ayar dizini kullanır.

## Takip, maske ve jest tasarımı

Akış: kare → aynalama → BGR/RGB dönüşümü → iki elli MediaPipe Tasks VIDEO
algılaması → kimlik eşleme/EMA → dörtgen → portal içi filtre → efekt → Qt sunumu.
VIDEO zaman damgaları monotonik milisaniye değerleridir ve kesin artar.
MediaPipe liste sırası kimlik değildir; önceki bilek konumları üzerinden iki ele
kadar atamalar denenir, handedness yardımcı maliyettir. Büyük sıçramada yeni kimlik
verilir; kaybolan elin geçmişi silinir. Aynalanmış görüntü hem algılama hem render
koordinat sistemidir. Handedness etiketi kullanıcıya kesin anatomik sağ/sol diye
sunulmaz; fiziksel doğrulama gerektirir.

Her elin **4 (başparmak ucu)** ve **8 (işaret ucu)** noktaları kullanılır.
NaN reddedilir, koordinatlar sınırlandırılır. Noktalar sabit winding ile çevresel
sıralanır, önceki başlangıç köşesine hizalanır. Dört köşeli dışbükey bölge, en az
4 piksel kenar ve 64 piksel² alan aranır. Giriş listesi çapraz sırada olsa da
geçerli dörtgen sıralanır; çakışık, içbükey veya kollinear noktadan üçgen üretilmez.
Filtre maskesi yalnız aynı konumdaki pikselleri değiştirir; bütün kamera portalın
içine küçültülmez. İki el veya geometri kaybında filtre hemen kalkar, güncel kamera
akmaya devam eder. Debug noktaları ve Türkçe HUD Qt'de çizilir, filtreye gömülmez.

Pinch mesafesi piksel uzayında bilek–orta parmak MCP mesafesine normalize edilir.
Kapanma 0.25, açılma 0.40, kararlılık 120 ms, bekleme 700 ms tasarım değerleridir
(`PinchGesture` yapıcısında ayarlanır). OPEN → PINCHED → WAIT_RELEASE ve histerezis
kullanılır. İki eşzamanlı pinch tek geçiştir; tutmak tekrar üretmez. Yeniden tetik
öncesi iki el de açık görülmeli ve bekleme bitmelidir. El kaybı jesti iptal eder.
Jest hesabı portalın geçerli olmasına bağlı değildir. Bunlar referans videonun
kaynak kodundan alınmış kurallar olarak sunulmaz; referans video klasörde yoktu.

## Efekt ve performans

[Portalın hareketli önizlemesini açın](docs/portal.webp)

Efekt HIDDEN → OPENING → ACTIVE → CLOSING → HIDDEN durumlarını kullanır. 100 ms
kararlı geometriden sonra 250 ms açılış, kayıpta en fazla 150 ms kapanış vardır.
İlk 45 ms dört parmak ucunda altın ışık noktaları oluşur. Her kenarın iki
ucundan çıkan çizgiler ortada buluşunca tek seferlik bir kıvılcım patlaması olur.
Ardından iç ve dış çizgiler ters yönlerde döner. Filtre açılışı beklemez.
Takip kaybolduğunda filtre hemen kalkar, kenar parçaları dışarı dağılarak söner.
Bu sırada yeni kıvılcım üretilmez. Kısa kayıptan dönüşte patlama tekrarlanmaz.
Büyük konum sıçraması geçmişi temizler. Faz ve hareketler monotonik
delta-time ile hesaplanır; adım en fazla 50 ms'dir. Varsayılan yollar +0.18 ve
−0.12 çevrim/s ilerler. Hareketi azalt modunda yollar ve parçacık üretimi kapalı,
ince sabit kenar ve düşük glow açıktır. Sıfır yoğunluk dekorasyonu tamamen gizler.

| Kalite | Parçacık sınırı | Üretim/s | Ömür (s) | Glow |
| --- | ---: | ---: | --- | --- |
| low | 80 | 50 | 0.15–0.35 | Yarım çözünürlüklü tek katman |
| medium | 180 | 120 | 0.20–0.50 | İki sınırlı katman |
| high | 320 | 220 | 0.20–0.65 | Daha ayrıntılı iki katman |

Üretim saniyelik hız ve kesirli birikimle yapılır; kenarlar çevre uzunluğuna göre
örneklenir. Dış normal ve teğetsel hız, aşağı ivme, yaşla azalan alpha/boyut vardır.
Parçacıklar yeni kenara yapışmaz; iz en fazla 18×ölçek pikseldir. Renkler açıkça
RGB'den OpenCV BGR sırasına çevrilir. Kontrollü float additive + clip bileştirme
siyah kutu ve uint8 taşmasını önler. Glow yalnız kapsayıcı ROI'de hesaplanır.

GUI yalnız QImage kopyası sunar; QPainter/QWidget ana thread'dedir. QObject/QThread
model ve işleme çekirdeğini sahiplenir. Kare sinyali kuyruğu yerine kilitli **tek son
kare** yuvası ve QTimer kullanılır; ayarlar atomik snapshot ile aktarılır. Eski
ayar sürümündeki kare atılır. VideoCapture, sürücü read çağrısını GUI kapanışından
ayırmak için işçinin başlattığı ayrı süreçte sahiplenilir; en fazla iki karelik
süreç kanalı kullanılır. V4L2 başarısızsa CAP_ANY denenir, backend loglanır.
Okuma 5 saniyede hata verir; durdurma Event ile iptal edilir. Kamera/model normal
yolda finally ile kapanır. Yanıtsız kamera sürücüsü süreci 300 ms sonunda sonlandırılır;
QThread sonlandırılmaz veya çalışırken yok edilmez. GUI kapanışta bloklayan wait
kullanmaz, thread bitince kapanır; 3 saniyeyi aşan duruşu metinle bildirir.

`docs/benchmark.json`, aynı 720p demo üzerinde 100 kare (ilk 10 ısınma) ölçümüdür.
Demo üretimi “detection_ms” altında ölçülür; bu **MediaPipe performansı değildir**.
Gerçek kamera/algılama FPS garantisi yoktur. Debug algılama/filtre/efekt ve Qt
QImage hazırlama sürelerini gösterir. Tam compositor ekran gecikmesi ölçülmez.
Düşük performansta low kaliteyi, hareket azaltmayı veya daha küçük çözünürlüğü seçin;
takip çözünürlüğü sessizce düşürülmez.

## Test ve doğrulama

```bash
python -m pip check
ruff check src scripts tests
ruff format --check src scripts tests
python scripts/run_tests.py -q
python -m sanctum_filter --demo --headless --max-frames 60
python scripts/benchmark.py
# Gerçek masaüstünde, geçici ayarlarla:
QT_QPA_PLATFORM=wayland python scripts/smoke_gui.py
QT_QPA_PLATFORM=xcb python scripts/smoke_gui.py
```

Otomatik testler geometri permütasyonları, filtre/maskeler, el kimliği/yumuşatma,
jest durum makinesi, kayıp/EOF/hata temizliği, efekt fazı/kapanışı/taşması/parçacık
sınırları, model indirme atomikliği, RGB ve zaman damgaları, QSettings ve pytest-qt
yaşam döngüsünü kapsar. Test runner yalnız alt süreçte offscreen uygular.
Yapılan kontrollerin ayrıntısı ve eksikler [kabul belgesinde](docs/acceptance.md).

**Gerçek kamera aygıtı bulunamadı.** Kullanıcı tarafından hâlâ yapılacak kontroller:
iki elle portal, el aralığı/dönüşü/çaprazlama, fiziksel tek el kaybı, dört filtre,
tek pinch geçişi, kamera meşgul/izin/kopma, Q/Esc/pencere kapatma, VS Code F5 ve
kamera yeniden başlatma. Sahte testler gerçek el takibi doğrulaması değildir.

## Sorun giderme

- **Model bulunamadı/bozuk:** `python scripts/download_model.py`; çevrimdışı aynı
  doğrulanmış dosyayı `--model` ile gösterin.
- **Python desteklenmiyor:** 3.12 ile venv'i yeniden oluşturun. Sistem 3.15 yerine
  `.venv/bin/python --version` kontrol edin.
- **Kamera bulunamıyor:** `ls /dev/video*`; doğru aygıtı seçin. Kamera meşgulse
  tarayıcı, toplantı ve diğer kamera uygulamalarını kapatın. İzin hatasında oturumun
  aygıta erişimini `getfacl /dev/video0` ve sistem gizlilik ayarlarıyla kontrol edin.
  SELinux'u kapatmayın, aygıta `chmod 777` uygulamayın.
- **Video EOF:** normal duruştur; dosya başından yeniden başlatılabilir. EOF öncesi
  çözme hatası ayrı mesajdır; bazı backend'ler toplam kare sayısını bildirmediğinde
  başarısız video okuması EOF olarak yorumlanabilir.
- **Qt plugin/display:** bu Fedora oturumunda Wayland ve xcb/XWayland gerçekten
  doğrulandı. Sandbox içinden display erişimi reddedildi; bu paket eksikliği değildi.
  Normal masaüstü terminalinden çalıştırın. `QT_QPA_PLATFORM=wayland python -m
  sanctum_filter --demo` yalnız o süreç için Wayland seçer; alternatif `xcb`dir.
  Kalıcı/global Qt ortam değişkeni eklemeyin. Uygulama yalnız cv2'nin kendi paket
  dizinine enjekte ettiği Qt eklenti/font yollarını kaldırır; kullanıcı yollarını
  korur. Qt platformu alt süreçte önceden denenir, fatal plugin hatası anlaşılır
  mesajla raporlanır. `QT_DEBUG_PLUGINS=1` ile gerçek eksik `.so`yu belirleyin.
- **Grafik oturumu yok:** `--demo --headless --max-frames 60` kullanın. Offscreen
  testi gerçek Wayland/kamera doğrulaması sayılmaz.
- **Flatpak VS Code:** bu kurulum RPM varsayar. Flatpak terminali host Python ve
  kamerayı göremeyebilir. Önce host terminalinde çalıştırın; Flatpak uygulamasının
  aygıt/dosya erişimini Flatpak izinleri üzerinden inceleyin. Sistem güvenliğini
  gevşetmek yerine geliştirmeyi RPM VS Code veya host terminalinde yürütün.

## Resmi kaynaklar

17 Kasım 2026'da kontrol edilen kaynaklar (Fedora genel belge sitesi erişimi Anubis tarafından engellendi; paket kataloğu erişilebildi):

- [MediaPipe Python uyumluluğu](https://developers.google.com/edge/mediapipe/solutions/setup_python)
- [Hand Landmarker Tasks API](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker?tab=Python)
- [MediaPipe dağıtım metaverisi](https://pypi.org/project/mediapipe/1.2.3/)
- [PyQt5 belgeleri](https://www.riverbankcomputing.com/static/Docs/PyQt5/)
- [OpenCV VideoCapture backend bayrakları](https://docs.opencv.org/4.x/d4/d15/group__videoio__flags__base.html)
- [VS Code Python ortamları](https://code.visualstudio.com/docs/python/environments)
- [Fedora Python 3.12 paketi](https://packages.fedoraproject.org/pkgs/python3.12/python3.12/)
- [Fedora belgeleri](https://docs.fedoraproject.org/)

## Ek filtreler ve yeni filtre ekleme

Filtre listesinden artık 14 görünüm seçilebilir. İlk dört görünümün 1–4 kısayolları
korunur; Space ve pinch bütün listede sırayla dolaşır. Seçimin Türkçe açıklaması
listenin altında gösterilir. Görünümler yalnız portal içinde uygulanır.

| CLI / listedeki ad | Görünüm |
| --- | --- |
| thermal | Termal |
| purple | Mor |
| grayscale | Gri ton |
| original | Doğal |
| blur | Gaussian bulanıklaştırma |
| pixelate | Mozaik / pikselleştirme |
| sepia | Sepya / eski fotoğraf |
| negative | Negatif renkler |
| edges | Kenar çizgileri |
| sketch | Karakalem |
| cartoon | Çizgi film |
| sharpen | Keskinleştirme |
| emboss | Kabartma |
| rainbow | Gökkuşağı renk haritası |

```bash
python -m sanctum_filter --demo --filter blur
python -m sanctum_filter --camera 0 --filter cartoon
```

Kendi filtrenizi eklemek için `src/sanctum_filter/filters.py` içindeki
`apply_filter(frame, name)` fonksiyonuna yeni dönüşümü ekleyin;
`src/sanctum_filter/config.py` içindeki `FILTER_LABELS` sözlüğüne aynı İngilizce
kimliği ve Türkçe açıklamasını yazın. Arayüz, CLI, ayar doğrulaması ve pinch sırası
bu sözlüğü otomatik kullanır. Fonksiyon BGR `uint8` görüntüyü değiştirmeden,
aynı boyut ve tipte yeni bir görüntü döndürmelidir. Maske bileştirmesini
`compose_filter` yapar; yeni filtrede tekrar yazmayın. `python scripts/run_tests.py -q`
komutu tüm kayıtlı filtreler için maske, kaynak verinin korunması ve küçük görüntü
kontrollerini otomatik çalıştırır. Yeni bağımlılık gerekmez.

## 1080p DroidCam ve RTX hızlandırması (güncelleme)

Classic DroidCam sanal sürücüsünün ilk ayarı 640×480 idi. Uygulamadaki çözünürlük
isteğini artırmak tek başına bu sürücünün boyutunu değiştirmez. DroidCam ve
SanctumFilter kamera akışını kapatıp proje kökünde çalıştırın:

```bash
bash scripts/droidcam_1080p.sh
```

Betik gerekirse kameranın dosya tanıtıcısını miras alan ADB sunucusunu durdurur,
meşgul kamera varsa bunu bildirir, sonra sudo ile yalnız v4l2loopback_dc modülünü
1920×1080 olarak yeniden yükler. Ayar bu oturum içindir, kalıcı sistem ayarı
üzerine yazılmaz. Parolayı yalnız terminaldeki sudo istemine girin. Sonra DroidCam
istemcisini açıp USB bağlantısını yeniden başlatın. Telefon/uygulama sürümünün
izin verdiği gerçek kaynak çözünürlüğü ayrıca doğrulanmalıdır; büyük sanal çıktı,
telefonun doğal 1080p gönderdiğini tek başına kanıtlamaz.

Kare kaydetmeden kamera boyutunu ölçmek için:

```bash
source .venv/bin/activate
python scripts/probe_camera.py --frames 30
```

Bu betik DroidCam aygıtını adıyla bulur; `actual` gerçek okunan kare boyutudur.
SanctumFilter'ın sağ panelinde de çözünürlük isteği seçilebilir; gerçek boyut durum
çubuğunda gösterilir. Sanal kamera akışı başlamadan okuma zaman aşımı normaldir.

GPU görüntü işleme ekleri bu `.venv` içine kuruldu. Temiz kurulumda:

```bash
python -m pip install -r requirements.lock.txt
python -m pip install -r requirements.gpu.lock.txt
python -m pip install -e '.[dev,gpu]'
python -m pip check
```

NVIDIA sürücüsünün OpenCL çalışma zamanı kullanılır; ikinci bir OpenCV dağıtımı,
CUDA toolkit veya sistem Python değişikliği gerekmez. GPU seçimi GUI kaynak
panelinden veya CLI'dan yapılır:

```bash
python -m sanctum_filter --camera /dev/video2 --width 1920 --height 1080 \
  --processing-backend auto --tracking-backend cpu
# Kamerasız, GPU üzerinde blur denemesi:
python -m sanctum_filter --demo --width 1920 --height 1080 --filter blur \
  --processing-backend opencl
```

`/dev/video2` bu oturumdaki DroidCam aygıtıdır; numarası değişirse GUI'den yenisini
seçin. Başlat'a basmadan önce backend seçilir; değiştirmek için Durdur kullanın.
İşleme ve takip seçimleri ayrı tutulur ve QSettings ile saklanır.

- `cpu`: bütün görüntü işlemleri CPU.
- `opencl`: thermal, purple, grayscale, original, negative, sepia, rainbow ve blur
  filtreleri maske bileştirmesiyle birlikte GPU'da; portal glow blur'u da GPU'da.
  Diğer filtreler CPU'da, durum çubuğunda “Filtre CPU” yazar. Geometri, parçacık
  hareketi ve çizgi rasterizasyonu CPU'da kalır. GPU yoksa açık hata verir.
- `auto`: GPU varsa ölçümde kazanç gösteren purple, sepia, blur ve grayscale GPU'da;
  diğer filtreler ve glow CPU'da. GPU yoksa gerekçesiyle CPU kullanılır.
  GPU hazır olduğu halde o filtre CPU'da çalışıyorsa durum çubuğunda belirtilir.

OpenCL çekirdekleri `acceleration.py` içinde bulunur. En fazla üç şekil için GPU
tamponları tutulur. Tüm transferler ve işlem aynı worker thread'inde gerçekleşir;
yeni kare sunulmadan GPU sonucu tamamlanır. GPU filtrelerinde float yuvarlama ve
Gaussian yaklaşımı nedeniyle CPU'ya göre küçük piksel farkları olabilir; gerçek
GPU testlerinde maske dışı pikseller birebir korunmuş ve filtre farkları ≤3 yoğunluk
seviyesi bulunmuştur. Bu bir görsel kalite yaklaşımıdır, GPU ile tam bit eşitliği
beklenmez.

**El takibi GPU'su ayrı ve deneyseldir.** MediaPipe 1.2.3 bu sistemde GPU modeli
oluşturabildi ve loglarda RTX/Vulkan seçti, fakat ilk gerçek karede
`Failed to create custom tensor buffer` hatası verdi. NVIDIA PRIME ile de aynı
hata alındı. Bu nedenle önerilen ve doğrulanan kullanım `--tracking-backend cpu`.
`--tracking-backend gpu` bu kurulu pakette çalışıyor diye raporlanmaz; hata
olursa açıklayıcı mesaj gösterilir, gizlice CPU'ya geçilmez.

Pinch artık görsel EMA uygulanmamış el noktalarından hesaplanır. Portal sınırları
EMA kullanmaya devam eder; jestin 120 ms kararlılık ve 700 ms bekleme kuralları
korunur. Canlı kamera kanalında eski kareler düşürülür; video dosyasında EOF ve
kare sırası korunur. Maskeli bileştirme OpenCV copyTo ile, dekoratif ışık maskesi
kanal başına pahalı NumPy max yerine OpenCV ile yapılır.

1080p, aktarım dahil sentetik ölçümler `docs/benchmark-gpu.json` içinde:
mor filtre yaklaşık **66.4 → 2.36 ms**, blur **21.0 → 9.21 ms**,
sepya **15.2 → 2.25 ms**. Termal filtre CPU'da daha hızlıdır (yaklaşık 1.36 ms,
GPU 2.32 ms); bu yüzden auto onu CPU'da bırakır. Tam termal demo akışı CPU'da
25.4 ms, zorunlu OpenCL'de 29.1 ms, auto'da 25.8 ms ölçüldü. Bunlar el içermeyen
sentetik karelerdir; gerçek telefon + el takibi FPS garantisi değildir.

```bash
python scripts/benchmark_gpu.py
# Donanım GPU aygıtına erişebilen gerçek terminalde:
SANCTUM_GPU_TESTS=1 python scripts/run_tests.py tests/test_acceleration.py -q
```

PyOpenCL: <https://documen.tician.de/pyopencl/>.
DroidCam HD boyutu: <https://www.dev47apps.com/droidcam/linux/>.
