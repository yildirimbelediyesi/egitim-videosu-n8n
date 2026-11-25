// İstem, senaryo/istem/senaryo_istemi.md şablonundan kurulur (n8n/tek_ekran_ayarla.py buraya gömer).
// İstek OpenAI uyumlu sunucuya gider (Ayarlar > SENARYO.url, /v1/chat/completions).
// Kaynak: n8n/kod/senaryo_istegi.js.
const a = $('Ayarlar').first().json;
const B = $('Bölüm ekranları').first().json;
const SABLON = "__SABLON__";
if (!String(a.senaryo.url || '').trim())
  throw new Error('Ayarlar > SENARYO.url boş. OpenAI uyumlu senaryo sunucusunun adresini yazın (…/v1/chat/completions).');
const koy = (s, k, v) => s.split(k).join(v);
let istem = SABLON;
for (const [k, v] of [['{{MODUL}}', B.modul], ['{{BOLUM}}', String(B.bolum)], ['{{SISTEM}}', B.sistem],
                      ['{{SONRAKI_KURAL}}', B.sonrakiKural], ['{{EKRANLAR}}', JSON.stringify(B.istemGirdisi, null, 1)]])
  istem = koy(istem, k, v);
// Yeniden yazdırılıyorsa önceki taslak ve geri bildirim (denetim uyarıları ve kullanıcının notu) eklenir.
if ($('Senaryo kararı').isExecuted) {
  const k = $('Senaryo kararı').last().json;
  istem += '\n\n# Düzeltme isteği\nÖnceki taslağın sorunları ve geri bildirim aşağıda. Kurallara uyarak senaryoyu baştan yaz; '
    + 'anlatılmadığı söylenen her düğmeyi ve bölümü ekle.\n' + k.geriBildirim
    + '\n\nÖnceki taslak:\n```json\n' + JSON.stringify(k.oncekiTaslak) + '\n```';
}
// Bağlam sınırı: istem + yanıt modelin bağlamına (baglamToken) sığmalı. Türkçe metin ve JSON için
// token başına yaklaşık 2,5 karakter varsayılır; yanıt sınırı kalan yere göre küçültülür.
const girdiToken = Math.ceil(istem.length / 2.5);
const kalan = (a.senaryo.baglamToken || 16384) - girdiToken - 256;
if (kalan < 1500)
  throw new Error(`İstem modelin bağlamına sığmıyor: yaklaşık ${girdiToken} token, bağlam ${a.senaryo.baglamToken || 16384}. `
    + 'Ekran ayrıntısı çok uzun; senaryoyu elle yazıp paket olarak yükleyin.');
return [{ json: { istek: { model: a.senaryo.model, messages: [{ role: 'user', content: istem }],
  max_tokens: Math.min(a.senaryo.maksToken, kalan), temperature: a.senaryo.sicaklik ?? 0.3, stream: true } } }];
