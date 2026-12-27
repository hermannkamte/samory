import { chromium } from '/opt/node22/lib/node_modules/playwright/index.mjs';
import path from 'path';
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.5 });
for (const v of ['A','B','C','D']) for (const t of ['light','dark']) { await p.goto('file://' + path.resolve(`${v}-${t}.html`)); await p.screenshot({ path: `${v}-${t}.png` }); }
// planche comparative 3 colonnes x 2 lignes (A,B,C ; clair en haut, sombre en bas)
const sheet = `<html><body style="margin:0;background:#888;font:600 20px Segoe UI,Inter,sans-serif;color:#fff"><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;padding:10px">` +
  ['light','dark'].flatMap(t => ['A','B','C'].map(v => `<div><div style="padding:4px 2px">${v} — ${t==='light'?'clair':'sombre'}</div><img style="width:100%;display:block" src="file://${path.resolve(`${v}-${t}.png`)}"></div>`)).join('') + `</div></body></html>`;
await p.setViewportSize({ width: 2400, height: 1000 }); await p.setContent(sheet); await p.waitForTimeout(500);
await p.screenshot({ path: 'planche-ABC.png', fullPage: true });
await b.close();
