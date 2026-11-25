// "Form: modül" sayfasında seçilen modülün bölümlerini "Form: bölüm" sayfasına açılır liste olarak verir.
// Kaynak: n8n/kod/form_bolumleri.js (n8n/form_secmeli_yap.py gömer).
const { moduller } = $('Modül seçenekleri').first().json;
const secilen = String($input.first().json['Modül'] ?? '');
const m = moduller.find(x => x.etiket === secilen);
if (!m) throw new Error(`Modül seçimi anlaşılmadı: "${secilen}". Formu yeniden açın.`);
const alanlar = [{ fieldLabel: 'Bölüm', fieldType: 'dropdown', requiredField: true,
  fieldOptions: { values: m.bolumler.map(b => ({ option: b.etiket })) } }];
return [{ json: { baslik: `${m.modul} · ${m.sistem}`, bolumSayisi: m.bolumler.length, alanlar } }];
