"""n8n'den dışa aktarılan avatarlı eğitim akışını "her video tek ekran" düzenine getirir.

Kullanım (veri/ klasöründen):
    python n8n/tek_ekran_ayarla.py "<n8n'den indirilen akış.json>" n8n/avatarli_egitim_videosu_slayt.json
    python n8n/tek_ekran_ayarla.py <kaynak> <hedef> --senaryo-url https://<sunucu>/v1/chat/completions

Senaryo sunucusunun adresi koda gömülmez. Sırasıyla şuradan alınır: --senaryo-url, SENARYO_URL ortam
değişkeni ya da veri/.env dosyasındaki SENARYO_URL satırı, kaynak akıştaki Ayarlar > SENARYO.url. Hiçbiri yoksa boş kalır; n8n'de Ayarlar düğümünde
SENARYO.url satırına yazılır (boşsa akış "Senaryo isteği hazırla" adımında açık bir hatayla durur).

Akış n8n'de değişince güncel hâlini dışa aktarıp (⋯ > Download) bu betiği yeniden çalıştırın. Betik hem
ilk sürüm akışa hem de daha önce yamalanmış akışa uygulanabilir; sonuç aynıdır.

Yapılanlar:
  * Ayarlar > SENARYO: ekranSayisi = 1 (bir bölüm = bir ekran = bir video); model qwen3-vl-8b, OpenAI uyumlu
    sunucu (SENARYO.url), bağlam 16384 token, yanıt sınırı ve sıcaklık
  * Ayarlar > OKUNUS.llm = false (Ollama'ya özgü /api/chat okunuş isteği kapanır; kurallar çalışmaya devam eder)
  * Ayarlar > KVKK: yalnızca Ollama satırları değişir (url :11434 ise boşaltılır ve SENARYO.url kullanılır, model
    qwen3-vl:30b → qwen3-vl-8b); LLM ön kontrolü de böylece senaryo sunucusuna gider. "Ollama modelini boşalt"
    devre dışı. LLM satırları (saglayici, llmUrl, llmModel) değişmez.
  * "Senaryo yaz" isteği KVKK adresine değil SENARYO.url'ye gider (kimlik bilgisi aynı kalır)
  * "Bölüm ekranları": n8n/kod/bolum_ekranlari.js (ekran ayrıntısı "detay" istem girdisine eklenir)
  * "Senaryo isteği hazırla": n8n/kod/senaryo_istegi.js + senaryo/istem/senaryo_istemi.md şablonu
  * "Senaryoyu denetle" ve "Senaryo kararı": n8n/kod/senaryo_denetimi.js (anlatılmayan düğme, önemli bölüm ve
    İşlemler menüsü uyarısı; konuşmada meta cümle ve yapay sese uygun olmayan işaret hatası)
  * Form açıklaması ve Bölüm alanı ipucu
  * KVKK fotoğraf sahneleri: istem form ile tabloyu ayırır (etiket, açılır liste değeri, kurum adı işaretlenmez);
    fotoğrafta yalnız kişisel tablo sütunları kapanır, tablo başlıkları açık kalır (liste görüntüsü eskisi gibi)

Dokunulmayanlar (betik bunları sınar): düğüm adları ve sayısı, bağlantılar, kimlik bilgisi eşlemeleri,
KVKK'nın LLM satırları, yukarıdakiler dışındaki bütün düğümler (KVKK LLM, TTS, avatar, altyazı).
Beklenen kod bulunamazsa hiçbir şey yazmadan durur. Hedef dosya varsa önce n8n/yedek/ altına kopyalanır.
"""
import argparse
import copy
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
KOD = KOK / 'n8n' / 'kod'
SABLON = KOK / 'senaryo' / 'istem' / 'senaryo_istemi.md'
DEGISEN = {'Ayarlar', 'Bölüm ekranları', 'Senaryo isteği hazırla', 'Senaryoyu denetle', 'Senaryo kararı',
           'Senaryo yaz', 'Form: yeni video', 'Ollama modelini boşalt', 'API kontrollerini tamamla',
           'Dosyaları hazırla', 'KVKK isteklerini hazırla', 'KVKK durumu', 'Foto maskeleme komutları',
           'KVKK insan kontrolü'}


SENARYO_URL_IFADE = ("={{ String($('Ayarlar').first().json.senaryo.url).trim().replace(/\\/+$/, '')"
                     ".replace(/\\/v1(\\/chat)?\\/completions$|\\/v1$/, '') + '/v1/chat/completions' }}")


class Durdur(Exception):
    pass


def bekle(kosul, mesaj):
    if not kosul:
        raise Durdur(mesaj)


def dugum(d, ad):
    r = [n for n in d['nodes'] if n['name'] == ad]
    bekle(len(r) == 1, f'"{ad}" düğümü bulunamadı ya da birden fazla')
    return r[0]


def blok(kod, ad):
    """Ayarlar'daki `const AD = { ... };` bloğu (başlangıç, bitiş)."""
    m = re.search(r'const ' + ad + r' = \{\n.*?\n\};\n', kod, re.S)
    bekle(m, f'Ayarlar: {ad} bloğu bulunamadı')
    return m


def deger(metin, anahtar, varsayilan):
    m = re.search(r'\n\s*' + anahtar + r':\s*([^,\n]+),', metin)
    return m[1].strip() if m else varsayilan


def senaryo_blogu(kod, url):
    m = blok(kod, 'SENARYO')
    eski = m[0]
    bekle('karakterSn' in eski and 'maksDeneme' in eski, 'Ayarlar: SENARYO bloğunda karakterSn/maksDeneme yok')
    if url is None:
        url = json.loads(deger(eski, 'url', "''").replace("'", '"'))
    yeni = (
        "const SENARYO = {\n"
        f"  url: {json.dumps(url, ensure_ascii=False).replace(chr(34), chr(39))},"
        "                // OpenAI uyumlu sunucu: https://<sunucu>/v1/chat/completions (Header Auth: Senaryo yaz düğümündeki)\n"
        "  model: 'qwen3-vl-8b',   // sunucudaki model adı\n"
        "  baglamToken: 16384,     // modelin bağlamı; istem + yanıt buna sığmalı\n"
        "  maksToken: 3000,        // yanıt sınırı; istem uzunsa bağlama göre küçültülür\n"
        "  sicaklik: 0.3,          // düşük = kurallara daha sıkı uyar\n"
        "  ekranSayisi: 1,         // bölüm başına ekran: her video tek ekran (senaryo/istem_hazirla.py ile aynı olmalı)\n"
        f"  karakterSn: {deger(eski, 'karakterSn', '13')},         // TTS okuma hızı tahmini; süre denetimi için\n"
        f"  maksDeneme: {deger(eski, 'maksDeneme', '5')},          // yeniden yazdırma sınırı\n"
        "};\n")
    yeni_kod = kod[:m.start()] + yeni + kod[m.end():]
    # Bloğun üstündeki açıklama satırı (eski: "senaryoyu sunucudaki Ollama yazar (KVKK ile aynı adres ...)")
    yeni_kod = re.sub(r'// Formda Modül seçilince senaryoyu[^\n]*\n(?=const SENARYO)',
                      '// Formda Modül seçilince senaryoyu OpenAI uyumlu sunucudaki model yazar (KVKK ayarlarından bağımsız)\n',
                      yeni_kod)
    return yeni_kod


def okunus_kapat(kod):
    m = blok(kod, 'OKUNUS')
    bekle(re.search(r'\n  llm: (true|false),', m[0]), 'Ayarlar: OKUNUS.llm satırı bulunamadı')
    yeni = re.sub(r'\n  llm: true,( *)//[^\n]*', "\n  llm: false,             // Ollama'ya özgü /api/chat isteği; OpenAI uyumlu sunucuda kapalı (yalnız kurallar)", m[0])
    return kod[:m.start()] + yeni + kod[m.end():]


LLM_SATIRLARI = r'\n  (saglayici|llmUrl|llmModel):[^\n]*'
SUNUCU_ATAMA = (
    "// Ollama kapalı: KVKK'nın sunucu yolu (LLM dışındaki seçenek) ve LLM ön kontrolü de senaryo sunucusunu kullanır.\n"
    "// Adres hangi biçimde yazılırsa yazılsın /v1/chat/completions ucuna tamamlanır.\n"
    "const sohbetUcu = u => String(u || '').trim().replace(/\\/+$/, '').replace(/\\/v1(\\/chat)?\\/completions$|\\/v1$/, '') + '/v1/chat/completions';\n"
    "if (SENARYO.url) SENARYO.url = sohbetUcu(SENARYO.url);\n"
    "if (!KVKK.url) KVKK.url = SENARYO.url;\n")


def kvkk_sunucusu(kod):
    """KVKK bloğunda yalnızca Ollama satırları değişir: url (11434 ise boşaltılır → SENARYO.url) ve model.
    LLM satırları (saglayici, llmUrl, llmModel) aynen kalır."""
    m = blok(kod, 'KVKK')
    eski = m[0]
    bekle(re.search(r"\n  url: '[^'\n]*',", eski) and re.search(r"\n  model: '[^'\n]*',", eski), 'Ayarlar: KVKK.url/model satırı bulunamadı')
    yeni = re.sub(r"\n  url: '[^'\n]*:11434[^'\n]*',[^\n]*",
                  "\n  url: '',                // boşsa SENARYO.url (OpenAI uyumlu sunucu); Ollama kapalı", eski)
    yeni = re.sub(r"\n  model: 'qwen3-vl:30b',[^\n]*", "\n  model: 'qwen3-vl-8b',   // görsel okuyan model (senaryo sunucusundaki)", yeni)
    bekle(re.findall(LLM_SATIRLARI, eski) == re.findall(LLM_SATIRLARI, yeni), 'Ayarlar: LLM satırları değişti (olmamalı)')
    kod = kod[:m.start()] + yeni + kod[m.end():]
    # Bloğun üstündeki eski açıklama ("Kareler doğrudan sunucudaki Ollama'ya gider ... qwen3-vl:30b ...")
    kod = re.sub(r"// Kareler doğrudan sunucudaki Ollama'ya gider\.[^\n]*\n(?://[^\n]*\n)*?(?=const KVKK)",
                 "// KVKK taraması LLM ile yapılır (saglayici: 'llm'). 'ollama' seçilirse kareler url/model satırlarındaki\n"
                 "// OpenAI uyumlu sunucuya gider (boşsa SENARYO.url). \"LLM bağlantısını kontrol et\" ve \"KVKK kuyruğa al\"\n"
                 "// düğümlerinde aynı Header Auth seçili olmalı (llm-gateway). Anahtar burada tutulmaz.\n", kod)
    if SUNUCU_ATAMA not in kod:
        bitis = '// ==================================================================================\n'
        bekle(kod.count(bitis) == 1, 'Ayarlar: ayar bloğunun bitiş çizgisi bulunamadı')
        kod = kod.replace(bitis, bitis + SUNUCU_ATAMA)
    return kod


def fonksiyonu_degistir(kod, ad, fonksiyon):
    bas = kod.find('function senaryoyuDenetle(')
    bekle(bas >= 0, f'{ad}: senaryoyuDenetle fonksiyonu bulunamadı')
    son = kod.find('\n}\n', bas)
    bekle(son > bas, f'{ad}: senaryoyuDenetle fonksiyonunun sonu bulunamadı')
    kalan = kod[son + 3:]
    bekle('senaryoyuDenetle(' in kalan and "$('Bölüm ekranları')" in kalan, f'{ad}: fonksiyon çağrısı bulunamadı')
    return kod[:bas] + fonksiyon.rstrip('\n') + '\n' + kalan


def ayarla(d, url):
    sablon = SABLON.read_text(encoding='utf-8')
    for yer in ['{{MODUL}}', '{{BOLUM}}', '{{SISTEM}}', '{{SONRAKI_KURAL}}', '{{EKRANLAR}}', '# Örnek senaryo']:
        bekle(yer in sablon, f'şablonda {yer} yok')

    # 1. Ayarlar: SENARYO, OKUNUS ve KVKK'nın Ollama satırları; LLM satırları aynen kalmalı
    p = dugum(d, 'Ayarlar')['parameters']
    kvkk = blok(p['jsCode'], 'KVKK')[0]
    bekle('saglayici:' in kvkk, 'Ayarlar: KVKK.saglayici bulunamadı')
    p['jsCode'] = kvkk_sunucusu(okunus_kapat(senaryo_blogu(p['jsCode'], url)))

    # 1b. Ollama'ya özgü düğümler: model boşaltma (/api/generate) devre dışı, ön kontrol mesajı sunucuya göre
    # (n8n/gereksizleri_temizle.py bu düğümü akıştan çıkarır; çıkarılmışsa atlanır)
    if any(x['name'] == 'Ollama modelini boşalt' for x in d['nodes']):
        n = dugum(d, 'Ollama modelini boşalt')
        bekle('/api/generate' in n['parameters'].get('url', ''), 'Ollama modelini boşalt: /api/generate bulunamadı')
        n['disabled'] = True
        n['notes'] = "Ollama kapalı; OpenAI uyumlu sunucuda /api/generate yok. Devre dışı (veri olduğu gibi geçer)."
    p = dugum(d, 'API kontrollerini tamamla')['parameters']
    for eski, yeni in [('modelinin sunucuda kurulu olduğunu (ollama list) kontrol edin.',
                        'modelinin senaryo sunucusunda (Ayarlar > SENARYO.url) çalıştığını kontrol edin.'),
                       ('(ör. qwen3-vl:30b)', '(ör. qwen3-vl-8b)')]:
        bekle(eski in p['jsCode'] or yeni in p['jsCode'], f'API kontrollerini tamamla: "{eski}" bulunamadı')
        p['jsCode'] = p['jsCode'].replace(eski, yeni)

    # 2. Bölüm ekranları
    p = dugum(d, 'Bölüm ekranları')['parameters']
    for parca in ["getBinaryDataBuffer(0, 'data')", 'istemGirdisi', 'sonrakiKural', 'bolumSayisi']:
        bekle(parca in p['jsCode'], f'Bölüm ekranları: {parca} bulunamadı')
    p['jsCode'] = (KOD / 'bolum_ekranlari.js').read_text(encoding='utf-8')

    # 3. Senaryo isteği hazırla (şablon gömülür)
    p = dugum(d, 'Senaryo isteği hazırla')['parameters']
    for parca in ['const SABLON = ', "$('Senaryo kararı').isExecuted", 'geriBildirim', 'oncekiTaslak']:
        bekle(parca in p['jsCode'], f'Senaryo isteği hazırla: {parca} bulunamadı')
    kod = (KOD / 'senaryo_istegi.js').read_text(encoding='utf-8')
    bekle(kod.count('"__SABLON__"') == 1, 'senaryo_istegi.js: "__SABLON__" yer tutucusu yok')
    p['jsCode'] = kod.replace('"__SABLON__"', json.dumps(sablon, ensure_ascii=False))

    # 4. Senaryo denetimi (iki düğümde aynı fonksiyon)
    fonksiyon = (KOD / 'senaryo_denetimi.js').read_text(encoding='utf-8')
    bekle('\n}\n' not in fonksiyon.rstrip('\n'), 'senaryo_denetimi.js: fonksiyon içinde sütun başında "}" olmamalı')
    for ad in ['Senaryoyu denetle', 'Senaryo kararı']:
        p = dugum(d, ad)['parameters']
        p['jsCode'] = fonksiyonu_degistir(p['jsCode'], ad, fonksiyon)

    # 5. Senaryo yaz: OpenAI uyumlu sunucu (kimlik bilgisi değişmez)
    # Adres hangi biçimde yazılırsa yazılsın (kök, /v1, /v1/completions) istek sohbet ucuna gider; vLLM'in
    # /v1/completions ucu "messages" değil "prompt" bekler ve "Either prompt or prompt_embeds" hatası verir.
    p = dugum(d, 'Senaryo yaz')['parameters']
    bekle(p.get('url') in ("={{ $('Ayarlar').first().json.kvkk.url }}", "={{ $('Ayarlar').first().json.senaryo.url }}", SENARYO_URL_IFADE),
          'Senaryo yaz: beklenen url ifadesi bulunamadı')
    p['url'] = SENARYO_URL_IFADE

    # 6. Form metinleri (seçmeli formda modül ve bölüm açılır listedir: n8n/form_secmeli_yap.py; metinlere dokunulmaz)
    if not any(n['name'] == 'Form: modül' for n in d['nodes']):
        p = dugum(d, 'Form: yeni video')['parameters']
        yeni = ('(3) Modül + bölüm + avatar: her bölüm tek bir ekranı anlatan bir video olur (bölüm numaraları '
                'senaryo/katalog.md içinde); senaryoyu sunucudaki model yazar, siz onaylarsınız.')
        eski = '(3) Modül + bölüm + avatar: senaryoyu sunucudaki model yazar, siz onaylarsınız.'
        bekle(yeni in p['formDescription'] or eski in p['formDescription'], 'Form: (3) numaralı açıklama bulunamadı')
        p['formDescription'] = p['formDescription'].replace(eski, yeni)
        alan = [a for a in p['formFields']['values'] if a['fieldLabel'] == 'Bölüm']
        bekle(len(alan) == 1, 'Form: Bölüm alanı bulunamadı')
        # Bölüm artık metin: fotoğrafı çok olan ekranlar parçalara bölünür (1a, 1b)
        alan[0].pop('fieldType', None)
        alan[0]['placeholder'] = '1 ya da parçalı ekranda 1a, 1b (numaralar senaryo/katalog.md içinde)'
    p = dugum(d, 'Dosyaları hazırla')['parameters']
    eski = ("  const bolum = Number(it.json?.['Bölüm'] || 1);\n"
            "  if (!Number.isInteger(bolum) || bolum < 1) throw new Error('Bölüm 1, 2, 3… gibi bir tam sayı olmalı.');\n")
    yeni = ("  const bolum = String(it.json?.['Bölüm'] ?? '').trim().toLocaleLowerCase('tr') || '1';   // 1, 2 ya da parçalı ekranda 1a, 1b\n"
            "  if (!/^[1-9]\\d*[a-z]?$/.test(bolum)) throw new Error('Bölüm 1, 2, 3… ya da parçalı ekranlarda 1a, 1b gibi yazılmalı.');\n")
    bekle(eski in p['jsCode'] or yeni in p['jsCode'], 'Dosyaları hazırla: Bölüm denetimi bulunamadı')
    p['jsCode'] = p['jsCode'].replace(eski, yeni)
    # Yeniden yazdırmada önceki taslağın sahne görselleri de modele gider
    p = dugum(d, 'Senaryo kararı')['parameters']
    eski, yeni = '({ tur: x.tur, menu_id: x.menu_id, kart:', '({ tur: x.tur, menu_id: x.menu_id, gorsel: x.gorsel, kart:'
    bekle(eski in p['jsCode'] or yeni in p['jsCode'], 'Senaryo kararı: önceki taslak bulunamadı')
    p['jsCode'] = p['jsCode'].replace(eski, yeni)

    # 7. KVKK: fotoğraf sahneleri (detay formu, açılır pencere) tümüyle değil, yalnız kişisel alanlarıyla bulanıklaşır
    kvkk_fotograf(d)


def degistir(p, alan, ad, eski, yeni):
    """Metni bir kez değiştirir; zaten değişmişse dokunmaz (betik yamalı akışa yeniden uygulanabilir)."""
    if yeni in p[alan]:
        return
    bekle(p[alan].count(eski) == 1, f'{ad}: beklenen kod bulunamadı: {eski[:60]!r}')
    p[alan] = p[alan].replace(eski, yeni)


# KVKK isteminde form ve tablo ayrımı. Eski istem "GÖRÜNEN HER sütunu" istiyordu; modelin form etiketlerini de
# sütun sayması ve Ayarlar > KVKK.tablo = 'tumu' ile her sütunun bulanıklaşması fotoğrafın tamamını kapatıyordu.
KVKK_ISTEM = [
    ("TABLOLAR VE LİSTELER: Ekranda tablo veya liste varsa KVKK değerlendirmesini SÜTUN SÜTUN yap.\nGÖRÜNEN HER sütunu",
     "TABLOLAR VE LİSTELER: Ekranda tablo veya liste varsa KVKK değerlendirmesini SÜTUN SÜTUN yap.\n"
     "Tablo, üstte başlık satırı ve altında veri satırları olan ızgaradır. Form alanlarının etiketleri (solda Tarih,\n"
     "Konu, Açıklama gibi etiket, sağında değer kutusu), sekme adları ve düğmeler sütun DEĞİLDİR; columns'a yazma.\n"
     "GÖRÜNEN HER tablo sütununu"),
    ("(soyadı büyük harfli) yazılar kişi adıdır.\n",
     "(soyadı büyük harfli) yazılar kişi adıdır.\n"
     "FORMLAR (kayıt detayı, açılır pencere): içi DOLU her değer kutusunu (metin kutusu, açılır liste, tarih, arama\n"
     "kutusu, açıklama gibi her giriş alanı) \"fields\" listesinde ver: \"bbox\" yalnız değer kutusunun kutusu, solundaki\n"
     "etiket dahil değil. Boş kutuları, alan etiketlerini, sekme adlarını, düğmeleri ve tablo başlık satırındaki süzgeç\n"
     "kutularını yazma. Tablo hücreleri fields'e girmez, tablo columns ile verilir.\n"),
    ('{\"regions\":[{\"category\":\"face\",\"bbox\":[100,200,300,400],\"uncertain\":false}],\"columns\":[{\"header\":\"Gönderen\",\"bbox\":[500,80,640,110],\"bottom\":950,\"kisisel\":true}]}',
     '{\"regions\":[{\"category\":\"face\",\"bbox\":[100,200,300,400],\"uncertain\":false}],\"columns\":[{\"header\":\"Gönderen\",\"bbox\":[500,80,640,110],\"bottom\":950,\"kisisel\":true}],\"fields\":[{\"bbox\":[150,300,420,330]}]}'),
    ('Hiç aday ve tablo yoksa {\"regions\":[],\"columns\":[]} döndür.',
     'Hiç aday, tablo ve dolu alan yoksa {\"regions\":[],\"columns\":[],\"fields\":[]} döndür.'),
    ("Çok sayıda kişisel bilgi içeren bir belge için\nbelge alanını tek kutuda verebilirsin.",
     "Fotoğrafı ya da taraması görünen, çok sayıda kişisel bilgi\n"
     "içeren kâğıt belge için belge alanını tek kutuda verebilirsin; uygulama ekranı (form, liste) belge değildir,\n"
     "tamamını tek kutuda verme."),
]

KVKK_DURUMU = [
    ("const requests = $('KVKK isteklerini hazırla').all().map(i => i.json);\n",
     "const requests = $('KVKK isteklerini hazırla').all().map(i => i.json);\n"
     "// Slayt modunda üst bandı korunan sahne liste görüntüsüdür; diğerleri fotoğraftır (detay formu, açılır pencere).\n"
     "// Fotoğrafta yalnız gerçek tablonun (aynı satırda en az iki başlık) sütunları şeritle kapanır, başlıklar açık kalır;\n"
     "// tek başına duran \"başlık\" form etiketidir. Formun içi dolu kutuları (model \"fields\" listesinde verir) kapanır.\n"
     "const fotoSahne = k => !!a.slayt && !($('Senaryo').first().json.sahneler?.[k]?.korunan || []).length;\n"),
    ("const KISI_SUTUNU = /olu[sş]turan|g[oö]nder|", "const KISI_SUTUNU = /olu[sş]turan|kimden|^kime|g[oö]nder|"),
    ("function sutunBirlestir(kutular) {", "function sutunBirlestir(kutular, aralik = 0.35) {"),
    ("bosluk > 0.35 * e.H) continue;", "bosluk > aralik * e.H) continue;"),
    ("  seen.add(frame.k);\n  const response = responses[i].json;\n",
     "  seen.add(frame.k);\n  const foto = fotoSahne(frame.k);\n  const response = responses[i].json;\n"),
    ("  basliklar.forEach((s, i) => {\n", "  const acik = [];   // fotoğrafta maskeden çıkarılacak tablo başlıkları [x, y, w, h]\n  basliklar.forEach((s, i) => {\n"),
    ("    const gen = s.hb[2] - s.hb[0];\n",
     "    if (foto && s.hb[3] - s.hb[1] <= 60) acik.push([Math.floor(s.hb[0] * e.W / 1000), Math.floor(s.hb[1] * e.H / 1000),\n"
     "      Math.ceil((s.hb[2] - s.hb[0]) * e.W / 1000), Math.ceil((s.hb[3] - s.hb[1]) * e.H / 1000)]);\n"
     "    if (foto && !sol && !sag) return;\n"
     "    const gen = s.hb[2] - s.hb[0];\n"),
    # Fotoğrafta sütun, altında aynı hizada başlayan başka başlıkta (başka tablo ya da form alanı) biter; altında
    # başlık yoksa sayfanın sonuna iner (model liste fotoğrafında tablonun altını kısa verebiliyor).
    ("    const x1 = sag ? (s.hb[2] + sag.hb[0]) / 2 : s.hb[2] > 950 ? 1000 : s.hb[2] + gen * 0.25;\n",
     "    const x1 = sag ? (s.hb[2] + sag.hb[0]) / 2 : s.hb[2] > 950 ? 1000 : s.hb[2] + gen * 0.25;\n"
     "    const alttaki = basliklar.filter(o => o.hb[1] >= s.hb[3] && o.hb[0] < x1 && o.hb[2] > x0).map(o => o.hb[1]);\n"
     "    const sinir = !foto ? s.alt : alttaki.length ? Math.min(s.alt, ...alttaki) : 1000;\n"),
    ("    const bottom = Math.min(e.H, Math.ceil(s.alt * e.H / 1000) + a.kvkk.payPx);\n",
     "    const bottom = Math.min(e.H, Math.ceil(sinir * e.H / 1000) + (foto && sinir < s.alt ? 0 : a.kvkk.payPx));\n"),
    ("|^isim|personel|kullan[ıi]c[ıi]|", "|^isim|person|adres|mahalle|cadde|sokak|parsel|kullan[ıi]c[ıi]|"),
    # KVKK.tablo = 'tumu' iken fotoğrafta da verisi olan her sütun kapanır. 'kisisel' seçilirse fotoğrafta modelin
    # "kisisel" kararı kullanılmaz (aynı listenin fotoğraflarında tutarsız); başlık adı ve kişi verisi kutusu belirler.
    ("    if (a.kvkk.tablo !== 'tumu' && !s.kisisel && !hucreVar && !KISI_SUTUNU.test(s.ad.toLocaleLowerCase('tr'))) return;\n",
     "    const kisiHucre = hucreler.some(b => KISI_HUCRE.has(b.category) && b.x + b.width / 2 >= x && b.x + b.width / 2 <= right\n"
     "      && b.y + b.height / 2 >= y && b.y + b.height / 2 <= bottom);\n"
     "    const kisiAdi = KISI_SUTUNU.test(s.ad.toLocaleLowerCase('tr'));\n"
     "    if (a.kvkk.tablo !== 'tumu' && (foto ? !kisiAdi && !kisiHucre : !s.kisisel && !hucreVar && !kisiAdi)) return;\n"),
    ("const SUTUN = new Set([", "const KISI_HUCRE = new Set(['person_name','identity_number','phone','email','signature','personal_address','financial_data']);\n"
     "const SUTUN = new Set(["),
    # Fotoğrafta form alanları alt alta durur; uzak alanların kutuları birleşip aradaki seçim kutularını kapatmasın.
    ("  frames.push({ k: frame.k, t: frame.t, regions: sutunBirlestir(boxes) });",
     "  frames.push({ k: frame.k, t: frame.t, regions: [...sutunBirlestir(boxes, foto ? 0.05 : 0.35), ...dolu], ...(foto ? { acik } : {}) });"),
    # Fotoğraftaki formun içi dolu kutuları (etiketler açık kalsın diye kutu payı küçük)
    ("  if (gecersiz) {\n",
     "  const dolu = [];\n"
     "  for (const f of foto && Array.isArray(data.fields) ? data.fields.slice(0, 200) : []) {\n"
     "    let b = Array.isArray(f?.bbox) && f.bbox.length === 4 ? f.bbox.map(Number) : null;\n"
     "    if (!b || !b.every(Number.isFinite)) { gecersiz = true; continue; }\n"
     "    if (b[2] <= b[0] || b[3] <= b[1]) b = [b[0], b[1], b[0] + b[2], b[1] + b[3]];\n"
     "    if (piksel) b = b.map((v, j) => v * 1000 / frame.boyut[j % 2]);\n"
     "    b = b.map(v => Math.min(1000, Math.max(0, v)));\n"
     "    if (b[2] <= b[0] || b[3] <= b[1]) { gecersiz = true; continue; }\n"
     "    const x = Math.max(0, Math.floor(b[0] * e.W / 1000) - 2), y = Math.max(0, Math.floor(b[1] * e.H / 1000) - 2);\n"
     "    dolu.push({ category: 'private_screen_data', uncertain: false, x, y,\n"
     "      width: Math.min(e.W, Math.ceil(b[2] * e.W / 1000) + 2) - x, height: Math.min(e.H, Math.ceil(b[3] * e.H / 1000) + 2) - y });\n"
     "  }\n"
     "  if (gecersiz) {\n"),
    # Liste tablosunda (aynı satırda en az beş başlık, ekranın en az %60'ı) model kenardaki sütunları columns'a
    # yazmayabiliyor (Gelen Evrak süzgeç fotoğrafında Tamamlanma sütunu açık kaldı). İlk ve son sütunun şeridi
    # ekranın kenarına uzar; aradaki atlanan sütunlar zaten komşu başlıkların ortasına kadar kapanır.
    ("    const x = Math.max(0, Math.floor(x0 * e.W / 1000));\n",
     "    const satir = basliklar.filter(o => o === s || ayniSatir(o));\n"
     "    const genis = satir.length >= 5 && Math.max(...satir.map(o => o.hb[2])) - Math.min(...satir.map(o => o.hb[0])) >= 600;\n"
     "    const x = Math.max(0, Math.floor((genis && !sol ? 0 : x0) * e.W / 1000));\n"),
    ("    const right = Math.min(e.W, Math.ceil(x1 * e.W / 1000));\n",
     "    const right = Math.min(e.W, Math.ceil((genis && !sag ? 1000 : x1) * e.W / 1000));\n"),
]

FOTO_MASKELEME = [
    ("const bolgeler = new Map(scan.frames.map(f => [f.k, f.regions]));\n",
     "const bolgeler = new Map(scan.frames.map(f => [f.k, f.regions]));\n"
     "const acik = new Map(scan.frames.map(f => [f.k, f.acik || []]));\n"),
    ("    .filter(b => b.width > 0 && b.height > 0);\n  // Liste ekranında",
     "    .filter(b => b.width > 0 && b.height > 0);\n"
     "  // Fotoğraf sahnesinde (detay formu, açılır pencere) tablo başlıkları açık kalır; kutuları KVKK durumu verir.\n"
     "  if (!korunan.length) r = acik.get(k).reduce((l, kb) => l.flatMap(b => cikar(b, kb)), r).filter(b => b.width > 0 && b.height > 0);\n"
     "  // Liste ekranında"),
]


def kvkk_fotograf(d):
    p = dugum(d, 'KVKK isteklerini hazırla')['parameters']
    for eski, yeni in KVKK_ISTEM:
        degistir(p, 'jsCode', 'KVKK isteklerini hazırla', eski, yeni)
    p = dugum(d, 'KVKK durumu')['parameters']
    for eski, yeni in KVKK_DURUMU:
        degistir(p, 'jsCode', 'KVKK durumu', eski, yeni)
    p = dugum(d, 'Foto maskeleme komutları')['parameters']
    for eski, yeni in FOTO_MASKELEME:
        degistir(p, 'jsCode', 'Foto maskeleme komutları', eski, yeni)
    # Onay formu taramayı "sunucudaki Ollama" ile yapılmış gösteriyordu; sağlayıcı LLM
    o = dugum(d, 'KVKK insan kontrolü')['parameters']['options']
    o['formDescription'] = o['formDescription'].replace(
        '${a.kvkk.model} (sunucudaki Ollama) ile tarandı',
        "${a.kvkk.saglayici === 'llm' ? a.kvkk.llmModel : a.kvkk.model} ile tarandı")


def degismeyenler(d):
    """Düğüm adları, bağlantılar, kimlik bilgileri ve değişmemesi gereken düğümlerin tamamı."""
    return {
        'adlar': [n['name'] for n in d['nodes']],
        'baglantilar': d.get('connections'),
        'kimlik': {n['name']: n.get('credentials') for n in d['nodes']},
        'tur': {n['name']: (n['type'], n.get('typeVersion')) for n in d['nodes']},
        'diger': {n['name']: n for n in d['nodes'] if n['name'] not in DEGISEN},
    }


def env_oku():
    """veri/.env içindeki ANAHTAR=değer satırları; ortamda zaten tanımlı olanlar ezilmez."""
    yol = KOK / '.env'
    if not yol.exists():
        return
    for satir in yol.read_text(encoding='utf-8').splitlines():
        satir = satir.strip()
        if satir and not satir.startswith('#') and '=' in satir:
            anahtar, deger = satir.split('=', 1)
            os.environ.setdefault(anahtar.strip(), deger.strip().strip('"\''))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    env_oku()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('kaynak')
    ap.add_argument('hedef')
    ap.add_argument('--senaryo-url', default=os.environ.get('SENARYO_URL'),
                    help='OpenAI uyumlu senaryo sunucusu (…/v1/chat/completions); varsayılan SENARYO_URL ortam değişkeni')
    a = ap.parse_args()
    kaynak, hedef = Path(a.kaynak), Path(a.hedef)
    d = json.loads(kaynak.read_text(encoding='utf-8'))
    once = copy.deepcopy(degismeyenler(d))
    try:
        ayarla(d, a.senaryo_url)
        sonra = degismeyenler(d)
        for k in once:
            bekle(once[k] == sonra[k], f'yama "{k}" kısmını değiştirdi (olmamalı)')
    except Durdur as e:
        sys.exit(f'DURDU, hiçbir şey yazılmadı: {e}')
    if hedef.exists():
        yedek = KOK / 'n8n' / 'yedek' / f'{hedef.stem}_{datetime.now():%Y%m%d_%H%M%S}.json'
        yedek.parent.mkdir(exist_ok=True)
        shutil.copy2(hedef, yedek)
        print('yedek:', yedek.relative_to(KOK))
    hedef.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding='utf-8')
    url = dugum(d, 'Ayarlar')['parameters']['jsCode']
    dolu = re.search(r"\n  url: '([^']+)'", blok(url, 'SENARYO')[0])
    print(f'tamam: {hedef} | {len(d["nodes"])} düğüm | SENARYO.url ' + ('dolu' if dolu else 'BOŞ (n8n\'de Ayarlar düğümünde yazın)'))


if __name__ == '__main__':
    main()
