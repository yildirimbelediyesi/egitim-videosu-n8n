"""n8n'den indirilen akışı GitHub'a yüklenebilir hâle getirir: sunucu adreslerini ve kuruma özel kimlikleri çıkarır.

Kullanım (repo kökünden):
    python n8n/yayin_icin_temizle.py "<INDIRILEN_DOSYA>.json" n8n/avatarli_egitim_videosu_slayt.json

Yapılanlar:
  * Ayarlar düğümünde SENARYO.url '' olur, KVKK.llmUrl ve KVKK.llmModel yer tutucuya
    (<llm-ag-gecidi>, <model-adi>) döner; kullanılan LLM servisi ve modeli repoda görünmez.
  * Form adreslerinin yolu olan webhookId'ler düğüm adından türeyen sabit kimliklerle değişir.
  * Giriş bilgilerinin (credentials) kimlikleri silinir; adlar README'deki adlara (llm-gateway, kvkk-llm) çekilir.
  * En üstteki id, versionId ve meta (n8n kurulum kimliği) silinir; pinData boşaltılır, akış pasif kaydedilir.
Sonra dosyada izin verilenler (comfyui, medya-worker, <...> yer tutucuları) dışında adres kaldıysa hiçbir şey yazmadan durur.

Betik tekrar çalıştırılabilir; hedef önce n8n/yedek/ altına kopyalanır.
"""
import json
import re
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent

ADRES_YAMALARI = [
    (re.compile(r"(const SENARYO = \{\s*\n\s*url: )'[^']*'"), r"\1''"),
    (re.compile(r"(llmUrl: )'[^']*'"), r"\1'https://<llm-ag-gecidi>/v1/messages'"),
    (re.compile(r"(llmModel: )'[^']*'"), r"\1'<model-adi>'"),
]
IZINLI_ADRES = re.compile(r'^https?://(comfyui:8188|medya-worker:8090|<[^>]+>)(/|$)')


def giris_adi(dugum_adi):
    return 'kvkk-llm' if dugum_adi == "KVKK LLM'e gönder" else 'llm-gateway'


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    kaynak, hedef = Path(sys.argv[1]), Path(sys.argv[2])
    d = json.loads(kaynak.read_text(encoding='utf-8'))
    dugum = {n['name']: n for n in d['nodes']}

    if 'Ayarlar' in dugum:   # yardımcı akışlarda (kaynak_yukle, kvkk_foto_goster) Ayarlar düğümü yoktur
        kod = dugum['Ayarlar']['parameters'].get('jsCode', '')
        for desen, yeni in ADRES_YAMALARI:
            if len(desen.findall(kod)) != 1:
                sys.exit(f'DURDU, hiçbir şey yazılmadı: Ayarlar düğümünde beklenen satır bulunamadı ({desen.pattern})')
            kod = desen.sub(yeni, kod)
        dugum['Ayarlar']['parameters']['jsCode'] = kod

    for n in d['nodes']:
        if 'webhookId' in n:   # canlı form adresinin yolu; düğüm adından türeyen sabit kimlikle değişir
            n['webhookId'] = str(uuid.uuid5(uuid.NAMESPACE_URL, 'egitim-videosu/' + n['name']))
        for tur, bilgi in (n.get('credentials') or {}).items():
            n['credentials'][tur] = {'name': giris_adi(n['name']) if tur == 'httpHeaderAuth' else bilgi['name']}
    for alan in ('id', 'versionId', 'meta'):
        d.pop(alan, None)
    d['pinData'] = {}
    d['active'] = False

    metin = json.dumps(d, indent=2, ensure_ascii=False)
    kalan = sorted({a for a in re.findall(r'https?://[^\s"\'`\\]+', metin) if not IZINLI_ADRES.match(a)})
    if kalan:
        sys.exit('DURDU, hiçbir şey yazılmadı: dosyada şu adresler kaldı, elle temizleyin:\n  ' + '\n  '.join(kalan))

    if hedef.exists():
        yedek = KOK / 'n8n' / 'yedek' / f'{hedef.stem}_{datetime.now():%Y%m%d_%H%M%S}.json'
        yedek.parent.mkdir(exist_ok=True)
        shutil.copy2(hedef, yedek)
        print('yedek:', yedek.relative_to(KOK))
    hedef.write_text(metin, encoding='utf-8')
    print(f'tamam: {hedef}')


if __name__ == '__main__':
    main()
