"""n8n'in senaryoyu kendisinin yazabilmesi için sunucuya kopyalanacak veriyi hazırlar.

Kullanım (veri/ klasöründen):
    python senaryo/sunucu_verisi.py

Çıktı: sunucu_verisi/kaynak/
    ekranlar.json        ekran kataloğu: amaç, kullanıcı, işlemler, sütun adları ve
                         sütunların görüntüdeki yerleri, kullanım sayısı, kayıt sayısı;
                         cagri/ klasörü varsa ekran ayrıntısı (detay: bölümler, açılır liste,
                         işlemler, yazma düğmeleri; bkz. senaryo/detay_ozet.py)
    ekran/<sistem>_<menu_id>.png
                         1600x900'e sığdırılmış ekran görüntüleri
                         Fotoğraf sahnelerinde "kvkk": kelime analiziyle bulunan, kapatılacak değer alanları
                         (senaryo/kvkk_ocr.py, Tesseract gerekir); n8n bunları LLM'in bulduklarıyla birleştirir
    kart_zemin.png       başlık kartlarının zemini (yazılar n8n'de eklenir)

Bu klasör, n8n ve medya-worker'ın /data olarak gördüğü klasöre "kaynak" adıyla
kopyalanır (/data/kaynak). Sunucuya erişim gerekmez: betik aynı içeriği
sunucu_verisi/yukle/kaynak_<n>_<toplam>.zip parçalarına da böler; bunlar n8n'deki
"Kaynak yükle" formuyla (n8n/kaynak_yukle.json) tek tek gönderilir.
Açıklama ya da ekran görüntüleri değişince yeniden çalıştırıp yükleyin.

Katalogda ekrandaki kayıtlar, kullanıcı adları ve SQL yoktur. Ekran görüntülerinin
bir kısmında gerçek kayıtlar görünür (katalogda "kayit" > 0); bunlar sunucuda
kalır ve videoya girmeden önce n8n'deki KVKK fotoğraf taramasından ve onayından geçer.
"""
import json
import sys
import zipfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paketle import (KOK, DUGMELER, baslik_haplari, dugme_var_mi, ekran_bilgisi, hap_kutusu,  # noqa: E402
                     kart_ciz, sutun_kutulari, tuvale_sigdir)
from istem_hazirla import kullanim  # noqa: E402
from detay_ozet import topla as detaylari_topla, foto_topla, sadelestir  # noqa: E402
from kvkk_ocr import ekran_sozlugu, maske_kutulari, tesseract_yolu  # noqa: E402

CIKTI = KOK / 'sunucu_verisi' / 'kaynak'
YUKLE = KOK / 'sunucu_verisi' / 'yukle'
PARCA_MB = 8   # n8n'in varsayılan yükleme sınırı 16 MB; tek seferde bir zip gönderilir
# Bir video 90 sn'yi aşmasın diye ekranın sahneleri parçalara bölünür. Birim: liste sahnesi (amaç ve düğmeler
# anlatılır) 3, her fotoğraf 1. Bir parça en çok PARCA_BIRIM birim alır; parçalar dengeli dağıtılır.
PARCA_BIRIM = 10
# Videoda yeni bir şey göstermeyen fotoğraflar sahne olmaz: yakın görünümler (ince bir şerit, 1600x900'e
# sığdırılınca okunmaz ve asıl fotoğrafın kopyasıdır) ve ekranın liste görüntüsü varken düz liste fotoğrafları
# (açılış, sonraki sayfa, toplam kayıt). Bunlar aynı listeyi, aynı sütunları bulanık olarak tekrar gösterir.
TEKRAR_GORUNUM = {'ilk açılış', 'listenin sonraki sayfası', 'listenin toplam kayıt bilgisi'}


def tekrar_mi(foto, liste_gorseli):
    """Fotoğraf başka bir sahnenin kopyası mı (yakın görünüm ya da liste görüntüsünü tekrarlayan düz liste)?"""
    if 'yakın görünüm' in foto['gorunum']:
        return True
    duz_liste = [b['ad'] for b in foto['bolumler']] == ['Liste'] and set(foto['gorunum']) <= TEKRAR_GORUNUM
    return liste_gorseli and duz_liste


def parcala(birimler):
    """[3, 1, 1, ...] → [[0, 1, ...], [k, ...]]: sahne sırası korunur, parçalar birime göre dengelenir."""
    toplam = sum(birimler)
    n = max(1, -(-toplam // PARCA_BIRIM))
    hedef = toplam / n
    parcalar, once = [[] for _ in range(n)], 0
    for i, u in enumerate(birimler):
        parcalar[min(n - 1, int((once + u / 2) / hedef))].append(i)
        once += u
    return [p for p in parcalar if p]


def main():
    (CIKTI / 'ekran').mkdir(parents=True, exist_ok=True)
    kart_ciz('', '').save(CIKTI / 'kart_zemin.png', optimize=True)
    katalog, sutunsuz, atlanan_foto, tekrar_foto = [], 0, [], []
    # Fotoğraflarda kelime analiziyle KVKK maskesi (senaryo/kvkk_ocr.py); Tesseract yoksa yalnız n8n'deki LLM taraması kalır
    tesseract, ocr_kapatilan = tesseract_yolu(), 0
    if not tesseract:
        print('UYARI: Tesseract bulunamadı; fotoğraflara kelime analizi maskesi eklenmedi (yalnız LLM taraması kalır).')
    detaylar = detaylari_topla()   # cagri/ klasörlerinden: detay formu, sekmeler, açılır liste, işlemler
    foto_klasorleri = foto_topla()  # cagri/<sistem>/<menu_id>/foto: her fotoğrafın gösterdiği bölümler
    for eski in (CIKTI / 'ekran').glob('*_f[0-9][0-9].png'):
        eski.unlink()
    for sistem in ['bilimp', 'teracity']:
        adet = kullanim(sistem)
        with open(KOK / f'aciklama_{sistem}.jsonl', encoding='utf-8') as f:
            for satir in f:
                d = json.loads(satir)
                fotolar = sorted((KOK / 'ekran_foto' / sistem / str(d['menu_id'])).glob('*_liste.png'))
                cagri_foto, baglanmayan = foto_klasorleri.get((sistem, d['menu_id']), ([], []))
                tekrar = [f['dosya'] for f in cagri_foto if tekrar_mi(f, bool(fotolar))]
                if tekrar:
                    tekrar_foto.append(f'{sistem} {d["menu_id"]}: ' + ', '.join(tekrar))
                    cagri_foto = [f for f in cagri_foto if f['dosya'] not in tekrar]
                if not fotolar and not cagri_foto:
                    continue
                bilgi = ekran_bilgisi(sistem, d['menu_id'])
                basliklar, kutular, haplar, dugme, donustur = bilgi.get('basliklar') or [], {}, [], False, None
                ad = f'{sistem}_{d["menu_id"]}.png'
                if fotolar:   # liste ekranının görüntüsü: düğme ve sütun konumları bilinir
                    im = Image.open(fotolar[-1]).convert('RGB')
                    kutular = sutun_kutulari(im, basliklar)
                    haplar = baslik_haplari(im)   # adlarla eşleşmese de KVKK şeridi sütuna bunlarla yaslanır
                    dugme = dugme_var_mi(im)
                    im, donustur = tuvale_sigdir(im)
                    im.save(CIKTI / 'ekran' / ad, optimize=True)
                    sutunsuz += bool(basliklar) and not kutular
                # cagri/<sistem>/<menu_id>/foto: ekranın bütün fotoğrafları (detay, sekmeler, menüler), 1600x900'e sığdırılır
                foto_sahneleri = []
                sozluk = ekran_sozlugu({'detay': detaylar.get((sistem, d['menu_id'])), 'sutunlar': list(kutular),
                                        'dugmeler': list(DUGMELER) if dugme else [], 'fotolar': cagri_foto})
                for n, f in enumerate(cagri_foto, 1):
                    fad = f'{sistem}_{d["menu_id"]}_f{n:02d}.png'
                    fim, _ = tuvale_sigdir(Image.open(KOK / 'cagri' / sistem / str(d['menu_id']) / 'foto' / f['dosya']).convert('RGB'))
                    fim.save(CIKTI / 'ekran' / fad, optimize=True)
                    sahne = {'gorsel': f'kaynak/ekran/{fad}', 'bolumler': f['bolumler'], 'gorunum': f['gorunum']}
                    if tesseract:   # 1600x900 pikselinde kapatılacak değer alanları [x, y, w, h]
                        sahne['kvkk'], _, _ = maske_kutulari(fim, sozluk, tesseract)
                        ocr_kapatilan += len(sahne['kvkk'])
                    foto_sahneleri.append(sahne)
                if baglanmayan:
                    atlanan_foto.append(f'{sistem} {d["menu_id"]}: ' + ', '.join(baglanmayan))
                kayit = {
                    'sistem': sistem,
                    'menu_id': d['menu_id'],
                    'modul': d['yol'].split(' > ')[0].strip(),
                    'yol': d['yol'].strip(),
                    'gorsel': f'kaynak/ekran/{ad}' if fotolar else foto_sahneleri[0]['gorsel'],
                    # Parantez içleri ("(EBYS)", "(LISTADDMODEL)" gibi kodlar) atılır: seslendirmeye taşınmasın.
                    'amac': sadelestir(d.get('amac', '')),
                    'kim_kullanir': sadelestir(d.get('kim_kullanir', '')),
                    'degisiklik_islemleri': [sadelestir(x) for x in d.get('degisiklik_islemleri', [])],
                    'kullanma': d.get('emin_olunamayan', []),
                    'sutunlar': list(kutular),
                    'sutun_kutulari': {k: donustur(v) for k, v in kutular.items()},
                    'sutun_araliklari': [[k[0], k[0] + k[2]] for k in (donustur(hap_kutusu(*h)) for h in haplar)],
                    'dugmeler': {k: donustur(v) for k, v in DUGMELER.items()} if dugme else {},
                    'liste_gorseli': bool(fotolar),
                    'adet': adet.get(bilgi.get('model'), 0),
                    'kayit': bilgi.get('toplam') or 0,
                }
                if (sistem, d['menu_id']) in detaylar:
                    kayit['detay'] = detaylar[(sistem, d['menu_id'])]
                if foto_sahneleri:
                    # Sahneler: liste görüntüsü (varsa) ve fotoğraflar; parcalar sahne sıra numaralarıdır.
                    kayit['fotolar'] = foto_sahneleri
                    kayit['parcalar'] = parcala(([3] if fotolar else []) + [1] * len(foto_sahneleri))
                katalog.append(kayit)
    (CIKTI / 'ekranlar.json').write_text(json.dumps(katalog, ensure_ascii=False), encoding='utf-8')
    moduller = sorted({(e['sistem'], e['modul']) for e in katalog})
    boyut = sum(p.stat().st_size for p in CIKTI.rglob('*') if p.is_file()) // (1024 * 1024)
    print(f'Tamam: {CIKTI.relative_to(KOK)} | {len(katalog)} ekran, {len(moduller)} modül, '
          f'{sum(e["kayit"] > 0 for e in katalog)} ekranda kayıt görünüyor, '
          f'{sutunsuz} ekranda sütunlar bulunamadı | {boyut} MB')
    if tesseract:
        print(f'Kelime analizi: fotoğraflarda {ocr_kapatilan} değer alanı KVKK için işaretlendi')
    for e in katalog:
        if e.get('fotolar'):
            print(f'  {e["yol"]}: {len(e["fotolar"])} fotoğraf, {len(e["parcalar"])} parça')
    for x in atlanan_foto:
        print(f'  cagri.json içinde bir bölüme bağlı olmadığı için alınmayan fotoğraflar: {x}')
    for x in tekrar_foto:
        print(f'  başka bir sahneyi tekrarladığı için alınmayan fotoğraflar: {x}')
    parcalar = zip_parcala()
    print(f'Yükleme parçaları: {YUKLE.relative_to(KOK)} | {len(parcalar)} zip '
          f'({", ".join(f"{p.name} {p.stat().st_size // (1024 * 1024) + 1} MB" for p in parcalar)})')


def zip_parcala():
    """Klasörü n8n'deki "Kaynak yükle" formuyla gönderilecek, PARCA_MB'yi aşmayan ziplere böler.

    Zip içindeki adlar düzdür (klasör yok): ekranlar.json, kart_zemin.png ve <sistem>_<menu_id>.png.
    n8n akışı ekran görüntülerini adından tanıyıp /data/kaynak/ekran altına koyar.
    """
    YUKLE.mkdir(parents=True, exist_ok=True)
    for eski in YUKLE.glob('kaynak_*.zip'):
        eski.unlink()
    dosyalar = [CIKTI / 'ekranlar.json', CIKTI / 'kart_zemin.png', *sorted((CIKTI / 'ekran').glob('*.png'))]
    gruplar, boyut = [[]], 0
    for p in dosyalar:
        if gruplar[-1] and boyut + p.stat().st_size > PARCA_MB * 1024 * 1024:
            gruplar.append([])
            boyut = 0
        gruplar[-1].append(p)
        boyut += p.stat().st_size
    parcalar = []
    for i, grup in enumerate(gruplar, 1):
        yol = YUKLE / f'kaynak_{i}_{len(gruplar)}.zip'
        with zipfile.ZipFile(yol, 'w', zipfile.ZIP_STORED) as z:
            for p in grup:
                z.write(p, p.name)
        parcalar.append(yol)
    return parcalar


if __name__ == '__main__':
    main()
