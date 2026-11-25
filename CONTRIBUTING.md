# Katkı rehberi

## Değişiklik akışı

1. `main` dalından yeni bir dal açın: `git checkout -b ozellik/kisa-ad`
2. Akışı n8n'de değiştirip indirin ve [README](README.md#akışta-değişiklik-yapmak) içindeki betikleri sırayla çalıştırın.
3. Kod düğümlerini doğrudan n8n'de değil, `n8n/kod/` altındaki dosyalarda düzenleyin; `tek_ekran_ayarla.py` onları akışa gömer.
4. Kendi verinizle sınayın: `node n8n/dogrula_akis.js`
5. Değişiklik isteği (pull request) açın ve şablondaki kontrol listesini doldurun.

## Yüklemeden önce kontrol

- [ ] `python n8n/yayin_icin_temizle.py` her akış için çalıştırıldı ve hata vermedi.
- [ ] `git status` çıktısında `.env`, ekran görüntüsü, `ekranlar.json`, `katalog.md`, `.paket.json` ya da `n8n/yedek/` yok.
- [ ] Örnek veriler sahte; gerçek ad, T.C. kimlik no, telefon, e-posta, adres, IBAN ya da plaka içermiyor.

## Yazım kuralları

- Dosya, değişken ve düğüm adları Türkçe ve ASCII'dir (`bolum_ekranlari.js`, `yayin_icin_temizle.py`).
- Akışı değiştiren betikler `kaynak hedef` biçiminde iki argüman alır, tekrar çalıştırılabilir ve hedefi önce `n8n/yedek/` altına kopyalar.
- Commit mesajları kısa ve Türkçe: `Altyazı satır sınırı 2'ye indirildi`.
