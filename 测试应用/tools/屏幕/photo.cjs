// Turns the drawings (SVG inside files called .png) into real pictures, with the computer's own Chromium.
// Usage: FONTS=…/noto-sans-sc/wght.css node photo.cjs FOLDER OUT [SCALE]
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
(async()=>{
  const [from,to,scale='2']=process.argv.slice(2); fs.mkdirSync(to,{recursive:true});
  const files=fs.readdirSync(from).filter(f=>f.endsWith('.png')&&fs.readFileSync(path.join(from,f),'utf8').startsWith('<svg'));
  const b=await chromium.launch(), c=await b.newContext({deviceScaleFactor:+scale}), page=await c.newPage();
  const css=process.env.FONTS?`<link rel="stylesheet" href="${pathToFileURL(process.env.FONTS)}">`:'', html=path.join(to,'.page.html');
  // one page with all drawings, so that the fonts load once
  fs.writeFileSync(html,`<!doctype html><meta charset="utf-8">${css}<style>body{margin:0}div{margin-bottom:8px;width:max-content}svg{display:block}</style>`+files.map((f,i)=>`<div id="p${i}">${fs.readFileSync(path.join(from,f),'utf8').replace(/(id="|url\(#)c(\d)/g,`$1p${i}c$2`)}</div>`).join(''));
  await page.goto(pathToFileURL(html).href); await page.evaluate(()=>document.fonts.ready); await page.waitForTimeout(300);
  for(const [i,f] of files.entries()) await page.locator('#p'+i).screenshot({path:path.join(to,f)});
  fs.unlinkSync(html); console.log(files.length+' pictures'); await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
