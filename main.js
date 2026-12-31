'use strict';
const $=id=>document.getElementById(id), $$=s=>[...document.querySelectorAll(s)];
const svgPaths={
 up:'M5 19 19 5M6 5h13v13',arrow:'M3 12h18m-7-7 7 7-7 7',menu:'M3 6h18M3 12h18M3 18h18',
 pointer:'M5 4l6 17 2-7 8-3L5 4ZM4 0v1M0 6h1M10 1 9 3M1 12l2-2',
 download:'M12 3v12m-5-5 5 5 5-5M3 15v6h18v-6',play:'M7 4v16l13-8Z',pause:'M8 4v16M16 4v16',
 sliders:'M3 6h5m4 0h9M3 12h11m4 0h3M3 18h4m4 0h10M8 4v4M18 10v4M7 16v4',
 image:'M3 4h18v16H3zM3 17l6-6 4 4 3-3 5 5M16 8a1 1 0 1 1-2 0 1 1 0 1 1 2 0',
 waves:'M2 8Q7 2 12 6T22 4M2 14q5-6 10-2t10-2M2 20q5-6 10-2t10-2',
 heat:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM18 12a6 6 0 1 1-12 0 6 6 0 1 1 12 0ZM14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
 expand:'M3 9V3h6M15 3h6v6M3 15v6h6M15 21h6v-6',close:'M5 5l14 14M19 5 5 19',
 reset:'M3 5v6h6M3.5 11a9 9 0 1 1 2 7',
 git:'M12 .7a11.5 11.5 0 0 0-3.64 22.4c.57.1.78-.25.78-.55v-2.14c-3.2.69-3.87-1.36-3.87-1.36-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.15.08 1.76 1.18 1.76 1.18 1.04 1.76 2.7 1.25 3.35.96.1-.74.4-1.25.73-1.54-2.55-.29-5.23-1.28-5.23-5.69 0-1.26.45-2.29 1.19-3.09-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.16 1.18a10.9 10.9 0 0 1 5.74 0c2.19-1.49 3.16-1.18 3.16-1.18.63 1.59.23 2.76.11 3.05.74.8 1.19 1.83 1.19 3.09 0 4.42-2.69 5.39-5.25 5.68.42.36.78 1.06.78 2.14v3.15c0 .3.21.65.79.55A11.5 11.5 0 0 0 12 .7Z'
};
function icon(key){return '<svg viewBox="0 0 24 24" aria-hidden="true" fill="'+(['play','git'].includes(key)?'currentColor':'none')+'" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="'+(key=='git'?0:1.8)+'"><path d="'+svgPaths[key]+'"/></svg>'}
$$('[data-i]').forEach(el=>el.innerHTML=icon(el.dataset.i));
function setIcon(id,key,title){let b=$(id);b.innerHTML='<i data-i>'+icon(key)+'</i>';b.title=title;b.setAttribute('aria-label',title)}
const steps=['Init','1','2','3','4'], clamp=(x,l,h)=>Math.max(l,Math.min(h,x)),fix=(x,d=4)=>Number(x).toFixed(d),sign=(x,d=4)=>(x>0?'+':'')+fix(x,d);
function active(id,index){[...$(id).children].forEach((el,i)=>{el.classList.toggle('active',i===index);el.setAttribute('aria-pressed',i===index)})}
function buttons(id,entries,index,fn){
 const el=$(id);el.replaceChildren();
 entries.forEach((txt,i)=>{let b=document.createElement('button');b.innerHTML=txt;b.onclick=()=>{active(id,i);fn(i)};el.append(b)});active(id,index)
}
function options(id,items,selected){$(id).replaceChildren(...items.map(([v,t])=>new Option(t,v,false,v==selected)))}
function table(head,rows){return '<table><thead><tr>'+head.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>'}
function bars(labels,vals,h=0,d=3,max=Math.max(...vals)){
 return '<div class="bars">'+vals.map((v,i)=>'<div class="barline"><span>'+labels[i]+'</span><div><b class="'+(i===h?'on':'')+'" style="width:'+100*v/(max||1)+'%"></b></div><span>'+fix(v,d)+'</span></div>').join('')+'</div>'
}
const motionPreference=matchMedia('(prefers-reduced-motion: reduce)');
let motionOK=!motionPreference.matches;
motionPreference.onchange=()=>{motionOK=!motionPreference.matches;if(!motionOK)stopFlow()};

// Move only the selected control's background. Keep text and plotted values stationary.
document.addEventListener('click',event=>{
 const next=event.target.closest('.seg button');
 if(!motionOK||!next||!next.animate)return;
 const previous=next.parentElement.querySelector('.active');
 if(!previous||previous===next)return;
 const from=previous.getBoundingClientRect(),to=next.getBoundingClientRect();
 if(!from.width||!to.width||Math.abs(from.top-to.top)>2)return;
 next.animate([
  {transform:'translateX('+(from.left-to.left)+'px) scaleX('+from.width/to.width+')'},
  {transform:'none'}
 ],{pseudoElement:'::before',duration:190,easing:'cubic-bezier(.2,.7,.25,1)'});
},true);

function navOpen(on){
 $('nav').classList.toggle('open',on);
 $('menu').setAttribute('aria-expanded',on);
 setIcon('menu',on?'close':'menu',on?'Close navigation':'Open navigation');
 if(on)($('nav').querySelector('.current')||$('nav').firstElementChild).focus({preventScroll:true});
}
$('menu').onclick=()=>navOpen(!$('nav').classList.contains('open'));
document.addEventListener('click',e=>{
 if($('nav').classList.contains('open')&&!e.composedPath().includes($('menu')))navOpen(false);
 // Avoid scrolling through intermediate experiments that load and resize on entry.
 const link=e.target.closest('a[href^="#"]');
 const target=link&&$(link.hash.slice(1));
 if(!target||e.defaultPrevented||!motionOK)return;
 if(Math.abs(target.getBoundingClientRect().top)<innerHeight*1.5){
  document.documentElement.style.scrollBehavior='smooth';
  requestAnimationFrame(()=>document.documentElement.style.removeProperty('scroll-behavior'));
 }
});
const navLinks=$$('nav a');
let navFrame,activeLink;
function navScroll(){
 navFrame=0;
 const bottom=document.documentElement.scrollHeight-innerHeight;
 const current=scrollY>=bottom-4?navLinks.at(-1):navLinks.findLast(a=>$(a.hash.slice(1)).getBoundingClientRect().top<=120);
 if(current===activeLink)return;
 activeLink?.classList.remove('current');
 activeLink?.removeAttribute('aria-current');
 current?.classList.add('current');
 current?.setAttribute('aria-current','location');
 activeLink=current;
}
function scheduleNav(){if(!navFrame)navFrame=requestAnimationFrame(navScroll)}
window.addEventListener('scroll',scheduleNav,{passive:true});
new ResizeObserver(scheduleNav).observe(document.body);
scheduleNav();
window.GRIDS={};const pending={},pictures={};
function script(path){
 if(!pending[path])pending[path]=new Promise((ok,fail)=>{const tag=document.createElement('script');tag.onload=ok;tag.onerror=()=>{delete pending[path];fail(Error(path))};tag.src=path;document.head.append(tag)});
 return pending[path]
}
function picture(n,file){
 let url='assets/'+n+'/'+file+(file==='a'||file==='b'?'.webp':'.png');
 if(!pictures[url]){let im=new Image();im.src=url;pictures[url]=im.decode().then(()=>im).catch(e=>{delete pictures[url];throw e})}
 return pictures[url]
}
function bytes(s){return Uint8Array.from(atob(s),v=>v.charCodeAt(0))}
async function grid(n,t){
 let k=n+t;
 if(!GRIDS[k])await script('assets/'+n+'/'+t+'.js');
 if(typeof GRIDS[k]==='string')GRIDS[k]=new Float32Array(bytes(GRIDS[k]).buffer);
 return GRIDS[k]
}
function query(n,t,x,y){
 let data=GRIDS[n+t],i=3*(y/4*META[n].w/4+x/4),u=data[i],v=data[i+1];
 return {u,v,U:data[i+2],X:x+u,Y:y+v,e:Math.hypot(u-(n==='motion'?28:24),v)}
}
function onPoint(id,read,pick){
 const c=$(id);
 c.addEventListener('click',e=>{let r=c.getBoundingClientRect();pick((e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height,false)});
 c.onkeydown=e=>{let d=({ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]})[e.key];if(d){e.preventDefault();let [x,y]=read();pick(x+d[0]*4,y+d[1]*4,true)}}
}
function snap(x,max){return clamp(Math.round(x/4)*4,0,max-4)}
function startCanvas(c,w,h,scale=2){c.width=w*scale;c.height=h*scale;const ctx=c.getContext('2d');ctx.scale(scale,scale);return ctx}
function line(ctx,x,y,X,Y,color,width=2){ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(X,Y);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke()}
function circle(ctx,x,y,r,fill,stroke='white',width=2){
 ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();ctx.lineWidth=width;ctx.strokeStyle=stroke;ctx.stroke()
}
function target(ctx,x,y,col,r=7){
 ctx.save();ctx.shadowColor='#081223aa';ctx.shadowBlur=6;
 circle(ctx,x,y,r*1.9,'transparent','white',1.6);circle(ctx,x,y,r,col,'white',2.6);ctx.restore()
}
function vec(ctx,x,y,X,Y){
 let a=Math.atan2(Y-y,X-x);ctx.save();ctx.translate(x,y);ctx.rotate(a);let len=Math.hypot(Y-y,X-x);
 ctx.shadowColor='#021620';ctx.shadowBlur=5;line(ctx,0,0,len,0,'white',3);
 line(ctx,len-Math.min(9,len*.6),Math.min(5,len*.4),len,0,'white',3);line(ctx,len-Math.min(9,len*.6),-Math.min(5,len*.4),len,0,'white',3);ctx.restore()
}
function legend(layer,cap,u){
 if(layer==='flow')return '<span class="wheel"></span>Red points right. Yellow-green points down. Lighter colors indicate less motion. Scale limit '+fix(cap,2)+' px';
 if(layer==='u')return 'Low <span class="scale blue"></span> High · Display limit '+fix(u,3)+' (dimensionless)';
 if(layer==='rank')return 'Q1 <span class="scale blue"></span> Q5 · U quintiles within this image and step';
 if(layer==='error'||layer==='detail')return '0 <span class="scale"></span> ≥ '+(layer==='detail'?'0.10':'1')+' px · Endpoint error';
 return ''
}
function cross(c,x,y,d=9,ghost=false){
 c.save();if(ghost)c.setLineDash([3,2]);
 for(const [color,w] of [['#101b34',4],[ghost?'#e5edf8':'white',2]]){
  line(c,x-d,y,x+d,y,color,w);line(c,x,y-d,x,y+d,color,w)
 }
 c.restore()
}
function motionMark(c,x,y,u,v){
 cross(c,x,y,10,true);
 if(Math.hypot(u,v)>2)vec(c,x,y,x+u,y+v);
 circle(c,x+u,y+v,4,'#e75a18','white',1.5)
}
function sourceMark(c,x,y,r=8){
 circle(c,x,y,r,'transparent','white',5);circle(c,x,y,r,'transparent','#1664cd',3)
}
function frame(c,img,x,y,q,end,overlay){
 c.drawImage(img,0,0);
 const B=end&&!overlay,px=B?q.X:x,py=B?q.Y:y;
 if(B)motionMark(c,x,y,q.u,q.v);else sourceMark(c,x,y);
 if(narrow.matches)return;
 const lx=x<535?656:114,ly=y>230?110:320,r=85;
 c.save();c.setLineDash([6,5]);line(c,px,py,lx,ly,overlay?'#14203940':'#08122380',overlay?3.2:3.4);line(c,px,py,lx,ly,overlay?'#304dc8d9':'#ffffffeb',overlay?1.8:2);c.restore();
 c.save();c.shadowColor='#0a153a70';c.shadowBlur=18;circle(c,lx,ly,r,'#1a273f','white',4);c.restore();
 c.save();c.beginPath();c.arc(lx,ly,r-1,0,Math.PI*2);c.clip();
 if(end&&(q.X<0||q.Y<0||q.X>=768||q.Y>=432)){c.restore();return}
 c.drawImage(end||img,lx-x*4,ly-y*4,3072,1728);
 if(end)motionMark(c,lx,ly,4*q.u,4*q.v);else sourceMark(c,lx,ly);
 c.restore();c.fillStyle='#172331';c.fillRect(lx-40,ly+48,80,26);c.fillStyle='white';c.font='16px Arial';c.fillText((end?'B':'A')+' ×4',lx-18,ly+67)
}
const first=document.querySelector('#first canvas'),second=document.querySelector('#second canvas');
first.id='aCanvas';second.id='bCanvas';
function statusBox(id,msg,retry){
 const box=$(id+'Status');box.replaceChildren();if(!msg)return;
 box.textContent=msg;
 if(retry){const button=document.createElement('button');button.textContent='Retry';button.onclick=retry;box.append(button)}
}
function jump(id){
 const el=$(id);el.tabIndex=-1;el.focus({preventScroll:true});el.scrollIntoView({block:'start',behavior:'instant'})
}
function playGuard(el,stop){
 new IntersectionObserver(([e])=>{if(!e.isIntersecting)stop()}).observe(el);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()})
}
const narrow=matchMedia('(max-width:699px)');
const points=[[420,288],[440,200],[300,320]];
let fx=420,fy=288,ft=4,view='b',flowSeq=0,timer,teaser,auto=true,autoPlaying=false,showB=false;
function setSide(b){
 showB=b;document.querySelector('.photoPair').classList.toggle('showB',b);
 $('switchA').hidden=!b;
 active('views',!b&&narrow.matches?0:['a','b','flow','u'].indexOf(view))
}
function closeups(a,b,q){
 const c=startCanvas($('peek'),240,58);c.fillStyle='#10213a';c.fillRect(0,0,240,58);
 for(const [img,off,tag] of [[a,0,'A'],[b,122,'B']]){
  c.save();c.beginPath();c.rect(off,0,118,58);c.clip();
  c.drawImage(img,off+59-1.8*fx,32-1.8*fy,768*1.8,432*1.8);
  if(off)motionMark(c,off+59,32,1.8*q.u,1.8*q.v);else sourceMark(c,59,32,5);
  c.fillStyle='#0d213dc9';c.fillRect(off,0,16,16);c.fillStyle='white';c.font='bold 10px Arial';c.fillText(tag,off+4,12);c.restore()
 }
}
function drawCoordinates(qs){
 const cx=170,cy=122;
 const limit=Math.max(.05,...qs.flatMap(q=>[Math.abs(q.u),Math.abs(q.v)]))*1.12;
 const scale=96/limit;
 const pts=qs.map(q=>[cx+q.u*scale,cy+q.v*scale]);
 let art='<path d="M74 26H266V218H74Z M74 74H266M74 170H266M122 26V218M218 26V218" fill="none" stroke="#e0e8f4"/>';
 art+='<path d="M74 122H266M170 26V218" stroke="#9baeca"/><text x="74" y="17">±'+fix(limit,2)+' px</text><text x="269" y="126">+x</text><text x="164" y="235">+y</text>';
 art+='<polyline fill="none" stroke="#507eb6" stroke-dasharray="4 3" points="'+pts.map(p=>p.join(',')).join(' ')+'"/>';
 // Keep step labels apart even when the last predictions nearly coincide.
 const sorted=pts.map(([x,y],i)=>({x,y,i})).sort((a,b)=>a.y-b.y);
 sorted.forEach(({x,y,i},j)=>{
  const ly=42+j*40,c=i===ft?'#ba491a':'#1756a9',left=x<cx;
  art+='<path stroke="'+c+'" opacity=".55" d="M'+x+' '+y+'L'+(left?44:296)+' '+ly+'"/><text text-anchor="middle" fill="'+c+'" x="'+(left?30:310)+'" y="'+(ly+5)+'">'+i+'</text>';
 });
 art+='<path d="M164 122h12M170 116v12" stroke="#122744" stroke-width="2"/>';
 for(const [x,y] of pts)art+='<circle cx="'+x+'" cy="'+y+'" fill="#1756a9" r="4"/>';
 $('trail').innerHTML=art+'<circle cx="'+pts[ft][0]+'" cy="'+pts[ft][1]+'" r="6" fill="#df591e" stroke="white" stroke-width="1.5"/>';
 $('sourceCoord').textContent='Source pixel ('+fx+', '+fy+') · +x right, +y down';
 const focusedRow=$('coordTable').contains(document.activeElement)?document.activeElement.sectionRowIndex:-1;
 $('coordTable').innerHTML=table(['Step','Δx / px','Δy / px','Endpoint in B'],qs.map((p,i)=>[i||'0 · Initial',fix(p.u,2),fix(p.v,2),'('+fix(p.X,2)+', '+fix(p.Y,2)+')']));
 $('coordTable').querySelectorAll('tbody tr').forEach((tr,i)=>{
  if(i===ft)tr.setAttribute('aria-current','step');
  tr.tabIndex=0;tr.title='Show '+(i?'step '+i:'initial estimate');
  if(i===focusedRow)tr.focus({preventScroll:true});
  tr.onclick=()=>{stopFlow();ft=i;paintFlow()};
  tr.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();tr.click()}};
 });
}
function presetValue(idx,t){
 const [u,v,U]=META.real.presets[idx][t];
 return {u,v,U,X:fx+u,Y:fy+v}
}
async function paintFlow(){
 const seq=++flowSeq;
 setSide(showB);active('spots',points.findIndex(([x,y])=>x===fx&&y===fy));active('fsteps',ft);
 let delay=setTimeout(()=>{if(seq===flowSeq)statusBox('hero','Loading step '+ft+'…')},200);
 try{
 const idx=points.findIndex(([x,y])=>fx===x&&fy===y);
 const [a,b,img]=await Promise.all([picture('real','a'),picture('real','b'),picture('real',view==='b'?'b':view+ft),...(idx<0?steps.map((_,i)=>grid('real',i)):[])]);
 if(seq!==flowSeq)return;
 statusBox('hero','');document.querySelector('.photoPair').style.visibility='';
 const q=idx<0?query('real',ft,fx,fy):presetValue(idx,ft);closeups(a,b,q);
 frame(startCanvas(first,768,432),a,fx,fy,q,false,false);
 frame(startCanvas(second,768,432),img,fx,fy,q,b,view!=='b');
 $('rightBadge').textContent=({b:'B',flow:'F',u:'U'})[view];
 $('rightTitle').textContent=({b:'Target',flow:'Optical flow',u:'Uncertainty'})[view];
 setSide(showB);

 let outside=q.X<0||q.Y<0||q.X>=768||q.Y>=432;
 const axis=(n,a,b)=>Math.abs(n)<.005?'':(fix(Math.abs(n),2)+' px '+(n<0?a:b));
 $('pointRead').textContent=[axis(q.u,'left','right'),axis(q.v,'up','down')].filter(Boolean).join(', ')||'Motion is near zero';
 $('flowlegend').innerHTML=outside?'Prediction outside frame B · ('+fix(q.X,2)+', '+fix(q.Y,2)+')':narrow.matches&&!showB?'Blue marks the source. Switch to B for the prediction.':view==='b'?'Dashed cross = source · Orange dot = prediction':view==='flow'?'<span class="wheel" style="--angle:'+Math.atan2(q.v,q.u)+'rad"></span>Hue shows direction. Lighter colors mean less motion · '+fix(META.real.cap,2)+' px cap':legend('u',0,META.real.u)+' · U '+q.U.toPrecision(3)+' · No ground truth';
 const qs=steps.map((_,i)=>idx<0?query('real',i,fx,fy):presetValue(idx,i));
 drawCoordinates(qs);
 }catch(e){if(seq===flowSeq){stopFlow();document.querySelector('.photoPair').style.visibility='hidden';for(const id of ['pointRead','coordTable','sourceCoord','flowlegend','trail'])$(id).replaceChildren();$('peek').width=1;statusBox('hero','Could not load frames',paintFlow)}}
 finally{clearTimeout(delay)}
}
function stopFlow(){auto=false;autoPlaying=false;clearTimeout(teaser);clearInterval(timer);timer=null;setIcon('playFlow','play','Play all five predictions')}
function startFlow(fromTeaser=false){
 if(timer){stopFlow();return}
 stopFlow();autoPlaying=fromTeaser===true;ft=0;paintFlow();setIcon('playFlow','pause','Pause');
 timer=setInterval(()=>{ft++;paintFlow();if(ft>=4)stopFlow()},1000)
}
function preset(i,t=4,v=view){
 stopFlow();[fx,fy]=points[i];ft=t;view=v;paintFlow()
}
buttons('spots',['Lower edge','Nose','Road'],0,i=>preset(i,ft));
buttons('fsteps',steps,4,i=>{stopFlow();ft=i;paintFlow()});
onPoint('aCanvas',()=>[fx,fy],(x,y,abs)=>{stopFlow();fx=snap(abs?x:x*768,768);fy=snap(abs?y:y*432,432);paintFlow()});
second.onclick=()=>{stopFlow();$('bTip').hidden=false;setTimeout(()=>$('bTip').hidden=true,1800)};
$('switchA').onclick=()=>{stopFlow();setSide(false);view='b';paintFlow()};
$('playFlow').onclick=startFlow;
$('homeFlow').onclick=()=>{setSide(false);preset(0,4,'b')};
$$('#views button').forEach(b=>b.onclick=()=>{if(autoPlaying&&ft<4)ft=4;stopFlow();view=b.dataset.v==='a'?'b':b.dataset.v;setSide(b.dataset.v!=='a');paintFlow()});
playGuard(document.querySelector('.photoPair'),()=>{if(timer||teaser)stopFlow()});
narrow.onchange=()=>{if($('sampleSheet').open)$('sampleSheet').close();setSide(view!=='b'||showB);paintFlow()};
$('expand').onclick=()=>{
 stopFlow();
 const viewer=document.querySelector('.viewer'),on=!viewer.classList.contains('large');
 $('flow').style.minHeight=on?$('flow').offsetHeight+'px':'';
 viewer.classList.toggle('large',on);
 for(const el of $$('header,.skip,main>section:not(#flow),#returnTo'))el.inert=on;
 setIcon('expand',on?'close':'expand',on?'Collapse viewer':'Expand viewer');
 $('expand').focus({preventScroll:true});
};
document.addEventListener('keydown',e=>{
 if(e.key!=='Escape')return;
 if($('nav').classList.contains('open')){navOpen(false);$('menu').focus()}
 if(document.querySelector('.viewer.large'))$('expand').click();
});
for(const a of document.querySelectorAll('nav a')){
 a.addEventListener('click',()=>{const el=$(a.hash.slice(1));el.tabIndex=-1;el.focus({preventScroll:true})})
}
paintFlow();
if(motionOK&&!location.hash){
 const preview=new IntersectionObserver(([entry])=>{
  if(entry.intersectionRatio<.8)return;
  preview.disconnect();
  if(auto&&!document.hidden)teaser=setTimeout(()=>startFlow(true),1250);
 },{threshold:.8});
 preview.observe(document.querySelector('.photoPair'));
}
const movie=document.querySelector('video'),cuts=[0,11,21,32,45,61,78,98,116,138,161],
roadAt=16.368,detailAt=70.379,textureAt=107.565,
fmtTime=s=>String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0'),
subs=[
 'At the dog’s nose, SEA-RAFT predicts a shift of 1.12 px left and 10.73 px up.',
 'Hue shows direction and lighter colors indicate less motion; the road stays nearly still.',
 'The bear moves 28 px right. We score only matching foreground pixels.',
 'On a 24 px paired crop, all five predictions estimate the same endpoint for the same frames.',
 'On the book cover, center EPE rises from 0.2045 to 0.9631 px (mean 0.1560 to 0.4792 px).',
 'For the scissors, mean EPE falls from 0.0359 to 0.0204 px; the 0.10 px scale reveals fine gains.',
 'Across 50 images, 24 improve and 26 worsen; excluding Moon flips mean ΔEPE from −0.0110 to +0.0625 px.',
 'From step 4 to 12, EPE rises on 48 of 50 images; across 49 images, high-gradient pixels drift more.',
 'On the book center pixel, U drops from 0.0571 to 5.86 × 10⁻⁶ while EPE rises; across 44 images, U↓ & EPE↑ hits 27.13%.',
 'On eight Middlebury pairs, 7 of 8 improve (step 2 → 4), 6 edge up (step 4 → 12), and 21.51% show U↓ & EPE↑.',
 'Two extra updates add 22.34 ms (2 → 4), and 4 → 12 adds 75.17 ms in a separate run; lower U alone is unreliable.'
];
let chapter=0;
buttons('chapters',['Nose','Direction','Bear','Endpoint','Book','Scissors','50 Images','Steps 0–12','Uncertainty','Middlebury','Timing'].map((s,i)=>'<time>'+fmtTime(cuts[i])+'</time> '+s),0,i=>{movie.currentTime=cuts[i];movie.play().catch(()=>$('movieError').textContent='Use the video controls to start playback.')});
movie.ontimeupdate=movie.onseeked=()=>{
 chapter=Math.max(0,cuts.findLastIndex(s=>movie.currentTime>=s));active('chapters',chapter);
 $('sub').textContent=subs[chapter]+(chapter===5?(movie.currentTime>=detailAt?' Detail scale 0–0.10 px. Predictions are unchanged.':' Shared scale 0–1 px.'):'');
};
movie.onplaying=()=>{$('movieError').textContent=''};
movie.onerror=()=>{$('movieError').textContent='Video unavailable. Read the captions below or download the MP4.'};
playGuard(movie,()=>movie.pause());
$('sub').textContent=subs[0];$('transcript').innerHTML=subs.map(s=>'<li>'+s+'</li>').join('');
$('revisit').onclick=async()=>{
 movie.pause();
 const at=movie.currentTime;chapter=Math.max(0,cuts.findLastIndex(s=>at>=s));
 saveBack($('revisit'),'video at '+fmtTime(Math.floor(at)));
 if(chapter<2){
  // Direction follows the nose before switching to the road in movie.py.
  const road=chapter===1&&at>=roadAt;
  setSide(true);preset(road?2:1,4,chapter?'flow':'b');jump('flow')
 }
 else if(chapter===2){$('truthMode').lastChild.click();$('truthViews').firstChild.click();jump('truthBlock')}
 else if(chapter===3){sample(0,true,false,false)}
 else if(chapter<6){goStep(chapter===4?1:3);if(chapter===5&&at>=detailAt){lab.detail=true;renderLab()};jump('compare')}
 else if(chapter===6)await allStats();
 else if(chapter===7){
  await loadExtendedStats();
  const tab=$('extTab').children[at>=textureAt?1:0];
  if(tab)tab.click();
  jump('extended')
 }
 else if(chapter===8){await loadBaseStats();jump('uncertainty')}
 else if(chapter===9){await loadExtendedStats();jump('realCheck')}
 else {
  await loadBaseStats();
  if(!$('timeSteps').lastElementChild){jump('stats');return}
  if($('initial').checked)$('initial').click();
  $('timeSteps').lastElementChild.click();jump('cost')
 }
};
$('copy').onclick=async()=>{let b=$('copy');try{await navigator.clipboard.writeText($('bib').textContent)}catch{let r=document.createRange();r.selectNodeContents($('bib'));getSelection().removeAllRanges();getSelection().addRange(r);if(!document.execCommand('copy')){b.textContent='Selected. Press Ctrl+C';return}}b.textContent='Copied';setTimeout(()=>b.textContent='Copy citation',1800)};
