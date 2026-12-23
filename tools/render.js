// Usage: node tools/render.js <product.html[?query]> <output.pdf> <pngDir>
const { chromium } = require('playwright');
const [html, pdf, pngDir] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 816, height: 1056 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const [file, query] = html.split('?'); await p.goto('file://' + require('path').resolve(file) + (query ? '?' + query : ''));
  await p.pdf({ path: pdf, preferCSSPageSize: true, printBackground: true });
  require('fs').mkdirSync(pngDir, { recursive: true });
  const pages = p.locator('section.page'); const n = await pages.count();
  for (let i = 0; i < n; i++) await pages.nth(i).screenshot({ path: `${pngDir}/p${i+1}.png` });
  // flag any page whose content overflows its box
  const over = await p.$$eval('section.page', els => els.map((e,i)=>e.scrollHeight>e.clientHeight+1?i+1:0).filter(Boolean));
  console.log(JSON.stringify({ pages: n, errors: errs, overflowing: over }));
  await b.close();
})();
