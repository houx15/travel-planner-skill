const fs=require('node:fs'), path=require('node:path'), {pathToFileURL}=require('node:url');
const {chromium}=require('playwright'), assert=require('node:assert/strict');
async function test(browser,folder,width){
 const viewport={width,height:width<600?844:950};
 const ctx=await browser.newContext({viewport});
 const page=await ctx.newPage(),errors=[];
 page.on('pageerror',err=>errors.push(err.message));
 page.setDefaultTimeout(5500);
 const trip=JSON.parse(fs.readFileSync(path.join(folder,'trip.json'),'utf8'));
 const n=trip.days.length;
 const url=pathToFileURL(path.resolve(folder,'index.html')).href;
 await page.goto(url,{waitUntil:'domcontentloaded'});
 await page.locator('#atlas .pin').first().waitFor();
 assert.equal(await page.locator('article').count(),n);
 if(n===1){
   assert.equal(await page.locator('.stage,.strip,.openDay,[data-back],article > details').count(),0);
   assert.ok(await page.locator('#d0 .stop').first().isVisible(),'day trip must open straight to the schedule');
   assert.ok(await page.locator('#d0 .detail #atlas').isVisible());
 }else{
   assert.equal(await page.locator('article > details[open]').count(),0);
 }
 const result={viewport,n,errors,thumbs:[],expected:[]};
 const checkWidth=async()=>assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow on '+page.url());
 await checkWidth();
 const tiles=()=>page.locator('#atlas img.leaflet-tile-loaded').count();
 await page.waitForTimeout(1200);
 result.baseTiles=await tiles();
 result.localMap=await page.locator('#atlas .leaflet-image-layer').count()>0;
 if(result.localMap){
   await ctx.setOffline(true);
   await page.reload({waitUntil:'domcontentloaded'});
   await page.waitForFunction(()=>document.querySelector('#atlas .leaflet-image-layer')?.naturalWidth>0);
   await page.screenshot({path:path.join(folder,width+'-offline.png')});
   await ctx.setOffline(false);
   await page.reload({waitUntil:'domcontentloaded'});
   await page.waitForFunction(()=>document.querySelector('#atlas .leaflet-image-layer')?.naturalWidth>0);
   await page.locator('#fitMap').click();
 }
 await page.screenshot({path:path.join(folder,width+'.png'),timeout:12000});
 if(!result.localMap && process.env.REVIEW_ALL==='1'){
   const cold=await browser.newContext({viewport,offline:true});
   try{
     const offline=await cold.newPage();
     offline.setDefaultTimeout(5000);
     await offline.goto(url,{waitUntil:'domcontentloaded'});
     for(let j=-1;j<(n===1?0:n);j++){
       if(j>=0)await offline.locator('#d'+j+' .openDay').click();
       const id=j<0?'atlas':'detail'+j;
       const area=offline.locator('#'+id);
       await area.locator('.pin').first().waitFor();
       const msg=offline.locator('#warning-'+id);
       await msg.waitFor();
       const a=await area.boundingBox(), b=await msg.boundingBox();
       assert.ok(b.y>=a.y+a.height-1,'offline notice covers '+id);
       await area.screenshot({path:path.join(folder,width+'-offline-'+id+'.png')});
       if(j>=0)await offline.locator('#d'+j+' [data-back]').click();
     }
     result.offlinePins=n===1?1:n+1;
   }finally{await cold.close()}
 }
 const marker=page.locator('#atlas .pin').last();
 const expands=await marker.getAttribute('data-expand');
 const count=await page.locator('#atlas .pin').count();
 await marker.evaluate(x=>x.click());
 if(expands){
   await page.waitForFunction(n=>document.querySelectorAll('#atlas .pin').length>n,count);
   await page.locator('#fitMap').click();
 }else await page.locator('#atlas .leaflet-popup').first().waitFor();
 await page.keyboard.press('Escape');
 const amount=await page.locator('.strip a').count();
 assert.equal(amount,n===1?0:n);
 const photos=[];
 for(let i=0;i<n;i++){
   if(n>1){
     await page.locator('.strip a').nth(i).click();
     await page.waitForURL(url+'#d'+i);
   }
   const article=page.locator('#d'+i);
   await article.locator('img:not(.leaflet-tile)').evaluateAll(els=>Promise.all(els.map(x=>{x.loading='eager';return x.decode().catch(()=>null)})));
   const thumbs=article.locator('.thumb');
   result.expected.push((trip.days[i].picks||[]).filter(p=>p[4]).length);
   result.thumbs.push(await article.locator('.thumb img').evaluateAll(els=>els.filter(x=>x.complete && x.naturalWidth>0 && x.naturalHeight>0).length));
   if(i===0||i===n-1||process.env.REVIEW_ALL==='1'){
     await article.screenshot({path:path.join(folder,width+'-overview-'+(i+1)+'.png'),timeout:15000,style:'header{visibility:hidden!important}'});
     if(await thumbs.count()){
       await thumbs.first().click();
       await page.locator('dialog[open] img').evaluate(el=>el.decode());
       await page.locator('dialog button').click();
       assert.equal(await page.locator('dialog[open]').count(),0);
     }
   }
   if(n===1){
     for(const id of ['atlas','schedule','highlights']){
       await article.locator('a.jump[href="#'+id+'"]').click();
       await page.waitForURL(url+'#'+id);
       await page.waitForFunction(id=>{
         const box=document.getElementById(id).getBoundingClientRect();
         return box.top>=0 && box.top<innerHeight;
       },id);
     }
   }
   for(const more of await article.locator('.excerpt summary').all()){
     await more.click();
     await more.click();
   }
   if(n>1)await article.locator('.openDay').click();
   await article.locator('.detail .pin').first().waitFor();
   if(process.env.REVIEW_ALL==='1'){
     await page.waitForTimeout(450);
     const map=article.locator('.detail .map');
     if(result.localMap)await map.locator('.leaflet-image-layer').evaluate(x=>x.decode());
     await map.screenshot({path:path.join(folder,width+'-map-'+(i+1)+'.png')});
     await article.screenshot({path:path.join(folder,width+'-detail-'+(i+1)+'.png'),timeout:15000,style:'body>header{visibility:hidden!important}'});
   }
   assert.ok(await article.locator('.stop').count()>=1);
   const day=trip.days[i];
   assert.equal(await article.locator('.mapkey [data-spot]').count(),day.spots.length);
   assert.equal(await article.locator('.stop').count(),(day.blocks||day.steps).length);
   const links=await article.locator('.directions a,.step-nav a').evaluateAll(xs=>xs.map(x=>x.href));
   const actual=links.map(x=>{
     const params=new URL(x).searchParams;
     return ['origin','destination','travelmode'].map(k=>params.get(k));
   });
   const distinct=xs=>[...new Set(xs.map(x=>JSON.stringify(x)))].sort();
   assert.deepEqual(distinct(actual),distinct((day.legs||[]).map(x=>x.slice(1))));
   await article.locator('.mapkey [data-spot]').last().click();
   await article.locator('.local .leaflet-popup').waitFor();
   if(n===1)await page.locator('#fitMap').click();
   else await article.locator('.mapkey button').last().click();
   await checkWidth();
   if(i===0)await article.screenshot({path:path.join(folder,width+'-day.png'),timeout:12000,style:'header{visibility:hidden!important}'});
   if(n>1){
     await article.locator('[data-back]').click();
     assert.equal(await article.locator(':scope > details').getAttribute('open'),null);
   }
   if(await article.locator('img[alt]:not(.leaflet-tile)').evaluateAll(els=>els.some(x=>x.parentElement.tagName==='FIGURE'&&x.naturalWidth>0)))photos.push(i+1);
 }
 result.photos=photos;
 result.directions=trip.days.reduce((n,d)=>n+(d.legs||[]).length,0);
 result.imageFailures=trip.days.flatMap((d,i)=>{
   const failed=[];
   if(d.photo&&!photos.includes(i+1))failed.push('D'+(i+1)+' 主图');
   if(result.thumbs[i]!==result.expected[i])failed.push('D'+(i+1)+' 小图 '+result.thumbs[i]+'/'+result.expected[i]);
   return failed;
 });
 if(n===1)assert.doesNotMatch(await page.locator('#route').innerText(),/住宿|房费|入住|退房/);
 for(const section of ['book','todo','route']){
   await page.locator('header nav a[href="#'+section+'"]').click();
   await page.locator('#'+section).waitFor();
   if(section==='route'&&n===1)assert.ok(await page.locator('#d0 .stop').last().isVisible());
   await checkWidth();
   if(section==='book'){
     const links=new Set();
     const tabs=await page.locator('.info-switch a').evaluateAll(els=>els.map(x=>x.hash));
     assert.ok(tabs.includes('#budget'));
     assert.equal(tabs.includes('#stays'),n>1);
     result.tabs=tabs;
     for(const tab of tabs){
       await page.locator('.info-switch a[href="'+tab+'"]').click();
       await page.waitForURL(url+tab);
       await page.locator('.info-switch a.on[href="'+tab+'"]').waitFor();
       await checkWidth();
       for(const link of await page.locator('#book table a').evaluateAll(els=>els.map(x=>x.href)))links.add(link);
       if(width<750) {
         const spill=await page.locator('#book .scroller:not(.wide)').evaluateAll(els=>els.some(x=>x.scrollWidth>x.clientWidth+1));
         if(spill)(result.hiddenDetails??=[]).push(tab);
       }
       await page.screenshot({path:path.join(folder,width+'-'+tab.slice(1)+'.png'),fullPage:true});
     }
     for(const [x,y,key] of trip.bookings){
       assert.ok(links.has(new URL(trip.sources[key][1]).href),'missing '+key);
     }
     result.bookingLinks=trip.bookings.length;
     result.total=await page.locator('.budget-summary').innerText();
     assert.equal(await page.locator('.prices tbody tr').count(),n);
     await page.locator('#prices summary').click();
     const cost=page.locator('[data-cost="0"]');
     async function verifyBalance(changed){
       const quoted=trip.costs.map(([,lo,hi],i)=>changed&&i===0?12345:hi);
       const msg=await page.locator('#budget-balance').innerText();
       const missing=quoted.filter(x=>x==null).length;
       const status=page.locator('#quote-status');
       assert.equal(await status.evaluate(x=>!x.hidden),!!missing||(trip.limit!=null&&Math.round((quoted.reduce((x,y)=>x+(y??0),0)-trip.limit)*100)>0));
       if(missing)assert.ok(msg.includes(missing+' 项未核价'));
       if(trip.limit!=null){
         const left=Math.round((trip.limit-quoted.reduce((total,x)=>total+(x??0),0))*100)/100;
         assert.ok(msg.includes(left<0?'超预算':missing?'最多可用':'预算还剩'),msg);
         assert.ok(msg.replaceAll(',','').includes(String(Math.abs(left))+' '+trip.currency),msg);
       }
     }
     await verifyBalance(false);
     await cost.fill('12345');
     await verifyBalance(true);
     const changed=await page.locator('.budget-summary').innerText();
     assert.notEqual(changed,result.total);
     await page.reload({waitUntil:'domcontentloaded'});
     assert.equal(await page.locator('.budget-summary').innerText(),changed);
     await page.locator('#prices summary').click();await page.locator('#resetBudget').click();
     assert.equal(await page.locator('.budget-summary').innerText(),result.total);
     await verifyBalance(false);
     result.quoteReload=true;
     if(width<750)await page.locator('.compact summary').first().click();
   }
   if(section==='todo'){
     await page.screenshot({path:path.join(folder,width+'-todo.png'),fullPage:true});
     const box=page.locator('#todo input').first();
     await box.check();await page.reload({waitUntil:'domcontentloaded'});assert.ok(await box.isChecked());await box.uncheck();
     result.todoReload=true;
   }
 }
 assert.deepEqual(errors,[]);
 await ctx.close();
 console.log(JSON.stringify(result));
 return result;
}
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH});
 try{
   for(const folder of process.argv.slice(2)){
     const results=[];
     for(const width of [1366,390])results.push(await test(browser,folder,width));
     fs.writeFileSync(path.join(folder,'browser.json'),JSON.stringify(results,null,2));
     if(results.some(x=>x.hiddenDetails?.length)){
       console.error('手机有横向隐藏的条款，请核对 '+folder);
       process.exitCode=1;
     }
     if(results.some(x=>!x.localMap&&!x.baseTiles)){
       console.error('只有图钉，未加载地理底图 '+folder);
       process.exitCode=1;
     }
     if(results.some(x=>x.imageFailures.length)){
       console.error('部分配图未显示，请检查 '+path.join(folder,'browser.json'));
       process.exitCode=1;
     }
   }
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
