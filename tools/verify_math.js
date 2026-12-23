// Usage: node tools/verify_math.js <grade>   Re-solves every printed problem and compares with the printed answer key.
const { chromium } = require('playwright');
const grade = process.argv[2];
const g = (a, b) => b ? g(b, a % b) : a;
const frac = (n, d) => { if (n === 0) return '0'; const k = g(n, d); n /= k; d /= k; const w = Math.floor(n / d), r = n % d; return r ? (w ? `${w} ${r}/${d}` : `${r}/${d}`) : `${w}`; };
const dp = s => (s.split('.')[1] || '').length;
const scaled = (s, p) => Math.round(parseFloat(s) * 10 ** p);
function solve(a, op, b) {
  const p = Math.max(dp(a), dp(b));
  if (op === '+' || op === '−') { const r = op === '+' ? scaled(a, p) + scaled(b, p) : scaled(a, p) - scaled(b, p); return p ? (r / 10 ** p).toFixed(p) : `${r}`; }
  if (op === '×') { const pa = dp(a), pb = dp(b); const r = scaled(a, pa) * scaled(b, pb); const q = pa + pb; return q ? (r / 10 ** q).toFixed(q) : `${r}`; }
  if (op === '÷') { const x = +a, y = +b, q = Math.floor(x / y), r = x % y; return r ? `${q} R${r}` : `${q}`; }
}
(async () => {
  const br = await chromium.launch(); const pg = await br.newPage();
  await pg.goto(`file:///home/user/Math/math/workbook.html?grade=${grade}`);
  const d = await pg.evaluate(() => {
    const out = [];
    document.querySelectorAll('section.page').forEach(sec => {
      const t = sec.querySelector('h2')?.textContent; const items = [];
      sec.querySelectorAll('.prob').forEach(e => items.push({k:'v', a:e.querySelector('.a').textContent, op:e.querySelector('.op').textContent, b:e.querySelector('.bv').textContent}));
      sec.querySelectorAll('.drill .q').forEach(e => items.push({k:'h', txt:e.textContent, box: !!e.querySelector('.mbox')}));
      sec.querySelectorAll('.ld').forEach(e => items.push({k:'ld', a:e.querySelector('.dvnd').textContent, b:e.querySelector('.dvsr').textContent}));
      sec.querySelectorAll('.frp').forEach(e => { const f = [...e.querySelectorAll('.fr')].map(x => [+x.querySelector('.nu').textContent, +x.querySelector('.de').textContent]); items.push({k:'fr', f, op:e.querySelector('.op').textContent}); });
      sec.querySelectorAll('.wp .txt').forEach(e => items.push({k:'wp', txt:e.firstChild.textContent}));
      if (items.length) out.push({t, items});
    });
    const keys = {};
    document.querySelectorAll('.key .blk').forEach(b => keys[b.querySelector('h4').textContent] = [...b.querySelectorAll('.grid span')].map(s => s.childNodes[1].textContent));
    return {out, keys};
  });
  let checked = 0, errors = 0;
  for (const s of d.out) {
    const key = d.keys[s.t]; if (!key) { console.log('MISSING KEY:', s.t); errors++; continue; }
    if (key.length !== s.items.length) { console.log('COUNT MISMATCH:', s.t, key.length, s.items.length); errors++; }
    s.items.forEach((it, i) => {
      let want;
      if (it.k === 'v') want = solve(it.a, it.op, it.b);
      else if (it.k === 'ld') want = solve(it.a, '÷', it.b);
      else if (it.k === 'fr') { const [[a,b],[c,e]] = it.f; const n = it.op === '+' ? a*e + c*b : a*e - c*b; want = frac(n, b*e); }
      else if (it.k === 'h') { const m = it.txt.replace(/\s+/g,' ').trim();
        if (it.box) { const [, a, op, c] = m.match(/^(\d+) ([+−]) = (\d+)$/); want = op === '+' ? `${c - a}` : `${a - c}`; }
        else { const [, a, op, b] = m.match(/^([\d.]+) ([+−×÷]) ([\d.]+) =$/); want = solve(a, op, b); } }
      else if (it.k === 'wp') { console.log(`  ${s.t} #${i+1}: ${key[i]}  |  ${it.txt}`); return; }
      checked++;
      if (want !== key[i]) { errors++; console.log('WRONG:', s.t, '#' + (i+1), JSON.stringify(it), 'key', key[i], 'should be', want); }
    });
  }
  console.log(`Grade ${grade}: re-solved ${checked} printed problems, ${errors} errors, ${Object.keys(d.keys).length} answer keys`);
  await br.close();
})();
