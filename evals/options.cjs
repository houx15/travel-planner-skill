// Re-enter the itinerary from the budget, like a traveler who just changed trains.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path'), assert=require('node:assert/strict');
async function test(browser,folder,width){
 const page=await browser.newPage({viewport:{width,height:880},offline:true});
 page.setDefaultTimeout(6000);
 const url=pathToFileURL(path.resolve(folder,'index.html')).href;
 await page.goto(url+'#budget');
 const options=await page.locator('#book select[data-option] option').allTextContents();
 assert.ok(options.length>=2,'missing alternative');
 const variants=JSON.parse(await page.locator('#alternatives').textContent());
 const base=JSON.parse(await page.locator('#data').textContent());
 for(let j=1;j<options.length;j++){
   const next=url+'?option='+j;
   const alt=variants[j-1][2];
   await page.locator('#book select[data-option]').selectOption(String(j));
   await page.waitForURL(next+'#budget');
   const amount=alt.costs||base.costs;
   const value=amount.reduce((acc,c)=>acc+(c[1]??0),0);
   assert.equal(parseFloat((await page.locator('#group-total').innerText()).replaceAll(',','')),Math.round(value*100)/100);
   await page.screenshot({path:path.join(folder,width+'-option-'+j+'-budget.png')});
   await page.locator('header nav a[href="#route"]').click();
   await page.locator('#route').waitFor();
   assert.equal(await page.locator('#route select[data-option]').inputValue(),String(j));
   for(const [i,delta] of Object.entries(alt.days)){
     const day={...base.days[+i],...delta};
     const article=page.locator('#d'+i);
     if(base.days.length>1)await article.locator('.openDay').click();
     else assert.ok(await article.locator('.stop').first().isVisible(),'day trip must stay expanded after switching');
     const slots=await article.locator('.stop>span').allTextContents();
     assert.deepEqual(slots,day.blocks.map(b=>b[0]+'–'+b[1]));
     const nav=await article.locator('.step-nav a,.directions a').evaluateAll(xs=>xs.map(x=>x.href));
     const pairs=nav.map(link=>new URL(link).searchParams);
     for(const [,a,b,mode] of day.legs||[]){
       assert.ok(pairs.some(p=>p.get('origin')===a&&p.get('destination')===b&&p.get('travelmode')===mode));
     }
     await article.locator('.detail .pin').first().waitFor();
     await article.screenshot({path:path.join(folder,width+'-option-'+j+'-D'+(+i+1)+'.png'),timeout:18000});
     if(base.days.length>1)await article.locator('[data-back]').click();
   }
   await page.locator('#route select[data-option]').selectOption('0');
   await page.waitForURL(u=>!u.search);
   await page.locator('header nav a[href="#book"]').click();
   await page.locator('.info-switch a[href="#budget"]').first().click();
   await page.waitForURL(url+'#budget');
   assert.equal(await page.locator('#book select[data-option]').inputValue(),'0');
 }
 await page.close();
 console.log(width,options);
}
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
 try{for(const width of [390,1366])await test(browser,process.argv[2],width)}
 finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
