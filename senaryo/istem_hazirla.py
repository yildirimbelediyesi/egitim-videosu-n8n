"""Bir modül için senaryo istemlerini (prompt) hazırlar.

Kullanım (veri/ klasöründen):
    python senaryo/istem_hazirla.py "Bilgi İşlem"
    python senaryo/istem_hazirla.py "İletişim Merkezi" --ekran-sayisi 1
    python senaryo/istem_hazirla.py "Belediye Gelir Takip" --sistem teracity

Modülün ekran görüntüsü olan ekranlarını kullanıma göre sıralar (son 30 gün;
eşitlikte tanım ekranları sona), her ekranı ayrı bir bölüm yapar ve her bölüm için
senaryo/istem/<modul>_b<n>.md dosyasını yazar. Bu dosyanın tamamı bir dil
modeline verilir; dönen JSON senaryo/<modul>_b<n>.json olarak kaydedilip
paketle.py ile paketlenir.

İsteme yalnız ekranın amacı, kullanıcısı, işlemleri ve sütun adları girer;
ekrandaki kayıtlar, kullanıcı adları ve kullanım istatistikleri girmez.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paketle import KOK, dugme_var_mi, ekran_bilgisi, sutun_kutulari  # noqa: E402
from detay_ozet import topla as detaylari_topla, sadelestir  # noqa: E402

ISTEM = Path(__file__).resolve().parent / 'istem'


def dosya_adi(metin):
    tr = str.maketrans('çğıöşüÇĞİÖŞÜ', 'cgiosuCGIOSU')
    return re.sub(r'[^a-z0-9]+', '_', metin.translate(tr).lower()).strip('_')


def kullanim(sistem):
    yol = KOK / f'kullanim_{sistem}.json'
    adet = {}
    if yol.exists():
        for m in json.loads(yol.read_text(encoding='utf-8'))['modeller']:
            adet[m['model']] = adet.get(m['model'], 0) + int(m['adet'])
    return adet


def ekranlari_topla(modul, sistem):
    adet = kullanim(sistem)
    detaylar = detaylari_topla()
    ekranlar = []
    with open(KOK / f'aciklama_{sistem}.jsonl', encoding='utf-8') as f:
        for satir in f:
            d = json.loads(satir)
            if d['yol'].split(' > ')[0].strip() != modul:
                continue
            fotolar = sorted((KOK / 'ekran_foto' / sistem / str(d['menu_id'])).glob('*_liste.png'))
            if not fotolar:
                continue
            bilgi = ekran_bilgisi(sistem, d['menu_id'])
            im = Image.open(fotolar[-1]).convert('RGB')
            basliklar = bilgi.get('basliklar') or []
            sutunlar = basliklar if sutun_kutulari(im, basliklar) else []
            ekranlar.append({
                'menu_id': d['menu_id'],
                'yol': d['yol'].strip(),
                'gorsel': fotolar[-1].relative_to(KOK).as_posix(),
                'amac': sadelestir(d.get('amac', '')),   # parantez içindeki kodlar seslendirmeye taşınmasın
                'kim_kullanir': sadelestir(d.get('kim_kullanir', '')),
                'degisiklik_islemleri': [sadelestir(x) for x in d.get('degisiklik_islemleri', [])],
                'sutunlar': sutunlar,
                'dugmeler': ['Yeni', 'Tabloda Aç', 'Kişiselleştir', 'Ara'] if dugme_var_mi(im) else [],
                'kullanma': d.get('emin_olunamayan', []),
                '_adet': adet.get(bilgi.get('model'), 0),
                '_kayit': bilgi.get('toplam') or 0,
                '_sutun_bulunamadi': bool(basliklar) and not sutunlar,
                '_detay': detaylar.get((sistem, d['menu_id'])),
            })
    ekranlar.sort(key=lambda e: (-e['_adet'], 'Tanım' in e['yol'], e['yol']))
    return ekranlar


def main():
    sys.stdout.reconfigure(encoding='utf-8')   # Windows konsolunda "→" yazdırırken çökmesin
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('modul', help='Menü yolunun ilk parçası, ör. "Bilgi İşlem"')
    p.add_argument('--sistem', default='bilimp', choices=['bilimp', 'teracity'])
    p.add_argument('--ekran-sayisi', type=int, default=1, help='Bölüm başına ekran (varsayılan 1: her video tek ekran)')
    a = p.parse_args()

    ekranlar = ekranlari_topla(a.modul, a.sistem)
    if not ekranlar:
        sys.exit(f'"{a.modul}" modülünde ekran görüntüsü olan ekran bulunamadı.')
    kok = dosya_adi(a.modul)

    # Daha önce yazılmış bölümlerdeki ekranlar atlanır, numaralandırma kaldığı yerden sürer.
    ilk, kullanilan = 1, set()
    for yol in sorted(Path(__file__).resolve().parent.glob(f'{kok}_b*.json')):
        s = json.loads(yol.read_text(encoding='utf-8'))
        ilk = max(ilk, int(s.get('bolum', 0)) + 1)
        kullanilan |= {sh.get('menu_id') for sh in s.get('sahneler', [])}
        print(f'Var olan bölüm: {yol.name} (ekranları atlanıyor)')
    ekranlar = [e for e in ekranlar if e['menu_id'] not in kullanilan]
    if not ekranlar:
        sys.exit('Bu modülün bütün ekranları mevcut bölümlerde kullanılmış.')
    bolumler = [ekranlar[i:i + a.ekran_sayisi] for i in range(0, len(ekranlar), a.ekran_sayisi)]
    sablon_yolu = ISTEM / 'senaryo_istemi.md'
    if not sablon_yolu.exists():
        sys.exit(f'İstem şablonu bulunamadı: {sablon_yolu.relative_to(KOK)}. Bu dosya silinmemeli; '
                 'istem/ klasöründeki diğer .md dosyaları ise yeniden üretilebilir.')
    sablon = sablon_yolu.read_text(encoding='utf-8')

    for n, bolum in enumerate(bolumler, ilk):
        if n - ilk + 1 < len(bolumler):
            sonraki = ' · '.join(e['yol'].split(' > ')[-1].strip() for e in bolumler[n - ilk + 1])
            kural = (f'`kart.ust` "Sıradaki bölüm", `kart.alt` şu ekranların adları: "{sonraki}". '
                     'Metin bir sonraki bölüme geçileceğini söylesin.')
        else:
            kural = (f'Bu modülün son bölümü. `kart.ust` "{a.modul}", `kart.alt` "Eğitim tamamlandı". '
                     'Metin kısa bir kapanış cümlesi olsun.')
        girdi = [{k: v for k, v in e.items() if not k.startswith('_')} | ({'detay': e['_detay']} if e['_detay'] else {})
                 for e in bolum]
        metin = (sablon.replace('{{MODUL}}', a.modul).replace('{{BOLUM}}', str(n)).replace('{{SISTEM}}', a.sistem)
                 .replace('{{SONRAKI_KURAL}}', kural)
                 .replace('{{EKRANLAR}}', json.dumps(girdi, ensure_ascii=False, indent=2)))
        cikti = ISTEM / f'{kok}_b{n}.md'
        cikti.write_text(metin, encoding='utf-8')
        print(f'{cikti.relative_to(KOK)}  →  kaydedilecek senaryo: senaryo/{kok}_b{n}.json')
        for e in bolum:
            notlar = []
            if e['_kayit']:
                notlar.append(f'{e["_kayit"]} kayıt görünüyor: kişisel veri kontrolü gerekli')
            if e['_sutun_bulunamadi']:
                notlar.append('sütunlar görüntüde bulunamadı: yalnız düğme vurgusu yapılabilir')
            print(f'   {e["menu_id"]:>6}  {e["yol"]}  (30 gün: {e["_adet"]} işlem)' + ''.join(f'\n           ! {x}' for x in notlar))
    print(f'\n{len(ekranlar)} ekran, {len(bolumler)} bölüm.')


if __name__ == '__main__':
    main()
