<div align="center">

# Avatarlı Eğitim Videosu Üretim Akışı

Kurum içi uygulamaların ekranlarını anlatan, sağ altta konuşan bir anlatıcının bulunduğu kısa eğitim videolarını otomatik hazırlayan **n8n** akışı.

![n8n](https://img.shields.io/badge/n8n-akış-EA4B71?style=flat-square&logo=n8n&logoColor=white)
![ComfyUI](https://img.shields.io/badge/ComfyUI-TTS%20%2B%20avatar-4B5563?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-18%2B-339933?style=flat-square&logo=nodedotjs&logoColor=white)
![KVKK](https://img.shields.io/badge/KVKK-insan%20onaylı%20maskeleme-0F766E?style=flat-square)

[Nasıl çalışır?](#nasıl-çalışır) · [Kurulum](#kurulum) · [Kullanım](#kullanım) · [Kullanım kılavuzu](docs/kullanim_kilavuzu.md) · [Güvenlik](SECURITY.md)

</div>

---

## İçindekiler

- [Hakkında](#hakkında)
- [Nasıl çalışır?](#nasıl-çalışır)
- [Kullanılan bileşenler](#kullanılan-bileşenler)
- [Proje yapısı](#proje-yapısı)
- [Gerekenler](#gerekenler)
- [Kurulum](#kurulum)
- [Kullanım](#kullanım)
- [Akışta değişiklik yapmak](#akışta-değişiklik-yapmak)
- [Repoda bulunmayanlar](#repoda-bulunmayanlar)
- [Kişisel verilerin korunması](#kişisel-verilerin-korunması)
- [Katkı](#katkı)
- [Lisans](#lisans)

## Hakkında

Bir formu doldurursunuz; akış ekranı seçer, anlatım metnini hazırlar, ekran görüntülerindeki kişisel verileri kapatır, metni seslendirir ve anlatıcılı bir video üretir. Süreç iki yerde durur ve sizden onay ister: anlatım metni hazır olduğunda ve kişisel veriler kapatıldıktan sonra.

- Her video **tek bir ekranı** anlatır ve en çok **90 saniye** sürer.
- Üç başlangıç yolu vardır: **katalogdaki bir ekran** (senaryoyu akış yazar), **hazır senaryo paketi** (`.paket.json`) ya da **ekran kaydı ve anlatım metni**.
- Seslendirme ve anlatıcı videosu yerel sunucuda (ComfyUI) üretilir.

## Nasıl çalışır?

```mermaid
flowchart TD
    A[Form doldurulur] --> B[Ekran ve görüntüler seçilir]
    B --> C[Anlatım metni yazılır ve kurallara göre denetlenir]
    C --> D{1. ONAY<br/>Metin uygun mu?}
    D -- Yeniden yazdır --> C
    D -- Onayla --> E[Görüntülerdeki kişisel veriler bulanıklaştırılır]
    E --> F{2. ONAY<br/>Kişisel veri kaldı mı?}
    F -- Durdur --> X[Akış durur]
    F -- Onayla --> G[Seslendirme · Trendyol TTS]
    G --> H[Slayt videosu ve konuşan anlatıcı · ComfyUI]
    H --> I[İsteğe bağlı altyazı]
    I --> J[Video indirilir]
```

Akış kanvasındaki notlar adımları sırasıyla anlatır: **0. Yükleme**, **0a. Modül modu**, **0b. Slayt modu**, **1. Ayarlar ve hazırlık**, **2. KVKK taraması**, **3. Ses**, **4. Avatar**, **5. Yerleştirme ve çıktı**.

## Kullanılan bileşenler

| Görev | Model / araç | Nerede çalışır? | n8n giriş bilgisi |
|---|---|---|---|
| Akışı çalıştırmak, formları göstermek | n8n | Sunucu | — |
| Anlatım metnini yazmak, bağlantı ön kontrolü | `qwen3-vl-8b` | Senaryo sunucusu (`SENARYO.url`) | `llm-gateway` |
| Görüntülerdeki kişisel verileri bulmak (KVKK) | LLM (`KVKK.llmModel`) | KVKK tarama servisi (`KVKK.llmUrl`) | `kvkk-llm` |
| Metni seslendirmek | Trendyol TTS | ComfyUI (yerel) | — |
| Konuşan anlatıcı videosu | Wan 2.1 I2V 14B + InfiniteTalk | ComfyUI (yerel) | — |
| Video birleştirme, kare çıkarma, altyazı için yazıya dökme | FFmpeg ve konuşma tanıma | medya-worker (yerel) | — |
| Fotoğraflardaki değer alanlarını bulmak | Tesseract OCR | Kendi bilgisayarınız | — |

Kapalı olan: *Okunuşları sor* (`gemma3:27b`, Ollama) adımı `OKUNUS.llm = false` ile atlanır; okunuşlar yalnızca kurallarla düzeltilir.

## Proje yapısı

```
.
├── n8n/                                  n8n'e aktarılan akışlar ve akışı değiştiren betikler
│   ├── avatarli_egitim_videosu_slayt.json   Ana akış: videoyu baştan sona üretir
│   ├── kaynak_yukle.json                    Ekran listesini ve görüntüleri sunucuya yükler (kurulumda bir kez)
│   ├── kvkk_foto_goster.json                Maskelenmiş görüntüleri onaydan önce gösterir
│   ├── kod/                                 Akıştaki kod düğümlerinin kaynak dosyaları
│   ├── tek_ekran_ayarla.py                  kod/ ve istem şablonunu akışa gömer, .env'deki adresi yazar
│   ├── form_secmeli_yap.py                  Form sayfalarını ve seçeneklerini kurar
│   ├── ocr_maskesi_ekle.py                  OCR ile bulunan alanların maskelenmesini ekler
│   ├── video_kalitesi_ayarla.py             FFmpeg kodlama kalitesini ayarlar
│   ├── gereksizleri_temizle.py              Eski sürümlerden kalan düğümleri siler
│   ├── yayin_icin_temizle.py                GitHub'a yüklemeden önce adresleri ve kimlikleri çıkarır
│   └── dogrula_akis.js                      Akışı kendi verinizle sınar (Node.js)
├── senaryo/                              Ekran kataloğunu, istemleri ve senaryo paketlerini hazırlayan betikler
│   ├── istem/senaryo_istemi.md              Anlatım metninin nasıl yazılacağını tarif eden şablon
│   ├── sunucu_verisi.py                     Sunucuya yüklenecek kaynak klasörünü ve zip'leri üretir
│   ├── paketle.py                           Senaryodan .paket.json üretir
│   ├── kvkk_ocr.py                          Tesseract ile fotoğraflardaki değer alanlarını bulur
│   └── katalog_uret.py · istem_hazirla.py · detay_ozet.py
├── docs/
│   └── kullanim_kilavuzu.md              Adım adım kullanım ve hata çözümleri
├── assets/                               README görselleri (akış ekran görüntüsü, örnek video karesi)
├── .github/                              Hata bildirimi ve değişiklik isteği şablonları
├── .env.example                          Ayar dosyası örneği
├── CHANGELOG.md · CONTRIBUTING.md · SECURITY.md
└── README.md
```

> Betikler yolları repo köküne göre bulur (`n8n/kod/`, `senaryo/istem/`); klasör adlarını değiştirmeyin.

## Gerekenler

Akışın çalışacağı sunucuda:

| Bileşen | Akıştaki adresi | Not |
|---|---|---|
| n8n | — | Form tetikleyicisi 2.2 ve üstü |
| ComfyUI | `http://comfyui:8188` | Ayarlar düğümündeki `MODEL` dosyaları ve seslendirme eklentisi kurulu olmalı |
| medya-worker | `http://medya-worker:8090` | **Bu repoda yoktur, ayrıca kurulmalıdır.** n8n ile aynı `/data` klasörünü kullanmalı |
| Senaryo sunucusu | `.env` → `SENARYO_URL` | OpenAI uyumlu, görsel okuyabilen bir model |
| KVKK tarama servisi | Ayarlar → `KVKK.llmUrl` | Görsel okuyabilen bir LLM; Messages API biçimli uç nokta (`/v1/messages`, ör. LiteLLM ağ geçidi) |

Kendi bilgisayarınızda:

- **Python 3.10+**: betikleri çalıştırmak için.
- **Tesseract OCR** (Türkçe dil paketiyle; Windows'ta `C:\Program Files\Tesseract-OCR`): yoksa betik uyarır ve yalnızca LLM taraması kalır.
- **Node.js 18+**: yalnızca `n8n/dogrula_akis.js` ile sınamak için.

## Kurulum

**1. Repoyu indirin**

```bash
git clone https://github.com/yildirimbelediyesi/egitim-videosu-n8n 
cd egitim-videosu-n8n
```

**2. Ayar dosyasını oluşturun ve `SENARYO_URL` satırını doldurun**

```bash
cp .env.example .env
```


**3. Sunucu adresini akışa yazın** (isterseniz bu adımı atlayıp 5. adımda n8n içinden yazabilirsiniz)

```bash
python n8n/tek_ekran_ayarla.py n8n/avatarli_egitim_videosu_slayt.json n8n/avatarli_egitim_videosu_slayt.json
```

> Adres eklenmiş akışı GitHub'a yüklemeden önce [temizleyin](#akışta-değişiklik-yapmak).

**4. Akışları n8n'e aktarın**: **Workflows → Import from File** ile `n8n/` klasöründeki üç `.json` dosyasını sırayla içe aktarın.

**5. Ayarlar düğümünü doldurun**

| Satır | Ne yazılmalı? |
|---|---|
| `SENARYO.url` | Senaryo sunucusunun adresi (3. adımı yaptıysanız doludur) |
| `KVKK.llmUrl` | KVKK tarama servisinin adresi; `<llm-ag-gecidi>` kısmını değiştirin |
| `KVKK.llmModel` | Tarama servisindeki modelin adı; dosyada `<model-adi>` yazan kısmı değiştirin |
| `MODEL` bölümü | ComfyUI'daki dosya adlarınız farklıysa düzeltin |

**6. Giriş bilgilerini tanımlayın**: Repoda şifre ya da anahtar yoktur. n8n'de **Credentials → Add credential → Header Auth** ile şu ikisini oluşturun:

| Ad | Kullanan adımlar | İçerik |
|---|---|---|
| `llm-gateway` | Senaryo yaz, LLM bağlantısını kontrol et, KVKK kuyruğa al, Okunuşları sor | Senaryo sunucusunun anahtarı |
| `kvkk-llm` | KVKK LLM'e gönder | KVKK tarama servisinin anahtarı |

Adlar birebir aynıysa n8n bunları ilgili adımlara kendisi bağlar; bağlamazsa adımı açıp listeden seçin.

**7. Ekran listesini yükleyin**

```bash
python senaryo/sunucu_verisi.py
```

Komut `sunucu_verisi/yukle/` altında `kaynak_1_7.zip`, `kaynak_2_7.zip` gibi dosyalar üretir. **Kaynak yükle** akışını etkinleştirip formundan zip'leri adlarını değiştirmeden, birer birer yükleyin.

**8. Akışı açın**: Ana akışta **Active** düğmesini açın. **Form: yeni video** adımının adresi, video üretme formunuzdur.

## Kullanım

1. Formu açın ve **Katalogdaki bir ekran** seçin. Sonraki sayfalarda modülü ve bölümü (ör. `1a · Gelen Evrak (liste + 2 fotoğraf)`) açılır listeden seçin.
2. Son sayfada anlatıcı görselini yükleyin; ses, avatar boyutu ve altyazıyı seçip **Gönder**'e basın.
3. **1. onay:** Anlatım metnini okuyun. Uygunsa onaylayın, değilse **Yeniden yazdır** seçip notunuzu yazın.
4. **2. onay:** `kvkk_foto_goster` akışıyla görüntülere bakın. Kişisel veri görünmüyorsa onaylayın, görünüyorsa durdurun.
5. Video hazırlanınca indirme sayfası açılır. Uzun videolarda bu adım bir iki saat sürebilir.

Ayrıntılı anlatım ve hata çözümleri: [docs/kullanim_kilavuzu.md](docs/kullanim_kilavuzu.md)

## Akışta değişiklik yapmak

1. Değiştirdiğiniz akışı n8n'den indirin (**⋯ → Download**).
2. Kod düğümlerini ve istem şablonunu güncelleyin:

   ```bash
   python n8n/tek_ekran_ayarla.py "<INDIRILEN_DOSYA>.json" n8n/avatarli_egitim_videosu_slayt.json
   ```

3. Form sayfalarını değiştirdiyseniz `n8n/form_secmeli_yap.py`, eski sürümden gelen bir akışsa `n8n/gereksizleri_temizle.py` betiğini aynı biçimde çalıştırın (ikisi de tekrar çalıştırılabilir).
4. **GitHub'a yüklemeden önce** adresleri ve kimlikleri çıkarın:

   ```bash
   python n8n/yayin_icin_temizle.py n8n/avatarli_egitim_videosu_slayt.json n8n/avatarli_egitim_videosu_slayt.json
   ```

   Betik `SENARYO.url` ve `KVKK.llmUrl` satırlarını yer tutucuya çevirir, giriş bilgisi ve kurulum kimliklerini siler, form adreslerinin kimliklerini değiştirir. Dosyada izin verilmeyen bir adres kalırsa hiçbir şey yazmadan durur.

Betikler hedef dosyanın önceki hâlini `n8n/yedek/` altına kopyalar; bu klasör repoya girmez.

## Repoda bulunmayanlar

Kişisel veri ya da kuruma özel bilgi içerebildiği için aşağıdakiler **bilerek eklenmemiştir** (`.gitignore`):

- ekran görüntüleri ve fotoğraflar, ekran listesi (`ekranlar.json`, `katalog.md`),
- senaryo paketleri, örnek anlatım metinleri, sınama verisi ve akış yedekleri,
- `.env`, şifreler ve anahtarlar.

Bu nedenle `senaryo/` betikleri ve `n8n/dogrula_akis.js` ancak kendi verinizle çalışır.

## Kişisel verilerin korunması

- Ekran görüntüleri, kişisel verilerin bulunması için KVKK tarama servisine gönderilir. Bu servisi kurumunuzun veri güvenliği kurallarına uygun seçin.
- Taramada sorun çıkan görüntü güvenlik için tamamen bulanıklaştırılır; örnekleme tüm kareleri taramadığı için **insan onayı zorunludur**.
- Doğrulanmamış bilgi videoda seslendirilmez, yalnızca "Modül sorumlusuna sorulacaklar" listesine yazılır.

Güvenlik açığı ya da sızan veri bildirimi için: [SECURITY.md](SECURITY.md)

## Katkı

Değişiklik önermeden önce [CONTRIBUTING.md](CONTRIBUTING.md) dosyasını okuyun. Sürüm notları: [CHANGELOG.md](CHANGELOG.md)

