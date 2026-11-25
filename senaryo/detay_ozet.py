"""cagri/ klasörlerindeki ekran ayrıntılarını senaryo girdisine (katalogdaki "detay") çevirir.

Her cagri/<sistem>/<menu_id>/cagri.json bir ekranın detay yapısını anlatır: detay formu ve alanları,
sekmeler ve alt bölümler, ekler, dağıtım, işlemler menüsü, açılır liste değerleri (SQL'deki CASE
eşlemeleri) ve yazma düğmelerinin adları. Bu betik yalnızca yapıyı alır: alan adları, bölüm adları,
düğme adları ve kod-etiket eşlemeleri. Kayıt değerleri (ornek_ozet, satir, ornek_kayit, kişi adları,
oturum bilgisi, sayılar) alınmaz.

Çıktı (ekran başına):
    bolumler          [{ad, tur, onemli, alanlar}]  ad Türkçe ve okunur ("Özel Etiketler"); ham kimlik yazılmaz
    acilir_liste      {alan adı: [seçenek, ...]}    SQL CASE eşlemelerinden
    islemler          [komut, ...]                  İşlemler menüsü
    yazma_dugmeleri   [düğme, ...]                  Kaydet, Sil gibi kayıt değiştiren düğmeler (detay ekranında)
    dogrulanacaklar   [madde, ...]                  modül sorumlusuna sorulacaklar; seslendirilmez

Kullanım (veri/ klasöründen):
    python senaryo/detay_ozet.py            # özet yazar
    python senaryo/detay_ozet.py --json x   # tümünü x dosyasına yazar
    python senaryo/detay_ozet.py --denetle  # ham kimlikten türeyen ya da sayı içeren ad varsa çıkış kodu 1

sunucu_verisi.py ve istem_hazirla.py bu modülün topla() fonksiyonunu kullanır.
Klasör adı sayı olmayan (ör. 8403_eski) ve cagri.json içermeyen klasörler atlanır.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paketle import KOK  # noqa: E402

CAGRI = KOK / 'cagri'
ATLANAN_TURLER = {'oturum', 'acilis'}
ATLANAN_IDLER = {'kullanici', 'liste', 'liste_filtre_konu', 'liste_filtre'}   # liste sütunları ekran kataloğunda zaten var
TALI_TURLER = {'alt_tab', 'yan_sekme', 'rapor_sorgu', 'rapor_cikti', 'rapor', 'ilgili', 'ilgili_islem', 'ilgili_rapor'}
RAPOR_TURLERI = {'rapor_sorgu', 'rapor_cikti'}   # rapor filtre ve çıktı sayfaları; anlatılacak bölüm değil

# Sık geçen bölüm kimlikleri için Türkçe adlar (ses ve denetim için). Bunların dışındaki kimlikler
# KELIMELER sözlüğüyle sözcük sözcük Türkçeleştirilir; bölüm adı "Bir > İki" biçiminde ise alt bölümdür.
ADLAR = {
    'detay': 'Detay formu', 'sicil_secim': 'Sicil seçici', 'sicil_mesajlari': 'Sicil mesajları',
    'gidecegi_yer': 'Gideceği Yer', 'imza_akisi': 'İmza Akışı', 'islem_gecmisi': 'İşlem Geçmişi',
    'ekler': 'Ekler', 'ilgi': 'İlgi', 'bilgi': 'Bilgi', 'iliskili_evraklar': 'İlişkili Evraklar',
    'bilesenler': 'Bileşenler', 'islemler': 'İşlemler', 'dagitim': 'Dağıtım',
    'ozel_etiketler': 'Özel Etiketler', 'kayit_gecmisi': 'Kayıt Geçmişi',
    'tab:kimlik': 'Kimlik', 'tab:iletisim': 'İletişim', 'tab:iletisim/ev_bilgileri': 'İletişim > Ev bilgileri',
    'tab:iletisim/is_bilgileri': 'İletişim > İş bilgileri', 'tab:fotograf': 'Fotoğraf',
    'tab:ek_bilgiler': 'Ek bilgiler', 'tab:sorumlu': 'Sorumlu', 'tab:mesaj': 'Mesajlar',
    'tab:vekalet': 'Vekalet', 'tab:arsiv_bilgileri': 'Arşiv bilgileri',
    'tab:kvkk_kod_bilgileri': 'KVKK kod bilgileri', 'tab:beden': 'Beden', 'tab:iletisim_merkezi': 'İletişim merkezi',
    'ilgili:sicil_bilgi_goruntuleme': 'İlgili > Sicil bilgi görüntüleme', 'ilgili:hesap_ozeti': 'İlgili > Hesap özeti',
    'ilgili:ikametgah_dokumu': 'İlgili > İkametgah dökümü', 'ilgili_islemler': 'İlgili işlemler',
    'sayaclar': 'Sayaçlar', 'gelir:tahakkuk:376': 'Gelir Tahakkuk 376 İşlemleri',
}

# Kimlikteki ASCII sözcüklerin Türkçe yazılışı (yalnız yapı adları; kayıt değeri yok).
KELIMELER = {
    'gelir': 'Gelir', 'beyan': 'Beyan', 'bina': 'Bina', 'arsa': 'Arsa', 'tahakkuk': 'Tahakkuk', 'bakiye': 'Bakiye',
    'tahsilat': 'Tahsilat', 'mahsup': 'Mahsup', 'ihbarname': 'İhbarname', 'vergi': 'Vergi', 'sicil': 'Sicil',
    'modul': 'Modül', 'no': 'No', 'ozet': 'Özet', 'odeme': 'Ödeme', 'takip': 'Takip', 'emri': 'Emri',
    'haciz': 'Haciz', 'varakasi': 'Varakası', 'tasinmaz': 'Taşınmaz', 'uyumsuzluk': 'Uyumsuzluk',
    'muhasebe': 'Muhasebe', 'fis': 'Fiş', 'isyeri': 'İşyeri', 'ruhsat': 'Ruhsat', 'basvuru': 'Başvuru',
    'kayit': 'Kayıt', 'zabita': 'Zabıta', 'tutanak': 'Tutanak', 'varaka': 'Varaka', 'idari': 'İdari',
    'yaptirim': 'Yaptırım', 'denetim': 'Denetim', 'pazar': 'Pazar', 'yeri': 'Yeri', 'evlendirme': 'Evlendirme',
    'beyanname': 'Beyanname', 'encumen': 'Encümen', 'meclis': 'Meclis', 'belediye': 'Belediye',
    'mulkleri': 'Mülkleri', 'kira': 'Kira', 'sosyal': 'Sosyal', 'yardim': 'Yardım', 'imar': 'İmar',
    'yapi': 'Yapı', 'kontrol': 'Kontrol', 'tespit': 'Tespit', 'tatil': 'Tatil', 'yikim': 'Yıkım', 'su': 'Su',
    'abone': 'Abone', 'hukuk': 'Hukuk', 'dava': 'Dava', 'tesis': 'Tesis', 'uye': 'Üye', 'kutuphane': 'Kütüphane',
    'sms': 'SMS', 'bilgileri': 'Bilgileri', 'tasinir': 'Taşınır', 'satin': 'Satın', 'alma': 'Alma',
    'ilgili': 'İlgili', 'sorumlu': 'Sorumlu', 'siciller': 'Siciller', 'raporu': 'Raporu', 'hesap': 'Hesap',
    'ekstresi': 'Ekstresi', 'islemler': 'İşlemler', 'tab': '',
}

TUR_ADLARI = [   # ham tür → okunur tür (ilk eşleşen)
    (r'^detay$', 'detay formu'), (r'izgara', 'tablo'), (r'^(alt_tab|yan_sekme)$', 'alt sekme'),
    (r'tab|sekme', 'sekme'), (r'popup', 'açılır pencere'), (r'menu', 'menü'), (r'^ekler$', 'ekler'),
    (r'^ilgili|rapor', 'ilgili rapor'), (r'^secim$', 'seçici'), (r'^sayi$', 'sayaç'), (r'^form$', 'form'),
    (r'^panel$', 'panel'), (r'^liste$', 'liste'), (r'bilgi', 'menü'), (r'bilesen', 'menü'),
]

HAM_ADLAR = []   # Türkçeleştirilemeyen kimlikler (--denetle bunları raporlar)


def sadelestir(metin):
    """Parantez içini (örnek değerler, "(=615)" gibi) ve fazla boşlukları atar."""
    s = re.sub(r'\s*\([^)]*\)?', '', str(metin)).replace('|', ' ')
    return re.sub(r'\s+', ' ', s).strip(' -:;,')


def turkcelestir(kimlik):
    """'zabita:tutanak:varaka' → 'Zabıta Tutanak Varaka'. Bilinmeyen sözcük HAM_ADLAR'a yazılır."""
    sozcukler = [s for s in re.split(r'[_:/\s]+', kimlik) if s]
    cikti = []
    for s in sozcukler:
        k = s.lower()
        if k in KELIMELER:
            if KELIMELER[k]:
                cikti.append(KELIMELER[k])
        elif k.isdigit():
            cikti.append(k)
        else:
            HAM_ADLAR.append(kimlik)
            cikti.append(s.capitalize())
    ad = ' '.join(cikti)
    return ad[:1].upper() + ad[1:]


def bolum_adi(dg):
    kimlik = dg['dugum_id']
    if kimlik in ADLAR:
        return ADLAR[kimlik]
    if kimlik.removeprefix('tab:') in ADLAR:   # "tab:ozel_etiketler" → "ozel_etiketler"
        return ADLAR[kimlik.removeprefix('tab:')]
    if '>' in kimlik:   # teracity sicil ekranları: "Beyan / Bildirim > Bina - 0 Açık / 0 Kapalı"
        ust, alt = (okunur(p.split(' - ')[0]) for p in kimlik.split('>', 1))
        ad = f'{ust} > {alt}'
        return 'İ' + ad[1:] if ad.startswith('i') else ad[:1].upper() + ad[1:]
    if re.fullmatch(r'[a-z0-9_:/]*[a-z][a-z0-9_:/]*', kimlik):
        return turkcelestir(kimlik)
    return okunur(kimlik) if re.search(r'[A-Za-zÇĞİÖŞÜçğıöşü]{2}', kimlik) else kimlik.strip()   # zaten okunur bir ad


def tur_adi(tur):
    t = re.split(r'[:]', str(tur))[0]
    for desen, ad in TUR_ADLARI:
        if re.search(desen, t):
            return ad
    return 'bölüm'


def kucuk(s):
    return s.replace('I', 'ı').replace('İ', 'i').lower()


def okunur(metin, bag=' ve '):
    """Ses için: büyük harfle yazılmış sözcükleri düzeltir, '/' ve '&' işaretlerini sözcüğe çevirir.

    'A/B/C' → 'A, B ve C' (bag=' veya ' ise 'A, B veya C'). Cümle içindeki büyük harfli sözcük küçülür
    ('YENİ SEKMEDE' → 'yeni sekmede'), tek başına değer baş harfi büyük kalır ('AKTİF' → 'Aktif').
    """
    s = str(metin).strip()
    if re.fullmatch(r'[A-ZÇĞİÖŞÜ]{3,}', s) and s not in KISALTMALAR:
        s = s[:1] + kucuk(s[1:])
    s = re.sub(r'\b([A-ZÇĞİÖŞÜ]{3,})\b', lambda m: m[1] if m[1] in KISALTMALAR else kucuk(m[1]), s)
    s = re.sub(r'\s*&\s*', ' ve ', s)
    parcalar = [p.strip() for p in re.split(r'\s*/\s*', s)]
    if len(parcalar) > 1 and all(parcalar):
        s = ', '.join(parcalar[:-1]) + bag + parcalar[-1]
    return re.sub(r'\s+', ' ', s).strip()


KISALTMALAR = {'EBYS', 'KVKK', 'SGK', 'SMS', 'KDV', 'TC'}


CASE_LIST = re.compile(
    r"CASE\s+(?P<kolon>[^\s]+)\s+(?P<whens>(?:WHEN\s+\S+\s+THEN\s+N?'[^']*'\s*)+)"
    r"(?:ELSE\s+N?'[^']*'\s*)?END\s+AS\s+\[(?P<ad>[^\]]+)\]")   # ELSE yalnız metinse; CAST içeren ELSE atlanır
CASE_EVET = re.compile(
    r"CASE\s+WHEN\s+(?P<kosul>[^\n]+?)\s+THEN\s+N?'(?P<a>[^']*)'\s+ELSE\s+N?'(?P<b>[^']*)'\s+END\s+AS\s+\[(?P<ad>[^\]]+)\]")


def case_eslemeleri(sql):
    """SQL'deki CASE ... END AS [Ad] eşlemelerinden açılır liste değerlerini çıkarır."""
    sonuc = {}
    for m in CASE_LIST.finditer(sql):
        degerler = re.findall(r"THEN\s+N?'([^']*)'", m['whens'])
        sonuc.setdefault(sadelestir(m['ad']), []).extend(degerler)
    for m in CASE_EVET.finditer(sql):
        sonuc.setdefault(sadelestir(m['ad']), []).extend([m['a'], m['b']])
    temiz = {}
    for ad, degerler in sonuc.items():
        uniq = [okunur(v) for v in dict.fromkeys(degerler) if v and not re.search(r'\d', v)]
        if ad and uniq and len(uniq) <= 12:
            temiz[okunur(ad)] = list(dict.fromkeys(uniq))
    return temiz


def alan_listesi(liste, sinir=12):
    """Alan adları: '#' ve 'günlük: a, b' gibi ön ekler atılır, ön ekli liste öğelere bölünür."""
    sonuc = []
    for x in liste or []:
        s = sadelestir(x)
        if ':' in s:
            s = s.split(':', 1)[1]
        for parca in (s.split(',') if ',' in s else [s]):
            p = okunur(parca.strip(' #'))
            if p and len(p) <= 60 and p[:1].isupper() and p not in sonuc:
                sonuc.append(p)
    return sonuc[:sinir]


def islem_listesi(liste):
    """İşlemler menüsü: 'Raporlar: A, B' gibi grup satırları komutlara bölünür."""
    sonuc = []
    for x in liste or []:
        s = sadelestir(x)
        s = s.split(':', 1)[1] if ':' in s else s
        for p in s.split(','):
            p = okunur(p.strip(), bag=' veya ')
            if p and p not in sonuc:
                sonuc.append(p)
    return sonuc


def dugme_listesi(liste, haric=()):
    """Yazma düğmeleri: '+ Yeni' → 'Yeni'; menü yolları ('İşlemler > …') ve açıklama cümleleri atılır."""
    sonuc = []
    for x in liste or []:
        s = sadelestir(x).lstrip('+… ').strip()
        if not s or '>' in s or ':' in s or '…' in s or not s[:1].isupper():
            continue
        s = okunur(s, bag=' veya ')
        if s not in sonuc and s not in haric:
            sonuc.append(s)
    return sonuc[:30]


def acilis_notu(not_):
    """Açılış notundan teknik cümleler (aspx, postback) atılır; yalnız kullanıcının gördüğü davranış kalır."""
    cumleler = re.split(r'(?<=[.;])\s+', sadelestir(not_))
    kalan = [c for c in cumleler if c and not re.search(r'aspx|NewPageOpen|postback|popup|\+|"|\d|:', c, re.I)]
    return okunur(' '.join(kalan)).rstrip(';') + ('.' if kalan and not kalan[-1].endswith('.') else '')


def ekran_detayi(cagri_json):
    d = json.loads(cagri_json.read_text(encoding='utf-8'))
    durum = d.get('durum', '')
    bolumler, acilir, islemler, dogrulanacaklar, eksik = [], {}, [], [], []
    for dg in d.get('dugumler', []):
        kimlik, tur = dg.get('dugum_id', ''), dg.get('tur', '')
        ek = dg.get('ekran') or {}
        sql = dg.get('sql') or {}
        if sql.get('metin'):
            for ad, degerler in case_eslemeleri(sql['metin']).items():
                acilir.setdefault(ad, [])
                acilir[ad] += [v for v in degerler if v not in acilir[ad]]
        if tur in {'islemler', 'menu_islemler'}:
            islemler += islem_listesi(ek.get('kolonlar'))
            continue
        if tur in ATLANAN_TURLER or kimlik in ATLANAN_IDLER or kimlik == '(açılış)' or tur in RAPOR_TURLERI:
            continue
        ad = bolum_adi(dg)
        # Önemli bölüm: ayrı bir alt bölüm değil ('>' yok), tali tür değil ve modüller arası veri listesi değil
        # (teracity sicil ekranlarındaki 'liste' düğümleri başka modüllerin kayıtlarını gösterir).
        onemli = '>' not in ad and tur not in TALI_TURLER and tur != 'liste'
        dogrulama = (sql.get('dogrulama') or {}).get('eslesme') or ('sql_yok' if not sql.get('metin') else '')
        if onemli and dogrulama and dogrulama != 'tam':
            eksik.append(ad)
        if any(b['ad'] == ad for b in bolumler):
            continue
        bolumler.append({'ad': ad, 'tur': tur_adi(tur), 'onemli': onemli, 'alanlar': alan_listesi(ek.get('kolonlar'))})
    if eksik:
        ilk = list(dict.fromkeys(eksik))
        metin = ', '.join(ilk[:15]) + (f' ve {len(ilk) - 15} bölüm daha' if len(ilk) > 15 else '')
        dogrulanacaklar.append(f'Şu bölümlerin alanları tam doğrulanmadı: {metin}.')
    yazma = dugme_listesi((d.get('guvenlik') or {}).get('yasak'), haric=set(islemler))
    if 'Yeni' in yazma:
        dogrulanacaklar.append('Yeni kayıt formunun alanları ve zorunlu alanları bu veride yok; '
                               'görüntüleme formu ile aynı varsayılmadı.')
    if any(b['ad'] == 'Özel Etiketler' for b in bolumler):
        dogrulanacaklar.append('Özel etiketlerin hangilerinin zorunlu olduğu bu veride yok; Zorunlu sütunu kayıt bazında.')
    if yazma:
        dogrulanacaklar.append('Yazma düğmelerinin, örneğin Kaydet ve Sil, çalışma biçimi bu veride doğrulanmadı.')
    if durum and durum != 'dogrulandi':
        dogrulanacaklar.insert(0, 'Bu ekranın ayrıntıları kısmen doğrulandı; bölüm adları ve alanları modül sorumlusuyla teyit edilmeli.')
    acilis = acilis_notu((d.get('acilis') or {}).get('not', '')) if (d.get('acilis') or {}).get('not') else ''
    return {
        'durum': 'dogrulandi' if durum == 'dogrulandi' else 'kismen',
        'acilis_notu': acilis,
        'bolumler': bolumler,
        'acilir_liste': acilir,
        'islemler': list(dict.fromkeys(islemler)),
        'yazma_dugmeleri': yazma,
        'dogrulanacaklar': dogrulanacaklar,
    }


# Fotoğraf dosya adından yalnız görünümün türü alınır (yakın görünüm, boş, açılır pencere...). Adın geri kalanı
# (kayıt numarası, süzgeçte aranan sözcük, kişi adı) alınmaz.
GORUNUM_IPUCLARI = [
    (r'zoom', 'yakın görünüm'), (r'toplam', 'listenin toplam kayıt bilgisi'), (r'sayfa\d', 'listenin sonraki sayfası'),
    (r'filtre|sorgula', 'süzgeç ya da sorgu uygulanmış liste'), (r'uc_nokta', 'üç nokta menüsü açık'),
    (r'(^|_)bos(_|\.|$)', 'boş görünüm, kayıt yok'), (r'pdf|goruntule|onizleme', 'ek belgenin önizlemesi'),
    (r'popup|penceresi', 'açılır pencere'), (r'paneli', 'panel'), (r'sorguyu_goster', 'sorgu gösterimi'),
    (r'acilis|acildi', 'ilk açılış'),
]
LISTE_ADLARI = {'liste': 'Liste', 'liste_filtre_konu': 'Konu süzgeci', 'liste_filtre': 'Süzgeç'}


def fotolar(cagri_json):
    """cagri.json'da bir düğüme bağlı her fotoğraf, dosya adı sırasıyla: hangi bölümleri gösterdiği ve alanları.

    Hiçbir düğüme bağlı olmayan fotoğraflar (oturum ya da zaman aşımı ekranları, ham görüntüler) alınmaz;
    ne gösterdikleri cagri.json'da yazmaz. Döner: ([{dosya, bolumler, gorunum}], [bağlanmayan dosya adları]).
    """
    d = json.loads(cagri_json.read_text(encoding='utf-8'))
    klasor = cagri_json.parent / 'foto'
    bagli = {}
    for dg in d.get('dugumler', []):
        kimlik, tur = dg.get('dugum_id', ''), dg.get('tur', '')
        if tur in ATLANAN_TURLER or kimlik == 'kullanici':
            continue
        ad = LISTE_ADLARI.get(kimlik) or bolum_adi(dg)
        bolum = {'ad': ad, 'tur': 'liste' if kimlik in LISTE_ADLARI else tur_adi(tur),
                 'alanlar': alan_listesi((dg.get('ekran') or {}).get('kolonlar'), sinir=8)}
        for f in dg.get('foto') or []:
            liste = bagli.setdefault(Path(f).name, [])
            if all(b['ad'] != ad for b in liste):
                liste.append(bolum)
    # Eşleşme uzantıdan bağımsızdır: bir fotoğraf aynı adla yeniden (ör. .jpg yerine yüksek çözünürlüklü .png)
    # alındıysa yenisi kullanılır. Aynı adın birden çok dosyası varsa PNG ve daha büyük olanı seçilir.
    bagli = {Path(ad).stem: b for ad, b in bagli.items()}
    secilen = {}
    for p in (klasor.iterdir() if klasor.exists() else []):
        if p.suffix.lower() not in {'.png', '.jpg', '.jpeg'}:
            continue
        onceki = secilen.get(p.stem)
        if not onceki or (p.suffix.lower() == '.png', p.stat().st_size) > (onceki.suffix.lower() == '.png', onceki.stat().st_size):
            secilen[p.stem] = p
    tum = sorted(p.name for p in secilen.values())
    sonuc = []
    for ad in tum:
        if Path(ad).stem not in bagli:
            continue
        gorunum = [ip for desen, ip in GORUNUM_IPUCLARI if re.search(desen, ad.lower())]
        sonuc.append({'dosya': ad, 'bolumler': bagli[Path(ad).stem], 'gorunum': list(dict.fromkeys(gorunum))})
    return sonuc, [ad for ad in tum if Path(ad).stem not in bagli]


def foto_topla():
    """{(sistem, menu_id): ([foto, ...], [bağlanmayan, ...])} — cagri/<sistem>/<sayı>/foto klasörü olanlar."""
    sonuc = {}
    if not CAGRI.exists():
        return sonuc
    for yol in sorted(CAGRI.glob('*/*/cagri.json')):
        if yol.parent.name.isdigit() and (yol.parent / 'foto').exists():
            sonuc[(yol.parent.parent.name, int(yol.parent.name))] = fotolar(yol)
    return sonuc


def topla():
    """{(sistem, menu_id): detay} sözlüğü. Yalnızca cagri/<sistem>/<sayı>/cagri.json olanlar."""
    sonuc = {}
    if not CAGRI.exists():
        return sonuc
    for sistem_klasor in sorted(p for p in CAGRI.iterdir() if p.is_dir()):
        for ekran_klasor in sorted(p for p in sistem_klasor.iterdir() if p.is_dir()):
            if not ekran_klasor.name.isdigit():
                continue
            yol = ekran_klasor / 'cagri.json'
            if not yol.exists():
                continue
            sonuc[(sistem_klasor.name, int(ekran_klasor.name))] = ekran_detayi(yol)
    return sonuc


def sorunlar(detaylar):
    """Ham kimlik ya da kayıt değeri izi taşıyan adlar (TC/telefon gibi uzun sayılar, tarih)."""
    bulunan = [f'Türkçeleştirilemeyen kimlik: {k}' for k in dict.fromkeys(HAM_ADLAR)]
    for (sistem, menu_id), d in detaylar.items():
        adlar = [b['ad'] for b in d['bolumler']] + [a for b in d['bolumler'] for a in b['alanlar']] + d['islemler'] \
            + d['yazma_dugmeleri'] + [v for l in d['acilir_liste'].values() for v in l]
        for ad in adlar:
            if re.search(r'_|^tab\b|\d{5,}|\d{1,2}\.\d{1,2}\.\d{4}', ad, re.I):
                bulunan.append(f'{sistem} {menu_id}: "{ad}"')
    return bulunan


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--json', help='tüm detayları bu dosyaya yaz')
    p.add_argument('--denetle', action='store_true', help='ham kimlik ya da kayıt değeri izi varsa çıkış kodu 1')
    a = p.parse_args()
    detaylar = topla()
    if a.json:
        cikti = {f'{s}:{m}': v for (s, m), v in detaylar.items()}
        Path(a.json).write_text(json.dumps(cikti, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'{len(cikti)} ekran detayı yazıldı: {a.json}')
        return
    for (sistem, menu_id), d in detaylar.items():
        print(f'{sistem} {menu_id}: {len(d["bolumler"])} bölüm ({sum(b["onemli"] for b in d["bolumler"])} önemli), '
              f'{len(d["acilir_liste"])} açılır liste, {len(d["islemler"])} işlem, '
              f'{len(d["yazma_dugmeleri"])} yazma düğmesi, {len(d["dogrulanacaklar"])} doğrulanacak')
    if a.denetle:
        s = sorunlar(detaylar)
        for x in s:
            print('  SORUN', x)
        print('Ad denetimi:', 'sorun yok' if not s else f'{len(s)} sorun')
        sys.exit(1 if s else 0)


if __name__ == '__main__':
    main()
