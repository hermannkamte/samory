import { chromium } from '/opt/node22/lib/node_modules/playwright/index.mjs';
import path from 'path';
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.5 });
for (const v of ['A','B','C']) for (const t of ['light','dark']) { await p.goto('file://' + path.resolve(`${v}-${t}.html`)); await p.screenshot({ path: `${v}-${t}.png` }); }
await b.close();
