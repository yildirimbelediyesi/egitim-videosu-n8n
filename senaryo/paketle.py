"""Senaryo JSON'unu n8n formuna yüklenecek tek dosyalık pakete çevirir.

Kullanım (veri/ klasöründen):
    python senaryo/paketle.py senaryo/bilgi_islem_b1.json
    python senaryo/paketle.py senaryo/bilgi_islem_b1.json --kayitli-ekran-onayli

Çıktı: senaryo/paket/<ad>.paket.json
Bu dosya formdaki "Senaryo paketi" alanına yüklenir; ekran görüntüleri ve
kart görselleri içine gömülüdür, başka dosya gerekmez.

Denetimler: metin uzunluğu ve tahmini süre, vurgu tetiklerinin metinde
geçmesi, kutuların görsel içinde kalması, görselin bulunması ve kayıt içeren
(kişisel veri görünebilecek) ekranların açıkça onaylanması.
"""
import argparse
import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

KOK = Path(__file__).resolve().parent.parent          # veri/
GENISLIK, YUKSEKLIK = 1600, 900
KARAKTER_SN = (15, 13)        # TTS okuma hızı aralığı (karakter/sn); pilotta ölçülüp düzeltilecek
SAHNE_ARASI_SN = 0.4
UST_SINIR_SN = 90
FONTLAR = {
    'baslik': ['C:/Windows/Fonts/seguisb.ttf', 'C:/Windows/Fonts/arialbd.ttf', 'DejaVuSans-Bold.ttf'],
    'alt': ['C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/arial.ttf', 'DejaVuSans.ttf'],
}


def font(tur, boyut):
    for yol in FONTLAR[tur]:
        try:
            return ImageFont.truetype(yol, boyut)
        except OSError:
            continue
    return ImageFont.load_default()


def kart_ciz(ust, alt):
    """Uygulamanın renklerine yakın, sade bir başlık kartı."""
    im = Image.new('RGB', (GENISLIK, YUKSEKLIK), 'white')
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, GENISLIK, 12], fill=(74, 159, 213))
    f1, f2 = font('baslik', 84), font('alt', 40)
    for metin, f, y, renk in [(ust, f1, 330, (74, 159, 213)), (alt, f2, 500, (90, 90, 90))]:
        w = d.textlength(metin, font=f)
        d.text(((GENISLIK - w) / 2, y), metin, font=f, fill=renk)
    d.line([(GENISLIK / 2 - 120, 476), (GENISLIK / 2 + 120, 476)], fill=(74, 159, 213), width=3)
    return im


def tuvale_sigdir(im):
    """Görseli oranını koruyarak 1600x900 beyaz tuvale ortalar. Video ve KVKK taraması aynı
    kareyi gördüğü için tarama kutuları doğrudan videoya uygulanabilir. Kutu dönüştürücüsünü de döndürür."""
    w, h = im.size
    if (w, h) == (GENISLIK, YUKSEKLIK):
        return im, lambda k: k
    r = min(GENISLIK / w, YUKSEKLIK / h)
    yw, yh = round(w * r), round(h * r)
    ox, oy = (GENISLIK - yw) // 2, (YUKSEKLIK - yh) // 2
    tuval = Image.new('RGB', (GENISLIK, YUKSEKLIK), 'white')
    tuval.paste(im.resize((yw, yh), Image.LANCZOS), (ox, oy))
    return tuval, lambda k: [round(ox + k[0] * r), round(oy + k[1] * r), round(k[2] * r), round(k[3] * r)]


def png_b64(im):
    tampon = io.BytesIO()
    im.save(tampon, format='PNG', optimize=True)
    return base64.b64encode(tampon.getvalue()).decode('ascii')


def ekran_bilgisi(sistem, menu_id):
    yol = KOK / ('ekran' if sistem == 'bilimp' else 'ekran_tera') / f'{menu_id}.json'
    if not yol.exists():
        return {}
    return json.loads(yol.read_text(encoding='utf-8'))


# Liste ekranının üst çubuğundaki düğmeler; "Yeni" varken yerleri sabittir.
DUGMELER = {'Yeni': [20, 15, 74, 27], 'Tabloda Aç': [103, 15, 117, 27],
            'Kişiselleştir': [229, 15, 120, 27], 'Ara': [358, 15, 69, 27]}
BASLIK_SATIRI = (76, 32)      # sütun başlığı hapının y'si ve yüksekliği (1600x900 liste ekranı)


def ad_esit(a, b):
    tr = str.maketrans('İIı', 'iii')
    return a.translate(tr).casefold().strip() == b.translate(tr).casefold().strip()


def baslik_haplari(im):
    """Başlık satırındaki beyaz hapların (sütun başlıklarının) x aralıklarını soldan sağa döndürür.
    Sağ kenara değen, yarım görünen başlık dahil edilmez."""
    if im.size != (GENISLIK, YUKSEKLIK):
        return []
    y = BASLIK_SATIRI[0] + 6
    haplar, bas = [], None
    for x in range(im.width + 1):
        beyaz = x < im.width and im.getpixel((x, y)) == (255, 255, 255)
        if beyaz and bas is None:
            bas = x
        elif not beyaz and bas is not None:
            if x - bas > 20 and x < im.width:          # sağ kenara değen boşluk hap değildir
                haplar.append((bas, x - 1))
            bas = None
    return haplar


def hap_kutusu(x0, x1):
    return [x0 - 5, BASLIK_SATIRI[0], x1 - x0 + 11, BASLIK_SATIRI[1]]


def sutun_kutulari(im, basliklar):
    """Başlık haplarını sütun adlarıyla eşler. Hap sayısı başlık sayısını tutmazsa
    (sığmayan sütun, farklı düzen) boş döner."""
    if not basliklar:
        return {}
    haplar = baslik_haplari(im)
    if len(haplar) != len(basliklar):
        return {}
    return {ad: hap_kutusu(x0, x1) for ad, (x0, x1) in zip(basliklar, haplar)}


def dugme_var_mi(im):
    r, g, b = im.getpixel((30, 28))
    return im.size == (GENISLIK, YUKSEKLIK) and b > 180 and r < 100


def vurgu_kutulari(v, im, basliklar):
    """Vurgu üç biçimde yazılabilir: kutular (piksel), sutunlar (başlık adları) ya da dugme (üst çubuk)."""
    if 'kutular' in v:
        return v['kutular'], None
    if 'dugme' in v:
        if v['dugme'] not in DUGMELER:
            return None, f'bilinmeyen düğme "{v["dugme"]}" (olanlar: {", ".join(DUGMELER)})'
        if not dugme_var_mi(im):
            return None, 'bu ekranda düğme çubuğu standart değil; vurguyu kutular ile verin'
        return [DUGMELER[v['dugme']]], None
    if 'sutunlar' in v:
        kutular = sutun_kutulari(im, basliklar)
        if not kutular:
            return None, 'sütunlar ekran görüntüsünde otomatik bulunamadı; vurguyu kutular ile verin'
        sonuc = []
        for ad in v['sutunlar']:
            eslesen = next((k for a, k in kutular.items() if ad_esit(a, ad)), None)
            if not eslesen:
                return None, f'"{ad}" sütunu yok (olanlar: {", ".join(kutular)})'
            sonuc.append(eslesen)
        # Yan yana sütunlar tek kutuda birleşir.
        sonuc.sort()
        birlesik = [sonuc[0][:]]
        for k in sonuc[1:]:
            son = birlesik[-1]
            if k[0] - (son[0] + son[2]) < 20:
                son[2] = k[0] + k[2] - son[0]
            else:
                birlesik.append(k[:])
        return birlesik, None
    return None, 'vurguda kutular, sutunlar ya da dugme olmalı'


def paketle(senaryo_yolu, kayitli_onayli):
    s = json.loads(Path(senaryo_yolu).read_text(encoding='utf-8'))
    hatalar, uyarilar = [], []
    sahneler, gorseller, boyutlar = [], {}, {}
    toplam_karakter = 0

    for sh in s['sahneler']:
        etiket = f"Sahne {sh['sira']}"
        metin = (sh.get('metin') or '').strip()
        if not metin:
            hatalar.append(f'{etiket}: metin boş.')
        toplam_karakter += len(metin)
        ad = f"s{sh['sira']:02d}.png"

        basliklar = []
        if sh['tur'] == 'kart':
            im = kart_ciz(sh['kart']['ust'], sh['kart'].get('alt', ''))
        else:
            yol = KOK / sh['gorsel']
            if not yol.exists():
                hatalar.append(f'{etiket}: görsel yok: {sh["gorsel"]}')
                continue
            im = Image.open(yol).convert('RGB')
            bilgi = ekran_bilgisi(s.get('sistem', 'bilimp'), sh.get('menu_id'))
            basliklar = bilgi.get('basliklar') or []
            toplam = bilgi.get('toplam') or 0
            if toplam and not kayitli_onayli:
                hatalar.append(f'{etiket} ({sh.get("yol")}): ekranda {toplam} kayıt görünüyor. '
                               'Kişisel veri olmadığını kontrol edin ya da görüntüyü test ortamından alın; '
                               'kontrol ettiyseniz --kayitli-ekran-onayli ile çalıştırın.')

        w, h = im.size
        vurgular = []
        for v in sh.get('vurgular', []):
            if v['tetik'] not in metin:
                hatalar.append(f'{etiket}: tetik metinde geçmiyor: "{v["tetik"]}"')
            kutular, hata = vurgu_kutulari(v, im, basliklar)
            if hata:
                hatalar.append(f'{etiket}, "{v["tetik"]}": {hata}')
                continue
            for x, y, kw, kh in kutular:
                if x < 0 or y < 0 or kw <= 0 or kh <= 0 or x + kw > w or y + kh > h:
                    hatalar.append(f'{etiket}: kutu görselin dışında: {[x, y, kw, kh]} (görsel {w}x{h})')
            vurgular.append({'tetik': v['tetik'], 'kutular': kutular})

        im, donustur = tuvale_sigdir(im)
        for v in vurgular:
            v['kutular'] = [donustur(k) for k in v['kutular']]
        w, h = im.size
        gorseller[ad] = png_b64(im)
        boyutlar[ad] = [w, h]
        sahneler.append({'sira': sh['sira'], 'metin': metin, 'gorsel': ad, 'vurgular': vurgular})

    bosluk = SAHNE_ARASI_SN * len(sahneler)
    en_az, en_cok = toplam_karakter / KARAKTER_SN[0] + bosluk, toplam_karakter / KARAKTER_SN[1] + bosluk
    if en_az > UST_SINIR_SN:
        hatalar.append(f'Tahmini süre {en_az:.0f}-{en_cok:.0f} sn; {UST_SINIR_SN} sn sınırını aşıyor. Metni kısaltın ya da bölün.')
    elif en_cok > UST_SINIR_SN:
        uyarilar.append(f'Tahmini süre {en_az:.0f}-{en_cok:.0f} sn; ses yavaş çıkarsa {UST_SINIR_SN} sn sınırını aşabilir.')

    for u in uyarilar:
        print('UYARI:', u)
    if hatalar:
        for e in hatalar:
            print('HATA:', e)
        sys.exit(1)

    ad = Path(senaryo_yolu).stem
    paket = {
        'tur': 'senaryo_paketi',
        'surum': 1,
        'ad': ad,
        'baslik': s.get('baslik', ad),
        'tts': s.get('tts', {}),
        'sahneler': sahneler,
        'boyutlar': boyutlar,
        'gorseller': gorseller,
    }
    cikti = Path(senaryo_yolu).resolve().parent / 'paket' / f'{ad}.paket.json'
    cikti.parent.mkdir(exist_ok=True)
    cikti.write_text(json.dumps(paket, ensure_ascii=False), encoding='utf-8')
    print(f'Tamam: {cikti.relative_to(KOK)} | {len(sahneler)} sahne | {toplam_karakter} karakter | '
          f'tahmini {en_az:.0f}-{en_cok:.0f} sn | {cikti.stat().st_size // 1024} KB')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('senaryo')
    p.add_argument('--kayitli-ekran-onayli', action='store_true',
                   help='Kayıt görünen ekranları kişisel veri açısından kontrol ettim.')
    a = p.parse_args()
    paketle(a.senaryo, a.kayitli_ekran_onayli)
