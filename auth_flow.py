import base64, hashlib, json, re, secrets, sqlite3, time
from cryptography.fernet import Fernet
from flask import abort, flash, redirect, render_template, request, session, url_for
from account_codes import issue, consume, send_code

def install_auth(app, private, backend, service, lookup, limit):
    dbpath = private / 'email_codes.sqlite3'
    key = str(app.secret_key).encode()
    cipher = Fernet(base64.urlsafe_b64encode(hashlib.sha256(b'pending-auth:'+key).digest()))
    def db():
        con = sqlite3.connect(dbpath)
        con.execute('CREATE TABLE IF NOT EXISTS pending (token TEXT PRIMARY KEY, expires INTEGER, payload BLOB)')
        con.execute('DELETE FROM pending WHERE expires<=?', (int(time.time()),))
        return con

    def load():
        with db() as con:
            row = con.execute('SELECT payload FROM pending WHERE token=?',(session.get('auth_ticket',''),)).fetchone()
        return json.loads(cipher.decrypt(row[0])) if row else {}

    def store(data):
        token = secrets.token_urlsafe(32)
        with db() as con:
            con.execute('DELETE FROM pending WHERE token=?',(session.get('auth_ticket',''),))
            con.execute('INSERT INTO pending VALUES (?,?,?)',(token,int(time.time())+900,cipher.encrypt(json.dumps(data).encode())))
        session['auth_ticket']=token

    def finish():
        with db() as con:
            changed=con.execute('DELETE FROM pending WHERE token=?',(session.pop('auth_ticket',''),)).rowcount
        if not changed:
            raise ValueError('Sesi berakhir. Mulai kembali.')

    def deliver(d):
        d['until']=issue(dbpath,key,d['email'],d['purpose'],d['browser'],d.get('uid',''),
                         send_code if d['purpose']=='register' or d.get('uid') else None)

    def start(purpose):
        if request.method=='POST':
            try:
                limit()
                email=request.form.get('email','').strip().lower()
                if len(email)>254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):
                    raise ValueError('Masukkan alamat email yang valid.')
                d=dict(email=email,purpose=purpose,browser=session.setdefault('challenge_browser',secrets.token_urlsafe(32)),stage='verify')
                if purpose=='register':
                    name=request.form.get('username','').strip()
                    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9._]{2,29}',name):
                        raise ValueError('Username harus diawali huruf dan berisi 3–30 huruf, angka, titik, atau garis bawah.')
                    if name.lower() in {'admin','administrator','petugas','jalancare'} or any(str(u.get('nama','')).casefold()==name.casefold() for u in backend.users()):
                        raise ValueError('Pilih username lain.')
                    if lookup(email): raise ValueError('Alamat email sudah digunakan. Silakan masuk.')
                    d.update(name=name,password=checked_password())
                else:
                    d['uid']=lookup(email)
                deliver(d);store(d)
                return redirect(url_for('verify_account'))
            except ValueError as exc: flash(str(exc),'error')
            except Exception: flash('Permintaan belum berhasil. Periksa layanan email dan coba lagi.','error')
        return page(purpose)

    def checked_password():
        pw=request.form.get('password','')
        if not 8<=len(pw)<=128 or pw!=request.form.get('confirm_password'):
            raise ValueError('Gunakan 8–128 karakter dan isi konfirmasi dengan kata sandi yang sama.')
        return pw

    def page(step,d=None):
        d=d or {}
        email=d.get('email','')
        masked=email[:1]+'•••@'+email.split('@')[-1] if email else ''
        return render_template('account_step.html',step=step,masked=masked,remaining=max(0,int(d.get('until',0)-int(time.time()))),purpose=d.get('purpose'))

    app.add_url_rule('/register','register',lambda:start('register'),methods=['GET','POST'])
    app.add_url_rule('/forgot-password','forgot_password',lambda:start('reset'),methods=['GET','POST'])

    @app.route('/account/verify',methods=['GET','POST'])
    def verify_account():
        d=load()
        if d.get('stage')!='verify':
            flash('Mulai kembali untuk memperoleh kode verifikasi.','error')
            return redirect(url_for('login'))
        if request.method=='POST':
            try:
                limit()
                if request.form.get('action')=='resend':
                    if d['until']>time.time(): raise ValueError('Tunggu hingga hitung mundur selesai.')
                    deliver(d);store(d)
                    flash('Permintaan kode baru diproses. Periksa kotak masuk dan spam.','success')
                    return redirect(url_for('verify_account'))
                uid=consume(dbpath,key,d['email'],d['purpose'],d['browser'],request.form.get('otp',''))
                if d['purpose']=='register':
                    if any(str(u.get('nama','')).casefold()==d['name'].casefold() for u in backend.users()): raise ValueError('Username sudah digunakan. Ulangi pendaftaran.')
                    if app.config['MODE']=='firebase':
                        backend.create_user(d['email'],d['password'],d['name'],'warga',email_verified=True)
                    else: service.registrasiAkun(d['email'],d['password'],d['name'])
                    finish();return page('registered')
                if not uid or lookup(d['email'])!=uid: raise ValueError('Permintaan tidak berlaku.')
                d.update(stage='new',uid=uid);store(d)
                return redirect(url_for('new_password'))
            except ValueError as exc: flash(str(exc),'error')
            except Exception: flash('Verifikasi belum selesai. Coba lagi atau minta kode baru.','error')
        return page('verify',d)

    @app.route('/account/new-password',methods=['GET','POST'])
    def new_password():
        d=load()
        if d.get('stage')!='new': return redirect(url_for('forgot_password'))
        if request.method=='POST':
            try:
                pw=checked_password()
                if lookup(d['email'])!=d['uid']: raise ValueError('Permintaan tidak berlaku.')
                finish()
                if app.config['MODE']=='demo': backend.change_user(d['uid'],{},pw)
                else:
                    backend.auth.update_user(d['uid'],password=pw,app=backend.app)
                    backend.auth.revoke_refresh_tokens(d['uid'],app=backend.app)
                return page('changed')
            except ValueError as exc: flash(str(exc),'error')
            except Exception: flash('Perubahan belum berhasil. Mulai kembali pemulihan akun.','error')
        return page('new',d)
