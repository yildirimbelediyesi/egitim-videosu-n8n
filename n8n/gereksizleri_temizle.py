"""Ana akıştan artık çalışmayan düğümleri ve ulaşılamayan kodu çıkarır; akışın davranışı değişmez.

Kullanım (repo kökünden, form_secmeli_yap.py'den sonra):
    python n8n/gereksizleri_temizle.py n8n/avatarli_egitim_videosu_slayt.json n8n/avatarli_egitim_videosu_slayt.json

Yapılanlar:
  * Eski ComfyUI KVKK sorgu düğümleri silinir: "Kareleri ComfyUI'a taşı", "KVKK bekle", "KVKK sorgu listesi",
    "KVKK durumu sorgula". Dördü de devre dışı ve hiçbir düğüme bağlı değil; KVKK taraması bugün LLM ya da
    senaryo sunucusu yoluyla "KVKK durumu"na gider.
  * "Ollama modelini boşalt" silinir, önündeki iki düğüm ("Maskeleri uygula", "Foto maskeleme tamam") doğrudan
    "KVKK insan kontrolü"ne bağlanır. Düğüm devre dışıydı (veri olduğu gibi geçiyordu); OpenAI uyumlu sunucuda
    /api/generate ucu yok.
  * "Dosyaları hazırla": seçmeli formda ulaşılamayan iki denetim çıkar (aynı anda iki yol, slayt modunda hazır ses).
  * Notlar: KVKK taramasının Ollama'da değil LLM'de yapıldığı, senaryoyu senaryo sunucusunun yazdığı yazılır.

Betik tekrar çalıştırılabilir. Silinecek düğüm bağlıysa ya da devre dışı değilse hiçbir şey yazmadan durur.
Hedef dosya varsa önce n8n/yedek/ altına kopyalanır.
"""
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent

BAGLANTISIZ = ["Kareleri ComfyUI'a taşı", 'KVKK bekle', 'KVKK sorgu listesi', 'KVKK durumu sorgula']
ARADAN_CIKAR = ['Ollama modelini boşalt']

DOSYALARI_HAZIRLA = [
    ("if (yollar > 1) throw new Error('Ekran kaydı, senaryo paketi ve modül adından yalnız birini kullanın.');\n", ''),
    ("if ((bulunan.senaryo || modul) && bulunan.ses) throw new Error('Slayt modunda anlatım akışta üretilir; "
     "hazır ses dosyası yüklemeyin.');\n", ''),
    ("// Üç giriş yolu: ekran kaydı, senaryo paketi ya da modül adı (senaryoyu akış yazar).\n",
     "// Üç giriş yolu: ekran kaydı, senaryo paketi ya da modül adı (senaryoyu akış yazar). Form her seferinde yalnız\n"
     "// birini sorar (Ne hazırlanacak?); slayt modunda hazır ses alanı yoktur.\n"),
]

NOTLAR = {
    'Not 54': [("Ollama (qwen3-vl) erişimi ve görsel okuma yeteneği test görseliyle kontrol edilir",
                "senaryo sunucusunun (SENARYO.url, qwen3-vl-8b) erişimi ve görsel okuma yeteneği test görseliyle kontrol edilir")],
    'Not 55': [("## 2. KVKK taraması — Ollama qwen3-vl + FFmpeg", "## 2. KVKK taraması — LLM + FFmpeg"),
               ("kareleri sunucudaki Ollama'da Ayarlar'daki `KVKK.model` modeline gönder",
                "kareler **KVKK: LLM mi?** ile LLM'e (`KVKK.llmUrl`) gider; `KVKK.saglayici` 'ollama' ise "
                "senaryo sunucusundaki `KVKK.model` modeline gider"),
               ("**LLM bağlantısını kontrol et** ve **KVKK kuyruğa al**: aynı Header Auth (llm-gateway).",
                "**KVKK LLM'e gönder**: kvkk-llm; **LLM bağlantısını kontrol et** ve **KVKK kuyruğa al**: llm-gateway."),
               ("Model görsel desteklemeli (qwen3-vl:30b); desteklemiyorsa ön kontrol iş başlamadan durur.",
                "Senaryo sunucusundaki model görsel desteklemeli; desteklemiyorsa ön kontrol iş başlamadan durur."),
               (" Eski ComfyUI KVKK düğümleri devre dışı; avatar/TTS için ComfyUI korunur.", "")],
    'Not modül': [("Formda **Modül** (ve Bölüm) varsa:", "Formda **Katalogdaki bir ekran** seçilip modül ve bölüm seçilince:"),
                  ("sunucudaki Ollama senaryoyu yazar", "senaryo sunucusundaki model (SENARYO.model) senaryoyu yazar")],
    'Not slayt': [(" → Ollama boşaltılır", "")],
}


class Durdur(Exception):
    pass


def bekle(kosul, mesaj):
    if not kosul:
        raise Durdur(mesaj)


def degistir(metin, ad, ciftler):
    for eski, yeni in ciftler:
        bekle(eski in metin or (yeni and yeni in metin) or (not yeni and eski not in metin), f'{ad}: "{eski[:50]}…" bulunamadı')
        metin = metin.replace(eski, yeni)
    return metin


def ayarla(d):
    c = d['connections']
    hedefler = lambda ad: [x for o in c.get(ad, {}).get('main', []) for x in o]
    gelenler = lambda ad: [(k, i) for k, v in c.items() for i, o in enumerate(v.get('main', [])) for x in o if x['node'] == ad]
    adlar = {n['name']: n for n in d['nodes']}
    metin = {ad: json.dumps(n['parameters'], ensure_ascii=False) for ad, n in adlar.items()}
    silinen = set()

    for ad in BAGLANTISIZ:
        if ad not in adlar:
            continue
        bekle(adlar[ad].get('disabled') and not hedefler(ad) and not gelenler(ad), f'"{ad}" devre dışı değil ya da bağlı')
        silinen.add(ad)

    for ad in ARADAN_CIKAR:
        if ad not in adlar:
            continue
        bekle(adlar[ad].get('disabled'), f'"{ad}" devre dışı değil; aradan çıkarılırsa davranış değişir')
        sonraki = hedefler(ad)
        bekle(len(c[ad]['main']) == 1 and len(sonraki) == 1, f'"{ad}" tek bir düğüme bağlı olmalı')
        for kaynak, cikis in gelenler(ad):
            o = c[kaynak]['main'][cikis]
            o[:] = [x for x in o if x['node'] != ad] + [dict(sonraki[0])]
        silinen.add(ad)

    for ad in silinen:
        for baska, m in metin.items():
            bekle(baska in silinen or f"$('{ad}')" not in m, f'"{baska}" silinecek "{ad}" düğümünü okuyor')
        c.pop(ad, None)
    d['nodes'] = [n for n in d['nodes'] if n['name'] not in silinen]

    p = adlar['Dosyaları hazırla']['parameters']
    p['jsCode'] = degistir(p['jsCode'], 'Dosyaları hazırla', DOSYALARI_HAZIRLA)
    for ad, ciftler in NOTLAR.items():
        p = adlar[ad]['parameters']
        p['content'] = degistir(p['content'], ad, ciftler)
    return sorted(silinen)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    kaynak, hedef = Path(sys.argv[1]), Path(sys.argv[2])
    d = json.loads(kaynak.read_text(encoding='utf-8'))
    try:
        silinen = ayarla(d)
    except Durdur as e:
        sys.exit(f'DURDU, hiçbir şey yazılmadı: {e}')
    if hedef.exists():
        yedek = KOK / 'n8n' / 'yedek' / f'{hedef.stem}_{datetime.now():%Y%m%d_%H%M%S}.json'
        yedek.parent.mkdir(exist_ok=True)
        shutil.copy2(hedef, yedek)
        print('yedek:', yedek.relative_to(KOK))
    hedef.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'tamam: {hedef} | {len(d["nodes"])} düğüm | silinen: {", ".join(silinen) or "yok"}')


if __name__ == '__main__':
    main()
