// Formun Modül ve Bölüm açılır listelerini sunucudaki katalogdan (/data/kaynak/ekranlar.json) hazırlar.
// Bölüm numaraları ve parçalar bolum_ekranlari.js ile aynı kurala göre verilir: kullanım sıklığı, tanım ekranları
// sona, her bölüm tek ekran (Ayarlar > SENARYO.ekranSayisi = 1); fotoğraflı ekran "parcalar" ile 1a, 1b... olur.
// Seçilen etiket "Form bilgileri" adımında yeniden modül adına ve bölüm koduna çevrilir.
// Kaynak: n8n/kod/form_secenekleri.js (n8n/form_secmeli_yap.py gömer).
const katalog = JSON.parse((await this.helpers.getBinaryDataBuffer(0, 'data')).toString('utf8'));
const kar = (p, q) => (p < q ? -1 : p > q ? 1 : 0);
const harf = i => String.fromCharCode(97 + i);
const sahnelerOf = e => [
  ...(e.fotolar?.length && !e.liste_gorseli ? [] : [{ ana: true }]),
  ...(e.fotolar || []).map(() => ({ ana: false })),
];
const parcalarOf = e => (e.fotolar?.length ? e.parcalar : [[0]]);
const ekranAdi = e => e.yol.split(' > ').slice(1).join(' > ') || e.yol;
// Parçanın içeriği: "liste + 2 fotoğraf", "6 fotoğraf"
const icerik = (tum, parca) => {
  const liste = parca.some(i => tum[i].ana);
  const foto = parca.filter(i => !tum[i].ana).length;
  return [liste ? 'liste' : '', foto ? `${foto} fotoğraf` : ''].filter(Boolean).join(' + ');
};

const gruplar = new Map();
for (const e of katalog) {
  const anahtar = `${e.sistem}\u0000${e.modul}`;
  if (!gruplar.has(anahtar)) gruplar.set(anahtar, []);
  gruplar.get(anahtar).push(e);
}
const moduller = [...gruplar.values()].map(ekranlar => {
  ekranlar.sort((p, q) => (q.adet - p.adet) || (p.yol.includes('Tanım') - q.yol.includes('Tanım')) || kar(p.yol, q.yol));
  const { sistem, modul } = ekranlar[0];
  const bolumler = ekranlar.flatMap((e, i) => {
    const parcalar = parcalarOf(e);
    if (parcalar.length < 2) return [{ kod: String(i + 1), etiket: `${i + 1} · ${ekranAdi(e)}` }];
    const tum = sahnelerOf(e);
    return parcalar.map((p, j) => ({ kod: `${i + 1}${harf(j)}`, etiket: `${i + 1}${harf(j)} · ${ekranAdi(e)} (${icerik(tum, p)})` }));
  });
  return { etiket: `${modul} · ${sistem} (${ekranlar.length} ekran)`, sistem, modul, bolumler };
});
moduller.sort((p, q) => kar(p.sistem, q.sistem) || p.modul.localeCompare(q.modul, 'tr'));

const alanlar = [{ fieldLabel: 'Modül', fieldType: 'dropdown', requiredField: true,
  fieldOptions: { values: moduller.map(m => ({ option: m.etiket })) } }];
return [{ json: { alanlar, moduller } }];
