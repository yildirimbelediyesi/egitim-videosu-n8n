// Form sayfalarındaki seçimleri "Dosyaları hazırla" ve "Ayarlar"ın beklediği tek öğede, eski alan adlarıyla toplar.
// Açılır listedeki etiketler değere çevrilir: modül ve bölüm etiketi → modül adı, sistem, bölüm kodu (1a, 4);
// "Orta (%30)" → 30; "Ayarlar'daki ses" → boş. Yüklenen dosyalar hangi sayfada yüklendiyse oradan alınır.
// Kaynak: n8n/kod/form_bilgileri.js (n8n/form_secmeli_yap.py gömer).
const sayfa = ad => ($(ad).isExecuted ? $(ad).first() : null);
const deger = (s, k) => String(s?.json?.[k] ?? '').trim();
const json = {};
const binary = {};
for (const ad of ['Form: senaryo paketi', 'Form: ekran kaydı', 'Form: video ayarları']) {
  for (const b of Object.values(sayfa(ad)?.binary || {})) binary[`dosya${Object.keys(binary).length + 1}`] = b;
}

const bolumSayfasi = sayfa('Form: bölüm');
if (bolumSayfasi) {
  const { moduller } = $('Modül seçenekleri').first().json;
  const m = moduller.find(x => x.etiket === deger(sayfa('Form: modül'), 'Modül'));
  const b = m?.bolumler.find(x => x.etiket === deger(bolumSayfasi, 'Bölüm'));
  if (!b) throw new Error('Modül ya da bölüm seçimi anlaşılmadı. Formu yeniden açın.');
  Object.assign(json, { 'Modül': m.modul, 'Sistem': m.sistem, 'Bölüm': b.kod });
}
const kayit = sayfa('Form: ekran kaydı');
if (kayit) json['Anlatım metni'] = deger(kayit, 'Anlatım metni');

const ayar = sayfa('Form: video ayarları');
const ses = deger(ayar, 'Başka ses adı') || deger(ayar, 'Anlatıcı sesi');
json['Anlatıcı sesi'] = ses.startsWith('Ayarlar') ? '' : ses;
json['Avatar boyutu (%)'] = (deger(ayar, 'Avatar boyutu').match(/%(\d+)/) || [])[1] || '';
json['Altyazı ekle'] = deger(ayar, 'Altyazı ekle') || 'Evet';
return [{ json, binary }];
