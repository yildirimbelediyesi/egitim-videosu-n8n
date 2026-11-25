# Güvenlik ve kişisel veriler

## Bildirim

Güvenlik açığı, repoya yanlışlıkla eklenmiş bir anahtar ya da kişisel veri fark ederseniz **herkese açık issue açmayın**. Depo sahibine doğrudan yazın; GitHub'da **Security → Report a vulnerability** açıksa onu kullanın.

## Repoda olmaması gerekenler

| Tür | Örnek | Nerede durmalı? |
|---|---|---|
| Anahtar, token, şifre | Header Auth değerleri | n8n Credentials |
| Sunucu adresleri | `SENARYO_URL`, KVKK tarama servisi | `.env` ve n8n'deki Ayarlar düğümü |
| n8n kimlikleri | `credentials.id`, `meta.instanceId`, canlı form `webhookId` | Repoya girmeden `n8n/yayin_icin_temizle.py` siler |
| Kurum verisi | Ekran görüntüleri, `ekranlar.json`, `katalog.md`, senaryo paketleri | Yalnızca sunucuda (`/data/kaynak`) |
| Kişisel veri | Ad-soyad, T.C. kimlik no, telefon, e-posta, adres, IBAN, plaka | Hiçbir dosyada |

## Bir gizli bilgi yüklendiyse

1. Anahtarı hemen geçersiz kılın ve yenisini oluşturun; commit'i silmek tek başına yetmez.
2. Bilgiyi geçmişten temizleyin (`git filter-repo` ya da BFG) ve zorla gönderin.
3. Kişisel veri söz konusuysa kurumunuzun KVKK sorumlusuna haber verin.
