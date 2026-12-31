'use strict';
const scenes=['book','scissors','sheep','teddy','flower','llama','fullmoon'],sceneNames=['Book','Scissors','Sheep','Bear scene','Flower','Llama','Moon'];
const titleOf=n=>sceneNames[scenes.indexOf(n)]||n;
let loadNumbers=()=>script('assets/numbers.js').then(()=>window.TABLES);
const sectionsReady=new Map();
function near(id,fn){
 let started=false;
 function run(){if(!started){started=true;sectionsReady.set(id,Promise.resolve(fn()))}return sectionsReady.get(id)}
 let io=new IntersectionObserver(entries=>{if(entries[0].isIntersecting){io.disconnect();run()}},{rootMargin:id==='compare'?'40px':'320px'});
 io.observe($(id));return run
}
let truthN='book',tx=240,ty=160,tt=4,tv=0,tseq=0;
let invalidTruth=false;
const mask=bytes(META.motion.mask), pixelMask=bytes(META.motion.pixels);
function inToy(x,y){
 if(x<0||y<0||x>=484||y>=384)return false;
 const k=Math.floor(y)*512+Math.floor(x);return !!(pixelMask[k>>3]&(128>>(k%8)))
}
async function truthPaint(){
 const n=truthN,{w,h}=META[n],idx=++tseq,toy=n==='motion',dx=toy?28:24;
 $('cropLabel').hidden=document.querySelector('.crop').hidden=toy;
 try{
 let [im]=await Promise.all([picture(n,['a','b','error'+tt][tv]),grid(n,tt)]);
 if(idx!==tseq)return;
 const c=startCanvas($('truth'),w,h);c.drawImage(im,0,0);
 const q=query(n,tt,tx,ty),valid=!invalidTruth&&(toy?mask[ty/4*128+tx/4]:tx<488);
 if(!toy)hatch(c,tv===1?0:488,24,320);
 else if(tv!==2){
  c.fillStyle='#b2bed5ae';
  for(let y=0;y<h;y+=4)for(let x=0;x<w;x+=4)if(!inToy(x-(tv===1?28:0),y))c.fillRect(x,y,4,4)
 }
 if(valid&&tv!==2){
  let X=tv===1?tx+dx:tx;vec(c,tx,ty,tx+dx,ty);target(c,X,ty,'#3158bc',5);
  if(tv===1)circle(c,q.X,q.Y,3,'#ed8134')
 }else if(valid)target(c,tx,ty,'#3158bc',5);
 $('truthTitle').textContent=toy?'The bear moves 28 px to the right':'Two crops, 24 px apart';
 $('truthDesc').textContent=toy?'The book stays still. Select a point on the bear. We score only foreground pixels visible in both frames.':'Frame A uses the rightmost 512 columns of a 536 × 320 image. Frame B uses the leftmost 512. The last 24 columns of A have no match in B.';
 $('truthRead').textContent=(invalidTruth?'No match':'Source ('+tx+', '+ty+')')+'　'+(valid?'Ground truth ('+(tx+dx)+', '+ty+')\nEPE '+fix(q.e)+' px':'Excluded from scoring');
 let means=toy?META.motion.epe:[13.1260,.7330,.1560,.2700,.4792];
 $('truthMeans').textContent=(toy?'Foreground':'Overlap')+' mean EPE '+fix(means[tt])+' px. '+(tv===2?'Purple marks 0 px, yellow marks 1 px or more.':tv===1?'Blue marks the true endpoint, orange the prediction.':'The arrow shows the true shift.');statusBox('truth','')
 }catch(e){if(idx===tseq){$('truth').width=1;for(let id of ['truthRead','truthTitle','truthDesc','truthMeans'])$(id).textContent='';statusBox('truth','Could not load image',truthPaint)}}
}
buttons('truthMode',['Crops +24 px','Bear +28 px'],0,i=>{truthN=i?'motion':'book';invalidTruth=false;[tx,ty]=i?[256,192]:[240,160];truthPaint()});
buttons('truthViews',['Source','Target','Error map'],0,i=>{invalidTruth=false;tv=i;truthPaint()});
buttons('truthSteps',steps,4,i=>{tt=i;truthPaint()});
$('cropDrag').oninput=()=>{
 const value=+$('cropDrag').value;
 document.querySelector('.crop').style.setProperty('--shift',value*.044776+'%');
 $('cropRead').textContent='Offset between crops · '+fix(value*.24,1)+' px'+(value===100?' · Crops aligned':' · Drag right to align')
};
function locate(x,y,w,h,dx){
 if(x<0||x>=w-dx||y<0||y>=h)return null;
 return [snap(x,w-dx),snap(y,h)]
}
onPoint('truth',()=>[tx,ty],(x,y,abs)=>{
 let {w,h}=META[truthN],dx=truthN==='motion'?28:24;
 let pt=locate(abs?x:x*w-(tv===1?dx:0),abs?y:y*h,w,h,dx);
 if(pt&&truthN==='motion'){
  const px=abs?x:x*w-(tv===1?dx:0),py=abs?y:y*h;
  if(!inToy(px,py))pt=null;
  else if(!mask[pt[1]/4*128+pt[0]/4]){
   let best=Infinity;pt=null;
   mask.forEach((v,i)=>{if(!v)return;const X=i%128*4,Y=Math.floor(i/128)*4,d=Math.hypot(X-px,Y-py);if(d<best){best=d;pt=[X,Y]}})
  }
 }
 invalidTruth=!pt;if(pt)[tx,ty]=pt;truthPaint()
});
function hatch(c,x,w,h){
 c.save();c.beginPath();c.rect(x,0,w,h);c.clip();c.fillStyle='#cfd5e0';c.fillRect(x,0,w,h);
 for(let y=-w;y<h+w;y+=9)line(c,x,y,x+w,y+w,'#79859a',1.5);c.restore()
}
const layerNames=['flow','error','u','rank','a','b'];
const lab={n:'book',x:240,y:160,l:2,r:4,layer:'error',swipe:false,detail:false,vectors:true,invalid:false,inner:false,pan:false,side:0};
let labSeq=0,transform={x:0,y:0,s:1};
let guide=1,drag,wasDrag=false,ready=false;
let tutorial,exploration;
const saved={},returns=[];
let nextEntry=0;
function captureLab(){
 return {data:{...lab},guide,zoom:$('zoom').selectedIndex,cut:$('curtain').value}
}
function restoreLab(s){
 Object.assign(lab,s.data);guide=s.guide;$('zoom').selectedIndex=s.zoom;
 $('curtain').value=s.cut;renderLab()
}
function backLabel(){
 const dest=returns.at(-1);
 $('returnTo').hidden=!dest;
 if(dest)$('returnTo').textContent='Back to '+dest.title
}
function saveBack(el=document.activeElement,title){
 const src=el.closest('#video,#stats,#method,#paper,#lab,#flow');
 const entry=++nextEntry;
 history.replaceState({...history.state,experimentSource:entry},'');
 returns.push({entry,el,title:title||({method:'Method',stats:'Analysis',paper:'Paper results',lab:'Lab',flow:'Flow demo'})[src?.id]||'previous view',top:el.getBoundingClientRect().top,
   time:src?.id==='video'?movie.currentTime:null,
   lab:captureLab(),tutorial,exploration,area:statView?.capture(),hero:[fx,fy,ft,view,showB]});
 history.pushState({experiment:entry},'',location.href);
 backLabel()
}
function restoreBack(){
 const item=returns.pop();if(!item)return;
 backLabel();tutorial=item.tutorial;exploration=item.exploration;restoreLab(item.lab);
 if(item.area)statView.restore(item.area);
 if(item.time!==null){movie.pause();if(Math.abs(movie.currentTime-item.time)>.02)movie.currentTime=item.time}
 [fx,fy,ft,view,showB]=item.hero;stopFlow();paintFlow();
 requestAnimationFrame(()=>{
  item.el.focus({preventScroll:true});scrollTo({top:scrollY+item.el.getBoundingClientRect().top-item.top,behavior:'instant'})
 })
}
$('returnTo').onclick=()=>history.back();
// A new fragment can also fire popstate. Only a tagged source is a return.
function discardReturns(){returns.length=0;backLabel()}
document.addEventListener('click',e=>{
 if(returns.length&&e.button===0&&!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&!e.altKey&&e.target.closest('a[href^="#"]'))discardReturns()
},true);
addEventListener('popstate',e=>{
 if(!returns.length)return;
 const index=returns.findIndex(item=>item.entry===e.state?.experimentSource);
 if(index<0){discardReturns();return}
 returns.length=index+1;
 restoreBack()
});
function resetView(){
 lab.cx=lab.cy=null;lab.pan=false;lab.swipe=false;lab.side=0;lab.invalid=false;lab.detail=false;
 $('zoom').selectedIndex=0;$('curtain').value=50
}
function anchor(n){
 return n==='scissors'?[240,132]:[240,160]
}
function choose(n,point=anchor(n)){
 resetView();lab.n=n;[lab.x,lab.y]=point;
}
function resumeGuide(){
 if(guide)return;
 exploration=captureLab();
 if(tutorial)restoreLab(tutorial);else goStep(1)
}
function goStep(k){
 guide=k;lab.inner=false;lab.l=2;lab.r=4;
 choose(k===3?'scissors':'book',k===2?[40,40]:undefined);
 lab.layer='error';
 renderLab()
}
function sample(i,open=false,inner=false,remember=true){
 if(open){if(remember)saveBack();if(guide)tutorial=captureLab();else exploration=captureLab()}
 else if(!lab.invalid)saved[lab.n]=[lab.x,lab.y];
 $('sampleSheet').close();let n=scenes[i];choose(n,open?undefined:saved[n]);guide=0;
 if(open)Object.assign(lab,{inner,l:2,r:4,layer:'error'});
 renderLab();if(open)jump('compare')
}
buttons('labMode',['Examples','Explore'],0,i=>{
 if(!i){resumeGuide();return}
 if(guide===0)return;
 if(guide)tutorial=captureLab();
 if(exploration){restoreLab(exploration);return}
 guide=0;lab.layer='error';renderLab()
});
for(const card of $$('#preview button')){
 card.onclick=()=>{
  if(!guide)exploration=captureLab();
  goStep(Number(card.dataset.example))
 }
}
function selectPoint(k){
 guide=k;
 [lab.x,lab.y]=k===2?[40,40]:anchor(lab.n);
 lab.cx=lab.cy=null;lab.invalid=false;
 renderLab()
}
buttons('guideCases',['Near center','Top left','Rivet'],0,i=>selectPoint(i+1));
async function allStats(){
 await loadBaseStats();
 if(!statView){jump('stats');return}
 statView.reset();
 jump('stats')
}
$('swapSample').onclick=()=>{$('sampleSheet').append($('samples'));$('sampleSheet').showModal()};
$('sampleSheet').onclose=()=>$('sampleDock').append($('samples'));
$('closeSheet').onclick=()=>$('sampleSheet').close();
function syncLab(){
 active('labMode',guide?0:1);active('samples',scenes.indexOf(lab.n));active('layers',layerNames.indexOf(lab.layer));
 $('advanced').hidden=$('rounds').hidden=$('swapSample').hidden=!!guide;
 active('preview',guide?(guide===3?1:0):-1);
 $('guideCases').hidden=!guide;
 const spots=$('guideCases').children;
 spots[0].hidden=spots[1].hidden=guide===3;
 spots[2].hidden=guide!==3;
 const [ax,ay]=anchor(lab.n);
 const atAnchor=lab.x===ax&&lab.y===ay;
 const atCorner=lab.x===40&&lab.y===40&&lab.n==='book';
 active('guideCases',lab.invalid?-1:atAnchor?(guide===3?2:0):atCorner?1:-1);
 $('labTitle').textContent=!guide?'Compare prediction steps':guide===3?'Did EPE fall at every pixel?':'Did EPE rise at every pixel?';
 const focus=['Compare two repeats of the cover pattern.','Inspect the edge of the blade.','Trace the outline of the sheep.','Compare the fur with the background.','Check the edges of the petals.','Inspect fine hairs along the outline.','Compare the moon with the dark background.'][scenes.indexOf(lab.n)];
 $('labPrompt').textContent=!guide?focus:guide===3?'EPE fell at 76.99% of valid pixels.':'EPE fell at 21.33% of valid pixels.';
 $('labScope').textContent=titleOf(lab.n)+' · 4 px grid · '+(lab.inner?'Interior 424×256':'Overlap 488×320');
 active('inputLayers',layerNames.indexOf(lab.layer)-3);
 $('left').value=lab.l;$('right').value=lab.r;$('inside').checked=lab.inner;
 $('detail').hidden=lab.n!=='scissors'||lab.layer!=='error';
 $('detail').textContent=lab.detail?'Use 0–1 px scale':'Use 0–0.10 px scale';
 $('detail').classList.toggle('highlight',!lab.detail);
 $('vectors').hidden=lab.layer!=='flow';
 $('vectors').setAttribute('aria-pressed',lab.vectors);
 const single=['a','b'].includes(lab.layer);
 const pair=document.querySelector('.comparePair');
 pair.classList.toggle('single',single);pair.classList.toggle('swipe',lab.swipe&&!single);pair.classList.toggle('right',lab.side===1);
 $('compareMode').hidden=single;$('curtain').hidden=!lab.swipe||single;
 $('compareMode').textContent=lab.swipe?'Side by side':'Swipe view';
 $('restore').hidden=!!guide;
 $('zoomLabel').hidden=!!guide;
 $('move').hidden=!!guide||$('zoom').selectedIndex===0;
 $('move').disabled=$('zoom').selectedIndex===0;$('move').setAttribute('aria-pressed',lab.pan);pair.classList.toggle('pan',lab.pan);
 $('compareNames').innerHTML=single?(lab.layer==='a'?'Source A':'Target B'):'<b>● '+stepName(lab.l)+'</b><b>■ '+stepName(lab.r)+'</b>';
 $('mobileSides').hidden=single;
 [...$('mobileSides').children].forEach((b,i)=>b.textContent=i===2?'Swipe':stepName(i?lab.r:lab.l));
 active('mobileSides',lab.swipe?2:lab.side)
}
buttons('mobileSides',['','',''],0,i=>{lab.swipe=i===2;lab.side=i===1?1:0;renderLab()});
function plotTarget(qs,all){
 const {l,r}=lab;
 const baseR=lab.n==='scissors'?.125:1.25;
 const span=list=>Math.max(...list.map(q=>Math.max(Math.abs(q.u-24),Math.abs(q.v))*1.25));
 let R=all?Math.max(.125,span(qs)):Math.max(baseR,span([qs[l],qs[r]]));
 let s=rect(0,0,440,290,'#f6f8fd',10),h=110,w=220,cy=134;
 for(let i=-5;i<=5;i++){
 let v=i*22,b=i===0?'#8da1c3':'#dce4f1';
 s+=path('M110 '+(cy+v)+'H330M'+(220+v)+' 24V244',b);
 if(i%2===0||Math.abs(i)===5){
  let label=Number((R*i/5).toPrecision(2));
  if(i%2===0)s+=txt(220+v,260,label,M,11)+txt(101,cy+v+4,label,M,11,'end')
 }
 }
 s+=path('M212 134h16M220 126v16',K,2.4)+(all?'':txt(220,16,'Positive y points down',M,12));
 let outside=false;
 let ps=qs.map(q=>[220+(q.u-24)/R*h,cy+q.v/R*h]);
 if(all)s+=path('M'+ps.map(p=>p.join(' ')).join('L'),'#8194b7',1.4,'none','stroke-dasharray="3 3"');
 const selPos={};
 ps.forEach(([X,Y],i)=>{
 if(!all&&i!==l&&i!==r)return;
 let color=i===l?C:i===r?O:M;
 const scale=Math.max(1,Math.abs(X-220)/h,Math.abs(Y-cy)/h);
 let px=220+(X-220)/scale,py=cy+(Y-cy)/scale;
 if(scale>1){outside=true;
 let angle=Math.atan2(Y-cy,X-220);
 s+=path('M'+(px-11*Math.cos(angle-.45))+' '+(py-11*Math.sin(angle-.45))+'L'+px+' '+py+'L'+(px-11*Math.cos(angle+.45))+' '+(py-11*Math.sin(angle+.45)),color,2);
 }
 if(i===l||i===r)s+=path('M220 134L'+px+' '+py,color,2);
 s+=i===r?rect(px-4,py-4,8,8,O):dot(px,py,4,color);
 if(all){
 let lx=48+86*i;
 s+=path('M'+px+' '+py+'L'+lx+' 21',color,1,'none','stroke-dasharray="3 4"')+txt(lx,15,stepName(i),color,13)
 }else selPos[i]=[px,py,color];
 });
 if(!all){
  const place=(i,other)=>{
   const [px,py,color]=selPos[i],dx=px-220,dy=py-cy,dist=Math.hypot(dx,dy);
   const a=dist>4?Math.atan2(dy,dx):(i===l?-Math.PI/4:Math.PI/4);
   let lx=px+Math.cos(a)*14,ly=py+Math.sin(a)*14+4;
   if(Math.abs(lx-220)<16&&Math.abs(ly-cy)<16){lx=px+(dx<0?-14:14);ly=py+(i===l?-12:16)}
   return {i,lx:clamp(lx,118,322),ly:clamp(ly,34,240),align:lx>=px?'start':'end',color};
  };
  const a=place(l),b=place(r);
  if(Math.abs(a.lx-b.lx)<18&&Math.abs(a.ly-b.ly)<14){a.ly=clamp(a.ly-10,34,240);b.ly=clamp(b.ly+10,34,240)}
  for(const p of [a,b])s+=txt(p.lx,p.ly,p.i,p.color,12,p.align);
 }
 s+=txt(220,282,(outside?'Outliers shown at edge · ':'')+'Range ±'+Number(R.toPrecision(4))+' px',K,13);
 return s
}
function drawVectors(c,stepIdx,zoom){
 const gap=zoom>=4?16:zoom>=2?24:48,maxLen=gap*.72,scale=.85,w=1.5/zoom,head=5/zoom;
 c.save();c.beginPath();c.rect(0,0,488,320);c.clip();
 for(const [col,lw] of [['#101b3466',w+1.4/zoom],['#ffffffe0',w]]){
  c.strokeStyle=col;c.fillStyle=col;c.lineWidth=lw;c.lineCap='round';c.lineJoin='round';
  c.beginPath();
  for(let gy=Math.round(gap*.6/4)*4;gy<316;gy+=gap){
   for(let gx=Math.round(gap*.6/4)*4;gx<484;gx+=gap){
    const q=query(lab.n,stepIdx,gx,gy);
    const mag=Math.hypot(q.u,q.v);
    if(mag<.35)continue;
    const len=Math.min(mag*scale,maxLen),a=Math.atan2(q.v,q.u);
    const ex=gx+Math.cos(a)*len,ey=gy+Math.sin(a)*len,hl=Math.min(head,len*.45);
    c.moveTo(gx,gy);c.lineTo(ex,ey);
    c.moveTo(ex-Math.cos(a-.5)*hl,ey-Math.sin(a-.5)*hl);
    c.lineTo(ex,ey);
    c.lineTo(ex-Math.cos(a+.5)*hl,ey-Math.sin(a+.5)*hl);
   }
  }
  c.stroke();
 }
 c.restore();
}
function labDraw(a,b,field){
 let {x,y,swipe,layer}=lab,zoom=[1,2,4][$('zoom').selectedIndex];
 let X=layer==='b'?x+24:x,cut=+$('curtain').value*5.12;
 let ox=clamp((lab.cx??X)-256/zoom,0,512-512/zoom),oy=clamp((lab.cy??y)-160/zoom,0,320-320/zoom);transform={x:ox,y:oy,s:zoom};
 function draw(c,img,stepIdx){
  c.save();c.scale(zoom,zoom);c.translate(-ox,-oy);c.drawImage(img,0,0);
  if(layer==='flow'&&lab.vectors)drawVectors(c,stepIdx,zoom);
  if(layer==='b')hatch(c,0,24,320);else hatch(c,488,24,320);
  if(lab.inner){
   let left=layer==='b'?56:32;c.fillStyle='#67718499';
   c.fillRect(left-32,0,32,320);c.fillRect(left+424,0,32,320);
   c.fillRect(left,0,424,32);c.fillRect(left,288,424,32)
  }
  if(!lab.invalid&&X<512&&(!lab.inner||x>=32&&x<456&&y>=32&&y<288)){
   if(layer==='b'){
    let u=query(lab.n,lab.l,x,y),v=query(lab.n,lab.r,x,y);
    circle(c,u.X,u.Y,7/zoom,C);
    c.fillStyle=O;c.fillRect(v.X-4/zoom,v.Y-4/zoom,8/zoom,8/zoom);cross(c,X,y,11/zoom)
   }else target(c,X,y,'#3158bc',6/zoom)
  }
  c.restore()
 }
 let lc=startCanvas($('lc'),512,320);
 draw(lc,a,lab.l);
 if(swipe&&layer!=='a'&&layer!=='b'){
  lc.save();lc.beginPath();lc.rect(cut,0,512,320);lc.clip();draw(lc,b,lab.r);lc.restore();
  line(lc,cut,0,cut,320,'#08122366',5);line(lc,cut,0,cut,320,'white',2.5);
  lc.save();lc.shadowColor='#08122366';lc.shadowBlur=8;circle(lc,cut,160,13,C,'white',2);lc.restore();
  lc.save();lc.strokeStyle='white';lc.lineWidth=1.8;lc.lineCap='round';lc.lineJoin='round';lc.beginPath();
  lc.moveTo(cut-3,156);lc.lineTo(cut-7,160);lc.lineTo(cut-3,164);
  lc.moveTo(cut+3,156);lc.lineTo(cut+7,160);lc.lineTo(cut+3,164);lc.stroke();lc.restore();
  const tag=(text,x,right)=>{
   lc.save();lc.font='600 11px Segoe UI, sans-serif';const tw=lc.measureText(text).width+14,bx=right?x-tw:x;
   lc.fillStyle='#111b30ad';lc.beginPath();lc.roundRect(bx,10,tw,22,6);lc.fill();
   lc.fillStyle='white';lc.fillText(text,bx+7,25);lc.restore()
  };
  if(cut>76)tag(stepName(lab.l),10,false);
  if(cut<436)tag(stepName(lab.r),502,true);
 }else draw(startCanvas($('rc'),512,320),b,lab.r);
 let meta=META[lab.n];
 const scissorsPair=lab.n==='scissors'&&field==='error'&&!lab.inner&&lab.l===2&&lab.r===4;
 $('labLegend').innerHTML=(legend(field,meta.cap,meta.u)||(field==='b'?'Cross = true endpoint · Blue circle and orange square = predictions':'True shift = 24 px right'))+(scissorsPair?' · Most errors &lt; 0.10 px':'')+' · Stripes = no match'+(lab.inner?' · Gray = excluded border':'');
}
async function renderLab(){
 let id=++labSeq;syncLab();ready=false;statusBox('lab','');
 const {n,x,y,l,r,detail,layer}=lab;
 const field=layer==='error'&&detail?'detail':layer;
 const src=t=>field==='a'||field==='b'?field:field+t;
 const el=$('experiment');
 const ext=layer==='a'||layer==='b'?'.webp':'.png';
 if([l,r].some(t=>!pictures['assets/'+n+'/'+src(t)+ext])||!window.TABLES||steps.some((_,i)=>!GRIDS[n+i])){
  el.classList.add('pending');
  for(const key of ['origin','pointSummary','verdict','endpoint','trajectory','numbers','labLegend'])$(key).replaceChildren()
 }
 let delay=setTimeout(()=>{if(id===labSeq){el.classList.add('pending');statusBox('lab','Loading '+titleOf(n)+' '+stepName(l)+' / '+stepName(r))}},100);
 try{
 const [a,b,d]=await Promise.all([picture(n,src(l)),picture(n,src(r)),loadNumbers(),...steps.map((_,i)=>grid(n,i))]);
 if(id!==labSeq)return;
 el.classList.remove('pending');statusBox('lab','');ready=true;
 labDraw(a,b,field);
 let qs=steps.map((_,i)=>query(n,i,x,y)),u=qs[l],v=qs[r];
 let means=d.per_image.filter(row=>row.name===n&&row.region===(lab.inner?'inner':'full')).map(row=>row.epe);
 let delta=means[r]-means[l];
 const change=v=>v===0?'unchanged':(v<0?'fell by ':'rose by ')+(Math.abs(v)<.0001?'<0.0001':fix(Math.abs(v)))+' px';
 const tone=v=>v>0?'orange':v<0?'green':'';
 $('verdict').textContent=titleOf(n)+' · '+(lab.inner?'Interior':'Image')+' mean EPE '+change(delta);
 $('verdict').className=tone(delta);
 const outside=lab.inner&&(x<32||x>=456||y<32||y>=288),valid=!lab.invalid&&!outside;
 if(!valid)$('labPrompt').textContent=outside?'Clear the border trim to include this pixel.':'Choose a pixel outside the striped area.';
 $('origin').textContent=lab.invalid?'No matching point':outside?'Outside the selected region':'Source ('+x+', '+y+') → Ground truth ('+(x+24)+', '+y+')';
 const U=v=>v>0&&v<.001?v.toExponential(2):v.toPrecision(3);
 const loc=q=>'('+fix(q.X,3)+', '+fix(q.Y,3)+')';
 $('numbers').innerHTML=table(['Step','Endpoint in B','Pixel EPE / px',lab.inner?'Interior mean EPE / px':'Image mean EPE / px','U'],
  qs.map((q,i)=>[(i===l?'● ':i===r?'■ ':'')+stepName(i),valid?loc(q):'—',valid?fix(q.e):'—',fix(means[i]),valid?U(q.U):'—']));
 const rows=$('numbers').querySelectorAll('tbody tr');
 rows[l].className='leftStep';rows[r].className='rightStep';
 const pDelta=v.e-u.e;
 $('pointSummary').textContent=valid?'Pixel EPE '+change(pDelta):'Unscored';
 $('pointSummary').className=valid?tone(pDelta):'';
 const trendVal=valid?pDelta:delta;
 $('solution').dataset.trend=trendVal>0?'up':trendVal<0?'down':'flat';
 for(const id of ['endpoint','trajectory']){
  $(id).innerHTML=valid?plotTarget(qs,id==='trajectory'):txt(220,140,'Unscored',M,18)
 }
 }catch(e){
 if(id!==labSeq)return;
 for(const key of ['origin','pointSummary','verdict','endpoint','trajectory','numbers','labLegend'])$(key).replaceChildren();
 el.classList.add('pending');statusBox('lab',titleOf(n)+' '+stepName(l)+' / '+stepName(r)+' could not load.',renderLab);$('labStatus').insertAdjacentHTML('beforeend',' <a class="link" href="#stats">View analysis</a>')
 }finally{clearTimeout(delay)}
}
buttons('samples',scenes.map((n,i)=>'<img loading="lazy" alt="" src="assets/'+n+'/a.webp"><span>'+sceneNames[i]+'<small>'+['Patterns','Rivet','Outline','Texture','Small petals','Fine hair','Low texture'][i]+'</small></span>'),0,i=>sample(i));
function layerAt(i){
 lab.layer=layerNames[i];lab.detail=false;
 if(['a','b'].includes(lab.layer)){lab.pan=false;lab.cx=lab.cy=null}
 renderLab()
}
buttons('layers',['Flow','Error','Uncertainty U'],0,layerAt);
buttons('inputLayers',['U rank','Source A','Target B'],-1,i=>layerAt(i+3));
for(let [id,key,alt] of [['left','l','r'],['right','r','l']]){
 options(id,steps.map((_,i)=>[i,stepName(i)]),lab[key]);
 $(id).onchange=()=>{let t=+$(id).value;if(t===lab[alt])lab[alt]=lab[key];lab[key]=t;renderLab()}
}
$('restore').onclick=()=>selectPoint(0);
$('inside').onchange=()=>{lab.inner=$('inside').checked;renderLab()};
$('detail').onclick=()=>{lab.detail=!lab.detail;renderLab()};
$('vectors').onclick=()=>{lab.vectors=!lab.vectors;renderLab()};
$('compareMode').onclick=()=>{lab.swipe=!lab.swipe;renderLab()};
$('curtain').oninput=()=>renderLab();
$('zoom').onchange=()=>{lab.pan=false;lab.cx=lab.cy=null;renderLab()};
$('move').onclick=()=>{lab.pan=!lab.pan;syncLab()};
for(let id of ['lc','rc']){
 const c=$(id);
 c.onpointerdown=e=>{
 wasDrag=false;
 let r=c.getBoundingClientRect();
 const cut=lab.swipe&&!['a','b'].includes(lab.layer)&&Math.abs(e.clientX-r.left-r.width*$('curtain').value/100)<22;
 if(!cut&&!lab.pan)return;wasDrag=true;
 drag={cut,x:e.clientX,y:e.clientY,...{ox:transform.x,oy:transform.y}};c.setPointerCapture(e.pointerId)
 };
 c.onpointermove=e=>{
 if(!drag)return;wasDrag=true;
 let r=c.getBoundingClientRect();
 if(drag.cut)$('curtain').value=clamp((e.clientX-r.left)/r.width*100,0,100);
 else{
 lab.cx=drag.ox+(256-(e.clientX-drag.x)*512/r.width)/transform.s;
 lab.cy=drag.oy+(160-(e.clientY-drag.y)*320/r.height)/transform.s
 }
 renderLab()
 };
 c.onpointerup=c.onpointercancel=()=>{drag=null};
 onPoint(id,()=>[lab.x,lab.y],(x,y,abs)=>{
 if(!ready||(wasDrag||lab.pan)&&!abs)return;
 const {x:ox,y:oy,s}=transform;
 let px=abs?x:ox+x*512/s-(lab.layer==='b'?24:0),py=abs?y:oy+y*320/s;
 let pt=locate(px,py,512,320,24);
 if(pt&&lab.inner&&!abs){
 // Snap within the clicked region, including both sides of the inner boundary.
 const bounded=(raw,v,start,end)=>raw<start?Math.min(v,start-4):raw>=end?Math.max(v,end):clamp(v,start,end-4);
 pt=[bounded(px,pt[0],32,456),bounded(py,pt[1],32,288)]
 }
 lab.invalid=!pt;
 if(pt){[lab.x,lab.y]=pt;if(abs)lab.cx=lab.cy=null}
 renderLab()
 })
}
let statView;
syncLab();
$('cropDrag').oninput();
near('truthBlock',truthPaint);
near('compare',renderLab);
// Avoid fetching below-fold figures before their section comes into view.
near('highlights',()=>{
 for(const img of $$('#preview img[data-src]'))img.src=img.dataset.src;
});
near('method',()=>{
 for(const img of $$('#method image[data-href]'))img.setAttribute('href',img.dataset.href);
});
near('video',()=>{movie.poster=movie.dataset.poster});
