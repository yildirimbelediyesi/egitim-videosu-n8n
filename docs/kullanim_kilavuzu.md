# Kullanım Kılavuzu

Bu kılavuz, kurulumu tamamlanmış akışla bir eğitim videosunun nasıl üretileceğini adım adım anlatır. Kurulum için: [README.md](../README.md)

## Videoda ne anlatılır?

Her video tek bir ekranı şu sırayla anlatır:

1. **Ekranın amacı:** Bu ekran ne işe yarar?
2. **Ekrandaki düğmeler:** Soldan sağa, sırayla. Anlatılan her düğme ekranda turuncu bir çerçeveyle gösterilir.
3. **Ekranda görünmeyen bölümler:** Kayıt formu, sekmeler, ekler, dağıtım ve İşlemler menüsü kısaca, yalnızca adlarıyla anlatılır.

Doğruluğundan emin olunmayan bilgi videoda seslendirilmez. Bu bilgiler ayrı bir "Modül sorumlusuna sorulacaklar" listesine yazılır.

## 1. Formu açın

n8n'de **Form: yeni video** adımının adresini açın. Form sayfa sayfa ilerler. Her sayfada yalnızca seçtiğiniz yolun soruları gelir, bir şey yazmanız gerekmez.

### 1. sayfa: Ne hazırlanacak?

| Seçenek | Ne zaman? |
|---|---|
| **Katalogdaki bir ekran (senaryoyu akış yazar)** | Olağan kullanım. Anlatım metnini akış yazar, siz onaylarsınız. |
| Hazır senaryo paketi (.paket.json) | Elinizde `senaryo/paketle.py` ile üretilmiş bir paket varsa. |
| Ekran kaydı ve anlatım metni | Kendi ekran kaydınızı ve metninizi (ya da hazır sesinizi) kullanacaksanız. |

### 2. sayfa: Ekranı seçin

**Katalogdaki bir ekran** seçildiyse iki açılır liste gelir:

1. **Modül**: Listede modülün adı, sistemi ve ekran sayısı görünür, ör. `EBYS · bilimp (18 ekran)`.
2. **Bölüm**: Seçilen modülün videoları sırayla listelenir. Her seçenek bir videodur.

Bir ekranın anlatımı 90 saniyeye sığmıyorsa ekran birden fazla videoya bölünür. Bu durumda numaranın yanında bir harf, parantez içinde de o videoya giren görüntüler bulunur:

| Listede görünen | Anlamı |
|---|---|
| `1a · Gelen Evrak (liste + 2 fotoğraf)` | Gelen Evrak, 1. video: liste ve ilk iki fotoğraf |
| `1b · Gelen Evrak (6 fotoğraf)` | Gelen Evrak, 2. video: kalan fotoğraflar |
| `4 · Tanım > Dağıtım Grubu` | Tek videoluk bir ekran |

Listeler sunucudaki katalogdan (`/data/kaynak/ekranlar.json`) her form açılışında yeniden hazırlanır. Katalog güncellenince liste de güncellenir. Numaralar `senaryo/katalog.md` ile aynıdır.

Diğer iki yolda bu sayfada yalnızca dosya yüklenir: senaryo paketi ya da ekran kaydı, anlatım metni veya hazır ses.

### 3. sayfa: Video ayarları

| Alan | Ne seçilmeli? |
|---|---|
| Avatar görseli | Videoda konuşacak anlatıcının görseli (**zorunlu**) |
| Anlatıcı sesi | Listeden bir ses. *Ayarlar'daki ses* seçilirse Ayarlar düğümündeki ses kullanılır. |
| Başka ses adı | İsteğe bağlı. Listede olmayan, kendi kaydettiğiniz sesin adı. Doluysa listedeki sesin yerine geçer. |
| Avatar boyutu | Orta (%30), Küçük (%20) ya da Büyük (%40). Ekran yüksekliğine oranla. |
| Altyazı ekle | Evet ya da Hayır |

**Gönder**'e basın.

## 2. Anlatım metnini onaylayın (1. onay)

Anlatım metni hazırlanınca bir onay sayfası açılır. Sayfada metin, vurgulanacak düğmeler, **Hatalar** ve **Uyarılar** bulunur.

### Hatalar

Hata varsa metin bu hâliyle onaylanamaz. **Yeniden yazdır** seçin; hatalar bir sonraki denemeye kendiliğinden eklenir.

Hata sayılan durumlar:

- Metinde "soracağız", "bilinmiyor", "tahminen" gibi kesin olmayan ifadeler var.
- Metinde parantez, eğik çizgi, tırnak, ünlem ya da "vb." gibi kısaltmalar var. Bunlar seslendirmede doğru okunmaz.
- Bir cümle yarım kalmış.
- Metin 90 saniyeden uzun.

### Uyarılar

Uyarılar videoda bir eksik olduğunu gösterir:

- Bir düğme anlatılmamış ya da vurgulanmamış.
- Ekranın bazı bölümleri anlatılmamış.
- İşlemler menüsü anlatılmamış.
- Düğmeler soldan sağa sırayla anlatılmamış.

**Yeniden yazdır** seçerseniz bu uyarılar da bir sonraki denemeye eklenir.

"… kayıt görünüyor; KVKK fotoğraf onayında dikkatle bakın" uyarısı yalnızca bir hatırlatmadır, metinde eksik olduğu anlamına gelmez.

### Ne seçmeliyim?

| Durum | Seçim |
|---|---|
| Metin uygun | **Onaylıyorum, devam et** |
| Bir yerin değişmesi gerekiyor | **Yeniden yazdır**, *Not* alanına isteğinizi yazın (ör. "Ara düğmesini daha kısa anlat") |
| Metni kendim düzelteceğim | Düzeltilmiş metnin tamamını *Düzeltilmiş senaryo* alanına yapıştırın |

Metin en çok **5 kez** yeniden yazdırılabilir. Kendi düzelttiğiniz metin de aynı denetimden geçer.

Sayfadaki **Modül sorumlusuna sorulacaklar** listesini not alın. Bu maddeler videoda seslendirilmez, ilgili kişiye yazılı olarak sorulmalıdır.

## 3. Kişisel verileri kontrol edin (2. onay)

Ekran görüntülerindeki kişisel veriler (ad soyad, T.C. kimlik no, telefon vb.) bulanıklaştırılır, ardından KVKK kontrol sayfası açılır.

1. n8n'de `kvkk_foto_goster` akışını çalıştırın.
2. Çıkan sonuçta **Binary** sekmesini açıp **View** ile görüntülere bakın.
3. Karar verin:
   - Hiçbir görüntüde kişisel veri görünmüyorsa: **Onaylıyorum, devam et**
   - Görünüyorsa: **Reddediyorum, durdur** seçin ve nedenini not alanına yazın.

Neler kapatılır, neler açık kalır?

- **Kapatılır:** Tablolardaki kayıt satırları ve formlarda içi dolu kutular.
- **Açık kalır:** Sütun başlıkları, alan adları, sekme adları, düğmeler ve boş kutular.

## 4. Videonun hazırlanmasını bekleyin

Seslendirme, slayt videosu, anlatıcı videosu ve seçtiyseniz altyazı sırayla üretilir. Bu adım uzun sürebilir; akış en çok 2 saat bekler.

Video hazır olunca indirme sayfası açılır. Videonun bir kopyası sunucuda `data/outbox/` klasörüne de kaydedilir.

**Sonraki video için** formu yeniden açın ve Bölüm listesinden sıradakini seçin (`1a` → `1b` → `2a` …).

## Sık karşılaşılan hatalar

| Ekranda görünen mesaj | Ne yapmalı? |
|---|---|
| `Ayarlar > SENARYO.url boş` | Ayarlar düğümünde `SENARYO.url` satırına senaryo sunucusunun adresini yazın. |
| `Modül seçimi anlaşılmadı` ya da `Modül ya da bölüm seçimi anlaşılmadı` | Form açıkken katalog değişmiştir. Formu yeniden açıp seçin. |
| `Katalog oku (form)` adımında dosya bulunamadı | Sunucuda `/data/kaynak/ekranlar.json` yok. Kurulumdaki kaynak yükleme adımını yapın. |
| `İstem modelin bağlamına sığmıyor` | Ekranın ayrıntısı çok uzun. Metni kendiniz yazıp *Senaryo paketi* olarak yükleyin. |
| `Model boş yanıt verdi` | Ayarlar düğümündeki `SENARYO.model` adının sunucudaki adla aynı olduğunu ve sunucunun açık olduğunu kontrol edin. |
| `Model hata verdi: …` | Senaryo sunucusundan gelen hatadır. Giriş bilgisini ve `SENARYO.model` adını kontrol edin. |
| `Senaryo 5 denemede onaylanamadı` | Ayarlar düğümünde `SENARYO.maksDeneme` değerini artırın ya da metni kendiniz düzeltip yapıştırın. |
| `Metin çok uzun: … sn` | Yeniden yazdırırken not alanına "daha kısa yaz" yazın. |
| `LLM ön kontrolü başarısız` | Senaryo sunucusuna ulaşılamıyor. Adresi, sunucunun açık olduğunu ve `llm-gateway` giriş bilgisinin seçili olduğunu kontrol edin. |
| `Zipte beklenmeyen dosya` | `kaynak_yukle.json` akışının repodaki son hâlini yeniden içe aktarın. |
| Bir görüntü baştan sona bulanık | Tarama yanıtı eksik gelmiştir; görüntü güvenlik için tamamen kapatılır. Ayarlar düğümünde `KVKK.maksToken` değerini artırıp yeniden deneyin. |
| `ComfyUI … bitmedi` ya da `ComfyUI hata verdi` | ComfyUI'ın açık olduğunu ve ekran kartı belleğinin boş olduğunu kontrol edin. |

## Ayrıntısı anlatılan ekranlar

Şu ekranlarda kayıt formu, sekmeler ve İşlemler menüsü de videoya girer:

- EBYS → Gelen Evrak
- EBYS → Giden Evrak
- EBYS → Kurum İçi Gelen Evrak
- Sicil → İşlemler → Sicil Bilgileri
