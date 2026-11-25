"""Ekran fotoğraflarında kelime analiziyle KVKK maskesi: önce kelimeler bulunur, sonra değer olanların yeri kapatılır.

Tesseract (Türkçe dil paketiyle) fotoğraftaki her kelimeyi ve kutusunu çıkarır. Kelimeler satırlara, satırlar
aralarındaki boşluğa göre öbeklere ayrılır. Etiketler, başlıklar ve düğmeler açık kalır; giriş alanlarındaki
değerler ve tablo hücreleri kapatılır:

  * Ekranın bilinen arayüz yazısı (katalogdaki alan, düğme, sekme, sütun adları ve genel arayüz sözcükleri) açık kalır.
  * Satırın ilk öbeği, sağında başka bir öbek varsa ya da "*" / ":" ile bitiyorsa etikettir; açık kalır.
  * Tek başına duran kısa, rakamsız, baş harfi büyük öbek (Ekler, Cadde/Sokak) etikettir; açık kalır.
  * Rakam ya da büyük harfle yazılmış bir sözcük (soyadı, kurum adı, evrak sayısı) içeren öbek her zaman kapanır.
  * Geri kalan her öbek (değer kutusundaki yazı, tablo hücresi) kapanır.

Belirsiz durumda kapatır: kaçırmaktansa fazla kapatmak yeğlenir. Kutular n8n'de LLM'in bulduklarıyla
birleştirilir (yüzler, imzalar LLM'den gelir) ve KVKK insan onayından geçer.

Kullanım (veri/ klasöründen, tek fotoğrafı denemek için):
    python senaryo/kvkk_ocr.py sunucu_verisi/kaynak/ekran/bilimp_16637_f02.png [çıktı.png]
Çıktı verilirse kapatılacak alanlar kırmızı, açık kalan öbekler yeşil çerçeveyle çizilir.

Tesseract yolu: TESSERACT ortam değişkeni, PATH ya da C:\\Program Files\\Tesseract-OCR\\tesseract.exe.
"""
import csv
import io
import os
import re
import shutil
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

from PIL import Image

BUYUTME = 2          # küçük ekran yazısı büyütülünce daha iyi okunur
PAY = 3              # kapatılan kutunun her yandan payı (piksel)
GUVEN = 80           # metne dayalı kurallar yalnız OCR'ın bu güvenin üstünde okuduğu öbeklerde uygulanır
BOLGE_ARASI = 120    # satırda bundan geniş boşluk başka bir form bölgesidir (1600 px genişlikte)
# Her ekranda görülen arayüz yazıları: bunlar kişisel veri değildir
GENEL_ARAYUZ = {
    'kaydet', 'kaydet kapat', 'kayıt', 'yeni', 'sil', 'ara', 'ekle', 'düzenle', 'kapat', 'iptal', 'tamam', 'vazgeç',
    'seçiniz', 'seçilenleri sil', 'tümünü sil', 'tümü', 'temizle', 'filtrele', 'süz', 'listele', 'yazdır', 'görüntüle',
    'indir', 'yükle', 'gönder', 'geri', 'ileri', 'evet', 'hayır', 'işlemler', 'detay', 'bilgi', 'hata', 'uyarı',
    'tabloda aç', 'kişiselleştir', 'kayıtları önizle', 'kayıt i̇nceleme i̇çin görüntülenmektedir. değişiklik yapılamaz',
    'kayıt inceleme için görüntülenmektedir. değişiklik yapılamaz', 'yazarak giriş yapınız', 'yazma şeklinde giriş yapınız',
    'sayfa', 'toplam', 'kayıt bulunamadı', 'açıklama', 'not', 'dosya', 'ekler', 'tarih', 'no', 'sıra', 'durum',
}


def tesseract_yolu():
    for aday in [os.environ.get('TESSERACT'), shutil.which('tesseract'),
                 r'C:\Program Files\Tesseract-OCR\tesseract.exe',
                 str(Path.home() / 'AppData/Local/Programs/Tesseract-OCR/tesseract.exe')]:
        if aday and Path(aday).exists():
            return aday
    return None


def kucuk(s):
    s = s.replace('I', 'ı').replace('İ', 'i').lower()
    return re.sub(r'[\s*:.]+$', '', re.sub(r'\s+', ' ', s)).strip()


def kelimeler(im, tesseract):
    """[(x, y, w, h, metin, güven)]: fotoğraf pikselinde kelime kutuları."""
    b = im.convert('L').resize((im.width * BUYUTME, im.height * BUYUTME), Image.LANCZOS)
    tampon = io.BytesIO()
    b.save(tampon, format='PNG')
    # psm 11: dağınık metin (arayüz ekranında yazılar sütun sütun değil, kutu kutu durur)
    r = subprocess.run([tesseract, 'stdin', 'stdout', '-l', 'tur', '--psm', '11', 'tsv'],
                       input=tampon.getvalue(), capture_output=True, check=False)
    if r.returncode != 0:
        raise RuntimeError('Tesseract çalışmadı: ' + r.stderr.decode('utf-8', 'replace')[:300])
    sonuc = []
    for s in csv.DictReader(io.StringIO(r.stdout.decode('utf-8', 'replace')), delimiter='\t', quoting=csv.QUOTE_NONE):
        metin = (s.get('text') or '').strip()
        if s.get('level') != '5' or not metin or not re.search(r'\w', metin):
            continue
        x, y, w, h = (int(s[k]) / BUYUTME for k in ('left', 'top', 'width', 'height'))
        if w * h > 0:
            sonuc.append((x, y, w, h, metin, float(s.get('conf') or 0)))
    return sonuc


def obekler(kelime):
    """Kelimeleri satırlara (dikey örtüşme), satırları boşluğa göre öbeklere ayırır: [[öbek, ...], ...] satır satır.
    Satır, araları BOLGE_ARASI'ndan geniş parçalara bölünür: aynı yükseklikteki başka form bölgesi ayrı satır sayılır."""
    satirlar = []
    for k in sorted(kelime, key=lambda k: k[1] + k[3] / 2):
        orta = k[1] + k[3] / 2
        for s in satirlar:
            if abs(s['orta'] - orta) < 0.6 * max(s['h'], k[3]):
                s['k'].append(k)
                break
        else:
            satirlar.append({'orta': orta, 'h': k[3], 'k': [k]})
    sonuc = []
    for s in satirlar:
        ks = sorted(s['k'], key=lambda k: k[0])
        h = sorted(k[3] for k in ks)[len(ks) // 2]
        ob = [[ks[0]]]
        for k in ks[1:]:
            onceki = ob[-1][-1]
            if k[0] - (onceki[0] + onceki[2]) > 1.3 * h:   # iki boşluktan geniş ara: başka kutu ya da sütun
                ob.append([k])
            else:
                ob[-1].append(k)
        parca = []
        for o in ob:
            ob_ = {'metin': ' '.join(k[4] for k in o), 'guven': sum(k[5] for k in o) / len(o),
                   'kutu': (min(k[0] for k in o), min(k[1] for k in o),
                            max(k[0] + k[2] for k in o), max(k[1] + k[3] for k in o))}
            if parca and ob_['kutu'][0] - parca[-1]['kutu'][2] > BOLGE_ARASI:
                sonuc.append(parca)
                parca = []
            parca.append(ob_)
        sonuc.append(parca)
    return sonuc


def bilinen_mi(metin, sozluk):
    m = kucuk(metin)
    if len(m) < 2:
        return True   # tek harf ya da simge (OCR gürültüsü, ok, onay kutusu)
    return m in sozluk or any(SequenceMatcher(None, m, s).ratio() >= 0.85 for s in sozluk if abs(len(s) - len(m)) <= 3)


def kapanacak_mi(obek, satir, sira, sozluk):
    """Metne göre karar (yüksek çözünürlükte işe yarar): None = metinden karar çıkmadı."""
    metin = obek['metin']
    if obek.get('guven', 100) < GUVEN:
        return None   # bozuk okunmuş metin (küçük, sıkıştırılmış görüntü): karar yerleşimle verilir
    if len(kucuk(metin)) >= 3 and bilinen_mi(metin, sozluk):
        return False
    sozcuk = re.findall(r'\w+', metin)
    if sira > 0 and (any(ch.isdigit() for ch in metin)
                     or any(len(s) >= 3 and s.isupper() and kucuk(s) not in sozluk for s in sozcuk)):
        return True
    return None


def cerceve_ici(g, kutu):
    """Öbek bir giriş kutusunun ya da tablo satırının içinde mi: üstünde ya da altında, yazıdan belirgin uzun,
    ince (dolgu değil) ve sayfa boyu olmayan yatay bir çizgi var mı. Etiketlerin, başlıkların ve düğmelerin yoktur."""
    H, W = g.shape
    x0, y0, x1, y1 = (int(v) for v in kutu)
    gen = x1 - x0

    def uzunluk(y):
        if not 0 <= y < H:
            return 0
        satir, orta, n = g[y], (x0 + x1) // 2, 0
        for yon in (1, -1):
            x, bos = orta, 0
            while 0 <= x < W and bos <= 2:
                bos = 0 if satir[x] < 246 else bos + 1
                x += yon
                n += 1
        return n

    for ys in (range(y0 - 1, max(0, y0 - 12), -1), range(y1 + 1, min(H, y1 + 12))):
        for y in ys:
            n = uzunluk(y)
            if max(gen + 60, 110) <= n <= 0.8 * W and min(uzunluk(y - 3), uzunluk(y + 3)) < n / 2:
                return True
    return False


def siniflandir(satirlar, g, sozluk, tolerans=8):
    """Her öbeğe kapat/aç kararı. Yerleşim: aynı x'te hizalanan öbekler bir sütundur; satır başında sağında öbek
    olanların sütunu etiket sütunu, satır içinde (ikinci, üçüncü) duranlarınki değer sütunudur."""
    hizalar = []   # [x, etiket_sayisi, deger_sayisi]
    for satir in satirlar:
        for i, o in enumerate(satir):
            x = o['kutu'][0]
            h = next((h for h in hizalar if abs(h[0] - x) <= tolerans), None)
            if not h:
                h = [x, 0, 0]
                hizalar.append(h)
            if i == 0 and len(satir) > 1:
                h[1] += 1
            elif i > 0:
                h[2] += 1
    hiza = lambda o: next(h for h in hizalar if abs(h[0] - o['kutu'][0]) <= tolerans)
    kararlar = []
    for satir in satirlar:
        onceki_etiket = False
        for i, o in enumerate(satir):
            h = hiza(o)
            metin = kapanacak_mi(o, satir, i, sozluk)
            if metin is not None:
                kapat = metin
            elif cerceve_ici(g, o['kutu']):
                kapat = True                    # giriş kutusundaki değer ya da tablo hücresi
            elif i == 0 and h[1] >= 2 and h[1] >= h[2]:
                kapat = False                   # etiket sütunu
            elif h[2] >= 3 and h[2] > h[1]:
                kapat = True                    # değer sütunu (en az üç değerin hizalandığı x)
            else:   # etiketin sağında, arada belirgin boşlukla duran yazı değerdir (sekme ve düğme dizileri bitişiktir)
                kapat = i > 0 and onceki_etiket and o['kutu'][0] - satir[i - 1]['kutu'][2] > 40
            onceki_etiket = i == 0 and not kapat
            kararlar.append((o, kapat))
    return kararlar


def ekran_sozlugu(ekran):
    """Katalog kaydındaki arayüz yazıları (alan, bölüm, düğme, sekme, sütun, işlem adları)."""
    s = set(GENEL_ARAYUZ)
    d = ekran.get('detay') or {}
    for b in d.get('bolumler', []):
        s.add(b.get('ad', ''))
        s.update(b.get('alanlar', []))
    s.update(d.get('acilir_liste', {}).keys())
    for k in ('islemler', 'yazma_dugmeleri'):
        s.update(d.get(k, []))
    s.update(ekran.get('dugmeler') or [])
    s.update(ekran.get('sutunlar') or [])
    for f in ekran.get('fotolar') or []:
        for b in f.get('bolumler', []):
            s.add(b.get('ad', ''))
            s.update(b.get('alanlar', []))
    return {kucuk(x) for x in s if x}


def maske_kutulari(im, sozluk, tesseract):
    """(kapatılacak [[x, y, w, h], ...], açık kalan öbek kutuları, kelime sayısı)."""
    import numpy as np
    kelime = kelimeler(im, tesseract)
    g = np.asarray(im.convert('L')).astype(int)
    kapat, acik = [], []
    for o, karar in siniflandir(obekler(kelime), g, sozluk):
        x0, y0, x1, y1 = o['kutu']
        if karar:
            x0, y0 = max(0, int(x0) - PAY), max(0, int(y0) - PAY)
            x1, y1 = min(im.width, int(x1 + 0.999) + PAY), min(im.height, int(y1 + 0.999) + PAY)
            kapat.append([x0, y0, x1 - x0, y1 - y0])
        else:
            acik.append([int(x0), int(y0), int(x1 - x0), int(y1 - y0)])
    return kapat, acik, len(kelime)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    tesseract = tesseract_yolu()
    if not tesseract:
        sys.exit('Tesseract bulunamadı. Kurun ya da TESSERACT ortam değişkenine tesseract.exe yolunu yazın.')
    im = Image.open(sys.argv[1]).convert('RGB')
    kapat, acik, n = maske_kutulari(im, {kucuk(x) for x in GENEL_ARAYUZ}, tesseract)
    print(f'{n} kelime | {len(kapat)} alan kapanacak | {len(acik)} öbek açık kalacak')
    if len(sys.argv) > 2:
        from PIL import ImageDraw
        c = ImageDraw.Draw(im)
        for x, y, w, h in acik:
            c.rectangle([x, y, x + w, y + h], outline=(0, 160, 0))
        for x, y, w, h in kapat:
            c.rectangle([x, y, x + w, y + h], outline=(220, 0, 0), width=2)
        im.save(sys.argv[2])
        print('çizim:', sys.argv[2])


if __name__ == '__main__':
    main()
