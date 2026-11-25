// n8n akışındaki kod düğümlerini gerçekten çalıştırarak denetler (n8n dışında, Node ile).
//
// Kullanım (veri/ klasöründen):
//     node n8n/dogrula_akis.js
//
// Sınar:
//   1. Akıştaki her kod düğümünün sözdizimi geçerli mi.
//   2. "Bölüm ekranları" düğümü her modül, bölüm ve parça (1a, 1b) için senaryo/katalog.md'deki ekranı ve o parçanın
//      görsellerini seçiyor mu; fotoğraflı ekranlarda her fotoğraf sırayla tam bir kez kullanılıyor mu.
//   3. Şablondaki örnek senaryo (Giden Evrak 2a) "Senaryoyu denetle" düğümünden hatasız ve KVKK notu dışında uyarısız
//      geçiyor mu; anlatılmayan fotoğraf bölümü, düğme ve İşlemler menüsü uyarı, atlanan fotoğraf, meta cümle ve TTS'e
//      uygun olmayan işaret hata üretiyor mu; detay bölümüne verilen vurgu "sütun bulunamadı" uyarısı üretmiyor mu.
//   4. EBYS Bölüm 1 (Gelen Evrak) referans senaryoları (n8n/sinama/ebys_b1a_…, ebys_b1b_…) kabul ölçütlerini sağlıyor mu.
//   5. İstem: "Senaryo isteği hazırla" şablonu dolduruyor, ekran ayrıntısını (detay) modele iletiyor, bağlama sığıyor mu.
//   5b. Seçmeli form: Modül ve Bölüm açılır listeleri katalog.md ile aynı; seçimler Modül, Sistem, Bölüm alanlarına
//      çevriliyor ve "Bölüm ekranları" aynı parçayı seçiyor; üç yolun sayfa bağlantıları doğru.
//   6. Ayarlar ve bağlantılar: senaryo OpenAI uyumlu sunucuya gidiyor, okunuş isteği kapalı, KVKK (LLM) değişmemiş,
//      katalogdaki bölüm adlarında ham kimlik yok.
// Bir sınama başarısız olursa çıkış kodu 1 olur.
const fs = require('fs');
const path = require('path');

(async () => {
const KOK = path.resolve(__dirname, '..');
const oku = yol => fs.readFileSync(path.join(KOK, yol), 'utf8');
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;

const akis = JSON.parse(oku('n8n/avatarli_egitim_videosu_slayt.json'));
const katalogJson = oku('sunucu_verisi/kaynak/ekranlar.json');
const katalog = JSON.parse(katalogJson);
const kataloğaGore = oku('senaryo/katalog.md');
const istemSablonu = oku('senaryo/istem/senaryo_istemi.md');

let hatalar = 0;
const kontrol = (ok, mesaj) => {
  console.log(`${ok ? 'TAMAM ' : 'HATA  '} ${mesaj}`);
  if (!ok) hatalar++;
};

const dugum = ad => {
  const r = akis.nodes.filter(n => n.name === ad);
  if (r.length !== 1) throw new Error(`düğüm bulunamadı: ${ad}`);
  return r[0];
};

// Düğümü, n8n'in çalıştırdığı gibi (async gövde, $ ve $input ile) çalıştırır.
async function calistir(ad, girdi) {
  const kod = dugum(ad).parameters.jsCode;
  const fn = new AsyncFunction('$', '$input', '$runIndex', kod);
  const $ = name => ({
    first: () => ({ json: girdi.dugumler[name] }),
    last: () => ({ json: girdi.dugumler[name] }),
    isExecuted: name in girdi.dugumler,
    all: () => [],
  });
  const $input = { first: () => ({ json: girdi.girdi }) };
  const bagli = { helpers: { getBinaryDataBuffer: async () => Buffer.from(katalogJson, 'utf8') } };
  return fn.call(bagli, $, $input, 0);
}

// 1. Sözdizimi: her kod düğümü derlenebilmeli
{
  const kodlar = akis.nodes.filter(n => n.type === 'n8n-nodes-base.code');
  let sozdizimi = 0;
  for (const n of kodlar) {
    try {
      new AsyncFunction('$', '$input', '$runIndex', n.parameters.jsCode);
    } catch (e) {
      sozdizimi++;
      console.log(`  söz dizimi hatası: ${n.name}: ${e.message}`);
    }
  }
  kontrol(sozdizimi === 0, `${kodlar.length} kod düğümünün sözdizimi geçerli`);
}

// 2. Bölüm numaraları: katalog.md ile n8n'in seçtiği ekran ve parça birebir aynı olmalı
const bolumTablosu = {};   // "sistem|modul" → [{ menu_id, kodlar: ['1a', '1b'] }] (katalog.md sırasıyla)
{
  let anahtar = null;
  for (const satir of kataloğaGore.split(/\r?\n/)) {
    const baslik = satir.match(/^## (\w+) · (.*) \((\d+) ekran\)$/);
    if (baslik) {
      anahtar = `${baslik[1]}|${baslik[2]}`;
      bolumTablosu[anahtar] = [];
      continue;
    }
    const s = satir.match(/^\| (\d+) \| (\d+) \| .* \| ([^|]+) \|$/);
    if (s && anahtar) bolumTablosu[anahtar].push({ menu_id: Number(s[2]), kodlar: s[3].split(' · ').map(x => x.split(':')[0].trim()) });
  }
}
const bolumSec = async (sistem, modul, bolum) => (await calistir('Bölüm ekranları', {
  dugumler: { Ayarlar: { slayt: { sistem, modul, bolum }, senaryo: { ekranSayisi: 1 } } }, girdi: {},
}))[0].json;
const ekranBul = (sistem, menu_id) => katalog.find(e => e.sistem === sistem && e.menu_id === menu_id);
// Bir parçanın beklenen görselleri: liste görüntüsü (varsa) ve fotoğraflar, katalogdaki parça sıralarıyla
const beklenenGorseller = (e, p) => {
  if (!e.fotolar?.length) return [e.gorsel];
  const tum = [...(e.liste_gorseli ? [e.gorsel] : []), ...e.fotolar.map(f => f.gorsel)];
  return e.parcalar[p].map(i => tum[i]);
};
{
  let kontrolEdilen = 0, video = 0;
  const uyusmayan = [];
  const grup = {};
  for (const e of katalog) (grup[`${e.sistem}|${e.modul}`] ||= []).push(e);
  for (const anahtar of Object.keys(grup)) if (!bolumTablosu[anahtar]) uyusmayan.push(`katalog.md'de yok: ${anahtar}`);
  for (const [anahtar, satirlar] of Object.entries(bolumTablosu)) {
    const [sistem, modul] = anahtar.split('|');
    if (!grup[anahtar]) { uyusmayan.push(`katalogda yok: ${anahtar}`); continue; }
    if (grup[anahtar].length !== satirlar.length) uyusmayan.push(`ekran sayısı farklı: ${anahtar}`);
    for (const [i, satir] of satirlar.entries()) {
      kontrolEdilen++;
      for (const [p, kod] of satir.kodlar.entries()) {
        video++;
        const B = await bolumSec(sistem, modul, kod);
        const e = ekranBul(sistem, satir.menu_id);
        const gorseller = B.ekranlar.map(x => x.gorsel);
        if (B.ekranlar[0]?.menu_id !== satir.menu_id || B.bolumSayisi !== satirlar.length || B.bolum !== kod
            || JSON.stringify(gorseller) !== JSON.stringify(beklenenGorseller(e, p)))
          uyusmayan.push(`${anahtar} ${kod}: katalog ${satir.menu_id}, n8n ${B.ekranlar[0]?.menu_id} (${gorseller.length} görsel)`);
      }
      if (satir.kodlar.length > 1) {   // parçalı ekranda yalnız numara yazılırsa parçaları söyleyen hata
        let h = '';
        try { await bolumSec(sistem, modul, String(i + 1)); } catch (x) { h = x.message; }
        if (!h.includes(satir.kodlar.join(', '))) uyusmayan.push(`${anahtar} ${i + 1}: parça kodları hatada yok`);
      }
    }
  }
  kontrol(uyusmayan.length === 0 && kontrolEdilen === katalog.length,
    `${kontrolEdilen} bölüm numarası (${video} video) n8n kodunda katalog.md ile aynı (katalogda ${katalog.length} ekran)`);
  for (const u of uyusmayan.slice(0, 10)) console.log(`  ${u}`);
  const fotolu = katalog.filter(e => e.fotolar?.length);
  kontrol(fotolu.every(e => JSON.stringify(e.parcalar.flat()) === JSON.stringify([...Array((e.liste_gorseli ? 1 : 0) + e.fotolar.length).keys()])),
    `fotoğraflı ${fotolu.length} ekranda her fotoğraf sırayla tam bir kez kullanılıyor (${fotolu.map(e => `${e.menu_id}: ${e.fotolar.length}`).join(', ')})`);
}

// 3. Senaryo denetimi (şablondaki örnek: Giden Evrak 2a)
const ornek = (() => {
  const basla = istemSablonu.indexOf('# Örnek senaryo');
  const acilis = istemSablonu.indexOf('```json', basla);
  const kapanis = istemSablonu.indexOf('```', acilis + 7);
  return JSON.parse(istemSablonu.slice(acilis + 7, kapanis));
})();
const kopya = x => JSON.parse(JSON.stringify(x));
async function denetle(s, B) {
  const cikti = await calistir('Senaryoyu denetle', {
    dugumler: { Ayarlar: { senaryo: { karakterSn: 13 }, avatar: { maksSureSn: 90 } }, 'Bölüm ekranları': B },
    girdi: { choices: [{ message: { content: JSON.stringify(s) } }] },
  });
  return cikti[0].json;
}
const kvkkDisi = sonuc => sonuc.uyarilar.filter(u => !u.includes('KVKK fotoğraf onayında'));
const metniDegistir = (s, gorselSonu, fn) => { const k = kopya(s); const sh = k.sahneler.find(x => x.gorsel?.endsWith(gorselSonu)); sh.metin = fn(sh.metin); return k; };
const B2a = await bolumSec('bilimp', 'EBYS', '2a');
{
  const sonuc = await denetle(ornek, B2a);
  kontrol(sonuc.hatalar.length === 0 && kvkkDisi(sonuc).length === 0,
    `şablon örneği (Giden Evrak 2a, ${B2a.ekranlar.length} görsel) denetimden hatasız ve uyarısız geçiyor (hata: ${sonuc.hatalar.length}, KVKK dışı uyarı: ${kvkkDisi(sonuc).length})`);
  console.log(`  örnek: ${sonuc.senaryo.karakter} karakter, tahmini ${sonuc.senaryo.tahminiSn} sn`);
  for (const x of [...sonuc.hatalar, ...sonuc.uyarilar]) console.log(`  ${x}`);
  const ekr = sonuc.senaryo.sahneler.filter(x => x.tur === 'ekran');
  kontrol(ekr[0].korunan.length === 1 && ekr.slice(1).every(x => !x.korunan.length && !x.sutunAraliklari.length),
    'KVKK: üst bant yalnızca liste görüntüsünde maskeden muaf; fotoğrafların tamamı maskelenebilir');
  kontrol(sonuc.senaryo.dogrulanacaklar.length > 1, 'ekran ayrıntısının doğrulanacakları "Modül sorumlusuna sorulacaklar" listesine ekleniyor');
}
{
  const s = metniDegistir(ornek, '_f02.png', m => m.replace('Gideceği Yer ve İmza Akışı bölümleri', 'İmza Akışı bölümü'));
  const sonuc = await denetle(s, B2a);
  kontrol(sonuc.uyarilar.some(u => u.includes('fotoğraftaki şu bölümler anlatılmadı: Gideceği Yer')),
    'fotoğraftaki anlatılmayan "Gideceği Yer" bölümü uyarı üretiyor');
}
{
  const s = metniDegistir(ornek, 'bilimp_16634.png', m => m.replace(' Şeridin sonunda Ara düğmesi bulunur.', ''));
  s.sahneler[1].vurgular = s.sahneler[1].vurgular.filter(v => v.dugme !== 'Ara');
  const sonuc = await denetle(s, B2a);
  kontrol(sonuc.uyarilar.some(u => u.includes('"Ara" düğmesi anlatılmadı')), 'anlatılmayan "Ara" düğmesi uyarı üretiyor');
}
{
  const s = metniDegistir(ornek, '_f03.png', m => m + ' Tam işlevini modül sorumlusuna soracağız.');
  kontrol((await denetle(s, B2a)).hatalar.some(h => h.includes('meta cümle')), 'konuşmadaki "soracağız" cümlesi hata sayılıyor');
  const s2 = metniDegistir(ornek, '_f03.png', m => m.replace('yer alır.', 'yer alır (sayfa altında).'));
  kontrol((await denetle(s2, B2a)).hatalar.some(h => h.includes('yapay sesin okuyamayacağı')), 'parantez hata sayılıyor');
}
{
  const s = kopya(ornek);
  s.sahneler.find(x => x.gorsel?.endsWith('_f02.png')).vurgular = [{ tetik: 'Detay formunda', sutunlar: ['Gideceği Yer'] }, { tetik: 'İmza Akışı', sutunlar: ['Paraf'] }];
  const sonuc = await denetle(s, B2a);
  kontrol(!sonuc.uyarilar.some(u => u.includes('bulunamadı')), 'fotoğraftaki detay bölümlerine verilen vurgular sessizce atlanıyor ("sütun bulunamadı" uyarısı yok)');
}
{
  const eksik = kopya(ornek); eksik.sahneler = eksik.sahneler.filter(x => !x.gorsel?.endsWith('_f03.png'));
  const ters = kopya(ornek); [ters.sahneler[2], ters.sahneler[3]] = [ters.sahneler[3], ters.sahneler[2]];
  kontrol((await denetle(eksik, B2a)).hatalar.some(h => h.includes('Sahneler eksik')) && (await denetle(ters, B2a)).hatalar.some(h => h.includes('Sahneler eksik')),
    'atlanan ya da sırası değişen fotoğraf hata olarak yakalanıyor');
}
{
  // Fotoğrafı olmayan ekran eski düzende: tek liste sahnesi, düğmeler ve (varsa) ekran ayrıntısı
  const e = katalog.find(x => x.sistem === 'bilimp' && x.modul === 'EBYS' && !x.fotolar && Object.keys(x.dugmeler).length);
  const satir = bolumTablosu['bilimp|EBYS'].findIndex(x => x.menu_id === e.menu_id) + 1;
  const B = await bolumSec('bilimp', 'EBYS', String(satir));
  const s = { sahneler: [ornek.sahneler[0], { ...ornek.sahneler[1], menu_id: e.menu_id, gorsel: e.gorsel }, ornek.sahneler.at(-1)] };
  const sonuc = await denetle(s, B);
  kontrol(B.ekranlar.length === 1 && sonuc.hatalar.length === 0 && !sonuc.uyarilar.some(u => u.includes('düğmesi')),
    `fotoğrafı olmayan ekran (${e.yol}) tek sahneyle denetimden geçiyor`);
  for (const x of sonuc.hatalar) console.log(`  ${x}`);
}

// 4. EBYS Bölüm 1 (Gelen Evrak) referans senaryoları 1a ve 1b: kabul ölçütleri
{
  const e = ekranBul('bilimp', 16637);
  const B1a = await bolumSec('bilimp', 'EBYS', '1a'), B1b = await bolumSec('bilimp', 'EBYS', '1b');
  kontrol(B1a.ekranlar[0].menu_id === 16637 && B1a.parcaSayisi === 2 && B1a.ekranlar.length + B1b.ekranlar.length === 1 + e.fotolar.length,
    `EBYS Bölüm 1 = Gelen Evrak: 1a ve 1b, liste görüntüsü ve ${e.fotolar.length} fotoğrafın hepsi`);
  const s1a = JSON.parse(oku('n8n/sinama/ebys_b1a_gelen_evrak.json')), s1b = JSON.parse(oku('n8n/sinama/ebys_b1b_gelen_evrak.json'));
  const r1a = await denetle(s1a, B1a), r1b = await denetle(s1b, B1b);
  kontrol(r1a.hatalar.length === 0 && r1b.hatalar.length === 0, `Gelen Evrak 1a ve 1b referansları hatasız (hata: ${r1a.hatalar.length + r1b.hatalar.length})`);
  for (const h of [...r1a.hatalar, ...r1b.hatalar]) console.log(`  ${h}`);
  const liste = r1a.senaryo.sahneler.find(x => x.tur === 'ekran');
  const dugmeler = Object.keys(e.dugmeler);
  kontrol(dugmeler.every(ad => liste.metin.includes(ad) && liste.vurgular.filter(v => v.etiket === ad).length === 1),
    `ekrandaki her düğme adıyla anlatılıyor ve birer vurgu alıyor (${dugmeler.join(', ')})`);
  const metin1b = r1b.senaryo.sahneler.map(x => x.metin).join(' ');
  kontrol(['Özel Etiketler', 'İlişkili Evraklar', 'Kayıt Geçmişi', 'İşlemler menüsü'].every(ad => metin1b.includes(ad)),
    'bölüm adları doğru Türkçe adlarla geçiyor (Özel Etiketler, İlişkili Evraklar, Kayıt Geçmişi, İşlemler menüsü)');
  const tumMetin = [r1a, r1b].flatMap(r => r.senaryo.sahneler.map(x => x.metin)).join(' ');
  kontrol(!/soraca[gğ]|tahmin|bilinmiyor|\d/.test(tumMetin), 'konuşmada "soracağız", tahmin cümlesi ya da rakam yok');
  kontrol(![...r1a.uyarilar, ...r1b.uyarilar].some(u => u.includes('bulunamadı')), 'detay bölümleri için "sütun bulunamadı" uyarısı yok');
  kontrol(r1a.senaryo.tahminiSn <= 90 && r1b.senaryo.tahminiSn <= 90,
    `iki video da 90 sn içinde (1a: ${r1a.senaryo.tahminiSn} sn, 1b: ${r1b.senaryo.tahminiSn} sn)`);
  kontrol(metin1b.includes('kaydı kimin oluşturduğunu'), 'düzgün Türkçe ("kaydı kimin oluşturduğunu")');
  kontrol(kvkkDisi(r1a).length === 0 && kvkkDisi(r1b).length === 0 && r1a.uyarilar.length === 1 && r1b.uyarilar.length === 1,
    `uyarı listesinde yalnızca KVKK notu var (1a: ${r1a.uyarilar.length}, 1b: ${r1b.uyarilar.length})`);
  for (const u of [...kvkkDisi(r1a), ...kvkkDisi(r1b)]) console.log(`  uyarı: ${u}`);
  const eksik = metniDegistir(s1b, '_f05.png', () => 'Üç nokta menüsü burada açılır.');
  kontrol((await denetle(eksik, B1b)).uyarilar.some(u => u.includes('"İşlemler" menüsü anlatılmadı')), 'anlatılmayan İşlemler menüsü uyarı üretiyor');
}

// 5. İstem: "Senaryo isteği hazırla" şablonu doldurmalı, detayı ve sahneleri modele iletmeli, bağlama sığmalı
const ayarlar = (() => {
  const kod = dugum('Ayarlar').parameters.jsCode;
  const blok = ad => kod.match(new RegExp(`const ${ad} = \\{\\n[\\s\\S]*?\\n\\};`))[0];
  return { kod, blok, senaryo: new Function(blok('SENARYO').replace('const SENARYO =', 'return') )() };
})();
async function istemHazirla(sistem, modul, bolum, url = 'https://ornek.test/v1/chat/completions') {
  const B = await bolumSec(sistem, modul, bolum);
  const cikti = await calistir('Senaryo isteği hazırla', {
    dugumler: { Ayarlar: { senaryo: { ...ayarlar.senaryo, url } }, 'Bölüm ekranları': B }, girdi: {},
  });
  return cikti[0].json.istek;
}
{
  const istek = await istemHazirla('bilimp', 'EBYS', '1b');
  const icerik = istek.messages[0].content;
  kontrol(!/\{\{[A-Z_]+\}\}/.test(icerik), 'istemde yer tutucu kalmadı ({{...}})');
  kontrol(icerik.includes('"detay"') && icerik.includes('"islemler"') && icerik.includes('Özel Etiketler'),
    'istem, ekran ayrıntısını (detay: bölümler, işlemler) modele iletiyor');
  const gorseller = [...icerik.slice(icerik.indexOf('# Ekran (girdi)')).matchAll(/"gorsel": "([^"]+)"/g)].map(m => m[1]);
  kontrol(icerik.includes('Bölüm 1b') && JSON.stringify(gorseller) === JSON.stringify(beklenenGorseller(ekranBul('bilimp', 16637), 1)),
    `istem doğru parçayı (1b) ve onun ${gorseller.length} fotoğrafını sırayla taşıyor`);
  kontrol(!/"(ornek_ozet|satir)"/.test(icerik), 'istemde kayıt değeri alanı (ornek_ozet, satir) yok');
  kontrol(istek.model === 'qwen3-vl-8b' && istek.stream === true && istek.max_tokens > 0, `istek OpenAI biçiminde (model ${istek.model}, max_tokens ${istek.max_tokens})`);
  // Ayrıntılı ya da fotoğraflı bütün ekranların bütün parçalarında istem bağlama sığmalı
  const sigmayan = [];
  let enUzun = 0, sayi = 0;
  for (const [anahtar, satirlar] of Object.entries(bolumTablosu)) {
    const [sistem, modul] = anahtar.split('|');
    for (const satir of satirlar) {
      const e = ekranBul(sistem, satir.menu_id);
      if (!e.detay && !e.fotolar) continue;
      for (const kod of satir.kodlar) {
        sayi++;
        try { enUzun = Math.max(enUzun, Math.ceil((await istemHazirla(sistem, modul, kod)).messages[0].content.length / 2.5)); }
        catch (h) { sigmayan.push(`${e.yol} ${kod}: ${h.message}`); }
      }
    }
  }
  kontrol(sigmayan.length === 0, `ayrıntılı ekranların ${sayi} videosunun istemi 16384 token bağlama sığıyor (en uzun ~${enUzun} token)`);
  for (const x of sigmayan) console.log(`  ${x}`);
  let bosHata = '';
  try { await istemHazirla('bilimp', 'EBYS', '1a', ''); } catch (h) { bosHata = h.message; }
  kontrol(bosHata.includes('SENARYO.url boş'), 'SENARYO.url boşsa açık bir hatayla duruyor');
  const form = dugum('Dosyaları hazırla').parameters.jsCode;
  kontrol(form.includes('/^[1-9]\\d*[a-z]?$/'), 'Dosyaları hazırla bölüm kodlarını (1, 1a, 1b) kabul ediyor');
  const yukle = JSON.parse(oku('n8n/kaynak_yukle.json')).nodes.find(n => n.name === 'Dosyaları ayır').parameters.jsCode;
  const desen = new RegExp(yukle.match(/else if \(\/(\^\(bilimp\|teracity\)[^/]*)\/\.test/)[1]);
  kontrol(desen.test('bilimp_16637.png') && desen.test('bilimp_16637_f12.png') && !desen.test('bilimp_16637_x.png'),
    'Kaynak yükle akışı fotoğraf dosyalarını (bilimp_16637_f12.png) kabul ediyor');
}

// 5b. Seçmeli form: açılır listeler katalog.md ile aynı, seçimler "Dosyaları hazırla"nın beklediği alanlara çevriliyor
{
  const [{ json: S }] = await calistir('Modül seçenekleri', { dugumler: {}, girdi: {} });
  const uyusmayan = [];
  for (const [anahtar, satirlar] of Object.entries(bolumTablosu)) {
    const [sistem, modul] = anahtar.split('|');
    const m = S.moduller.find(x => x.sistem === sistem && x.modul === modul);
    if (!m || JSON.stringify(m.bolumler.map(b => b.kod)) !== JSON.stringify(satirlar.flatMap(x => x.kodlar))) uyusmayan.push(anahtar);
  }
  const kodlar = S.moduller.flatMap(m => m.bolumler.map(b => b.kod));
  kontrol(!uyusmayan.length && S.moduller.length === Object.keys(bolumTablosu).length
    && S.alanlar[0].fieldOptions.values.length === S.moduller.length,
    `form: ${S.moduller.length} modülün açılır bölüm listesi (${kodlar.length} video) katalog.md ile aynı`);
  for (const u of uyusmayan.slice(0, 10)) console.log(`  ${u}`);
  const desen = /^[1-9]\d*[a-z]?$/;   // Dosyaları hazırla'daki denetim (5. sınama)
  kontrol(kodlar.every(k => desen.test(k)), 'form: listedeki her bölüm kodunu Dosyaları hazırla kabul ediyor');
  const etiketler = S.moduller.flatMap(m => [m.etiket, ...m.bolumler.map(b => `${m.etiket} | ${b.etiket}`)]);
  kontrol(new Set(etiketler).size === etiketler.length, 'form: modül ve bölüm etiketleri benzersiz');

  const ebys = S.moduller.find(m => m.sistem === 'bilimp' && m.modul === 'EBYS');
  const [{ json: B }] = await calistir('Bölüm seçenekleri', { dugumler: { 'Modül seçenekleri': S }, girdi: { 'Modül': ebys.etiket } });
  const secenekler = B.alanlar[0].fieldOptions.values.map(v => v.option);
  const b1b = secenekler.find(o => o.startsWith('1b · '));
  kontrol(b1b === '1b · Gelen Evrak (6 fotoğraf)' && secenekler[0] === '1a · Gelen Evrak (liste + 2 fotoğraf)',
    `form: bölüm seçenekleri okunur (${secenekler[0]} / ${b1b})`);
  const yol = dugum('Form: yeni video').parameters.formFields.values[0].fieldOptions.values.map(v => v.option);
  const bilgi = async sayfalar => (await calistir('Form bilgileri', { dugumler: { 'Modül seçenekleri': S, ...sayfalar }, girdi: {} }))[0].json;
  const F = await bilgi({ 'Form: yeni video': { 'Ne hazırlanacak?': yol[0] }, 'Form: modül': { 'Modül': ebys.etiket },
    'Form: bölüm': { 'Bölüm': b1b }, 'Form: video ayarları': { 'Anlatıcı sesi': "Ayarlar'daki ses", 'Avatar boyutu': 'Büyük (%40)', 'Altyazı ekle': 'Hayır' } });
  const secilen = await bolumSec(F['Sistem'], F['Modül'], F['Bölüm']);
  kontrol(F['Modül'] === 'EBYS' && F['Sistem'] === 'bilimp' && F['Bölüm'] === '1b' && F['Anlatıcı sesi'] === ''
    && F['Avatar boyutu (%)'] === '40' && F['Altyazı ekle'] === 'Hayır' && secilen.ekranlar[0].menu_id === 16637 && secilen.parca === 2,
    'form: EBYS 1b seçimi Modül/Sistem/Bölüm alanlarına çevriliyor ve Bölüm ekranları aynı parçayı seçiyor');
  const K = await bilgi({ 'Form: yeni video': { 'Ne hazırlanacak?': yol[2] }, 'Form: ekran kaydı': { 'Anlatım metni': ' Merhaba. ' },
    'Form: video ayarları': { 'Anlatıcı sesi': 'ece2', 'Başka ses adı': 'benim_sesim', 'Avatar boyutu': 'Orta (%30)' } });
  kontrol(!('Modül' in K) && K['Anlatım metni'] === 'Merhaba.' && K['Anlatıcı sesi'] === 'benim_sesim'
    && K['Avatar boyutu (%)'] === '30' && K['Altyazı ekle'] === 'Evet',
    'form: ekran kaydı yolunda modül alanı yok, "Başka ses adı" listedeki sesin yerine geçiyor');
  const hedef = ad => JSON.stringify((akis.connections[ad]?.main || []).map(o => o.map(x => x.node)));
  const kosul = ad => dugum(ad).parameters.conditions.conditions[0].rightValue;
  kontrol(kosul('Yol: katalogdan mı?') === yol[0] && kosul('Yol: paket mi?') === yol[1]
    && hedef('Yol: katalogdan mı?') === '[["Katalog oku (form)"],["Yol: paket mi?"]]'
    && hedef('Yol: paket mi?') === '[["Form: senaryo paketi"],["Form: ekran kaydı"]]'
    && ['Form: bölüm', 'Form: senaryo paketi', 'Form: ekran kaydı'].every(a => hedef(a) === '[["Form: video ayarları"]]')
    && hedef('Form bilgileri') === '[["Dosyaları hazırla"]]' && dugum('Ayarlar').parameters.jsCode.includes("$('Form bilgileri').first().json"),
    "form: üç yol kendi sayfasına, oradan Video ayarları → Form bilgileri → Dosyaları hazırla; Ayarlar Form bilgileri'ni okuyor");
}

// 5c. Kelime analizi maskesi: katalogdaki fotoğraf kutuları (kvkk) sahneye taşınıyor ve fotoğrafta bulanıklaşıyor
{
  const fotoKutulu = katalog.map(e => ({ ...e, fotolar: (e.fotolar || []).map(f => ({ ...f, kvkk: [[11, 22, 33, 44]] })) }));
  const e = fotoKutulu.find(x => x.sistem === 'bilimp' && x.menu_id === 16637);
  const kod = dugum('Bölüm ekranları').parameters.jsCode;
  const fn = new AsyncFunction('$', '$input', kod);
  const B = (await fn.call({ helpers: { getBinaryDataBuffer: async () => Buffer.from(JSON.stringify(fotoKutulu), 'utf8') } },
    () => ({ first: () => ({ json: { slayt: { sistem: 'bilimp', modul: e.modul, bolum: '1b' }, senaryo: { ekranSayisi: 1 } } }) }), {}))[0].json;
  kontrol(B.ekranlar.length > 0 && B.ekranlar.every(s => JSON.stringify(s.kvkk) === '[[11,22,33,44]]'),
    'kelime analizi: fotoğraf sahnesinin kvkk kutuları Bölüm ekranları çıktısında');
  const [{ json: M }] = await calistir('Foto maskeleme komutları', {
    dugumler: { Ayarlar: { kvkk: { blurSigma: 30 } },
      Senaryo: { sahneler: [{ sira: 0, dosya: 'work/a.png', korunan: [], kvkk: [[11, 22, 33, 44]] }, { sira: 1, dosya: 'work/b.png', korunan: [], kvkk: [] }] } },
    girdi: { durum: 'tamam', frames: [{ k: 0, regions: [], acik: [] }, { k: 1, regions: [], acik: [] }] } });
  const denetim = oku('n8n/kod/senaryo_denetimi.js');
  kontrol(M.istek.args[1].includes('drawbox=x=7:y=18:w=41:h=52') && M.alan === 1 && denetim.includes('kvkkKutulari: e.ana ? [] : (e.kvkk || [])')
    && dugum('Senaryo').parameters.jsCode.includes('kvkk: sh.kvkkKutulari || []'),
    'kelime analizi: kutular senaryodan Foto maskeleme komutlarına geçiyor ve fotoğrafta 4 px payla bulanıklaşıyor');
}

// 6. Ayarlar, bağlantılar ve katalog adları
{
  kontrol(ayarlar.senaryo.ekranSayisi === 1 && ayarlar.senaryo.model === 'qwen3-vl-8b' && ayarlar.senaryo.baglamToken === 16384,
    'Ayarlar > SENARYO: ekranSayisi 1, model qwen3-vl-8b, bağlam 16384');
  kontrol(/\n  llm: false,/.test(ayarlar.blok('OKUNUS')), "Ayarlar > OKUNUS.llm = false (Ollama'ya özgü okunuş isteği kapalı)");
  {
    // n8n ifadesini ({{ ... }}) Ayarlar'daki farklı yazımlarla çalıştırır; hepsi sohbet ucuna gitmeli.
    const ifade = dugum('Senaryo yaz').parameters.url.replace(/^=\{\{([\s\S]*)\}\}$/, '$1');
    const adres = url => new Function('$', `return ${ifade}`)(() => ({ first: () => ({ json: { senaryo: { url } } }) }));
    const kok = 'https://ornek.test:8000';
    const sonuc = ['', '/', '/v1', '/v1/', '/v1/completions', '/v1/chat/completions', '/v1/chat/completions/'].map(s => adres(kok + s));
    kontrol(sonuc.every(x => x === kok + '/v1/chat/completions'),
      '"Senaryo yaz" her yazımda (kök, /v1, /v1/completions) /v1/chat/completions ucuna gidiyor');
  }
  const yedek = JSON.parse(oku('n8n/yedek/avatarli_egitim_videosu_slayt_onceki.json'));
  const yedekAyar = yedek.nodes.find(n => n.name === 'Ayarlar').parameters.jsCode;
  const llmSatirlari = k => k.match(/const KVKK = \{\n[\s\S]*?\n\};/)[0].match(/\n  (saglayici|llmUrl|llmModel):[^\n]*/g);
  kontrol(JSON.stringify(llmSatirlari(yedekAyar)) === JSON.stringify(llmSatirlari(ayarlar.kod)) && llmSatirlari(ayarlar.kod).length === 3,
    'Ayarlar > KVKK: LLM satırları (saglayici, llmUrl, llmModel) yedekteki ile aynı');
  {
    // Ayarlar düğümünü çalıştırır: Ollama kapalı; KVKK'nın sunucu yolu ve LLM ön kontrolü senaryo sunucusuna gitmeli.
    const kod = ayarlar.kod.replace(/const SENARYO = \{\n  url: '[^'\n]*',/, "const SENARYO = {\n  url: 'https://ornek.test:8000/v1',");
    const fn = new AsyncFunction('$', '$input', kod);
    const sonuc = (await fn(() => ({ first: () => ({ json: {} }) }),
      { first: () => ({ json: { kayit: 'k.mp4', avatar: 'a.png', ses: 's.wav', slayt: { kaynak: 'modul' } } }) }))[0].json;
    kontrol(sonuc.senaryo.url === 'https://ornek.test:8000/v1/chat/completions' && sonuc.kvkk.url === sonuc.senaryo.url
      && sonuc.kvkk.model === 'qwen3-vl-8b' && sonuc.kvkk.saglayici === 'llm' && !/11434|qwen3-vl:30b|Ollama'ya gider/.test(ayarlar.kod),
      "Ollama kalmadı: KVKK'nın sunucu yolu ve LLM ön kontrolü senaryo sunucusuna (qwen3-vl-8b) gidiyor; KVKK sağlayıcısı LLM");
    {
      // Devre dışı ya da hiçbir yere bağlı olmayan düğüm kalmamalı (n8n/gereksizleri_temizle.py)
      const bagli = new Set(Object.values(akis.connections).flatMap(v => (v.main || []).flat().map(x => x.node)));
      const gereksiz = akis.nodes.filter(n => !n.type.endsWith('stickyNote') && (n.disabled
        || (!bagli.has(n.name) && !n.type.endsWith('Trigger')) || !(akis.connections[n.name]?.main || []).flat().length
          && !n.type.endsWith('.form'))).map(n => n.name);
      kontrol(!gereksiz.length, `devre dışı ya da bağlantısız düğüm yok${gereksiz.length ? ': ' + gereksiz.join(', ') : ''}`);
      kontrol(dugum('Maskeleri uygula') && JSON.stringify(akis.connections['Maskeleri uygula'].main) === JSON.stringify(akis.connections['Foto maskeleme tamam'].main)
        && akis.connections['Maskeleri uygula'].main[0][0].node === 'KVKK insan kontrolü',
        'iki maskeleme yolu da doğrudan KVKK insan kontrolüne gidiyor');
    }
    const mesaj = dugum('API kontrollerini tamamla').parameters.jsCode;
    kontrol(!mesaj.includes('ollama list') && mesaj.includes('SENARYO.url'), 'ön kontrol hata mesajı Ollama yerine senaryo sunucusunu gösteriyor');
  }
  {
    // KVKK maskeleme: Gelen Evrak detay fotoğrafı gibi bir form. LLM yanıtı elle kurulur (kutular 1280x720 piksel).
    // Eski davranışta form etiketleri de sütun sayılıp KVKK.tablo = 'tumu' ile hepsi bulanıklaşıyor, fotoğrafın tamamı
    // (alttaki tablo başlıkları dahil) kapanıyordu.
    const kosu = async (ad, $map, girdiler) => {
      const fn = new AsyncFunction('$', '$input', '$runIndex', dugum(ad).parameters.jsCode);
      const $ = n => ({ first: () => ({ json: Array.isArray($map[n]) ? $map[n][0] : $map[n] }), all: () => [].concat($map[n]).map(json => ({ json })) });
      return fn.call({}, $, { first: () => ({ json: girdiler[0] }), all: () => girdiler.map(json => ({ json })) }, 0);
    };
    const kutu = (x0, y0, x1, y1) => [x0, y0, x1, y1];
    const sutun = (header, b, bottom, kisisel) => ({ header, bbox: b, bottom, kisisel });
    const yanit = veri => ({ type: 'message', stop_reason: 'end_turn', content: [{ type: 'text', text: JSON.stringify(veri) }] });
    const form = {
      regions: [{ category: 'person_name', bbox: kutu(20, 455, 170, 470) }, { category: 'person_name', bbox: kutu(20, 480, 170, 495) }],
      columns: [
        sutun('Tarih', kutu(5, 20, 60, 35), 700, true), sutun('Evrak Sahibi', kutu(5, 60, 80, 75), 700, true),
        sutun('Açıklama', kutu(5, 370, 70, 385), 700, true),
        sutun('Belge Türü', kutu(490, 20, 560, 35), 120, false), sutun('Belge Adı', kutu(570, 20, 640, 35), 120, false),
        sutun('Kimden', kutu(10, 430, 180, 445), 500, true), sutun('Kime', kutu(190, 430, 360, 445), 500, true),
        sutun('Başlangıç Tarihi', kutu(370, 430, 460, 445), 500, false), sutun('Durumu', kutu(470, 430, 600, 445), 500, false),
      ],
      // İçi dolu kutular: Tarih, Evrak Sahibi, Geliş Şekli (açılır liste). Alt Birim (y 100) boş olduğu için yok.
      fields: [{ bbox: kutu(110, 20, 270, 35) }, { bbox: kutu(110, 60, 270, 75) }, { bbox: kutu(110, 140, 270, 155) }],
    };
    const liste = { regions: [{ category: 'person_name', bbox: kutu(300, 200, 400, 215) }],
      columns: [sutun('No', kutu(50, 100, 150, 115), 700, false), sutun('Konu', kutu(160, 100, 290, 115), 700, false),
        sutun('Evrak Sahibi', kutu(300, 100, 450, 115), 700, true)] };
    // Liste fotoğrafı (Gelen Evrak açılış, sayfa 2, süzgeç): model bütün sütunlara "kisisel: true" diyor.
    const listeFoto = { regions: [{ category: 'person_name', bbox: kutu(60, 60, 110, 120) }],
      columns: [['Kayıt No', 5, 55], ['Kayıt Persone', 60, 110], ['Evrak Sahibi', 115, 200], ['T.C.Kimlik/', 205, 250],
        ['Konu', 600, 680], ['Dağıtım Yeri/Tipi', 900, 980], ['Durum', 1000, 1060]]
        .map(([ad, x0, x1]) => sutun(ad, kutu(x0, 40, x1, 52), 300, true)) };   // tablonun altını kısa veriyor
    const sahneler = [
      { sira: 1, dosya: 'kaynak/ekran/a.png', korunan: [[0, 0, 1600, 120]], sutunAraliklari: [] },
      { sira: 2, dosya: 'kaynak/ekran/a_f01.png', korunan: [], sutunAraliklari: [] },
      { sira: 3, dosya: 'kaynak/ekran/a_f02.png', korunan: [], sutunAraliklari: [] },
    ];
    const ayar = { slayt: true, slayt_ayar: { genislik: 1600, yukseklik: 900 },
      kvkk: { saglayici: 'llm', payPx: 10, tablo: 'tumu', blurSigma: 30 } };
    const istekler = sahneler.map((_, k) => ({ k, t: k, boyut: [1280, 720] }));
    const durum = (await kosu('KVKK durumu', { Ayarlar: ayar, 'KVKK isteklerini hazırla': istekler, Senaryo: { sahneler } },
      [yanit(liste), yanit(form), yanit(listeFoto)]))[0].json;
    const komut = await kosu('Foto maskeleme komutları', { Ayarlar: ayar, Senaryo: { sahneler } }, [durum]);
    const alanlar = komut.map(c => [...c.json.istek.args[1].matchAll(/drawbox=x=(\d+):y=(\d+):w=(\d+):h=(\d+)/g)].map(m => m.slice(1).map(Number)));
    // LLM pikseli (1280x720) → fotoğraf pikseli (1600x900)
    const kapali = (k, px, py) => alanlar[k].some(([x, y, w, h]) => px * 1.25 >= x && px * 1.25 <= x + w && py * 1.25 >= y && py * 1.25 <= y + h);
    const f = 1;
    kontrol(alanlar[f].every(([, , w, h]) => w * h < 0.25 * 1600 * 900),
      `KVKK: detay fotoğrafı tümüyle bulanıklaşmıyor (${alanlar[f].length} alan, en büyüğü kare alanının %${Math.round(Math.max(...alanlar[f].map(([, , w, h]) => w * h)) / 14400)})`);
    kontrol([90, 270, 410, 530].every(x => kapali(f, x, 462) && kapali(f, x, 487) && kapali(f, x, 650)),
      'KVKK: fotoğraftaki tablonun verisi olan bütün sütunları (Kimden, Kime, Başlangıç Tarihi, Durumu) bulanık');
    kontrol(![90, 270, 410, 530].some(x => kapali(f, x, 437)) && !kapali(f, 525, 28),
      'KVKK: fotoğraftaki tablo başlıkları (Kayıt Geçmişi, Ekler) açık');
    kontrol(kapali(f, 525, 80), 'KVKK: Ekler tablosunun hücreleri bulanık');
    kontrol(kapali(f, 200, 28) && kapali(f, 200, 68) && kapali(f, 200, 147),
      'KVKK: formun içi dolu kutuları (metin, açılır liste) bulanık');
    kontrol(!kapali(f, 30, 28) && !kapali(f, 30, 68) && !kapali(f, 30, 147) && !kapali(f, 200, 105) && !kapali(f, 30, 377),
      'KVKK: form etiketleri ve boş kutular açık');
    kontrol(alanlar[0].length === 1 && kapali(0, 100, 300) && kapali(0, 225, 300) && kapali(0, 375, 300) && !kapali(0, 225, 50),
      "KVKK: liste görüntüsü eskisi gibi (KVKK.tablo = 'tumu': üst bant dışında bütün sütunlar bulanık)");
    kontrol([30, 85, 160, 228, 400, 640, 940, 1030].every(x => kapali(2, x, 200) && kapali(2, x, 650)),
      'KVKK: liste fotoğrafında verisi olan bütün sütunlar sayfa sonuna kadar bulanık (model tablonun altını kısa verse de)');
    kontrol(![30, 85, 160, 228, 640, 940, 1030].some(x => kapali(2, x, 46)), 'KVKK: liste fotoğrafında sütun başlıkları açık');
    kontrol([1150, 1270].every(x => kapali(2, x, 200) && kapali(2, x, 650)),
      'KVKK: liste fotoğrafında modelin yazmadığı kenar sütunları (Tamamlanma gibi) da bulanık');
    const istem = dugum('KVKK isteklerini hazırla').parameters.jsCode;
    kontrol(istem.includes('sütun DEĞİLDİR') && istem.includes('"fields"') && istem.includes('uygulama ekranı (form, liste) belge değildir'),
      'KVKK istemi form etiketlerini sütun saymıyor, dolu kutuları "fields" ile istiyor, ekranın tamamını tek kutuda istemiyor');
  }
  const ayni = ad => JSON.stringify(yedek.nodes.find(n => n.name === ad)) === JSON.stringify(dugum(ad));
  const korunan = ["KVKK LLM'e gönder", 'LLM test isteği hazırla', 'KVKK: LLM mi?', 'TTS isteği hazırla',
    'Avatar isteği hazırla', 'Altyazı komutu', 'Senaryo onayı', 'Senaryo', 'Görselleri hazırla', 'Maskeleme komutu'];
  kontrol(korunan.every(ayni), `değişmemesi gereken düğümler aynı (${korunan.join(', ')})`);
  kontrol(JSON.stringify(yedek.connections) === JSON.stringify(akis.connections)
    && JSON.stringify(yedek.nodes.map(n => [n.name, n.credentials])) === JSON.stringify(akis.nodes.map(n => [n.name, n.credentials])),
    'düğüm adları, bağlantılar ve kimlik bilgisi eşlemeleri yedekteki ile aynı');
  const adlar = katalog.flatMap(e => (e.detay?.bolumler || []).map(b => b.ad));
  const ham = adlar.filter(ad => /_|^tab\b|^[a-z]/i.test(ad) && !/^[A-ZÇĞİÖŞÜ0-9]/.test(ad) || /_|^Tab /.test(ad));
  kontrol(adlar.length > 0 && ham.length === 0, `katalogdaki ${adlar.length} bölüm adında ham kimlik yok`);
  for (const x of ham.slice(0, 10)) console.log(`  ham ad: ${x}`);
}

console.log(hatalar === 0 ? '\nBütün sınamalar geçti.' : `\n${hatalar} sınama başarısız.`);
process.exit(hatalar === 0 ? 0 : 1);
})();
