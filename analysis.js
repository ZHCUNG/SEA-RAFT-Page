'use strict';
$('uToLab').onclick=()=>{saveBack($('uToLab'),'uncertainty analysis');goStep(1);lab.layer='u';renderLab();jump('compare')};
const openStats=near('stats',async()=>{
let data,ext;
 try{[data,ext]=await Promise.all([loadNumbers(),script('assets/extended.js').then(()=>window.EXTENDED)]);statusBox('stats','')}catch(e){statusBox('stats','Could not load statistics',()=>location.reload());return}
 const get=(key,g,reg='full')=>data[key].filter(r=>(r.group===g||(key==='per_image'&&g==='all50'))&&r.region===reg);
const cohorts=['pilot6','extra44','all50'];
let cohort=2,descSort=false,lastDs=[],lastSix=false;
const metric=(label,value,cls='')=>'<div><span>'+label+'</span><strong class="'+cls+'">'+value+'</strong></div>';
function dots(el,pts,lo,hi,choose){
 const pos=v=>clamp((v-lo)/(hi-lo)*100,0,100);
 const lanes=Array.from({length:10},()=>[]),margin=16/Math.max(280,el.clientWidth)*100;
 let track=document.createElement('div');track.className='track';track.style.height='145px';
 for(let x of [lo,0,hi]){
 let em=document.createElement('em');em.style.left=pos(x)+'%';em.textContent=String(x);track.append(em)
 }
 let line=document.createElement('span');line.className='guide';line.style.left=pos(0)+'%';track.append(line);
 for(const {n,v} of pts){
 let i=lanes.findIndex(a=>a.every(x=>Math.abs(x-pos(v))>margin));if(i===-1){lanes.push([]);i=lanes.length-1}
 lanes[i].push(pos(v));let b=document.createElement('button');
 b.dataset.name=n;b.title=titleOf(n)+'  '+sign(v);b.setAttribute('aria-label',b.title);
 b.style.cssText='left:'+pos(v)+'%;color:'+(v>0?C:O);
 b.dataset.lane=i;b.onclick=()=>choose(n);track.append(b)
 }
 const count=lanes.filter(a=>a.length).length;
 track.style.height=Math.max(96,count*16+10)+'px';
 for(const b of track.querySelectorAll('button'))b.style.top=(50+(+b.dataset.lane-(count-1)/2)*1600/parseFloat(track.style.height))+'%';
 el.append(track)
}
function chosen(where,n){$$(where+' .track button').forEach(b=>b.classList.toggle('picked',b.dataset.name===n))}
function rankedTable(ds,six){
 lastDs=ds;lastSix=six;
 const local=!six&&$('localRange').checked;
 const limit=local ? 0.5 : Math.max(.0001,...ds.map(a=>Math.abs(a.v)));
 const ordered=[...ds].sort((a,b)=>descSort?b.v-a.v:a.v-b.v);
 const rows=ordered.filter(a=>Math.abs(a.v)<=limit);
 $('rangeControl').hidden=six;
 $('sortDist').textContent=descSort?'Sort: Worsened first ↑':'Sort: Improved first ↓';
 $('rangeNote').textContent=(local?rows.length+' of '+ds.length+' images · ':'')+'EPE (px) · Left = decrease · Right = increase · ±'+fix(limit,2)+' px';
 $('dist').innerHTML=table(['Image','Initial','Step 1','Step 2','Step 3','Step 4','Step 4 − Step 2','Δ / px'],rows.map(a=>{
  const w=Math.abs(a.v)*50/limit;
  const bar='<i><b style="left:'+(a.v<0?50-w:50)+'%;width:'+w+'%;background:'+(a.v<0?G:O)+'"></b></i>';
  const name=six?titleOf(a.n):'<button data-name="'+a.n+'">'+titleOf(a.n)+'</button>';
  return [name,...a.e.map(v=>fix(v)),bar,sign(a.v)]
 }));
}
$('sortDist').onclick=()=>{descSort=!descSort;rankedTable(lastDs,lastSix);if(!lastSix)leave()};
function distribution(){
 $('search').setCustomValidity('');$('localRange').checked=false;descSort=false;
 let group=cohorts[cohort],reg=$('interior').checked?'inner':'full',mode=$('border').value;
 let six=!cohort,ds=[];
 $('border').disabled=!six;
 $('borderNote').hidden=six;
 if(six){
 ds=data.check.filter(r=>r.mode===mode).map(r=>({n:r.name,e:steps.map((_,i)=>r[reg+i])}))
 }else{
 let rows=get('per_image',group,reg);
 ds=rows.filter(a=>a.step===0).map(a=>({n:a.name,e:rows.filter(b=>b.name===a.name).map(b=>b.epe)}))
 }
 ds.forEach(a=>a.v=a.e[4]-a.e[2]);let sorted=ds.map(a=>a.v).sort((a,b)=>a-b),avg=ds.reduce((s,a)=>s+a.v,0)/ds.length,mid=(sorted[ds.length/2-1]+sorted[ds.length/2])/2;
 $('groupRead').innerHTML=metric('Improved',ds.filter(a=>a.v<0).length,'green')+metric('Worsened',ds.filter(a=>a.v>0).length,'orange')+metric('Mean ΔEPE / px',sign(avg))+metric('Median ΔEPE / px',sign(mid));
 $('stats').querySelector('h2').textContent=avg<0&&ds.filter(a=>a.v>0).length>ds.length/2?'Why does mean EPE fall when it rises on most images?':'How do two more updates affect EPE?';
 $('finding').textContent='All '+ds.length+' images carry equal weight. A negative change means lower EPE at step 4.';
 $('tiles').hidden=six;
 $('sixChart').hidden=!six;
 $('summaryGrid').classList.toggle('six',six);
 $('search').value='';
 let stat=get('change_summary',group,reg)[0];
 $('interval').textContent=mode==='reflect'?'We did not estimate a bootstrap interval for reflection padding.':'95% bootstrap interval for mean ΔEPE · ['+sign(stat.lo)+', '+sign(stat.hi)+'] px · 10,000 resamples of whole images';
 const el=$('sixChart');el.replaceChildren();
 if(six){
 let max=Math.max(...ds.flatMap(a=>[a.e[2],a.e[4]]))*1.03;
 el.innerHTML='<div class="small">● Step 2　<span class="orange">■ Step 4</span>　EPE scale · 0–'+fix(max,2)+' px</div>'+ds.map(({n,e,v})=>{
 let x=e[2]/max*100,y=e[4]/max*100;
 return '<div class="pairRow">'+(mode==='crop'?'<button data-name="'+n+'">'+titleOf(n)+' ↗</button>':'<span>'+titleOf(n)+'</span>')+'<div class="dumbbell" title="'+fix(e[2])+' → '+fix(e[4])+'"><span style="left:'+Math.min(x,y)+'%;width:'+Math.abs(x-y)+'%"></span><b style="left:'+x+'%"></b><b style="left:'+y+'%"></b></div><span class="'+(v>0?'orange':'green')+'">'+sign(v)+'</span></div>'
 }).join('');
 el.querySelectorAll('button').forEach(b=>b.onclick=()=>sample(scenes.indexOf(b.dataset.name),true,reg==="inner"));
 $('groupNote').textContent=mode==='crop'?'Select an image to compare steps 2 and 4 in the lab.':'We recorded only image means for reflection padding. The image content also changed, so we cannot isolate the effect of padding.'

 }else{
 ds.sort((a,b)=>a.v-b.v);
 function pick(n){$('omit').value=n;leave()}
 const mark=a=>'<button data-name="'+a.n+'" style="--shade:'+(a.v<0?G:O)+'" aria-label="'+titleOf(a.n)+' '+sign(a.v)+'" title="'+titleOf(a.n)+' '+sign(a.v)+'">';
 $('tiles').innerHTML=ds.map(a=>mark(a)+(a.v<0?'−':'+')+'</button>').join('');
 $('localRange').onchange=()=>{rankedTable(ds,false);leave()};
 for(const id of ['tiles','dist'])$(id).onclick=e=>{let b=e.target.closest('button');if(b)pick(b.dataset.name)};
 $('groupNote').textContent='Select a tile or image name to see how omitting that image affects mean ΔEPE.';
 options('omit',ds.map(a=>[a.n,titleOf(a.n)]),'fullmoon');
 $('search').oninput=()=>{
 const str=$('search').value.toLowerCase(),row=ds.find(a=>(a.n+' '+titleOf(a.n)).toLowerCase().includes(str));
 $('search').setCustomValidity(row?'':'No matching image');if(row)pick(row.n);else $('search').reportValidity()
 }
 }
 rankedTable(ds,six);
 $('loo').hidden=six;
 if(six){$('dist').onclick=null;$('localRange').onchange=null}
 else leave();
}
function leave(){
 const n=$('omit').value,group=cohorts[cohort],area=$('interior').checked?'inner':'full';
 let row=get('leave_one_out',group,area).find(r=>r.excluded===n);
 if(!row)return;
 let base=get('change_summary',group,area)[0],values=get('per_image',group,area).filter(a=>a.name===n);
 $('leaveDesc').textContent=titleOf(n)+' · Mean EPE, steps 2 → 4 · '+fix(values[2].epe)+' → '+fix(values[4].epe)+' px';
 const extent=Math.max(.001,Math.abs(base.mean_delta),Math.abs(row.delta_epe))*1.2;
 const zero=155,toX=v=>zero+v/extent*82;
 $('recheck').innerHTML='<svg viewBox="0 -6 355 94">'+path('M155 8V80',M)+txt(155,11,'0')+
  [base.mean_delta,row.delta_epe].map((v,i)=>{
   let y=29+35*i,c=v<0?G:O;
   return txt(0,y+5,(base.images-i)+' images',M,15,'start')+path('M155 '+y+'H'+toX(v),c,4)+dot(toX(v),y,6,c)+txt(350,y+5,sign(v)+' px',c,15,'end')
  }).join('')+'</svg><small>Mean ΔEPE with and without this image</small>';
 $('leaveResult').textContent='Without this image, mean EPE '+(row.delta_epe*base.mean_delta<0?'now ':'still ')+(row.delta_epe<0?'falls':'rises')+'.';
 for(let b of $$('#tiles button,#dist button'))b.classList.toggle('picked',b.dataset.name===n);
 const can=scenes.includes(n);
 $('openCase').hidden=!can;
 $('openCase').onclick=()=>sample(scenes.indexOf(n),true,area==='inner');
 $('selectedImage').innerHTML=can?'<div class="moonPair"><img src="assets/'+n+'/a.webp" alt="'+titleOf(n)+' A"><img src="assets/'+n+'/b.webp" alt="'+titleOf(n)+' B"><figure class="striped"><img src="assets/'+n+'/error4.png" alt="Error at step 4"></figure></div><p class="small">'+titleOf(n)+' · Full frame · Yellow marks step 4 errors of at least 1 px; stripes mark the 24 unmatched columns. '+(n==='fullmoon'?'Colors match at 85.49% of valid coordinates before alignment. The background has little texture, but the cause of the large error is unclear.':'')+'</p>':'<b>'+titleOf(n)+' · Mean EPE by step (px)</b>'+lineChart(values.map(r=>r.epe),-1);
}
statView={
 capture:()=>({cohort,mode:$('border').value,inner:$('interior').checked,n:$('omit').value,local:$('localRange').checked,search:$('search').value,open:$('changes').open}),
 restore:v=>{
  if(!v)return;
  if(v.cohort===cohort&&v.mode===$('border').value&&v.inner===$('interior').checked&&v.n===$('omit').value)return;
  cohort=v.cohort;active('cohort',cohort);$('border').value=v.mode;$('interior').checked=v.inner;distribution();
  if(cohort){$('omit').value=v.n;$('localRange').checked=v.local;$('localRange').onchange();$('search').value=v.search;$('changes').open=v.open}
 },
 reset:()=>{$('interior').checked=false;$('changes').open=true;$('cohort').lastChild.click()}
};
$('omit').onchange=()=>{leave()};
buttons('cohort',['Original 6','New 44','All 50'],2,i=>{cohort=i;$('border').value='crop';distribution()});
$('interior').onchange=$('border').onchange=distribution;distribution();
function dxPlot(i){
 let dx=[0,4,12,24][i],rows=data.sea.filter(r=>r.dx===dx),vals=steps.map((_,j)=>rows.reduce((s,r)=>s+r['epe'+j],0)/6);
 function chart(a,l){
 const max=Math.max(...a)*1.2;
 const ps=a.map((v,j)=>[76+j*282/(a.length-1),157-126*v/max]);
 return '<svg viewBox="0 0 400 200">'+path('M49 31V157H384')+
  txt(41,35,fix(max,3),M,11,'end')+txt(41,161,'0',M,12,'end')+
  path('M'+ps.map(p=>p.join(' ')).join('L'),C,2)+
  ps.map(([x,y],j)=>dot(x,y,4,C)+txt(x+(j&&y-ps[j-1][1]>45?18:0),y-12,fix(a[j]),K,12)+txt(x,182,stepName(j+l),M,12)).join('')+'</svg>'
 }
 $('dxChart').innerHTML='<div class="split plotPair"><figure><figcaption>Initial estimate and updates · Mean EPE (px)</figcaption>'+chart(vals,0)+'</figure><figure><figcaption>Updates only · Mean EPE (px)</figcaption>'+chart(vals.slice(1),1)+'</figure></div>'
}
buttons('dx',['0 px','4 px','12 px','24 px'],3,dxPlot);dxPlot(3);

function lineChart(vals,selected,start=0,second=null,intervals=null){
 let max=Math.max(...vals,...(second||[]),...(intervals||[]).map(r=>r.p75),.00001)*1.2;
 let X=i=>48+310*i/(vals.length-1),Y=n=>171-144*n/max;
 let s=path('M28 12V171H380')+txt(17,175,'0'),labels='';
 for(let [set,color] of [[vals,C],[second,O]]){
 if(!set)continue;
 s+=path('M'+set.map((v,i)=>X(i)+' '+Y(v)).join('L'),color,2.5);
 set.forEach((v,i)=>{
 let x=X(i),y=Y(v),r=intervals?.[i];
 if(r)s+=path('M'+x+' '+Y(r.p25)+'V'+Y(r.p75),K,6);
 if(color===C&&[2,4].includes(i+start))s+=path('M'+x+' '+(y+9)+'V196','#99b0d3',1,'none','stroke-dasharray="4 4"')+(i+start===2?'<circle cx="'+x+'" cy="'+y+'" r="8" fill="none" stroke="'+C+'"/>':path('M'+(x-8)+' '+(y-8)+'h16v16h-16Z',O,1.5));
 s+=dot(x,y,i+start===selected?6:3,color);
 const below=second&&(color===C?set[i]<second[i]:set[i]<=vals[i]);
 const dropIn=i>0&&y-Y(set[i-1])>45,dropOut=i+1<set.length&&Y(set[i+1])-y>45;
 const labelX=x+(!below&&dropIn?18:below&&dropOut?-18:0);
 labels+=txt(labelX,r?Y(r.p75)-12:y+(below?21:-14),fix(v,r?2:3),color,14);
 if(color===C)s+=txt(x,215,stepName(i+start),M,15)
 })
 }
 return '<svg viewBox="0 0 400 228">'+s+labels+'</svg>'
}
let timeIndex=2;
function cost(t){
 timeIndex=t;
 let start=$('initial').checked?0:1;
 const rows=data.latency.slice(1+start),r=data.latency[t+1];
 const additional=$('compareCost').checked?get('summary','extra44').slice(start).map(a=>a.epe):null;
 $('timeChart').innerHTML='<div class="split plotPair"><figure><figcaption>Original 6 · Median time (ms) · Bars span P25–P75</figcaption>'+lineChart(rows.map(a=>a.median),t,start,null,rows)+'</figure><figure><figcaption>Mean EPE (px)　<span class="blue">Original 6</span>'+(additional?'<span class="orange">　New 44</span>':'')+'</figcaption>'+lineChart(rows.map(a=>a.epe6),t,start,additional)+'</figure></div>';
 $('timeRead').textContent=stepName(t)+'　Median '+fix(r.median,2)+' ms　P90 '+fix(r.p90,2)+' ms　Original 6 · Mean EPE '+fix(r.epe6)+' px';

}
function timeControls(){
 let start=$('initial').checked?0:1;
 timeIndex=Math.max(start,timeIndex);buttons('timeSteps',steps.slice(start),timeIndex-start,i=>cost(i+start));cost(timeIndex)
}
$('initial').onchange=timeControls;$('compareCost').onchange=()=>cost(timeIndex);timeControls();
// The book is a pilot example. The 44-image trend below stays independent.
let rankMetric='epe',bin=0;
buttons('rankTabs',['U rank','Error'],0,i=>$('rankLesson').querySelector('.duo').classList.toggle('showError',!!i));
buttons('rankUnit',['Mean EPE (px)','EPE > 1 px (%)'],0,i=>{rankMetric=i?'over1_pct':'epe';rankBars()});
const bins=data.quintiles.filter(a=>a.name==='book'&&a.region==='full'&&a.step===4);
let rankImages;
function rankBars(){
 const vals=bins.map(v=>v[rankMetric]),max=Math.max(...vals);
 buttons('rankBars',vals.map((v,i)=>'<span>Q'+(i+1)+'</span><i style="width:'+100*v/max+'%"></i><b>'+fix(v,rankMetric==='epe'?4:2)+'</b>'),bin,i=>{bin=i;paintRank()});
 paintRank()
}
function paintRank(){
 if(!rankImages)return;
 const [im,err,mask]=rankImages;
 for(let [id,pic] of [['rankMask',im],['rankError',err]]){
  const ctx=startCanvas($(id),512,320,1);
  ctx.drawImage(pic,0,0);
  ctx.fillStyle='rgba(255,255,255,.76)';
  for(let y=0;y<320;y++){
   let left=-1;
   for(let x=0;x<=488;x++){
    if(x<488&&mask[488*y+x]!==bin+1){if(left<0)left=x}
    else if(left>=0){ctx.fillRect(left,y,x-left,1);left=-1}
   }
  }
  hatch(ctx,488,24,320);cross(ctx,240,160,12)
 }
 $('rankRead').textContent='Q'+(bin+1)+' · '+(rankMetric==='epe'?fix(bins[bin].epe)+' px':fix(bins[bin].over1_pct,2)+'%')+'. The cross marks pixel (240, 160).'
}
async function rankLoad(){
 try{
  const [im,err]=await Promise.all([picture('book','rank4'),picture('book','error4'),script('assets/book/bins.js')]);
  rankImages=[im,err,bytes(window.BOOK_BINS)];statusBox('rank','');paintRank()
 }catch{statusBox('rank','Could not load the quintile maps. The data are still available.',rankLoad)}
}
rankBars();near('rankLesson',rankLoad);
function trend(t){
 let rows=get('summary','extra44'),X=i=>50+i*100,Y=v=>151-v*184;
 let band=rows.map((a,i)=>[X(i),Y(a.rho_hi)]).concat(rows.map((a,i)=>[X(i),Y(a.rho_lo)]).reverse());
 let s=path('M20 151H480',M)+txt(12,155,'0')+path('M'+band.join('L')+'Z','none',0,'#dce9ff')+path('M'+rows.map((a,i)=>[X(i),Y(a.rho_mean)]).join('L'),C,3);
 rows.forEach((a,i)=>{s+=dot(X(i),Y(a.rho_mean),i===t?7:4,i===t?O:C)+txt(X(i),Y(a.rho_hi)-12,sign(a.rho_mean,3),K,17)+txt(X(i),207,stepName(i),M,16)});
 $('trend').innerHTML='<svg viewBox="0 0 500 222">'+s+'</svg><p class="small">'+stepName(t)+' · 95% interval ['+sign(rows[t].rho_lo,3)+', '+sign(rows[t].rho_hi,3)+'] · '+rows[t].positive_rho+' images with ρ > 0</p>';
 $$('#trend circle').forEach((el,i)=>el.onclick=()=>$('uSteps').children[i].click())
}
let ut=4,metricKey='epe';
const extra=get('per_image','extra44'),qs=get('quintiles','extra44');
options('uCase',[['all','Mean of 44 new images'],['except','Without the moon · 43 images'],...extra.filter(a=>a.step===0).map(a=>[a.name,titleOf(a.name)])],'all');
function qPlot(){
 let key=$('uCase').value;
 let records=qs.filter(a=>a.step===ut&&(key==='all'||(key==='except'?a.name!=='fullmoon':a.name===key)));
 let vs=[1,2,3,4,5].map(q=>records.filter(a=>a.quintile===q).reduce((v,r)=>v+r[metricKey],0)/(records.length/5));
 let selected=extra.filter(a=>a.step===ut&&(key==='all'||(key==='except'?a.name!=='fullmoon':a.name===key)));
 let rho=selected.reduce((v,r)=>v+r.rho,0)/selected.length;
 $('qChart').innerHTML=bars(['Q1 low U','Q2','Q3','Q4','Q5 high U'],vs,-1,metricKey==='epe'?4:2);
 $('uNote').textContent=(key==='except'?'All 44 · Mean ρ '+sign(get('summary','extra44')[ut].rho_mean,3)+' · Excluding Moon · ':'')+stepName(ut)+' · '+selected.length+(selected.length===1?' image':' images')+(selected.length===1?' · ρ ':' · Mean ρ ')+sign(rho,3)+' · Q5 − Q1 = '+sign(vs[4]-vs[0])+(metricKey==='epe'?' px':' percentage points');
 if($('rhoPicked'))$('rhoPicked').textContent=key==='all'?'Showing all 44 new images':key==='except'?'Showing 43 images (excl. Moon)':titleOf(key)+' · ρ = '+sign(rho,3);
 chosen('#rho',key)
}
function rhoPlot(t){
 ut=t;trend(t);let list=extra.filter(a=>a.step===t).map(a=>({n:a.name,v:a.rho}));
 $('rho').innerHTML='<div class="between rhoMeta"><p class="small">Select a dot to see the quintiles for that image. <span class="rhoKey"><i class="pos"></i>ρ &gt; 0</span><span class="rhoKey"><i class="neg"></i>ρ ≤ 0</span> · Dashed line: ρ = 0</p><span id="rhoPicked" class="small num"></span></div>';
 dots($('rho'),list,-1,1,n=>{$('uCase').value=n;qPlot()});qPlot()
}
buttons('uMetric',['Mean EPE (px)','EPE > 1 px (%)'],0,i=>{metricKey=i?'over1_pct':'epe';qPlot()});
$('uCase').onchange=qPlot;buttons('uSteps',steps,4,rhoPlot);rhoPlot(4);

// Extended 0..12 iterations, texture diagnostics, and Middlebury non-rigid control
if(ext){
 const extOpts=[
  {label:'All 50',title:'All 50 synthetic-shift images · Mean EPE (px)',vals:ext.groups.all50.epe,note:'Step 2: 0.3440 → Step 4: 0.3330 → Step 8: 0.4581 → Step 12: 0.5156 px (2 improved / 48 worsened from 4 → 12).'},
  {label:'Excl. Moon (49)',title:'49 images excluding Moon · Mean EPE (px)',vals:ext.groups.all49_no_moon.epe,note:'Step 2: 0.1207 → Step 4: 0.1832 → Step 8: 0.3184 → Step 12: 0.3752 px (1 improved / 48 worsened from 4 → 12).'},
  {label:'Book',title:'Book cover · Mean EPE (px)',vals:ext.featured.book.epe,note:'Book cover drifts steeply after step 2 (0.1560 → 0.4792 px at step 4) and plateaus near 0.75 px through step 12.'},
  {label:'Scissors',title:'Scissors · Mean EPE (px)',vals:ext.featured.scissors.epe,note:'Scissors is the lone synthetic-shift image that keeps improving monotonically all the way to step 12 (0.0359 → 0.0204 → 0.0177 px).'},
  {label:'Flower',title:'Flower · Mean EPE (px)',vals:ext.featured.flower.epe,note:'Flower improves from step 2 to 4 (0.0561 → 0.0360 px) but drifts >10× higher by step 12 (0.3921 px) past the 4-step training horizon.'},
  {label:'Middlebury (8)',title:'Middlebury 8 real/3D scenes · Mean EPE (px)',vals:ext.middlebury.summary.epe,note:'On real/3D motion, EPE improves through step 4 (0.2537 → 0.2396 px, 7/8 improve) and flattens slightly upward by step 12 (0.2410 px, 6/8 worsen).'}
 ];
 let extIdx=0;
 function drawExtCurve(){
  const opt=extOpts[extIdx],zero=$('extZero').checked,start=zero?0:1;
  const ys=opt.vals.slice(start),n=ys.length,max=Math.max(...ys,.01)*1.18;
  const X=i=>48+332*i/(n-1),Y=v=>172-140*v/max;
  const x4=X(4-start);
  let s=path('M42 24V172H388')+txt(34,28,fix(max,max<1?3:2),M,11,'end')+txt(34,176,'0',M,11,'end');
  s+=path('M'+x4+' 24V172',O,1.2,'none','stroke-dasharray="4 3"')+txt(x4+4,34,'Trained iters=4',O,10,'start');
  s+=path('M'+ys.map((v,i)=>X(i)+' '+Y(v)).join('L'),C,2.4);
  const marks=zero?[0,2,4,8,12]:[1,2,4,8,12];
  ys.forEach((v,i)=>{
   const st=i+start,x=X(i),y=Y(v),col=st===4?O:st===2?C:st===12?'#142340':C;
   s+=dot(x,y,[2,4,12].includes(st)?4.5:2.8,col);
   if(marks.includes(st)){
    const ly=st===4?y+17:(st===2&&i+2<n&&Y(ys[i+2])<y-12?y+16:y-10);
    const lx=st===12?x-4:st===0?x+8:x;
    s+=txt(lx,clamp(ly,36,164),fix(v,v>=10?2:3),col,11,st===12?'end':'middle');
   }
   if(st===0||st===1||st%2===0)s+=txt(x,191,st===0?'0':String(st),M,11);
  });
  s+=txt(215,212,'Update step',M,12);
  $('extCurveTitle').textContent=opt.title;
  $('extCurve').innerHTML='<svg viewBox="0 0 400 222">'+s+'</svg>';
  $('extRead').textContent=opt.note;
 }
 function drawExtHist(){
  const counts=ext.groups.all50.best,max=Math.max(...counts);
  const bw=20,gap=6,x0=42;
  let s=path('M36 24V172H386')+txt(28,28,String(max),M,11,'end')+txt(28,176,'0',M,11,'end');
  counts.forEach((c,i)=>{
   const x=x0+i*(bw+gap),h=c/max*134,y=172-h,col=i>=1&&i<=5?C:O;
   if(c)s+=rect(x,y,bw,h,col,3)+txt(x+bw/2,y-6,String(c),K,11);
   else s+=rect(x,170,bw,2,'#dce4f1');
   s+=txt(x+bw/2,191,String(i),M,11);
  });
  s+=txt(212,212,'Best step per image (0–12)',M,12);
  $('extHist').innerHTML='<svg viewBox="0 0 400 222">'+s+'</svg>';
 }
 buttons('extTab',['Steps 0–12','Texture & drift'],0,i=>{$('extPane0').hidden=!!i;$('extPane1').hidden=!i});
 buttons('extSeries',extOpts.map(o=>o.label),0,i=>{extIdx=i;drawExtCurve()});
 $('extZero').onchange=drawExtCurve;
 drawExtCurve();drawExtHist();

 // Part 02: Texture & drift diagnosis
 let diagIdx=0;
 function drawDiag(){
  const mode=diagIdx;
  if(mode<2){
   const d=mode===0?ext.diag.all49_no_moon:ext.diag.all50;
   const lbls=['Step 2','Step 4','Step 12'],max=Math.max(...d.low,...d.high)*1.22;
   let s=path('M44 26V174H384')+txt(36,30,fix(max,2),M,11,'end')+txt(36,178,'0',M,11,'end');
   s+=rect(118,8,12,10,'#7fa2e0',2)+txt(135,17,'Low-texture (bottom 25%)',M,11,'start');
   s+=rect(272,8,12,10,O,2)+txt(289,17,'High-texture (top 25%)',M,11,'start');
   lbls.forEach((lab,i)=>{
    const cx=104+i*112,bw=30;
    const h1=d.low[i]/max*138,h2=d.high[i]/max*138;
    s+=rect(cx-bw-2,174-h1,bw,h1,'#7fa2e0',3)+txt(cx-bw/2-2,168-h1,fix(d.low[i],3),K,10);
    s+=rect(cx+2,174-h2,bw,h2,O,3)+txt(cx+bw/2+2,168-h2,fix(d.high[i],3),K,10);
    s+=txt(cx,194,lab,M,12);
   });
   $('diagChart').innerHTML='<svg viewBox="0 0 400 208">'+s+'</svg>';
   $('diagRead').textContent=mode===0
    ?('Excluding Moon (49 images), high-texture pixels have higher error and larger 2→4 drift (+0.0701 px) than low-texture pixels (+0.0469 px). High-texture pixels worsen on '+d.high_wors+'/49 images vs. '+d.low_wors+'/49 for low-texture.')
    :('Across all 50 images, Moon inflates both quartiles via its 96.8% flat dark sky, yet high-texture pixels still exceed low-texture error at steps 4 and 12 ('+fix(d.high[1],4)+' vs. '+fix(d.low[1],4)+' px at step 4).');
  }else{
   const keys=['book','sheep','teddy','flower','llama','scissors'];
   const max=Math.max(...keys.flatMap(k=>[ext.featured[k].low4,ext.featured[k].high4]))*1.18;
   let s=path('M44 26V174H388')+txt(36,30,fix(max,2),M,11,'end')+txt(36,178,'0',M,11,'end');
   s+=rect(118,8,12,10,'#7fa2e0',2)+txt(135,17,'Low-texture EPE (Step 4)',M,11,'start');
   s+=rect(272,8,12,10,O,2)+txt(289,17,'High-texture EPE (Step 4)',M,11,'start');
   keys.forEach((k,i)=>{
    const f=ext.featured[k],cx=76+i*54,bw=18;
    const h1=f.low4/max*138,h2=f.high4/max*138;
    s+=rect(cx-bw-1,174-h1,bw,h1,'#7fa2e0',2)+rect(cx+1,174-h2,bw,h2,O,2);
    if(f.high4>0.2)s+=txt(cx+bw/2+1,168-h2,fix(f.high4,2),K,10);
    s+=txt(cx,194,titleOf(k).split(' ')[0],M,11);
   });
   $('diagChart').innerHTML='<svg viewBox="0 0 400 208">'+s+'</svg>';
   $('diagRead').textContent='On Book cover, step 4 error on the marbled pattern (0.7454 px) is 3.6× larger than on the flat yellow desk (0.2056 px), with 2→4 drift (+0.281, +0.211) px across both axes.';
  }
  const arch=['book','scissors','fullmoon'];
  $('diagTable').innerHTML=table(['Scene','Flat','Low 4','High 4','2→4 drift','Step 12'],arch.map(k=>{
   const f=ext.featured[k];
   return [titleOf(k),fix(f.flat_pct,1)+'%',fix(f.low4,3),fix(f.high4,3),'('+sign(f.drift24[0],2)+', '+sign(f.drift24[1],2)+')',fix(f.epe[12],3)]
  }));
 }
 buttons('diagMode',['49 images (excl. Moon)','All 50 images','Original 6 breakdown'],0,i=>{diagIdx=i;drawDiag()});
 drawDiag();

 // Panel 5: Middlebury non-rigid ground-truth control
 const mb=ext.middlebury,mbS=mb.summary;
 $('mbCompare').innerHTML=
  metric('Step 2 → 4 improved',mbS.imp24+' / '+mbS.count+' <small>vs. 24/50</small>','green')+
  metric('Step 4 → 12 worsened',mbS.wors412+' / '+mbS.count+' <small>vs. 48/50</small>','orange')+
  metric('Step 4 mean ρ(U, EPE)',sign(mbS.rho[4],3)+' <small>vs. −0.092</small>','blue')+
  metric('U↓ & EPE↑ (2 → 4)',fix(mbS.u_down_e_up,2)+'% <small>vs. 27.13%</small>','orange');
 let mbMode=0,mbPick=0;
 const mbNotes={
  Dimetrodon:'Smooth non-rigid creature motion (max 4.7 px): improves to step 4 (0.1328 px) then drifts slightly; U is negatively correlated (ρ = −0.192).',
  Grove2:'3D tree parallax with thin branches (max 5.0 px): best at step 4 (0.1489 px); U remains positively correlated (ρ = +0.213).',
  Grove3:'Heavy foliage occlusion & large 3D motion (max 18.6 px): keeps improving gently through step 12 (0.4732 px) with strong positive ρ = +0.358.',
  Hydrangea:'Rotating 3D petals (max 11.1 px): only Middlebury scene that slightly worsens 2→4 (0.1967 → 0.1976 px), yet highest U correlation (ρ = +0.468).',
  RubberWhale:'Real captured multi-object toys (max 4.6 px): improves 2→4 (0.1227 → 0.1203 px), worsens by step 12 (0.1258 px); ρ = −0.081.',
  Urban2:'Large-displacement 3D city parallax (max 22.2 px): largest benefit from extra steps (0.3004 → 0.2719 → 0.2543 px) with ρ = +0.384.',
  Urban3:'Complex urban occlusions (max 17.6 px): strong 2→4 gain (0.3586 → 0.3171 px), peaks at step 5, then drifts slightly; ρ = +0.276.',
  Venus:'Slanted 3D planes (max 9.4 px): improves 2→4 (0.2632 → 0.2539 px) then edges up to 0.2583 px at step 12; ρ = −0.079.'
 };
 function drawMb(){
  const sc=mb.scenes;
  let s='';
  if(mbMode===0){
   const max=Math.max(...sc.flatMap(r=>[r.epe[2],r.epe[4],r.epe[12]]))*1.15;
   const X=v=>96+v/max*276;
   s+=txt(96,14,'● Step 2   ■ Step 4   ◆ Step 12 · Mean EPE (px)',M,11,'start');
   s+=path('M96 24V228H380')+txt(96,243,'0',M,11)+txt(X(max/2),243,fix(max/2,2),M,11)+txt(372,243,fix(max,2),M,11);
   sc.forEach((r,i)=>{
    const y=38+i*24,x2=X(r.epe[2]),x4=X(r.epe[4]),x12=X(r.epe[12]);
    s+='<g class="mbRow'+(i===mbPick?' lit':'')+'" data-mb="'+i+'">';
    s+=rect(2,y-11,384,22,i===mbPick?'#eef4ff':'transparent',5);
    s+=txt(88,y+4,r.name,i===mbPick?C:K,12,'end');
    s+=path('M'+Math.min(x2,x4,x12)+' '+y+'H'+Math.max(x2,x4,x12),'#8ba1c5',2.2);
    s+=dot(x2,y,4.2,C)+rect(x4-3.8,y-3.8,7.6,7.6,O);
    s+='<polygon points="'+x12+','+(y-4.5)+' '+(x12+4.5)+','+y+' '+x12+','+(y+4.5)+' '+(x12-4.5)+','+y+'" fill="'+K+'"/>';
    s+='</g>';
   });
  }else{
   const X=v=>238+v*134;
   s+=txt(96,14,'Step 4 Spearman ρ(U, EPE) · Blue > 0, Orange ≤ 0',M,11,'start');
   s+=path('M238 24V228',M,1,'none','stroke-dasharray="4 3"')+path('M104 228H372')+txt(104,243,'−1',M,11)+txt(238,243,'0',M,11)+txt(372,243,'+1',M,11);
   sc.forEach((r,i)=>{
    const y=38+i*24,v=r.rho[4],x=X(v),col=v>0?C:O;
    s+='<g class="mbRow'+(i===mbPick?' lit':'')+'" data-mb="'+i+'">';
    s+=rect(2,y-11,384,22,i===mbPick?'#eef4ff':'transparent',5);
    s+=txt(88,y+4,r.name,i===mbPick?C:K,12,'end');
    s+=rect(Math.min(238,x),y-5,Math.abs(x-238),10,col,2)+txt(v>0?x+6:x-6,y+4,sign(v,3),col,11,v>0?'start':'end');
    s+='</g>';
   });
  }
  $('mbChart').innerHTML='<svg viewBox="0 0 390 252">'+s+'</svg>';
  $('mbTable').innerHTML=table(['Scene','Max GT','Step 2','Step 4','Step 12','Best','ρ₄'],sc.map(r=>[
   r.name,fix(r.max_gt,1)+' px',fix(r.epe[2]),fix(r.epe[4]),fix(r.epe[12]),String(r.best),sign(r.rho[4],3)
  ]));
  function pickMb(k){
   mbPick=k;
   const r=sc[k];
   $('mbRead').textContent=r.name+' ('+r.w+'×'+r.h+') · '+mbNotes[r.name];
   $$('#mbChart .mbRow').forEach((el,j)=>{el.classList.toggle('lit',j===k);el.querySelector('rect').setAttribute('fill',j===k?'#eef4ff':'transparent')});
   $$('#mbTable tbody tr').forEach((tr,j)=>tr.classList.toggle('lit',j===k));
  }
  $$('#mbChart .mbRow').forEach((g,j)=>{g.style.cursor='pointer';g.onclick=()=>pickMb(j)});
  $$('#mbTable tbody tr').forEach((tr,j)=>{tr.style.cursor='pointer';tr.onclick=()=>pickMb(j)});
  pickMb(mbPick);
 }
 buttons('mbMetric',['EPE: Steps 2 → 4 → 12','Uncertainty ρ(U, EPE)'],0,i=>{mbMode=i;drawMb()});
 drawMb();
}
});
near('uncertainty',openStats);
near('cost',openStats);
near('extended',openStats);
near('realCheck',openStats);

// Resolve lazy chart heights before scrolling to sections below them.
for(const hash of ['#cost','#uncertainty','#extended','#realCheck','#video','#resources']){
 const target=$(hash.slice(1));
 if(location.hash===hash)openStats().then(()=>{
  if(location.hash===hash)target.scrollIntoView({behavior:'instant'});
 });
 for(const link of $$('a[href="'+hash+'"]')){
  link.addEventListener('click',async e=>{
   if(e.defaultPrevented||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
   e.preventDefault();
   await openStats();
   if(location.hash!==hash)location.hash=hash;
   else target.scrollIntoView();
  });
 }
}
