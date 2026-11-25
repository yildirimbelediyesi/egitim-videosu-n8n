"""Modül bazında bölüm numaralı ekran kataloğunu (senaryo/katalog.md) üretir.

Kullanım (veri/ klasöründen):
    python senaryo/katalog_uret.py

Girdi, n8n'in okuduğu sunucu kataloğudur (sunucu_verisi/kaynak/ekranlar.json). Sıralama n8n'deki
"Bölüm ekranları" düğümüyle birebir aynıdır: son 30 gün işlem sayısına göre azalan, eşitlikte
tanım ekranları sona, sonra menü yoluna göre. Bölüm numarası, modül içinde bu sıradaki konumdur.
n8n/dogrula_akis.js bu numaraların n8n kodunun ürettiğiyle aynı olduğunu sınar.
"""
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent          # veri/
KATALOG = KOK / 'sunucu_verisi' / 'kaynak' / 'ekranlar.json'
CIKTI = KOK / 'senaryo' / 'katalog.md'
SISTEM_ADI = {'bilimp': 'bilimp', 'teracity': 'teracity'}


def bolumler(katalog):
    """{(sistem, modul): [ekran, ...]} — her liste n8n'deki sıralamayla aynıdır."""
    gruplar = {}
    for e in katalog:
        gruplar.setdefault((e['sistem'], e['modul']), []).append(e)
    for liste in gruplar.values():
        liste.sort(key=lambda e: (-e.get('adet', 0), 'Tanım' in e['yol'], e['yol']))
    return gruplar


def parca_ozeti(n, e):
    """'1a: liste + 4 fotoğraf · 1b: 8 fotoğraf' — fotoğrafı olmayan ekranda '1'."""
    if not e.get('fotolar'):
        return str(n)
    parcalar, ana = e['parcalar'], e.get('liste_gorseli')
    ozet = []
    for i, p in enumerate(parcalar):
        kod = f'{n}{chr(97 + i)}' if len(parcalar) > 1 else str(n)
        foto = sum(1 for j in p if not (ana and j == 0))
        ozet.append(f"{kod}: {'liste + ' if ana and 0 in p else ''}{foto} fotoğraf")
    return ' · '.join(ozet)


def satirlar(liste):
    for n, e in enumerate(liste, 1):
        yield (f"| {n} | {e['menu_id']} | {e['yol']} | {e.get('adet', 0)} | "
               f"{'evet' if e.get('kayit') else 'hayır'} | {'evet' if e.get('detay') else 'hayır'} | {parca_ozeti(n, e)} |")


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    katalog = json.loads(KATALOG.read_text(encoding='utf-8'))
    gruplar = bolumler(katalog)
    cikti = ['# Ekran kataloğu (bölüm numaraları)', '',
             'Bölüm numarası formdaki **Bölüm** alanına yazılır (her bölüm bir ekran). Sıra, son 30 gündeki kullanıma göre; '
             'eşitlikte tanım ekranları sona.',
             f'Toplam {len(katalog)} ekran. Bu dosya `senaryo/katalog_uret.py` ile `sunucu_verisi/kaynak/ekranlar.json` '
             'dosyasından üretilir; elle düzenlemeyin.',
             '"Detay" sütunu: ekranın `cagri/` ayrıntısı (detay formu, sekmeler, açılır liste) senaryo girdisine eklenir.',
             '"Videolar" sütunu: formdaki Bölüm alanına yazılacak kodlar. Fotoğrafı olan ekranda (`cagri/<sistem>/<menu_id>/foto`) '
             'her fotoğraf bir sahnedir; 90 saniyeye sığmayan ekran sıralı parçalara bölünür ve her parça ayrı videodur (1a, 1b).', '']
    for sistem, modul in sorted(gruplar, key=lambda k: (SISTEM_ADI.get(k[0], k[0]), k[1].lower())):
        liste = gruplar[(sistem, modul)]
        cikti += [f'## {sistem} · {modul} ({len(liste)} ekran)', '',
                  '| Bölüm | menu_id | Ekran | Son 30 gün işlem | Kayıt görünüyor | Detay | Videolar |',
                  '|---:|---:|---|---:|:---:|:---:|---|']
        cikti += list(satirlar(liste)) + ['']
    CIKTI.write_text('\n'.join(cikti), encoding='utf-8')
    print(f'{CIKTI.relative_to(KOK)}: {len(katalog)} ekran, {len(gruplar)} modül')


if __name__ == '__main__':
    main()
