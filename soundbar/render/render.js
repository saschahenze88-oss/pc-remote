const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const root=__dirname;const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.statusCode=404;return r.end()}r.setHeader('Content-Type',f.endsWith('.js')?'text/javascript':f.endsWith('.html')?'text/html':f.endsWith('.json')?'application/json':'application/octet-stream');r.end(d)})}).listen(8799);
const shots=JSON.parse(process.argv[2]);
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
for(const s of shots){const p=await b.newPage({viewport:{width:s.w,height:s.h},deviceScaleFactor:1});
 p.on('console',m=>{if(m.type()==='error')console.log('ERR',m.text())});p.on('pageerror',e=>console.log('PAGEERR',e.message));
 const q=new URLSearchParams({w:s.w,h:s.h,view:JSON.stringify(s.view),explode:s.explode||0,wall:s.wall||0,floor:s.floor===0?0:1});
 await p.goto('http://localhost:8799/scene.html?'+q);await p.waitForFunction('window.DONE===true',{timeout:240000});
 await p.screenshot({path:path.join(root,'..','3d_render',s.name+'.png')});console.log('ok',s.name);await p.close()}
await b.close();srv.close()})();
