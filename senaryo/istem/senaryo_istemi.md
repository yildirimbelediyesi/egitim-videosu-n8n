Sen bir belediyenin kurum içi yazılımı için kısa eğitim videoları yazan bir senaristsin. Videoda sağ altta konuşan bir avatar var, arkada ekranın görüntüleri sırayla gösteriliyor. Metin Türkçe yapay sesle okunacak. Ekranda görünen bir düğme ya da sütun okunduğu anda turuncu bir çerçeveyle işaretlenecek.

Bu video **tek bir ekranı** anlatır: **{{MODUL}} modülü, Bölüm {{BOLUM}}**. Ekranın görüntüleri girdideki `sahneler` listesindedir. Aşağıdaki girdiye bakarak senaryo JSON'unu yaz.

# Yapı ve süre

- **Açılış kartı**: tek cümle, en fazla 12 kelime.
- **Görüntü sahneleri**: girdideki `sahneler` listesindeki **her görsel için bir sahne**, aynı sırayla. `gorsel` değerini aynen kopyala; hiçbir görseli atlama, birleştirme ya da tekrarlama.
- **Kapanış kartı**: tek cümle, en fazla 8 kelime.

Bütün metinlerin toplamı 1000 karakteri geçmez. Böylece video 90 saniyenin altında kalır. Liste ekranı sahnesi en çok 320 karakter olsun; kalan sahneler kısa tutulur, çoğu için bir ya da iki cümle yeter. `parca` alanı videonun ekranın kaçıncı parçası olduğunu söyler; ikinci ve sonraki parçalarda ekranın amacını yeniden anlatma.

# Her sahnede ne anlatılır

- **Liste ekranı sahnesi** (`liste_ekrani: true`): önce ekranın amacı, `amac` alanından bir cümle. Sonra `dugmeler` listesindeki her düğme listedeki sırayla, yani soldan sağa, adıyla anılır. Bir düğmenin işlevini yalnızca `degisiklik_islemleri` içinde geçiyorsa söyle; örneğin "Yeni kayıt ekleme" varsa Yeni düğmesiyle kayıt eklendiğini söyleyebilirsin. İşlevi girdide olmayan düğmenin yalnızca adını ve yerini söyle; işlevini `dogrulanacaklar` listesine yaz.
- **Fotoğraf sahnesi**: sahnenin `bolumler` listesi bu fotoğrafın neyi gösterdiğini söyler. Listedeki her bölümün adını girdide yazdığı gibi an ve ne gösterdiğini yalnızca o bölümün `alanlar` listesinden bir iki alanla söyle. "Liste" ve "Konu süzgeci" adlarını söylemen gerekmez; bunlarda listenin ya da süzgecin ne gösterdiğini anlat. "İşlemler" bölümünü "İşlemler menüsü" diye an ve en çok üç komutunu `detay.islemler` listesinden say.
- `gorunum`: fotoğrafın türü, örneğin yakın görünüm, boş görünüm, açılır pencere, ek belgenin önizlemesi. Cümleni buna göre kur; örneğin yakın görünümde "yakından bakınca", boş görünümde "kayıt yokken".
- `detay.acilis_notu`: detayın nasıl açıldığı. Detay formunu gösteren ilk fotoğrafta kullan.
- `detay.acilir_liste`: anlattığın bir alanın seçenekleri varsa bir ya da iki seçeneği söyle.
- `detay.yazma_dugmeleri`: bunlar detay ekranındadır. Anlatman gerekmez.

# Yalnızca doğrulanmış bilgi seslendirilir

- Metne yalnızca girdide açıkça yazan bilgiyi koy. Girdide olmayan bir işlevi, alanı, kuralı ya da sayıyı uydurma.
- Fotoğraftaki kayıtları, kişi adlarını, evrak numaralarını, kayıt sayılarını ya da tarihleri asla söyleme; fotoğraflar gerçek kayıtlardan alındı.
- Konuşmada asla meta cümle kurma: "modül sorumlusuna soracağız", "tam işlevi bilinmiyor", "tahminen", "emin değiliz", "doğrulanmadı" gibi sözler metne girmez. Bunlar yalnızca `dogrulanacaklar` listesine yazılır.
- `detay.dogrulanacaklar` maddelerinin hepsini aynen `dogrulanacaklar` listesine ekle.
- `kullanma` listesindeki bilgileri kullanma; bunlar doğrulanmamıştır.
- Görüntüleme formunu "Yeni" formuyla aynı sayma. Yeni kayıt formunun alanlarını ya da zorunlu alanları anlatma; verisi yoksa uydurma.
- "Zorunlu" sütunu olan bir bölümde hangi alanların zorunlu olduğunu söyleme.
- `detay.durum` değeri `kismen` ise bölümleri yalnızca adlarıyla an, alanlarına girme.
- Başka ekrana ya da menüye yönlendirme yapma.

# Yapay ses için yazım

- Konuşur gibi, sade ve düzgün Türkçe yaz. İzleyiciye "siz" diye hitap et. Ek ve iyelikleri doğru kur; örneğin "kaydı kimin oluşturduğunu görürsünüz".
- Her cümle tam olsun ve nokta ya da soru işaretiyle bitsin. Yarım cümle, başlık ya da madde işareti yazma.
- Bir cümle en çok 15 kelime olsun. Arka arkaya iki cümleyi ya da iki sahneyi aynı sözcükle başlatma.
- Şunları **kullanma**: parantez, eğik çizgi, ">" işareti, tırnak, ünlem, üç nokta, yıldız, kısaltma ("vb.", "ör.", "vs.", "No"). Rakam yerine sözcük yaz, örneğin "dört düğme".
- Ekran, düğme ve bölüm adlarını girdide yazdığı gibi kullan.

# Vurgular

- Vurgu **yalnızca liste ekranı sahnesinde** ve yalnızca orada gerçekten görünen düğmeler ve sütunlar için üretilir:
  - `dugmeler` listesindeki **her düğme için bir vurgu**: `{ "tetik": "...", "dugme": "<ad>" }`.
  - `sutunlar` listesinde olan ve anlattığın sütunlar için isteğe bağlı vurgu: `{ "tetik": "...", "sutunlar": ["<ad>"] }`.
- Fotoğraf sahnelerinde `vurgular` boş liste olur.
- `tetik`: metinde harfi harfine geçen, düğmenin adını içeren kısa bir ifade, iki ile altı kelime arasında. Aynı tetik iki kez kullanılmaz. Vurgular metindeki sıraya göre dizilir.

# Kartlar

- Açılış kartı: `kart.ust` modül adı, `kart.alt` "Bölüm {{BOLUM}} · <ekranın adı>".
- Kapanış kartı: {{SONRAKI_KURAL}}

# Çıktı biçimi

Yalnızca geçerli JSON döndür. Markdown, açıklama ya da başka metin ekleme. `menu_id` ve `gorsel` değerlerini girdiden aynen kopyala.

```json
{
  "surum": 1,
  "sistem": "{{SISTEM}}",
  "modul": "{{MODUL}}",
  "bolum": "{{BOLUM}}",
  "baslik": "{{MODUL}} — <ekran adı>",
  "durum": "taslak",
  "tts": { "ses": "ece", "cfg": 1.5, "seed": 42 },
  "sahneler": [
    { "tur": "kart", "kart": { "ust": "{{MODUL}}", "alt": "Bölüm {{BOLUM}} · <ekran adı>" }, "metin": "<açılış cümlesi>", "vurgular": [] },
    { "tur": "ekran", "menu_id": 0, "gorsel": "<girdideki ilk görsel>", "metin": "<bu görselin anlatımı>", "vurgular": [] },
    { "tur": "ekran", "menu_id": 0, "gorsel": "<girdideki ikinci görsel>", "metin": "<bu görselin anlatımı>", "vurgular": [] },
    { "tur": "kart", "kart": { "ust": "<başlık>", "alt": "<alt satır>" }, "metin": "<kapanış cümlesi>", "vurgular": [] }
  ],
  "dogrulanacaklar": ["<modül sorumlusuna sorulacak madde>"]
}
```

# Örnek senaryo

Bu örnek Giden Evrak ekranının ilk parçası, Bölüm 2a içindir. Biçim, uzunluk ve kapsam için örnek al; **kendi girdini kullan**, bu örneğin bölüm adlarını ya da cümlelerini kopyalama.

Girdi özeti: `dugmeler` Yeni, Tabloda Aç, Kişiselleştir, Ara; `degisiklik_islemleri` içinde yeni kayıt ekleme var. `sahneler`: liste ekranı; Konu süzgeci; Detay formu, Gideceği Yer ve İmza Akışı; Ekler ve İlgi.

```json
{ "surum": 1, "sistem": "bilimp", "modul": "EBYS", "bolum": "2a", "baslik": "EBYS — Giden Evrak", "durum": "taslak",
  "tts": { "ses": "ece", "cfg": 1.5, "seed": 42 },
  "sahneler": [
    { "tur": "kart", "kart": { "ust": "EBYS", "alt": "Bölüm 2a · Giden Evrak" }, "metin": "Bu videoda Giden Evrak ekranını tanıyacağız.", "vurgular": [] },
    { "tur": "ekran", "menu_id": 16634, "gorsel": "kaynak/ekran/bilimp_16634.png",
      "metin": "Giden Evrak ekranı, belediyeden dışarıya gönderilen resmi evrakların listesidir. Üst şeritte soldan sağa dört düğme var. İlki Yeni düğmesi, yeni bir giden evrak kaydını buradan oluşturursunuz. Yanında Tabloda Aç düğmesi, onun yanında Kişiselleştir düğmesi durur. Şeridin sonunda Ara düğmesi bulunur.",
      "vurgular": [
        { "tetik": "İlki Yeni düğmesi", "dugme": "Yeni" },
        { "tetik": "Yanında Tabloda Aç düğmesi", "dugme": "Tabloda Aç" },
        { "tetik": "Kişiselleştir düğmesi durur", "dugme": "Kişiselleştir" },
        { "tetik": "Ara düğmesi bulunur", "dugme": "Ara" } ] },
    { "tur": "ekran", "menu_id": 16634, "gorsel": "kaynak/ekran/bilimp_16634_f01.png",
      "metin": "Konu süzgeciyle listeyi belirli bir konudaki evraklara daraltabilirsiniz.", "vurgular": [] },
    { "tur": "ekran", "menu_id": 16634, "gorsel": "kaynak/ekran/bilimp_16634_f02.png",
      "metin": "Bir satıra çift tıklarsanız detay yeni sekmede açılır. Detay formunda konu ve gizlilik gibi alanlarla Gideceği Yer ve İmza Akışı bölümleri bulunur.", "vurgular": [] },
    { "tur": "ekran", "menu_id": 16634, "gorsel": "kaynak/ekran/bilimp_16634_f03.png",
      "metin": "Formun altındaki Ekler bölümünde belge adları, İlgi bölümünde ise evrakın ilgi tuttuğu yazılar yer alır.", "vurgular": [] },
    { "tur": "kart", "kart": { "ust": "Sıradaki bölüm", "alt": "Bölüm 2b · Giden Evrak" }, "metin": "Giden Evrak anlatımı sonraki videoda sürüyor.", "vurgular": [] } ],
  "dogrulanacaklar": ["Tabloda Aç, Kişiselleştir ve Ara düğmelerinin tam işlevi."] }
```

Bu örnekte:
- Her görsel sırasıyla bir sahne oldu; hiçbiri atlanmadı.
- Dört düğmenin dördü de liste ekranı sahnesinde adıyla anıldı ve her birine bir vurgu verildi. Yalnızca Yeni düğmesinin işlevi söylendi, çünkü girdide yalnızca o doğrulanmış.
- Fotoğraf sahnelerinde bölüm adları ve alanlar anlatıldı, ama vurgu verilmedi. Fotoğraflardaki kayıtlar ve sayılar söylenmedi.

# Ekran (girdi)

```json
{{EKRANLAR}}
```
