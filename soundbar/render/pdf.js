const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file://'+path.join(__dirname,'plan.html'));await p.pdf({path:path.join(__dirname,'..','AURA_Soundbar_Bauplan.pdf'),preferCSSPageSize:true,printBackground:true});await b.close();console.log('pdf ok')})();
