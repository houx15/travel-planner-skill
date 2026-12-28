// Read the selected itinerary. Never infer a confirmed meeting from its first stop.
const tripTips=(()=>{
 const zone=d=>d.timeZone||t.timeZone;
 const iso=i=>date(i).toISOString().slice(0,10);
 function today(d){
   if(!zone(d))return null;
   try{
     const parts=new Intl.DateTimeFormat('en-US',{timeZone:zone(d),year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
     const v=Object.fromEntries(parts.map(p=>[p.type,p.value]));
     return v.year+'-'+v.month+'-'+v.day;
   }catch{return null}
 }
 function offset(d,i){
   const local=today(d);
   return local?Math.round((date(i)-Date.parse(local))/86400000):null;
 }
 const label=(d,i)=>({0:'今天 · ',1:'明天 · '}[offset(d,i)]||'')+fmt(i);
 const jump=i=>'<a href="#tips-'+(i+1)+'">'+label(days[i],i)+'</a>';
 function packing(){
   const modes=new Set(days.flatMap(d=>(d.legs||[]).map(l=>l[3])));
   const groups=t.packing||[
     ['随身',['手机与电源','离线行程','饮用水']],
     ...(modes.has('transit')?[['乘车',['车票或乘车码','备用支付方式']]]:[]),
     ...(drive?[['用车',['驾驶证件','车载充电线']]]:[]),
     ...(singleDay?[]:[['过夜',['换洗衣物','洗漱用品']]])
   ];
   return '<section class="memo bag"><h2>行李清单 <small id="pack-progress"></small></h2>'+
     groups.map(([group,items])=>'<div class="pack-group"><b>'+e(group)+'</b><div>'+items.map(item=>
       '<label><input type="checkbox" data-group="'+e(group)+'" value="'+e(item)+'"><span>'+e(item)+'</span></label>').join('')+'</div></div>').join('')+
     '<small id="pack-note">勾选保存在当前浏览器。<a href="#todo">查看待办 →</a></small></section>';
 }
 function bindPacking(){
   const boxes=[...el('tips').querySelectorAll('.bag input')];
   const count=()=>el('pack-progress').textContent=boxes.filter(x=>x.checked).length+' / '+boxes.length;
   function store(box,init){
     const key=JSON.stringify(['bag',t.title,t.start,t.end,box.dataset.group,box.value]);
     try{if(init)box.checked=localStorage.getItem(key)==='1';else localStorage.setItem(key,box.checked?'1':'0')}
     catch{el('pack-note').textContent='浏览器不允许保存，勾选仅本页有效。'}
   }
   for(const box of boxes){store(box,true);box.onchange=()=>{store(box,false);count()}}
   count();
 }
 function reminders(){
   const notices=days.map((d,i)=>{
     const n=d.notice;
     if(!n)return '';
     return '<div>'+jump(i)+' <b>'+e(n[0])+'</b><p>'+e(n[1])+' '+src(n[2],'核对')+'</p></div>';
   }).filter(Boolean);
   if(!notices.length){
     for(const [i,d] of days.entries()){
       if(!d.tip)continue;
       notices.push('<div>'+jump(i)+' <b>'+e(d.tip[0])+'</b><p>'+e(d.tip[1])+'</p></div>');
       if(notices.length===3)break;
     }
   }
   return '<section class="memo reminders"><h2>出发前确认</h2>'+
     (t.priority?'<p>'+e(t.priority)+' <a href="'+(t.priorityPage==='#stays'?'#stays':'#book')+'">查预订 →</a></p>':'')+
     (notices.length?notices.slice(0,3).join(''):'<a href="#todo">查看行前待办 →</a>')+
     (notices.length>3?'<details><summary>另有 '+(notices.length-3)+' 条提醒</summary>'+notices.slice(3).join('')+'</details>':'')+'</section>';
 }
 function card(i){
   const d=days[i], first=d.blocks?.[0], last=d.blocks?.at(-1);
   const meet=d.meeting;
   const stops=first?'<div class="start-at"><b>'+first[0]+' · '+(meet?'集合（'+e(meet[0])+'）':'计划起点')+'</b><br>'+
      searchPlace(first[3],first[3])+'<p>'+e(first[5])+'</p>'+(meet?'<p>'+e(meet[2])+'</p>':'')+'</div>':'';
   const choices=(d.decisions||[]).map(([at,by,action])=>'<p class="hint"><b>'+e(at)+' 核对 · '+e(by)+' 前决定</b>'+e(action)+'</p>').join('');
   const go=(d.legs||[]).map(l=>leg(...l));
   return '<section id="daily-card"><div class="tip-nav"><h2>'+label(d,i)+' · '+e(d.title)+'</h2>'+
     (singleDay?'':'<select aria-label="查看哪一天">'+days.map((v,j)=>'<option value="'+j+'"'+(i===j?' selected':'')+'>'+label(v,j)+' · '+e(v.stage)+'</option>').join('')+'</select>')+
     '</div><div class="day-note"><div><small>'+iso(i)+(zone(d)?' · '+e(zone(d)):' · 当地时间')+' · 行程计划</small>'+
     stops+'<p>'+e(d.transport)+'</p>'+(last?'<p><b>'+e(last[1])+' · 计划结束</b> '+e(last[4])+'</p>':'')+
     '<a class="full-day" href="#go-'+(i+1)+'">打开分时行程与地图 →</a></div><div>'+
     (d.photo?.startsWith('data:image/')?'<img alt="'+e(d.title)+'" src="'+e(d.photo)+'"><small>'+src(d.credit,'照片来源')+'</small>':'')+
     (d.tip?'<p class="hint"><b>'+e(d.tip[0])+'</b>'+e(d.tip[1])+'</p>':'')+choices+
     '<p><b>临时调整</b>　'+e(d.fallback)+'</p>'+
     (d.notice?'<p><b>'+e(d.notice[0])+'</b> '+e(d.notice[1])+' '+src(d.notice[2],'核对')+'</p>':'')+
     '</div></div>'+(go.length?'<details><summary>分段导航 · '+go.length+' 段</summary><div class="pills">'+go.join('')+'</div></details>':'')+'</section>';
 }
 const weatherDays=days.flatMap((d,i)=>{
   if(!d.weatherPlace)return [];
   const [name,lat,lon]=d.spots.find(s=>s[0]===d.weatherPlace);
   return [{i,d,name,lat,lon}];
 });
 const key=w=>JSON.stringify(['forecast-v1',w.lat,w.lon,zone(w.d),iso(w.i)]);
 const cached=new Map();
 function forecast(w){
   try{return cached.get(key(w))||JSON.parse(localStorage.getItem(key(w)))}catch{return null}
 }
 function status(w){
   const age=offset(w.d,w.i);
   if(age===null)return '时区不可用';
   if(age<0)return '日期已过';
   if(age>15)return '待发布';
   return '';
 }
 function drawWeather(w,empty){
   const box=el('wx-'+w.i), data=forecast(w);
   if(!box)return;
   const elapsed=Date.now()-data?.time;
   const valid=elapsed>=0&&elapsed<86400000&&Number.isFinite(data?.min)&&Number.isFinite(data?.max);
   if(status(w)||!valid){box.textContent=status(w)||empty;return}
   const at=new Date(data.time).toLocaleString('zh-CN',{timeZone:zone(w.d),month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
   box.innerHTML='<strong>'+Math.round(data.min)+' – '+Math.round(data.max)+' °C</strong>'+
     (Number.isFinite(data.rain)?'降水最高 '+Math.round(data.rain)+'%':'')+
     '<small>当地 '+e(at)+' 查询</small>';
 }
 function weather(){
   if(!weatherDays.length)return '';
   return '<section class="forecast"><div class="tip-nav"><h2>沿途天气</h2><button id="fetch-weather" type="button">查询预报</button></div>'+
    '<div class="wx-strip" tabindex="0" aria-label="沿途天气">'+weatherDays.map(w=>'<div>'+jump(w.i)+'<b>'+e(w.name)+'</b><span id="wx-'+w.i+'"></span></div>').join('')+'</div>'+
     '<small>全天温度范围与最高降水概率，最多覆盖未来 16 天。点击查询会向 '+a('https://open-meteo.com/','Open-Meteo')+' 发送预报期内公开地点的坐标和时区，仅供非商业使用。预报不代表全线路况。 <span id="wx-status" role="status"></span></small></section>';
 }
 async function updateWeather(){
   const button=el('fetch-weather'), msg=el('wx-status');
   button.disabled=true;
   const groups=new Map();
   for(const w of weatherDays){
     drawWeather(w,'查询中…');
     if(status(w))continue;
     const z=zone(w.d);
     if(!groups.has(z))groups.set(z,[]);
     groups.get(z).push(w);
   }
   let failed=0;
   await Promise.all([...groups].map(async([z,points])=>{
     const controller=new AbortController(), timer=setTimeout(()=>controller.abort(),8000);
     const params=new URLSearchParams({latitude:points.map(w=>w.lat).join(','),longitude:points.map(w=>w.lon).join(','),timezone:z,forecast_days:16,daily:'temperature_2m_min,temperature_2m_max,precipitation_probability_max'});
     try{
       const res=await fetch('https://api.open-meteo.com/v1/forecast?'+params,{referrerPolicy:'no-referrer',credentials:'omit',signal:controller.signal});
       if(!res.ok)throw Error();
       const raw=await res.json(), rows=Array.isArray(raw)?raw:[raw];
       if(rows.length!==points.length)throw Error();
       points.forEach((w,j)=>{
         const day=rows[j]?.daily, idx=day?.time?.indexOf(iso(w.i))??-1;
         const min=day?.temperature_2m_min?.[idx], max=day?.temperature_2m_max?.[idx], rain=day?.precipitation_probability_max?.[idx];
         if(idx<0||!Number.isFinite(min)||!Number.isFinite(max)||min>max){failed++;return}
         const rec={min,max,rain,time:Date.now()};
         cached.set(key(w),rec);
         try{localStorage.setItem(key(w),JSON.stringify(rec))}catch{}
       });
     }catch{failed+=points.length}finally{clearTimeout(timer)}
   }));
   weatherDays.forEach(w=>drawWeather(w,'未取得'));
   msg.textContent=failed?'部分地点未能更新，保留 24 小时内的查询结果。':'';
   button.disabled=false;
 }
 function open(requested){
   lastDate=days.map(today).join();
   const now=days.findIndex((d,i)=>offset(d,i)===0);
   const next=days.findIndex((d,i)=>offset(d,i)===1);
   const ended=days.every((d,i)=>offset(d,i)<0);
   const i=requested!=null&&days[requested]?requested:now>=0?now:next>=0?next:0;
   const intro='<div class="tip-nav"><h1>出行贴士</h1><nav>'+[now,next].filter(j=>j>=0).map(jump).join('')+
     (now<0&&next<0?'<span>'+(ended?'行程已结束':'行前准备')+'</span>':'')+'</nav></div>';
   const prep='<div class="prep-notes">'+packing()+reminders()+'</div>'+weather();
   el('tips').innerHTML=optionPicker()+intro+(now>=0||next>=0?card(i)+prep:prep+card(i));
   bindPacking();
   const picker=el('daily-card').querySelector('select');
   if(picker)picker.onchange=()=>{location.hash='tips-'+(Number(picker.value)+1)};
   if(weatherDays.length){
     weatherDays.forEach(w=>drawWeather(w,'可查询'));
     el('fetch-weather').disabled=weatherDays.every(status);
     el('fetch-weather').onclick=updateWeather;
   }
 }
 let lastDate;
 function refreshDate(){
   if(el('tips').hidden||document.hidden)return;
   const stamp=days.map(today).join();
   if(lastDate!==stamp)change();
   lastDate=stamp;
   weatherDays.forEach(w=>drawWeather(w,'可查询'));
 }
 document.addEventListener('visibilitychange',refreshDate);
 setInterval(refreshDate,60000);
 return {open};
})();
