// Sunucudaki katalogdan (/data/kaynak/ekranlar.json) modülün ekranlarını seçer. Sıralama ve
// bölümlere ayırma senaryo/istem_hazirla.py ve senaryo/katalog_uret.py ile aynıdır: kullanım sıklığı,
// tanım ekranları sona. Her bölüm tek ekrandır (Ayarlar > SENARYO.ekranSayisi = 1).
// Ekranın fotoğrafları varsa (cagri/<sistem>/<menu_id>/foto) her fotoğraf bir sahnedir; 90 sn'ye sığmayan ekran
// katalogdaki "parcalar" ile sıralı parçalara bölünür: Bölüm 1a, 1b... Tek parçalı ekranda "1" yeterlidir.
// Kaynak: n8n/kod/bolum_ekranlari.js (n8n/tek_ekran_ayarla.py gömer).
const a = $('Ayarlar').first().json;
const istek = a.slayt;
const katalog = JSON.parse((await this.helpers.getBinaryDataBuffer(0, 'data')).toString('utf8'));
const kucuk = s => String(s).toLocaleLowerCase('tr').trim();
const sistemde = katalog.filter(e => e.sistem === istek.sistem);
const ekranlar = sistemde.filter(e => kucuk(e.modul) === kucuk(istek.modul));
if (!ekranlar.length) {
  const moduller = [...new Set(sistemde.map(e => e.modul))].sort((p, q) => p.localeCompare(q, 'tr'));
  throw new Error(`"${istek.modul}" modülü bulunamadı (${istek.sistem}). Modüller: ${moduller.join(', ')}`);
}
const kar = (p, q) => (p < q ? -1 : p > q ? 1 : 0);
ekranlar.sort((p, q) => (q.adet - p.adet) || (p.yol.includes('Tanım') - q.yol.includes('Tanım')) || kar(p.yol, q.yol));
const n = a.senaryo.ekranSayisi;
const bolumler = [];
for (let i = 0; i < ekranlar.length; i += n) bolumler.push(ekranlar.slice(i, i + n));
const modul = ekranlar[0].modul;
const harf = i => String.fromCharCode(97 + i);
const ekranAdi = e => e.yol.split(' > ').at(-1).trim();
// Ekranın sahneleri: liste görüntüsü (düğme ve sütun konumları bilinir) ve fotoğraflar; parçalar sahne sıralarıdır.
const sahnelerOf = e => [
  ...(e.fotolar?.length && !e.liste_gorseli ? [] : [{ gorsel: e.gorsel, ana: true, bolumler: [], gorunum: [] }]),
  ...(e.fotolar || []).map(f => ({ ...f, ana: false })),
];
const parcalarOf = e => (e.fotolar?.length ? e.parcalar : [[0]]);
const kodlar = (b, e) => { const p = parcalarOf(e); return p.length > 1 ? p.map((_, i) => `${b}${harf(i)}`) : [String(b)]; };
const liste = () => bolumler.map((x, i) => `${kodlar(i + 1, x[0]).join(', ')} = ${x.map(e => e.yol.split(' > ').slice(1).join(' > ')).join(' · ')}`).join('; ');
const m = String(istek.bolum ?? '').trim().toLocaleLowerCase('tr').match(/^(\d+)([a-z]?)$/);
if (!m) throw new Error(`Bölüm "${istek.bolum}" anlaşılmadı; 1, 2 ya da parçalı ekranlarda 1a, 1b gibi yazın. Bölümler: ${liste()}`);
const b = Number(m[1]);
if (b < 1 || b > bolumler.length) throw new Error(`"${modul}" modülünde ${bolumler.length} bölüm var; 1 ile ${bolumler.length} arasında bir bölüm seçin. Bölümler: ${liste()}`);
const secilen = bolumler[b - 1];
const ekran = secilen[0];
const parcalar = parcalarOf(ekran);
if (parcalar.length > 1 && !m[2])
  throw new Error(`"${ekranAdi(ekran)}" ekranı ${parcalar.length} videoya bölündü; Bölüm alanına ${kodlar(b, ekran).join(', ')} yazın (her biri ayrı video).`);
const p = m[2] ? m[2].charCodeAt(0) - 97 : 0;
if (p >= parcalar.length) throw new Error(`"${ekranAdi(ekran)}" ekranında ${parcalar.length} parça var: ${kodlar(b, ekran).join(', ')}.`);
const bolumKodu = parcalar.length > 1 ? `${b}${harf(p)}` : String(b);
const tum = sahnelerOf(ekran);
// Denetim için sahneler: ekranın katalog bilgisi + sahnenin görseli (düğme ve sütun konumları yalnız liste görüntüsünde)
const sahneler = parcalar[p].map(i => ({ ...ekran, gorsel: tum[i].gorsel, ana: tum[i].ana, bolumler: tum[i].bolumler,
  gorunum: tum[i].gorunum, kvkk: tum[i].ana ? [] : (tum[i].kvkk || []), dugmeler: tum[i].ana ? ekran.dugmeler : {}, sutun_kutulari: tum[i].ana ? ekran.sutun_kutulari : {},
  sutun_araliklari: tum[i].ana ? ekran.sutun_araliklari : [], fotoluEkran: Boolean(ekran.fotolar?.length),
  fotolar: undefined, parcalar: undefined }));
let sonrakiKural;
if (p + 1 < parcalar.length)
  sonrakiKural = `\`kart.ust\` "Sıradaki bölüm", \`kart.alt\` "Bölüm ${b}${harf(p + 1)} · ${ekranAdi(ekran)}". Metin, aynı ekranın anlatımının bir sonraki videoda süreceğini söylesin.`;
else if (b < bolumler.length)
  sonrakiKural = `\`kart.ust\` "Sıradaki bölüm", \`kart.alt\` şu ekranın adı: "${ekranAdi(bolumler[b][0])}". Metin bir sonraki bölüme geçileceğini söylesin.`;
else sonrakiKural = `Bu modülün son bölümü. \`kart.ust\` "${modul}", \`kart.alt\` "Eğitim tamamlandı". Metin kısa bir kapanış cümlesi olsun.`;
// Ekran ayrıntısı modele kısaltılarak gider (bağlam 16 bin token): önemli bölümlerin en çok altı alanı,
// açılır listelerin en çok dört seçeneği. Tali bölümler yalnız adıyla gider.
const detayOzeti = d => d && ({
  durum: d.durum, acilis_notu: d.acilis_notu,
  bolumler: (d.bolumler || []).map(x => ({ ad: x.ad, tur: x.tur, onemli: x.onemli, alanlar: x.onemli ? (x.alanlar || []).slice(0, 6) : [] })),
  acilir_liste: Object.fromEntries(Object.entries(d.acilir_liste || {}).map(([k, v]) => [k, v.slice(0, 4)])),
  islemler: d.islemler || [], yazma_dugmeleri: d.yazma_dugmeleri || [], dogrulanacaklar: d.dogrulanacaklar || [],
});
const anaVar = sahneler.some(s => s.ana);
const istemGirdisi = [{ menu_id: ekran.menu_id, yol: ekran.yol, amac: ekran.amac, kim_kullanir: ekran.kim_kullanir,
  degisiklik_islemleri: ekran.degisiklik_islemleri, sutunlar: anaVar ? ekran.sutunlar : [],
  dugmeler: anaVar ? Object.entries(ekran.dugmeler || {}).sort((x, y) => x[1][0] - y[1][0]).map(([ad]) => ad) : [],   // soldan sağa
  kullanma: ekran.kullanma, ...(ekran.detay ? { detay: detayOzeti(ekran.detay) } : {}),
  parca: { bu: p + 1, toplam: parcalar.length },
  sahneler: sahneler.map((s, i) => ({ sira: i + 1, gorsel: s.gorsel, liste_ekrani: s.ana,
    bolumler: s.bolumler.map(x => ({ ad: x.ad, tur: x.tur, alanlar: (x.alanlar || []).slice(0, 6) })), gorunum: s.gorunum })) }];
return [{ json: { modul, bolum: bolumKodu, bolumSayisi: bolumler.length, parca: p + 1, parcaSayisi: parcalar.length,
  sistem: istek.sistem, ekranlar: sahneler, istemGirdisi, sonrakiKural } }];
