"""Videonun üç sıkıştırma adımında görüntü kalitesini yükseltir: ekran yazısı her adımda daha az bozulur.

Kullanım (repo kökünden):
    python n8n/video_kalitesi_ayarla.py n8n/avatarli_egitim_videosu_slayt.json n8n/avatarli_egitim_videosu_slayt.json

Video sırayla üç kez kodlanır: slayt videosu (Slayt komutu), avatarın yerleştirilmesi (Yerleşimi hesapla) ve altyazı
(Altyazı komutu). Önceki ayar en hızlı kipti (preset veryfast, crf 18 / 20 / 20); ince yazı her adımda biraz daha
bulanıklaşıyordu. Yeni ayar:
  * Slayt videosu: preset slow, tune stillimage (durağan ekran görüntüsü için), crf 14
  * Avatar ve altyazı adımları: preset slow, crf 15
Dosya biraz büyür ve kodlama birkaç kat uzun sürer (90 sn'lik videoda birkaç dakika).

Betik tekrar çalıştırılabilir. Beklenen kod bulunamazsa hiçbir şey yazmadan durur; hedef önce n8n/yedek/ altına kopyalanır.
"""
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent

YAMALAR = {
    'Slayt komutu': ("'-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',",
                     "'-c:v', 'libx264', '-preset', 'slow', '-tune', 'stillimage', '-crf', '14',"),
    'Yerleşimi hesapla': ("'-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',",
                          "'-c:v', 'libx264', '-preset', 'slow', '-crf', '15',"),
    'Altyazı komutu': ("'-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',",
                       "'-c:v', 'libx264', '-preset', 'slow', '-crf', '15',"),
}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    kaynak, hedef = Path(sys.argv[1]), Path(sys.argv[2])
    d = json.loads(kaynak.read_text(encoding='utf-8'))
    dugum = {n['name']: n for n in d['nodes']}
    for ad, (eski, yeni) in YAMALAR.items():
        kod = dugum.get(ad, {}).get('parameters', {}).get('jsCode', '')
        if yeni in kod:
            continue
        if kod.count(eski) != 1:
            sys.exit(f'DURDU, hiçbir şey yazılmadı: "{ad}" içinde beklenen kodlama ayarı bulunamadı')
        dugum[ad]['parameters']['jsCode'] = kod.replace(eski, yeni)
    if hedef.exists():
        yedek = KOK / 'n8n' / 'yedek' / f'{hedef.stem}_{datetime.now():%Y%m%d_%H%M%S}.json'
        yedek.parent.mkdir(exist_ok=True)
        shutil.copy2(hedef, yedek)
        print('yedek:', yedek.relative_to(KOK))
    hedef.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'tamam: {hedef}')


if __name__ == '__main__':
    main()
