"""Bounded, all-or-nothing CSV import for dated price/return series."""
import csv, io, math, datetime, base64, binascii
from .core import InputError

def import_series(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= 750000: raise InputError('CSV: 1 a 750000 bytes')
    if raw.startswith((b'\xff\xfe',b'\xfe\xff')): enc='utf-16'
    else:
        try: raw.decode('utf-8-sig'); enc='utf-8-sig'
        except UnicodeDecodeError: enc='cp1252'
    try: data=raw.decode(enc)
    except UnicodeError as e: raise InputError('Codificação inválida') from e
    if '\x00' in data: raise InputError('CSV contém NUL')
    try: dialect=csv.Sniffer().sniff(data[:8192], delimiters=',;\t|')
    except csv.Error: raise InputError('Separador não identificado')
    reader=csv.reader(io.StringIO(data,newline=''),dialect,strict=True)
    errors=[]; rows=[]; seen=set(); previous=None; total=0
    try:
        headers=[x.strip().lower() for x in next(reader,[])]
        aliases={'data':'date','preco':'price','preço':'price','retorno':'return','close':'price'}
        headers=[aliases.get(x,x) for x in headers]
        if len(headers)!=len(set(headers)) or set(headers) not in ({'date','price'},{'date','return'}): raise InputError('Colunas exigidas: date,price OU date,return; sem duplicatas')
        kind='price' if 'price' in headers else 'return'; di=headers.index('date'); vi=headers.index(kind)
        for row in reader:
            if not row or not any(x.strip() for x in row): continue
            total+=1
            if total>20000: raise InputError('CSV excede 20000 linhas')
            try:
                if len(row)!=2: raise ValueError('Número de colunas inválido')
                date=datetime.date.fromisoformat(row[di].strip()).isoformat()
                value=row[vi].strip()
                if dialect.delimiter!=',' and ',' in value:
                    if '.' in value: raise ValueError('Separador decimal ambíguo')
                    value=value.replace(',','.')
                v=float(value)
                if not math.isfinite(v) or (kind=='price' and not 0<v<=1e12) or (kind=='return' and not -1<v<=10): raise ValueError('Valor fora do domínio')
                if date in seen or (previous is not None and date<=previous): raise ValueError('Data duplicada ou fora de ordem')
                seen.add(date); previous=date; rows.append((date,v))
            except (ValueError,OverflowError) as e:
                if len(errors)<100: errors.append({'line':reader.line_num,'error':str(e)})
    except csv.Error as e: raise InputError(f'CSV malformado na linha {reader.line_num}: {e}')
    result={'encoding':enc,'delimiter':dialect.delimiter,'kind':kind,'rows':total,'invalid_rows':total-len(rows),'errors':errors}
    if errors: return dict(result,status='invalid')
    returns=[v for _,v in rows] if kind=='return' else [b[1]/a[1]-1 for a,b in zip(rows,rows[1:])]
    if len(returns)<5 or any(not -1<v<=10 for v in returns): raise InputError('Série exige ao menos 5 retornos válidos')
    return dict(result,status='ok',dates=[x[0] for x in (rows if kind=='return' else rows[1:])],returns=returns)

def decode_import(value):
    if not isinstance(value,str) or len(value)>1000000: raise InputError('CSV base64 inválido')
    try: raw=base64.b64decode(value,validate=True)
    except (binascii.Error,ValueError) as e: raise InputError('CSV base64 inválido') from e
    return import_series(raw)
