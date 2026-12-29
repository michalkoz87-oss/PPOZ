// Liczby w zapisie polskim: „2 000”, „1,5”, „1.234,5”.
export function liczba(v) {
  if (typeof v === 'number') return Number.isFinite(v) ? v : null;
  if (v == null || typeof v === 'boolean') return null;
  let t = String(v).replace(/[\s\u00a0\u202f]/g, '');
  if (!t) return null;
  if (t.includes(',')) {
    if (t.indexOf(',') !== t.lastIndexOf(',')) return null;
    t = t.replace(/\./g, '').replace(',', '.');
  }
  return /^-?\d+(\.\d+)?$/.test(t) ? Number(t) : null;
}

export function fmt(v, miejsca = 3) {
  if (v == null || !Number.isFinite(v)) return '–';
  const [c, u = ''] = Math.abs(v).toFixed(miejsca).split('.');
  const ulamek = u.replace(/0+$/, '');
  const calk = c.replace(/\B(?=(\d{3})+(?!\d))/g, '\u00a0');
  const zero = Number(c) === 0 && !ulamek;
  return (v < 0 && !zero ? '-' : '') + calk + (ulamek ? ',' + ulamek : '');
}

// true / false / null (nie ustalono)
export const takNie = v => (v === true || v === 'tak' ? true : v === false || v === 'nie' ? false : null);

// Sumy w tysięcznych, żeby 0,1 + 0,2 dawało 0,3.
export const suma = xs => Math.round(xs.reduce((a, b) => a + b, 0) * 1e6) / 1e6;
