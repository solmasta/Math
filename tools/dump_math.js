// Usage: node tools/dump_math.js <html> <grade> <out.json>  — dumps printed problems and printed answer keys
const { chromium } = require('playwright');
(async () => {
  const [html, grade, out] = process.argv.slice(2);
  const br = await chromium.launch(); const pg = await br.newPage();
  const errs = []; pg.on('pageerror', e => errs.push(String(e)));
  await pg.goto(`file://${require('path').resolve(html)}?grade=${grade}`);
  const d = await pg.evaluate(() => {
    const secs = [];
    document.querySelectorAll('section.page').forEach(sec => {
      const items = [...sec.querySelectorAll('[data-v]')].map(e => ({v: e.dataset.v, t: e.textContent}));
      if (items.length) secs.push({t: sec.querySelector('h2').textContent, items});
    });
    const keys = {};
    document.querySelectorAll('.key .blk').forEach(b => keys[b.querySelector('h4').textContent] = [...b.querySelectorAll('.av')].map(s => s.textContent));
    return {secs, keys, meta: window.__KEYS};
  });
  d.errors = errs;
  require('fs').writeFileSync(out, JSON.stringify(d, null, 1));
  await br.close();
})();
