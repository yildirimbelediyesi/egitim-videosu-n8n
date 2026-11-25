"""Fotoğraf sahnelerinde kelime analiziyle bulunan KVKK kutularını (katalogdaki "kvkk") maskeye ekler.

Kullanım (repo kökünden):
    python n8n/ocr_maskesi_ekle.py n8n/avatarli_egitim_videosu_slayt.json n8n/avatarli_egitim_videosu_slayt.json

Kutular senaryo/sunucu_verisi.py çalışırken senaryo/kvkk_ocr.py (Tesseract) ile hesaplanır: etiketler, başlıklar ve
düğmeler açık kalır, giriş alanlarındaki değerler ve tablo hücreleri kapanır. Akışta yol:
  Bölüm ekranları (sahnenin kvkk kutuları) → Senaryoyu denetle / Senaryo kararı (kvkkKutulari) → Senaryo (kvkk)
  → Foto maskeleme komutları: LLM'in bulduklarıyla birleştirilip fotoğrafta bulanıklaştırılır.
Katalogda kutu yoksa (Tesseract kurulmadan üretilmiş katalog) akış eskisi gibi yalnız LLM'le çalışır.

n8n/kod/bolum_ekranlari.js ve n8n/kod/senaryo_denetimi.js aynı değişikliği içerir (tek_ekran_ayarla.py onları gömer).
Betik tekrar çalıştırılabilir. Beklenen kod bulunamazsa hiçbir şey yazmadan durur; hedef önce n8n/yedek/ altına kopyalanır.
"""
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent

BOLUM = ("  gorunum: tum[i].gorunum, dugmeler:",
         "  gorunum: tum[i].gorunum, kvkk: tum[i].ana ? [] : (tum[i].kvkk || []), dugmeler:")
DENETIM = ("      sutunAraliklari: e.ana ? (e.sutun_araliklari || Object.values(e.sutun_kutulari || {}).map(k => [k[0], k[0] + k[2]])) : [] };",
           "      sutunAraliklari: e.ana ? (e.sutun_araliklari || Object.values(e.sutun_kutulari || {}).map(k => [k[0], k[0] + k[2]])) : [],\n"
           "      kvkkKutulari: e.ana ? [] : (e.kvkk || []) };   // kelime analiziyle bulunan değer alanları (senaryo/kvkk_ocr.py)")
SENARYO = ("korunan: sh.korunan || [], sutunAraliklari: sh.sutunAraliklari || [],",
           "korunan: sh.korunan || [], sutunAraliklari: sh.sutunAraliklari || [], kvkk: sh.kvkkKutulari || [],")
ACIK = "  if (!korunan.length) r = acik.get(k).reduce((l, kb) => l.flatMap(b => cikar(b, kb)), r).filter(b => b.width > 0 && b.height > 0);\n"
OCR_ILK = ("  // Kelime analiziyle (katalog, senaryo/kvkk_ocr.py) bulunan değer alanları da kapanır; etiketler açık kalır.\n"
           "  if (!korunan.length) r = r.concat((sh.kvkk || []).map(([x, y, width, height]) => ({ x, y, width, height })));\n")
OCR = ("  // Kelime analiziyle (katalog, senaryo/kvkk_ocr.py) bulunan değer alanları da kapanır; etiketler açık kalır.\n"
       "  // Her yandan 4 px pay: harf kuyrukları ve kutu kenarındaki yazı açıkta kalmasın.\n"
       "  if (!korunan.length) r = r.concat((sh.kvkk || []).map(([x, y, w, h]) =>\n"
       "    ({ x: Math.max(0, x - 4), y: Math.max(0, y - 4), width: w + 8, height: h + 8 })));\n")
# OCR kutuları tablo başlıkları (LLM'in "acik" kutuları) çıkarılmadan önce eklenir: başlıklar açık kalır.
MASKE = (ACIK, OCR + ACIK)
ESKILER = [ACIK + OCR_ILK, OCR_ILK + ACIK]   # betiğin önceki sürümlerinin yazdıkları


class Durdur(Exception):
    pass


def degistir(metin, ad, eski_yeni):
    eski, yeni = eski_yeni
    if yeni in metin:
        return metin
    if metin.count(eski) != 1:
        raise Durdur(f'{ad}: beklenen kod bulunamadı')
    return metin.replace(eski, yeni)


def ayarla(d):
    dugum = {n['name']: n for n in d['nodes']}
    for ad, yama in [('Bölüm ekranları', BOLUM), ('Senaryoyu denetle', DENETIM), ('Senaryo kararı', DENETIM),
                     ('Senaryo', SENARYO), ('Foto maskeleme komutları', MASKE)]:
        if ad not in dugum:
            raise Durdur(f'"{ad}" düğümü bulunamadı')
        p = dugum[ad]['parameters']
        if ad == 'Foto maskeleme komutları':
            for eski in ESKILER:
                p['jsCode'] = p['jsCode'].replace(eski, ACIK)
        p['jsCode'] = degistir(p['jsCode'], ad, yama)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    kaynak, hedef = Path(sys.argv[1]), Path(sys.argv[2])
    d = json.loads(kaynak.read_text(encoding='utf-8'))
    kodlar = {KOK / 'n8n' / 'kod' / 'bolum_ekranlari.js': BOLUM, KOK / 'n8n' / 'kod' / 'senaryo_denetimi.js': DENETIM}
    try:
        ayarla(d)
        yeni_kod = {yol: degistir(yol.read_text(encoding='utf-8'), yol.name, yama) for yol, yama in kodlar.items()}
    except Durdur as e:
        sys.exit(f'DURDU, hiçbir şey yazılmadı: {e}')
    for yol, metin in yeni_kod.items():
        yol.write_text(metin, encoding='utf-8')
    if hedef.exists():
        yedek = KOK / 'n8n' / 'yedek' / f'{hedef.stem}_{datetime.now():%Y%m%d_%H%M%S}.json'
        yedek.parent.mkdir(exist_ok=True)
        shutil.copy2(hedef, yedek)
        print('yedek:', yedek.relative_to(KOK))
    hedef.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'tamam: {hedef}')


if __name__ == '__main__':
    main()
