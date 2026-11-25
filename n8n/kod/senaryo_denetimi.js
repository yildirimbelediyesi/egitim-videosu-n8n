function senaryoyuDenetle(ham, ekranlar, ayar) {
  // n8n/kod/senaryo_denetimi.js — "Senaryoyu denetle" ve "Senaryo kararı" düğümlerine n8n/tek_ekran_ayarla.py gömer.
  // ekranlar: bu videonun sahneleri sırasıyla ("Bölüm ekranları" çıktısı); her biri ekranın katalog bilgisi ve
  // sahnenin görseli (liste görüntüsü ya da cagri/ fotoğrafı) ile o görselin gösterdiği bölümler.
  const hatalar = [], uyarilar = [];
  let s = ham;
  if (typeof s === 'string') {
    let t = s.replace(/<think>[\s\S]*?<\/think>/gi, '').trim();
    const f = t.match(/```(?:json)?\s*([\s\S]*?)\s*```/i);
    if (f) t = f[1];
    const b = t.indexOf('{'), e = t.lastIndexOf('}');
    if (b < 0 || e <= b) return { hatalar: ['Yanıtta JSON yok.'], uyarilar, senaryo: null };
    try { s = JSON.parse(t.slice(b, e + 1)); } catch { return { hatalar: ['JSON okunamadı (söz dizimi hatası).'], uyarilar, senaryo: null }; }
  }
  const sahneler = Array.isArray(s?.sahneler) ? s.sahneler : [];
  if (sahneler.length < 3) hatalar.push('Senaryoda en az giriş kartı, bir ekran sahnesi ve kapanış kartı olmalı.');
  if (sahneler[0]?.tur !== 'kart' || sahneler.at(-1)?.tur !== 'kart') hatalar.push('İlk ve son sahne kart olmalı.');
  // Her görsel sırasıyla bir sahne olmalı; sahne görseli girdiden aynen kopyalanır.
  const ad = g => String(g ?? '').split('/').pop();
  const beklenen = ekranlar.map(e => ad(e.gorsel));
  const ekranSahneleri = sahneler.filter(x => x?.tur === 'ekran');
  const gelen = ekranSahneleri.map(x => ad(x.gorsel));
  if (JSON.stringify(gelen) !== JSON.stringify(beklenen) || ekranSahneleri.some(x => Number(x.menu_id) !== ekranlar[0]?.menu_id))
    hatalar.push(`Sahneler eksik ya da sırası farklı: her görsel sırasıyla bir sahne olmalı. Beklenen: ${beklenen.join(', ')}; gelen: ${gelen.join(', ') || 'yok'}.`);
  const gorseleGore = new Map(ekranlar.map(e => [ad(e.gorsel), e]));
  const esit = (p, q) => { const n = x => String(x).replace(/[İIı]/g, 'i').toLowerCase().trim(); return n(p) === n(q); };
  // Türkçe harfleri sadeleştirir, noktalamayı boşluğa çevirir: "Kayıt Geçmişi'nde" → "kayit gecmisi nde".
  const norm = x => ' ' + String(x).replace(/İ/g, 'i').replace(/I/g, 'ı').toLocaleLowerCase('tr').replace(/ç/g, 'c').replace(/ğ/g, 'g')
    .replace(/ı/g, 'i').replace(/ö/g, 'o').replace(/ş/g, 's').replace(/ü/g, 'u').replace(/[^a-z0-9]+/g, ' ').trim() + ' ';
  const geciyor = (metin, ad) => norm(metin).includes(norm(ad).trimEnd());   // sözcük başından eşleşir, ek alabilir
  const tamGeciyor = (metin, ad) => norm(metin).includes(norm(ad));         // tam sözcük ("Ara" ≠ "aradığınız")
  // Konuşmaya girmemesi gerekenler: doğrulanmamış bilgi ya da meta cümle, ve yapay sesin bozuk okuduğu işaretler.
  const META = /soraca[gğ][iı]z|sorulaca[kğ]|sorumlusuna|bilinmiyor|bilmiyoruz|tam i[sş]levi|emin de[gğ]il|tahmin|muhtemelen|do[gğ]rulanma(d[iı]|m[iı][sş])/i;
  const ISARET = /[()\[\]{}<>\/\\|*#_"“”!…]|\.\.|(^|[\s,;])(vb|vs|ör|vd|bkz)\./i;
  const LISTE_ADLARI = new Set(['Liste', 'Konu süzgeci', 'Süzgeç']);   // liste fotoğrafları; adı söylenmesi gerekmez
  // Standart liste ekranında üst bant (düğmeler, ekran adı, sütun başlıkları) kişisel veri taşımaz; KVKK
  // maskesi buraya uygulanmaz. Bant, Yeni düğmesinden başlık satırının altına kadardır (paketle.py: 15 → 108 px).
  // Yalnız liste görüntüsünde geçerlidir; fotoğrafların üst bandı maskelenebilir.
  const ustBant = e => { const y = e.ana && e.dugmeler?.Yeni; if (!y) return []; return [[0, 0, 1600, Math.round(y[1] + 93 * y[3] / 27)]]; };
  let toplam = 0;
  const temiz = sahneler.map((sh, i) => {
    const metin = String(sh?.metin ?? '').trim();
    if (!metin) hatalar.push(`Sahne ${i}: metin boş.`);
    toplam += metin.length;
    const meta = metin.match(new RegExp('[^.?]*(' + META.source + ')[^.?]*[.?]?', 'i'));
    if (meta) hatalar.push(`Sahne ${i}: konuşmada doğrulanmamış bilgi ya da meta cümle var ("${meta[0].trim()}"). Bu bilgi yalnızca dogrulanacaklar listesine yazılmalı.`);
    const isaret = metin.match(ISARET);
    if (isaret) hatalar.push(`Sahne ${i}: yapay sesin okuyamayacağı işaret ya da kısaltma var ("${isaret[0]}"). Parantez, eğik çizgi, tırnak, ünlem, üç nokta ve kısaltma kullanılmamalı.`);
    if (metin && !/[.?]$/.test(metin)) hatalar.push(`Sahne ${i}: metin yarım bitiyor; son cümle nokta ya da soru işaretiyle bitmeli.`);
    if (sh?.tur === 'kart')
      return { sira: i, tur: 'kart', kart: { ust: String(sh.kart?.ust ?? '').trim(), alt: String(sh.kart?.alt ?? '').trim() }, metin, vurgular: [] };
    const e = gorseleGore.get(ad(sh?.gorsel));
    if (!e) { hatalar.push(`Sahne ${i}: tanınmayan görsel (${sh?.gorsel}).`); return null; }
    const d = e.detay || null;
    // Ekranda görünmeyen adlar: detay bölümleri ve alanları, İşlemler menüsü, yazma düğmeleri. Bunlara vurgu verilmez;
    // model yine de verirse sessizce atlanır (her biri için "sütun bulunamadı" uyarısı üretilmez).
    const gorunmeyen = new Set([...(d?.bolumler || []).flatMap(b => [b.ad, ...(b.alanlar || [])]), ...(d?.islemler || []),
      ...(d?.yazma_dugmeleri || []), ...(e.bolumler || []).flatMap(b => [b.ad, ...(b.alanlar || [])])].map(x => norm(x)));
    const vurgular = [], yokSutun = [], yokDugme = [];
    for (const v of Array.isArray(sh.vurgular) ? sh.vurgular : []) {
      const tetik = String(v?.tetik ?? '');
      if (!tetik || !metin.includes(tetik)) { uyarilar.push(`Sahne ${i}: "${tetik}" metinde geçmiyor; vurgu atlandı.`); continue; }
      let kutular = [], etiket;
      if (v.dugme) {
        const k = e.dugmeler?.[v.dugme];
        if (!k) { if (!gorunmeyen.has(norm(v.dugme)) && e.ana) yokDugme.push(v.dugme); continue; }
        kutular = [k]; etiket = v.dugme;
      } else if (Array.isArray(v.sutunlar) && v.sutunlar.length) {
        const bul = v.sutunlar.map(ad => Object.entries(e.sutun_kutulari || {}).find(([x]) => esit(x, ad))?.[1]);
        if (bul.some(k => !k)) {
          if (e.ana) yokSutun.push(...v.sutunlar.filter((ad, j) => !bul[j] && !gorunmeyen.has(norm(ad))));
          continue;
        }
        bul.sort((p, q) => p[0] - q[0]);
        for (const k of bul) {   // yan yana sütunlar tek kutuda birleşir
          const son = kutular.at(-1);
          if (son && k[0] - (son[0] + son[2]) < 20) son[2] = k[0] + k[2] - son[0]; else kutular.push([...k]);
        }
        etiket = v.sutunlar.join(' · ');
      } else { uyarilar.push(`Sahne ${i}: vurguda sütun ya da düğme yok; atlandı.`); continue; }
      vurgular.push({ tetik, kutular, etiket });
    }
    if (yokSutun.length) uyarilar.push(`Sahne ${i}: şu sütunlar ekran görüntüsünde bulunamadı, vurguları atlandı: ${[...new Set(yokSutun)].join(', ')}.`);
    if (yokDugme.length) uyarilar.push(`Sahne ${i}: şu düğmeler bu ekranda yok, vurguları atlandı: ${[...new Set(yokDugme)].join(', ')}.`);
    vurgular.sort((p, q) => metin.indexOf(p.tetik) - metin.indexOf(q.tetik));
    // Görünen her düğme adıyla anlatılmalı ve bir vurgu almalı; düğmeler soldan sağa sırayla anlatılmalı.
    const dugmeSirasi = Object.entries(e.dugmeler || {}).sort((p, q) => p[1][0] - q[1][0]).map(([ad]) => ad);
    for (const ad of dugmeSirasi) {
      if (!tamGeciyor(metin, ad)) uyarilar.push(`Sahne ${i}: "${ad}" düğmesi anlatılmadı.`);
      else if (!vurgular.some(v => v.etiket === ad)) uyarilar.push(`Sahne ${i}: "${ad}" düğmesinin vurgusu yok.`);
    }
    const anlatilan = dugmeSirasi.filter(ad => vurgular.some(v => v.etiket === ad));
    const okunan = vurgular.filter(v => dugmeSirasi.includes(v.etiket)).map(v => v.etiket);
    if (JSON.stringify(anlatilan) !== JSON.stringify(okunan))
      uyarilar.push(`Sahne ${i}: düğmeler soldan sağa sırayla anlatılmadı (beklenen sıra: ${dugmeSirasi.join(', ')}).`);
    if (!e.fotoluEkran) {
      // Fotoğrafı olmayan ekran: tek sahnede ekran ayrıntısının önemli bölümleri ve İşlemler menüsü anılmalı.
      const eksikBolum = (d?.bolumler || []).filter(b => b.onemli && !geciyor(metin, b.ad)).map(b => b.ad);
      if (eksikBolum.length) uyarilar.push(`Sahne ${i}: şu bölümler (ekran ayrıntısı) anlatılmadı: ${eksikBolum.join(', ')}.`);
      if (d?.islemler?.length && !/ islemler menu/.test(norm(metin))) uyarilar.push(`Sahne ${i}: "İşlemler" menüsü anlatılmadı.`);
    } else if (!e.ana) {
      // Fotoğraf sahnesi: fotoğrafın gösterdiği her bölüm o sahnede anılmalı.
      const eksik = (e.bolumler || []).filter(b => !LISTE_ADLARI.has(b.ad) && b.ad !== 'İşlemler' && !geciyor(metin, b.ad)).map(b => b.ad);
      if (eksik.length) uyarilar.push(`Sahne ${i}: fotoğraftaki şu bölümler anlatılmadı: ${eksik.join(', ')}.`);
      if ((e.bolumler || []).some(b => b.ad === 'İşlemler') && !/ islemler menu/.test(norm(metin)))
        uyarilar.push(`Sahne ${i}: "İşlemler" menüsü anlatılmadı.`);
    }
    const etiket = (e.bolumler || []).map(b => b.ad).join(', ') || 'Liste';
    return { sira: i, tur: 'ekran', menu_id: e.menu_id, yol: `${e.yol} · ${etiket}`, gorsel: e.gorsel, metin, vurgular, korunan: ustBant(e),
      // Başlık konumları yalnız liste görüntüsünde bilinir (sutun_araliklari); fotoğraflarda boş kalır.
      sutunAraliklari: e.ana ? (e.sutun_araliklari || Object.values(e.sutun_kutulari || {}).map(k => [k[0], k[0] + k[2]])) : [],
      kvkkKutulari: e.ana ? [] : (e.kvkk || []) };   // kelime analiziyle bulunan değer alanları (senaryo/kvkk_ocr.py)
  }).filter(Boolean);
  const ekran = ekranlar[0];
  if (ekran && (ekran.kayit || ekranlar.some(x => !x.ana)))
    uyarilar.push(`${ekran.yol}: ekran görüntülerinde ${ekran.kayit ? ekran.kayit + ' ' : 'gerçek '}kayıt görünüyor; KVKK fotoğraf onayında her fotoğrafa dikkatle bakın.`);
  const tahmin = toplam / ayar.karakterSn + 0.4 * temiz.length;
  if (tahmin > ayar.maksSureSn)
    hatalar.push(`Metin çok uzun: ${toplam} karakter, tahmini ${tahmin.toFixed(0)} sn (sınır ${ayar.maksSureSn} sn). Kısaltılmalı.`);
  // Modül sorumlusuna sorulacaklar: modelin yazdıkları ve ekran ayrıntısının doğrulanacakları (tekrarsız).
  const dogrulanacaklar = [...new Set([...(Array.isArray(s?.dogrulanacaklar) ? s.dogrulanacaklar.map(String) : []),
    ...(ekran?.detay?.dogrulanacaklar || [])])];
  return { hatalar, uyarilar, senaryo: { baslik: String(s?.baslik ?? ''), sahneler: temiz, dogrulanacaklar,
    karakter: toplam, tahminiSn: Math.round(tahmin) } };
}
