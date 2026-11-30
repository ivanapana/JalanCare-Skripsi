"""Presentation helpers: stored timestamps and narratives stay in their original format."""
from datetime import datetime, timezone, timedelta
import re

MONTHS = 'Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember'.split()
WITA = timezone(timedelta(hours=8))
def local_date(value, full=False):
    try:
        d = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        if len(str(value)) > 10:
            d = (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(WITA)
        return f'{d.day:02d} {MONTHS[d.month-1]} {d.year}, {d:%H.%M} WITA' if full else d.strftime('%d-%m-%Y')
    except (ValueError,TypeError):
        return '—'
def monthly(groups):
    years={}
    for key,count in sorted(groups.items()):
        try: d=datetime.strptime(key,'%Y-%m')
        except (TypeError,ValueError): continue
        years.setdefault(d.year,[]).append((MONTHS[d.month-1],count))
    return years
def sections(text):
    text=str(text or '')
    pieces=re.split(r'(?mi)^\s*[1-6]\.\s+(IDENTITAS LAPORAN|HASIL DETEKSI MODEL|DESKRIPSI|DATA PEMERIKSAAN LAPANGAN|TINDAK LANJUT|VALIDASI)\s*$',text)
    chunks={k.upper():v.strip() for k,v in zip(pieces[1::2],pieces[2::2])}
    return chunks.get('DESKRIPSI','' if chunks else text.strip()),chunks.get('TINDAK LANJUT','')
def edit_description(original,new):
    match=re.search(r'(?ims)(^3\. DESKRIPSI\s*\n)(.*?)(\n\s*4\. DATA PEMERIKSAAN LAPANGAN\s*$)',original)
    return original[:match.start(2)]+new+original[match.end(2):] if match else new
