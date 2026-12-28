// Offline browser checks for generated handbooks. Forecast responses are synthetic.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');

async function check(browser,dir,width){
 const trip=JSON.parse(fs.readFileSync(path.join(dir,'trip.json'),'utf8'));
 const page=await browser.newPage({viewport:{width,height:860},timezoneId:'America/Los_Angeles'});
 const url=pathToFileURL(path.resolve(dir,'index.html')).href;
 const errors=[],queries=[];
 page.on('pageerror',err=>errors.push(err.message));
 page.setDefaultTimeout(5500);
 const day=i=>new Date(Date.parse(trip.start)+86400000*i).toISOString().slice(0,10);
 const times=trip.days.map((_,i)=>day(i));
 const points=trip.days.filter(d=>d.weatherPlace);
 let fail=false;
 await page.route('https://**/*',async route=>{
   const u=new URL(route.request().url());
   if(u.hostname!=='api.open-meteo.com')return route.abort();
   queries.push(u);
   if(fail)return route.abort();
   const forecasts=u.searchParams.get('latitude').split(',').map(()=>({daily:{
     time:times,temperature_2m_min:times.map(()=>0),temperature_2m_max:times.map((_,i)=>9+i),
     precipitation_probability_max:times.map(()=>0)
   }}));
   return route.fulfill({json:forecasts.length===1?forecasts[0]:forecasts});
 });
 await page.clock.setFixedTime(new Date(day(-30)+'T12:00Z'));
 await page.goto(url+'#tips');
 const card=page.locator('#daily-card'), checkbox=page.locator('.bag input').first();
 const fit=async()=>assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow');
 await fit();
 assert.equal(queries.length,0);
 if(points.length)assert.equal(await page.locator('#fetch-weather').isVisible(),false);
 await checkbox.check();await page.reload();
 assert.ok(await checkbox.isChecked());await checkbox.uncheck();
 await page.screenshot({path:path.join(dir,width+'-prep.png')});
 const tokyo=trip.timeZone==='Asia/Tokyo';
 await page.clock.setFixedTime(new Date(day(0)+(tokyo?'T15:05Z':'T12:00Z')));
 await page.reload();
 const current=tokyo&&trip.days.length>1?1:0;
 if(trip.timeZone&&['Asia/Tokyo','Europe/London','America/New_York'].includes(trip.timeZone)&&current<trip.days.length){
   assert.ok((await card.locator('h2').innerText()).includes(trip.days[current].title));
 }
 if(points.length&&await page.locator('#fetch-weather').isVisible()){
   assert.equal(queries.length,0);
   await page.locator('#fetch-weather').click();
   await page.locator('.wx-strip strong').first().waitFor();
   assert.ok(queries.length);
   for(const u of queries){
     for(const k of u.searchParams.keys())assert.ok(['latitude','longitude','timezone','forecast_days','daily'].includes(k));
     const lat=u.searchParams.get('latitude').split(','),lon=u.searchParams.get('longitude').split(',');
     lat.forEach((x,i)=>assert.ok(points.some(d=>d.spots.some(s=>s[0]===d.weatherPlace&&s[1]===+x&&s[2]===+lon[i]))));
   }
   const readings=await page.locator('.wx-strip strong').allTextContents();
   assert.ok(readings.every(x=>x.startsWith('0 – ')));
   fail=true;
   await page.locator('#fetch-weather').click();
   await page.locator('#wx-status').getByText(/未能更新/).waitFor();
   assert.deepEqual(await page.locator('.wx-strip strong').allTextContents(),readings);
   await page.reload();
   assert.deepEqual(await page.locator('.wx-strip strong').allTextContents(),readings);
   await page.evaluate(()=>{
     for(const key of Object.keys(localStorage)){
       if(!key.startsWith('["forecast-v1"'))continue;
       const data=JSON.parse(localStorage.getItem(key));
       data.time-=86400001;
       localStorage.setItem(key,JSON.stringify(data));
     }
   });
   await page.reload();
   assert.equal(await page.locator('.wx-strip strong').count(),0,'expired forecast on a future trip');
 }
 for(const [i,d] of trip.days.entries()){
   if(trip.days.length>1){
     await card.locator('select').selectOption(String(i));
     await page.waitForFunction(title=>document.querySelector('#daily-card h2').textContent.includes(title),d.title);
   }
   const text=await card.innerText();
   assert.ok(text.includes(d.title)&&text.includes(d.fallback));
   if(d.blocks)assert.ok(text.includes(d.blocks[0][0])&&text.includes(d.blocks[0][3]));
   if(d.notice)assert.ok(text.includes(d.notice[1]));
   if(d.meeting)assert.ok(text.includes(d.meeting[0]));
   await fit();
 }
 const n=trip.days.length;
 await card.locator('.full-day').click();
 await page.locator('#d'+(n-1)+' .stop').first().waitFor();
 await page.locator('#d'+(n-1)+' .detail .pin').first().waitFor();
 if(trip.variants?.length){
   await page.goto(url+'#tips-'+n);
   await page.locator('#tips [data-option]').selectOption('1');
   await page.waitForURL(url+'?option=1#tips-'+n);
   const patch=trip.variants[0].days?.[n];
   if(patch?.notice)assert.ok((await card.innerText()).includes(patch.notice[1]));
   if(patch?.weatherPlace)assert.ok((await page.locator('.wx-strip').innerText()).includes(patch.weatherPlace));
 }
 await page.clock.setFixedTime(new Date(day(n+1)+'T12:00Z'));
 await page.goto(url+'#tips');await page.reload();
 if(trip.timeZone)assert.ok((await page.locator('#tips').innerText()).includes('行程已结束'));
 assert.equal(await page.locator('.wx-strip strong').count(),0);
 assert.deepEqual(errors,[]);
 console.log(width,n,'days checked',queries.length,'mock requests');
 await page.close();
}
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
 try{for(const dir of process.argv.slice(2))for(const w of [390,1366])await check(b,dir,w)}
 finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
