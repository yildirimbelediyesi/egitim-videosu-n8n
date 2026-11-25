"""Ana akışın "Form: yeni video" formunu sayfa sayfa ilerleyen, seçmeli bir forma çevirir.

Kullanım (repo kökünden):
    python n8n/form_secmeli_yap.py n8n/avatarli_egitim_videosu_slayt.json n8n/avatarli_egitim_videosu_slayt.json
    python n8n/form_secmeli_yap.py "<n8n'den indirilen akış.json>" n8n/avatarli_egitim_videosu_slayt.json

Form sayfaları:
  1. Form: yeni video      "Ne hazırlanacak?": katalogdaki bir ekran / senaryo paketi / ekran kaydı
  2. Katalogdaki ekran     Form: modül (açılır liste) → Form: bölüm (açılır liste, ör. "1a · Gelen Evrak (liste + 2 fotoğraf)")
     Senaryo paketi        Form: senaryo paketi (.paket.json)
     Ekran kaydı           Form: ekran kaydı (kayıt, anlatım metni ya da hazır ses)
  3. Form: video ayarları  avatar görseli, anlatıcı sesi, avatar boyutu, altyazı (hepsi seçmeli)

Modül ve bölüm listeleri sunucudaki katalogdan (/data/kaynak/ekranlar.json) her form açılışında hazırlanır
(n8n/kod/form_secenekleri.js); katalog güncellenince liste de güncellenir. "Form bilgileri" (n8n/kod/form_bilgileri.js)
seçimleri eski alan adlarıyla (Modül, Bölüm, Sistem, Anlatım metni, Anlatıcı sesi, Avatar boyutu (%), Altyazı ekle)
tek öğede toplar; "Dosyaları hazırla" ve sonrası değişmez, "Ayarlar" yalnızca form bilgisini bu adımdan okur.

Betik tekrar çalıştırılabilir: eklediği düğümleri günceller, ikinci kez eklemez. Formun adresi (webhook) değişmez.
Beklenen düğüm ya da kod bulunamazsa hiçbir şey yazmadan durur. Hedef dosya varsa önce n8n/yedek/ altına kopyalanır.
"""
import json
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
KOD = KOK / 'n8n' / 'kod'

TETIK = 'Form: yeni video'
YOL_ALANI = 'Ne hazırlanacak?'
YOL_MODUL = 'Katalogdaki bir ekran (senaryoyu akış yazar)'
YOL_PAKET = 'Hazır senaryo paketi (.paket.json)'
YOL_KAYIT = 'Ekran kaydı ve anlatım metni'
SESLER = ["Ayarlar'daki ses", 'ece', 'ece2', 'kurucu', 'k1_deniz_0cbd61', 'k1_murat_851c2c', 'varsayilan']
BOYUTLAR = ['Orta (%30)', 'Küçük (%20)', 'Büyük (%40)']
AYARLAR_ESKI = "const f = $('Form: yeni video').first().json;"
AYARLAR_YENI = "const f = $('Form bilgileri').first().json;"

X0, Y0 = -27136, 10192   # ilk sayfanın yeri; eklenen düğümler bunun sağına dizilir


class Durdur(Exception):
    pass


def bekle(kosul, mesaj):
    if not kosul:
        raise Durdur(mesaj)


def dugum_id(ad):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f'egitim-videosu-n8n/{ad}'))


def secenek(liste):
    return {'values': [{'option': x} for x in liste]}


def form(ad, x, y, baslik, aciklama, alanlar=None, json_ifade=None):
    p = {'options': {'formTitle': baslik, 'formDescription': aciklama}}
    if json_ifade:
        p.update({'defineForm': 'json', 'jsonOutput': json_ifade})
    else:
        p['formFields'] = {'values': alanlar}
    return {'parameters': p, 'id': dugum_id(ad), 'name': ad, 'type': 'n8n-nodes-base.form', 'typeVersion': 1,
            'position': [x, y], 'webhookId': dugum_id(ad + '/webhook')}


def kod(ad, x, y, dosya):
    return {'parameters': {'jsCode': (KOD / dosya).read_text(encoding='utf-8')}, 'id': dugum_id(ad), 'name': ad,
            'type': 'n8n-nodes-base.code', 'typeVersion': 2, 'position': [x, y]}


def esit_mi(ad, x, y, deger):
    return {'parameters': {'conditions': {
        'options': {'caseSensitive': True, 'leftValue': '', 'typeValidation': 'loose', 'version': 2},
        'conditions': [{'id': dugum_id(ad + '/kosul'), 'leftValue': "={{ $json['" + YOL_ALANI + "'] }}",
                        'rightValue': deger, 'operator': {'type': 'string', 'operation': 'equals'}}],
        'combinator': 'and'}, 'options': {}},
        'id': dugum_id(ad), 'name': ad, 'type': 'n8n-nodes-base.if', 'typeVersion': 2.2, 'position': [x, y]}


def yeni_dugumler():
    def dosya(etiket, tur, zorunlu=False):
        return {'fieldLabel': etiket, 'fieldType': 'file', 'multipleFiles': False, 'acceptFileTypes': tur,
                **({'requiredField': True} if zorunlu else {})}
    ust, orta, alt = Y0 - 192, Y0, Y0 + 192
    d = [
        esit_mi('Yol: katalogdan mı?', X0 + 224, orta, YOL_MODUL),
        esit_mi('Yol: paket mi?', X0 + 448, alt, YOL_PAKET),
        {'parameters': {'fileSelector': '/data/kaynak/ekranlar.json', 'options': {}}, 'id': dugum_id('Katalog oku (form)'),
         'name': 'Katalog oku (form)', 'type': 'n8n-nodes-base.readWriteFile', 'typeVersion': 1,
         'position': [X0 + 448, ust], 'notesInFlow': True,
         'notes': 'python senaryo/sunucu_verisi.py ile üretilen klasör /data/kaynak olarak kopyalanmalı.'},
        kod('Modül seçenekleri', X0 + 672, ust, 'form_secenekleri.js'),
        form('Form: modül', X0 + 896, ust, 'Modül seçin',
             'Listede yalnızca katalogda ekranı olan modüller var. Parantezdeki sayı modüldeki ekran sayısıdır.',
             json_ifade='={{ JSON.stringify($json.alanlar) }}'),
        kod('Bölüm seçenekleri', X0 + 1120, ust, 'form_bolumleri.js'),
        form('Form: bölüm', X0 + 1344, ust, 'Bölüm seçin',
             "={{ $json.baslik + ' modülünde ' + $json.bolumSayisi + ' video var. Her seçenek tek bir videodur. "
             "Aynı numaranın harfli kodları (1a, 1b) aynı ekranın ayrı videolarıdır; her birini ayrı üretin.' }}",
             json_ifade='={{ JSON.stringify($json.alanlar) }}'),
        form('Form: senaryo paketi', X0 + 1120, alt, 'Senaryo paketi',
             'senaryo/paketle.py ile üretilmiş .paket.json dosyasını yükleyin.',
             alanlar=[dosya('Senaryo paketi', '.json', True)]),
        form('Form: ekran kaydı', X0 + 1120, alt + 192, 'Ekran kaydı',
             'Ekran kaydını yükleyin. Anlatım metni yazın ya da hazır bir ses dosyası yükleyin.',
             alanlar=[dosya('Ekran kaydı', '.mp4,.mov,.mkv,.webm', True),
                      {'fieldLabel': 'Anlatım metni', 'fieldType': 'textarea',
                       'placeholder': 'Avatarın söyleyeceği metin. Hazır ses yüklerseniz boş bırakın.'},
                      dosya('Hazır ses dosyası', '.mp3,.wav,.flac,.m4a,.ogg')]),
        form('Form: video ayarları', X0 + 1568, orta, 'Video ayarları',
             'Avatar görseli zorunludur. Diğer alanlar hazır seçimle gelir; değiştirmeden gönderebilirsiniz.',
             alanlar=[dosya('Avatar görseli', '.png,.jpg,.jpeg,.webp', True),
                      {'fieldLabel': 'Anlatıcı sesi', 'fieldType': 'dropdown', 'fieldOptions': secenek(SESLER)},
                      {'fieldLabel': 'Başka ses adı',
                       'placeholder': 'İsteğe bağlı: listede olmayan, kendi kaydettiğiniz sesin adı (Anlatıcı sesi yerine kullanılır)'},
                      {'fieldLabel': 'Avatar boyutu', 'fieldType': 'dropdown', 'fieldOptions': secenek(BOYUTLAR)},
                      {'fieldLabel': 'Altyazı ekle', 'fieldType': 'dropdown', 'fieldOptions': secenek(['Evet', 'Hayır'])}]),
        kod('Form bilgileri', X0 + 1792, orta, 'form_bilgileri.js'),
        {'parameters': {'content': (
            '## Form sayfaları\n'
            '1. **Form: yeni video**: ne hazırlanacağı seçilir.\n'
            '2. Katalogdaki ekran → **Form: modül** → **Form: bölüm** (listeler /data/kaynak/ekranlar.json\'dan); '
            'senaryo paketi ya da ekran kaydı → kendi sayfası.\n'
            '3. **Form: video ayarları**: avatar, ses, boyut, altyazı.\n\n'
            '**Form bilgileri** seçimleri eski alan adlarıyla toplar; Dosyaları hazırla ve sonrası değişmez.\n'
            'Kaynak: n8n/form_secmeli_yap.py'), 'height': 300, 'width': 900, 'color': 7},
         'id': dugum_id('Not form'), 'name': 'Not form', 'type': 'n8n-nodes-base.stickyNote', 'typeVersion': 1,
         'position': [X0 - 64, Y0 - 560]},
    ]
    return d


def baglanti(*hedefler):
    return {'main': [[{'node': h, 'type': 'main', 'index': 0}] if h else [] for h in hedefler]}


def ayarla(d):
    adlar = {n['name']: n for n in d['nodes']}
    bekle(TETIK in adlar and 'Dosyaları hazırla' in adlar and 'Ayarlar' in adlar,
          'Form: yeni video, Dosyaları hazırla ya da Ayarlar düğümü bulunamadı')
    yeniler = yeni_dugumler()
    eklenen = {n['name'] for n in yeniler}
    d['nodes'] = [n for n in d['nodes'] if n['name'] not in eklenen] + yeniler

    t = adlar[TETIK]
    t['position'] = [X0, Y0]
    t['parameters'] = {
        'formTitle': 'Avatarlı eğitim videosu',
        'formDescription': ('Her video tek bir ekranı anlatır ve en çok 90 saniye sürer. Önce ne hazırlayacağınızı seçin; '
                            'sonraki sayfalarda yalnızca o yolun soruları gelir. Senaryo hazır olunca ve kişisel veriler '
                            'kapatılınca onayınız istenir.'),
        'formFields': {'values': [{'fieldLabel': YOL_ALANI, 'fieldType': 'dropdown', 'requiredField': True,
                                   'fieldOptions': secenek([YOL_MODUL, YOL_PAKET, YOL_KAYIT])}]},
        'options': t['parameters'].get('options', {}),
    }

    c = d['connections']
    c[TETIK] = baglanti('Yol: katalogdan mı?')
    c['Yol: katalogdan mı?'] = baglanti('Katalog oku (form)', 'Yol: paket mi?')
    c['Yol: paket mi?'] = baglanti('Form: senaryo paketi', 'Form: ekran kaydı')
    c['Katalog oku (form)'] = baglanti('Modül seçenekleri')
    c['Modül seçenekleri'] = baglanti('Form: modül')
    c['Form: modül'] = baglanti('Bölüm seçenekleri')
    c['Bölüm seçenekleri'] = baglanti('Form: bölüm')
    for ad in ['Form: bölüm', 'Form: senaryo paketi', 'Form: ekran kaydı']:
        c[ad] = baglanti('Form: video ayarları')
    c['Form: video ayarları'] = baglanti('Form bilgileri')
    c['Form bilgileri'] = baglanti('Dosyaları hazırla')

    p = adlar['Ayarlar']['parameters']
    bekle(AYARLAR_ESKI in p['jsCode'] or AYARLAR_YENI in p['jsCode'], 'Ayarlar: form okuma satırı bulunamadı')
    p['jsCode'] = p['jsCode'].replace(AYARLAR_ESKI, AYARLAR_YENI)

    # Akışta başka bir yer ilk sayfanın eski alanlarını okumamalı (yalnız "Form bilgileri" okur)
    for n in d['nodes']:
        if n['name'] != 'Form bilgileri':
            bekle(f"$('{TETIK}')" not in json.dumps(n['parameters'], ensure_ascii=False),
                  f'"{n["name"]}" düğümü hâlâ "{TETIK}" alanlarını okuyor; "Form bilgileri"ne çevrilmeli')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    kaynak, hedef = Path(sys.argv[1]), Path(sys.argv[2])
    d = json.loads(kaynak.read_text(encoding='utf-8'))
    try:
        ayarla(d)
    except Durdur as e:
        sys.exit(f'DURDU, hiçbir şey yazılmadı: {e}')
    if hedef.exists():
        yedek = KOK / 'n8n' / 'yedek' / f'{hedef.stem}_{datetime.now():%Y%m%d_%H%M%S}.json'
        yedek.parent.mkdir(exist_ok=True)
        shutil.copy2(hedef, yedek)
        print('yedek:', yedek.relative_to(KOK))
    hedef.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'tamam: {hedef} | {len(d["nodes"])} düğüm')


if __name__ == '__main__':
    main()
