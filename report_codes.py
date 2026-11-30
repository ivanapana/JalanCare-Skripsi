import re
import sqlite3
from contextlib import closing

REGIONS = (
    ('MINUT', 'minahasa utara|airmadidi|aermadidi'),
    ('MINSEL', 'minahasa selatan'), ('MITRA','minahasa tenggara'),
    ('BOLMUT','bolaang mongondow utara'), ('BOLSEL','bolaang mongondow selatan'),
    ('BOLTIM','bolaang mongondow timur'), ('BOLMONG','bolaang mongondow'),
    ('SITARO','sitaro|siau tagulandang biaro'), ('SANG','sangihe'),
    ('TLD','talaud'), ('MDO','manado'), ('BTG','bitung'), ('TMH','tomohon'),
    ('KTG','kotamobagu'), ('MIN','minahasa|tondano|urongo'),
)

def prefix(row):
    for field in ('kabupaten','daerah','alamatLokasi','namaJalan'):
        value = str(row.get(field) or '').casefold()
        for code, aliases in REGIONS:
            if re.search(r'\b(?:' + aliases + r')\b', value):
                return code
    return 'SLT'

def assign(path, rows):
    if not rows:
        return rows
    with closing(sqlite3.connect(path, timeout=15)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS report_codes (rid TEXT PRIMARY KEY, prefix TEXT, n INTEGER, UNIQUE(prefix,n))')
        known = {rid:(p,n) for rid,p,n in db.execute('SELECT rid,prefix,n FROM report_codes')}
        for row in sorted(rows, key=lambda r:(str(r.get('timestamp') or ''),r['idLaporan'])):
            rid = row['idLaporan']
            if rid not in known:
                p = prefix(row)
                n = db.execute('SELECT COALESCE(MAX(n),0)+1 FROM report_codes WHERE prefix=?',(p,)).fetchone()[0]
                db.execute('INSERT INTO report_codes VALUES (?,?,?)',(rid,p,n))
                known[rid] = p,n
            p,n = known[rid]
            row['kodeLaporan'] = f'{p}-{n:03d}'
    return rows
