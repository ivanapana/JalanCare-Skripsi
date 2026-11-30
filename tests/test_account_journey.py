from test_workflow import setup, token

def test_register_and_reset(setup, monkeypatch):
    app, store=setup
    client=app.test_client()
    sent=[]
    monkeypatch.setattr('auth_flow.send_code',lambda email,purpose,code: sent.append((purpose,code)))
    email='warga-test@example.org'
    def post(path,**fields):
        return client.post(path,data=dict(csrf=token(client,path),**fields),follow_redirects=True)
    assert b'Kode verifikasi' in post('/register',username='Warga_07',email=email,password='Awal12345',confirm_password='Awal12345').data
    assert not any(u['email']==email for u in store.users())
    post('/account/verify',action='resend')
    assert len(sent)==1
    assert b'Akun berhasil didaftarkan' in post('/account/verify',otp=sent[0][1]).data
    post('/forgot-password',email=email)
    assert sent[-1][0]=='reset'
    assert b'Buat kata sandi baru' in post('/account/verify',otp=sent[-1][1]).data
    assert b'Kata sandi berhasil diperbarui' in post('/account/new-password',password='Baru12345',confirm_password='Baru12345').data
    assert client.get('/account/new-password').status_code==302
