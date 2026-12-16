"""Local channel-plan editor. Never writes to the radio."""
import csv
from decimal import Decimal, InvalidOperation
FIELDS = ('Canal','Nome','RX_MHz','TX_MHz','CTCSS_TX','CTCSS_RX','Modo')

def normalize(row):
    try:
        n = int(row['Canal'])
        if not 1 <= n <= 1000:
            raise ValueError('Canal deve estar entre 1 e 1000')
        name = str(row['Nome']).strip()
        if not name or len(name) > 32:
            raise ValueError('Nome deve ter de 1 a 32 caracteres')
        values = []
        for key in ('RX_MHz','TX_MHz'):
            raw = str(row.get(key, '')).strip().replace(',', '.')
            if key == 'TX_MHz' and not raw:
                values.append(''); continue
            f = Decimal(raw)
            if not f.is_finite() or not 0 < f <= 1000:
                raise ValueError('Frequência inválida')
            if f != f.quantize(Decimal('0.00001')):
                raise ValueError('Use até cinco casas decimais')
            values.append(f'{f:.5f}')
        tones = []
        for key in ('CTCSS_TX','CTCSS_RX'):
            raw = str(row.get(key, '')).strip().replace(',', '.')
            if raw:
                t = Decimal(raw)
                if not t.is_finite() or not 67 <= t <= 254.1:
                    raise ValueError('CTCSS fora do intervalo de edição')
                raw = str(t)
            tones.append(raw)
        mode = str(row.get('Modo','NFM')).strip().upper()
        if mode not in ('FM','NFM','AM'):
            raise ValueError('Modo inválido')
        return dict(zip(FIELDS, (str(n),name,*values,*tones,mode)))
    except (KeyError, InvalidOperation) as exc:
        raise ValueError('Campos de canal inválidos') from exc

def validate(rows):
    clean = [normalize(row) for row in rows]
    if len({r['Canal'] for r in clean}) != len(clean):
        raise ValueError('Canais duplicados')
    return sorted(clean, key=lambda r:int(r['Canal']))

def load(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        if not set(FIELDS).issubset(reader.fieldnames or []):
            raise ValueError('Cabeçalho CSV incompatível; use o exemplo do projeto')
        return validate(reader)

def save(path, rows):
    rows = validate(rows)
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader(); writer.writerows(rows)
