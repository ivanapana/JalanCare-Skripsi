"""Single-use email challenges. SQLite is shared by workers on this host."""
import hashlib, hmac, os, secrets, smtplib, sqlite3, ssl, time
from email.message import EmailMessage

def digest(key, *parts):
    return hmac.new(key, '\0'.join(parts).encode(), hashlib.sha256).hexdigest()

def issue(path, key, email, purpose, browser, uid='', deliver=None):
    now = int(time.time())
    ident = digest(key, purpose, email)
    code = f'{secrets.randbelow(1000000):06d}'
    with sqlite3.connect(path) as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS codes (id TEXT PRIMARY KEY, sent INTEGER, mac TEXT, tries INTEGER, uid TEXT)')
        db.execute('DELETE FROM codes WHERE sent<=?', (now-600,))
        row = db.execute('SELECT sent FROM codes WHERE id=?',(ident,)).fetchone()
        if row and now-row[0]<60:
            return row[0]+60
        mac = digest(key, ident, browser, code)
        db.execute('INSERT OR REPLACE INTO codes VALUES(?,?,?,5,?)',(ident, now, mac, uid))
    if deliver:
        try:
            deliver(email, purpose, code)
        except Exception:
            with sqlite3.connect(path) as db:
                db.execute('DELETE FROM codes WHERE id=? AND mac=?',(ident,mac))
            raise
    return now+60

def consume(path, key, email, purpose, browser, code):
    ident = digest(key, purpose, email)
    with sqlite3.connect(path) as db:
        db.execute('BEGIN IMMEDIATE')
        exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='codes'").fetchone()
        row = db.execute('SELECT sent, mac, tries, uid FROM codes WHERE id=?',(ident,)).fetchone() if exists else None
        if not row or row[0]+600<=time.time():
            raise ValueError('Masa berlaku kode telah berakhir. Silakan kirim ulang kode verifikasi.')
        if row[2]<=0:
            raise ValueError('Batas percobaan tercapai. Minta kode baru setelah waktu tunggu selesai.')
        if row:
            if hmac.compare_digest(row[1], digest(key, ident, browser, code)):
                db.execute('DELETE FROM codes WHERE id=?',(ident,))
                return row[3]
            db.execute('UPDATE codes SET tries=tries-1 WHERE id=?',(ident,))
    raise ValueError('Kode verifikasi tidak sesuai. Periksa kembali enam angka dari email.')

def send_code(email, purpose, code):
    msg = EmailMessage()
    label = 'pendaftaran akun' if purpose=='register' else 'reset kata sandi'
    msg['Subject'] = 'JalanCare: kode ' + label
    msg['From'] = os.environ['SMTP_FROM']
    msg['To'] = email
    msg.set_content(f'Kode {label} JalanCare Anda: {code}\nBerlaku 10 menit. Jangan bagikan kode ini. Jika Anda tidak meminta kode, abaikan email ini.')
    with smtplib.SMTP(os.environ['SMTP_HOST'], int(os.getenv('SMTP_PORT','587')), timeout=12) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(os.environ['SMTP_USER'], os.environ['SMTP_PASSWORD'])
        smtp.send_message(msg)
