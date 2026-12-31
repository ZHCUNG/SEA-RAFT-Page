'use strict';
const C='#3158bc', O='#bd5126', G='#08776e', K='#142340', M='#586c89', L='#dce4f1';
function txt(x,y,s,c=M,size=14,align='middle'){
 return '<text x="'+x+'" y="'+y+'" font-size="'+size+'" fill="'+c+'" text-anchor="'+align+'">'+s+'</text>'
}
function path(d,color=L,width=1,fill='none',extra=''){
 return '<path d="'+d+'" stroke="'+color+'" stroke-width="'+width+'" fill="'+fill+'" '+extra+'/>'
}
function dot(x,y,r,c){return '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'"/>'}
function rect(x,y,w,h,c,r=0){return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+c+'"/>'}
function stepName(i){return i?'Step '+i:'Initial'}
{
 const copy=[
 ['One point, three candidates','The model compares one source feature with every target feature. Select a candidate in frame B to see its similarity score.'],
 ['Build a four-level pyramid','Each level halves the target grid’s width and height. A 9 × 9 window therefore covers more of the image at coarser levels.'],
 ['Look up nearby matches','Sampling a 9 × 9 window around the prediction at all four levels yields 324 correlation values.'],
 ['Add the residual and repeat','The model adds a correction to the flow. The dark ring marks the old center and the orange dot marks the new one.']];
 let current=0,ticker;

 let raft=false,stage=0,clock;
 function stopNet(){clearInterval(clock);clock=null;$('playNet').textContent='Play once'}
 function architecture(i){
 stage=i;
 const stepsInfo=[
 ['Start with two frames','A shared encoder extracts features from each frame. The windows show where each model first searches in frame B.'],
 ['Before the first lookup',raft?'RAFT uses only frame A for context and starts with zero flow.':'The context encoder takes both RGB frames as a six-channel input. The prediction head estimates the initial flow and distribution parameters.'],
 ['Build the correlation volume','Each location in A has a similarity map over B. Every update reuses the same four-level pyramid.'],
 ['Look up and refine','The motion encoder combines flow and local correlations. Its features, context and the hidden state feed into'+(raft?' a ConvGRU update.':' two ConvNeXt blocks. The head predicts a flow correction and new distribution parameters.')],
 ['Restore image resolution',raft?'RAFT upsamples the refined flow to the input resolution. We show its architecture for reference only.':'Learned upsampling combines a 3 × 3 neighborhood. Only the flow values are multiplied by 8.']];
 const block=(j,label)=>'<button data-step="'+j+'" aria-pressed="'+(i===j)+'">'+label+'</button>';
 $('net').innerHTML='<div class="network">'+
 block(0,'<img loading="lazy" src="assets/book/a.webp" alt="A"> A + B <img loading="lazy" src="assets/book/b.webp" alt="B">')+
 '<div class="paths"><div>↓ Context branch'+block(1,raft?'Encode frame A':'Encode A + B')+'↓ State h₀ and context c'+block(1,raft?'Zero flow f₀ = 0':'Head → f₀ and distribution')+'</div><div>↓ Matching branch'+block(2,'Shared feature encoder')+'↓ Features of A and B'+block(2,'Reuse four correlation levels')+'</div></div>'+
 '<div class="merger">↘ Current flow　　　　 Similarity ↙</div>'+
 block(3,'Lookup at p + fₜ → Motion encoder')+
 '<div class="loop">↓ Combine with c and hₜ ↺ Update state'+block(3,(raft?'ConvGRU':'ConvNeXt × 2')+'　→ Prediction head')+'<strong> fₜ₊₁ = fₜ + Δfₜ₊₁ ↺ Repeat</strong></div>'+
 block(4,raft?'Learned upsampling → Flow':'Initial + 4 updates → Upsample → Flow and distribution')+
 (!raft?'<div class="supervise">Training only · Outputs 0–4 + ground truth<br>↓ MoL loss · Less weight on earlier steps</div>':'')+'</div>';
 $$('#net button').forEach(b=>b.onclick=()=>{stopNet();architecture(+b.dataset.step);$('net').querySelector('[aria-pressed=true]').focus({preventScroll:true})});
 $('firstLookup').classList.toggle('raft',raft);
 $('stage').textContent=(i+1)+' / 5　'+(raft?'RAFT':'SEA-RAFT');
 $('netTitle').textContent=stepsInfo[i][0];$('netDesc').textContent=stepsInfo[i][1];
 }
 buttons('model',['SEA-RAFT','RAFT'],0,i=>{stopNet();raft=!!i;architecture(stage);show(current)});
 $('prevNet').onclick=()=>{stopNet();architecture((stage+4)%5)};
 $('nextNet').onclick=()=>{stopNet();architecture((stage+1)%5)};
 $('resetNet').onclick=()=>{stage=0;$('model').firstChild.click()};
 $('playNet').onclick=()=>{if(clock)return stopNet();architecture(0);$('playNet').textContent='Pause';clock=setInterval(()=>{architecture(stage+1);if(stage===4)stopNet()},2600)};
 playGuard($('architecture'),stopNet);architecture(0);
 // All views use the same coordinates on the finest feature grid.
 const positions=[[33,20],[31,20],[35,19]],scores=[1,.5,0];
 let candidate=0,level=0;
 buttons('choices',['① Match','② Match','③ Match'],0,j=>{stop();candidate=j;show(current)});
 buttons('selectLvl',['Overview','L1','L2','L3','L4'],0,j=>{stop();level=j;show(current)});
 function crop(side,x,center,attribute){
  return '<svg x="'+x+'" y="0" width="250" height="142" viewBox="'+(center-50)+' 132 100 56.8" style="overflow:hidden;width:250px"><image '+attribute+'="assets/book/'+side+'.webp" width="512" height="320"/></svg>'
 }
 function show(i,attribute='href'){
 current=i;active('csteps',i);
 $('corrStep').textContent=(raft?'RAFT':'SEA-RAFT')+' · 0'+(i+1)+' / 04';
 $('corrTitle').textContent=copy[i][0];$('corrDesc').textContent=copy[i][1];
 $('texture').innerHTML=crop('a',0,240,attribute)+crop('b',280,264,attribute)+rect(0,0,40,28,K)+txt(20,20,'A','white',18)+rect(280,0,40,28,K)+txt(300,20,'B','white',18)+path('M110 55h30v30h-30Z','white',3)+positions.map(([u,v],j)=>{
  const x=405+(u-33)*20,y=70+(v-20)*20,color=j===candidate?'#ff9a49':'#fff';
  return '<g data-candidate="'+j+'">'+path('M'+(x-15)+' '+(y-15)+'h30v30h-30Z',color,3,'transparent','stroke-dasharray="'+['none','6 3','2 3'][j]+'"')+dot(x,y+34,14,K)+txt(x,y+40,j+1,color,18)+'</g>'
 }).join('');
 $$('#texture g').forEach(g=>g.onclick=()=>$('choices').children[+g.dataset.candidate].click());
 $('calc').textContent='B ('+positions[candidate]+')　(1,1,0,0) · ('+['1,1,0,0','1,0,1,0','0,0,1,1'][candidate]+') / √4 = '+scores[candidate];
 $('mapGrid').hidden=$('selectLvl').hidden=i===0;
 if(!i){$('queryRead').textContent='These illustrative scores use a dot product divided by the square root of the feature dimension. Step through 2–4 above to inspect the four-level correlation pyramid.';return}
 const X0=raft?30:32,X1=X0+(i===3?.5:0);
 let html='';
 for(let k=0;k<4;k++){
  if(level&&level!==k+1)continue;
  const f=2**k, cols=64/f,rows=40/f,unit=Math.min(222/cols,127/rows,12.2),x=132-cols*unit/2,y=94-rows*unit/2;
  let art=txt(8,16,'L'+(k+1)+' · '+cols+' × '+rows,K,15,'start');
  for(let a=0;a<cols;a++)for(let b=0;b<rows;b++){
   const u=a*f,v=b*f,j=positions.findIndex(p=>p[0]===u&&p[1]===v);
   const value=j<0?.64*Math.exp(-.034*((u-33)**2+(v-20)**2))+.16*Math.sin(u*.36)**2:scores[j];
   art+=rect(x+a*unit,y+b*unit,unit-.3,unit-.3,'hsl(217 64% '+(96-value*62)+'%)')
  }
  const cx=u=>x+(u/f+.5)*unit,cy=v=>y+(v/f+.5)*unit;
  const [u,v]=positions[candidate];
  art+=path('M'+cx(u)+' '+cy(v)+'L205 19',G,1.5)+dot(cx(u),cy(v),3,G)+txt(221,17,['①','②','③'][candidate],G,18);
  if(i>=2){
   const center=cx(X1),Y=cy(20),r=unit*4.5;
   art+=path('M'+(center-r)+' '+(Y-r)+'h'+2*r+'v'+2*r+'h-'+2*r+'Z',O,2,'none',rows<9?'stroke-dasharray="5 3"':'')+dot(center,Y,3,O);
   if(i===3)art+='<circle cx="'+cx(X0)+'" cy="'+Y+'" r="5" stroke="'+K+'" fill="none"/>';
   art+=txt(132,174,'Center ('+X1/f+', '+20/f+')'+(rows<9?' · Clipped':''),O,14)
  }
  html+='<svg viewBox="0 0 264 178" style="overflow:hidden" role="img" aria-label="Level '+(k+1)+' correlation map">'+art+'</svg>'
 }
 $('mapGrid').classList.toggle('enlarged',!!level);$('mapGrid').innerHTML=html;
 $('queryRead').textContent=['','Two coordinates in A and two in B index the 4D correlation volume.','Source (30, 20), '+(raft?'Zero flow':'initial flow (2, 0)')+'. Orange outlines the window. Dashes indicate that it extends beyond the grid.','A residual of (+0.5, 0) cells moves the level 1 center from ('+X0+', 20) to ('+X1+', 20). Other levels shift proportionally.'][i]
 }
 function stop(){clearInterval(ticker);ticker=null;setIcon('corrPlay','play','Play the lookup')}
 buttons('csteps',['1','2','3','4'],0,i=>{stop();show(i)});
 $('corrNext').onclick=()=>{stop();show((current+1)%4)};
 $('corrPlay').onclick=()=>{if(ticker)return stop();show(0);setIcon('corrPlay','pause','Pause');ticker=setInterval(()=>{show(current+1);if(current===3)stop()},3000)};
 show(0,'data-href');

 $('corrBack').onclick=()=>{stop();show((current+3)%4)};playGuard($('query'),stop);
 let lossMode=0;
 function situation(i){
 $('lesson').innerHTML='<div class="example"><img loading="lazy" alt="Source texture" src="assets/'+(i===1?'book':'real')+'/a.webp"><div'+(i===2?' class="occluded"':'')+'><img loading="lazy" alt="Target patch" src="assets/'+(i===1?'book':'real')+'/b.webp"></div></div><div><p>'+['Distinctive textures make matching easier. Try a prediction close to the true position.','Repeated patterns create several plausible matches. Both loss components share one center.','Move the striped mask to hide part of the target. The slider changes only the illustration.'][i]+'</p>'+(i===2?'<label class="maskControl"><span>Occluder position</span><input type="range" aria-label="Move the occluder" id="maskPos" value="57"></label>':'')+'<button id="caseR">'+(i?'Try a large error':'Try zero error')+'</button></div>';
 if(i===1){
 let group=document.createElement('div');group.id='patterns';group.className='seg';$('lesson').lastChild.append(group);
 buttons('patterns',['Match 1','Match 2','Match 3'],0,j=>{
 const patch=document.querySelector('.example div img');patch.style.transformOrigin=['52% 50%','40% 66%','59% 46%'][j];patch.style.transform='scale(2.6)'
 });group.firstChild.click()
 }
 if(i===2){let slider=$('maskPos'),target=document.querySelector('.example .occluded');slider.oninput=()=>target.style.setProperty('--left',slider.value+'%');slider.oninput()}
 $('caseR').onclick=()=>{$('residual').value=i?8:0;mol()};$('caseR').click()
 }
 function mol(){
 const width=+$('widthB').value;$('wideLabel').textContent='Wide scale '+width;$('scaleValue').textContent=width;
 let a=$('alpha').value/100,r=+$('residual').value,p=(x,b)=>Math.exp(-Math.abs(x)/b)/(2*b),mix=x=>a*p(x,1)+(1-a)*p(x,width);
 $('alphav').textContent=fix(a,2);$('rv').textContent=fix(r,1);
 let max=lossMode?10:.5,Y=v=>232-(lossMode?-Math.log(v):v)*195/max;
 let s=txt(48,17,lossMode?'Negative log-likelihood':'Density',M,14,'start');
 for(let j=0;j<=5;j++)s+=path('M48 '+(232-j*39)+'H456')+txt(39,237-j*39,fix(j*max/5,1),M,14,'end');
 for(let j=-8;j<=8;j+=4)s+=txt(252+j*24,252,j);
 for(let [func,c] of [[x=>p(x,1),O],[x=>p(x,width),G],[mix,C]]){
 let d='';for(let j=0;j<=408;j++)d+=(j?'L':'M')+(48+j)+' '+fix(Y(func((j-204)/24)),2);
 s+=path(d,c,c===C?3:2,'none',c===C?'':'stroke-dasharray="5 4"')
 }
 let x=252+r*24;
 $('mol').innerHTML=s+path('M'+x+' 30V232',M)+dot(x,Y(mix(r)),5,C)+txt(252,274,'Residual r');
 let v=-Math.log(mix(r)),base=-Math.log(p(r,1));
 $('tradeoff').textContent='Loss difference (mixture − fixed) = '+sign(v-base,3);
 $('mol').setAttribute('aria-label',lossMode?'Negative log-likelihood':'Density');
 $('loss').innerHTML='<span>Fixed-scale loss <b>'+fix(base,3)+'</b></span><span>Mixture loss <b>'+fix(v,3)+'</b></span><p class="small">'+(Math.abs(v-base)<.0005?'The losses are nearly identical.':v>base?'Lower density at this residual increases the mixture loss.':'Higher density at this residual reduces the mixture loss.')+'</p>'
 }
 buttons('situation',['Distinct texture','Repeated texture','Occlusion'],0,situation);situation(0);
 buttons('function',['Density','Negative log-likelihood'],0,i=>{lossMode=i;mol()});
 $('widthB').oninput=$('alpha').oninput=$('residual').oninput=mol;$('alphaReset').onclick=()=>{$('widthB').value=4;$('alpha').value=80;$('function').firstChild.click();$('situation').firstChild.click()};
 let raf;
 function camera(){
 let v=Number($('camera').value)/100;$('camv').textContent=fix(v,2)+' m';
 let s=rect(0,0,480,260,'#eef4ff',15)+path('M0 143L100 63 182 140 320 54 480 150V167H0Z','none',0,'#d6e3f6')+rect(0,144,480,116,'#e1edea')+path('M216 144H267L445 260H40Z','none',0,'#bccadd');
 for(let j=0;j<4;j++)s+=rect(235-8*v,150+Math.pow(j,2)*10,4+j,5+3*j,'white');
 for(const [x,y,z,h,c,name] of [[370,176,10,68,G,'Far'],[199,234,+$('depth').value,111,C,'Near']]){
 let shift=240*v/z,X=x-shift;
 s+=rect(x-2,y-h,4,h,'#9aaac0')+rect(X-2,y-h,4,h,K)+rect(X-26,y-h-30,52,35,c,6)+txt(X,y-h-7,name,'white',16);
 if(shift>1)s+=path('M'+x+' '+(y+5)+'h-'+shift+'l6 -4m-6 4l6 4',c,2);
 s+=txt(X,y-h-39,(shift?'← ':'')+fix(shift,1)+' px',c,14)
 }
 $('depthV').textContent=$('depth').value+' m';
 let x=165+110*v;
 const cameras=v===0?txt(165,102,'A = B'):txt(156,102,'A')+txt(x+9,102,'B',C);
 $('above').innerHTML=txt(66,25,'Top view')+cameras+path('M165 85H'+x,K,2)+[[125,85-7*Number($('depth').value)],[350,15]].map(([u,y])=>path('M165 85L'+u+' '+y+'L'+x+' 85',C,1.5)+dot(u,y,5,G)).join('');
 $('rigid').innerHTML=s+txt(462,245,'Schematic',M,12,'end')
 }
 $('depth').oninput=$('camera').oninput=()=>{cancelAnimationFrame(raf);camera()};
 $('camAgain').onclick=()=>{cancelAnimationFrame(raf);let t0=performance.now();function tick(t){$('camera').value=motionOK?clamp((t-t0)/23,0,100):100;camera();if(Number($('camera').value)<100)raf=requestAnimationFrame(tick)}raf=requestAnimationFrame(tick)};camera();
 const variants=[['Zero flow',.201,'Starting from zero saves computation but increases EPE.'],['L1 loss',.206,'Replacing the Laplace mixture with L1 loss increases EPE on these sequences.'],['+ TartanAir',.179,'Pretraining on rigid flow from TartanAir reduces EPE.'],['One Laplace',.217,'A single Laplace distribution yields higher EPE than the mixture.'],['Free scales',.248,'Allowing both scales to vary gives the highest EPE among the settings shown.'],['RAFT GRU',.189,'The RAFT update block uses more computation for a similar EPE.']];

 playGuard($('pretrain'),()=>cancelAnimationFrame(raf));
 variants.push(['Baseline',.187,'The baseline predicts the initial flow and uses two ConvNeXt blocks and a Laplace mixture with one fixed scale.']);
 variants.sort((a,b)=>a[1]-b[1]);
 function ab(i){
 active('abChart',i);
 let [label,v,note]=variants[i];
 $('abName').textContent=label+' · '+sign(v-.187,3)+' px';$('abExplain').textContent=note;
 }
 buttons('abChart',variants.map(([label,v])=>{
  const p=(v-.187)/.07*50+50,col=v<.187?G:v>.187?O:M,l=Math.min(50,p),w=Math.abs(p-50);
  return '<span>'+label+'</span><i><u style="left:'+l+'%;width:'+w+'%;background:'+col+'"></u><b style="left:'+p+'%;background:'+col+'"></b></i><span>'+fix(v,3)+'　'+sign(v-.187,3)+'</span>';
 }),3,ab);ab(3);
 const sota=[
  {name:'SEA-RAFT (M)',short:'M',ms:70.96,clean:1.44,final:2.86,kitti:4.64,ours:1,note:'4 updates · TartanAir pretraining. 2.0× faster than RAFT with equal Sintel Final EPE and lower KITTI Fl-all (4.64% vs. 5.10%).'},
  {name:'SEA-RAFT (L)',short:'L',ms:108.0,clean:1.31,final:2.60,kitti:4.30,ours:2,note:'12 updates (same weights as M). Adds 37.04 ms (+52.2%) to cut Sintel Final by 0.26 px and KITTI Fl-all to 4.30% — beating every baseline shown on KITTI.'},
  {name:'RAFT',short:'RAFT',ms:140.7,clean:1.61,final:2.86,kitti:5.10,sMark:'⋆',note:'Warm-start on Sintel (24/32 updates). SEA-RAFT(M) matches its Sintel Final EPE at half the latency; SEA-RAFT(L) outperforms it on all three metrics while still faster.'},
  {name:'GMA',short:'GMA',ms:183.3,clean:1.39,final:2.47,kitti:5.15,sMark:'⋆',note:'Warm-start on Sintel. Lower Sintel Final EPE than SEA-RAFT(L) (2.47 vs. 2.60), but 1.7× slower and higher KITTI outlier rate (5.15% vs. 4.30%).'},
  {name:'RPKNet',short:'RPKNet',ms:183.3,clean:1.31,final:2.65,kitti:4.64,note:'Matches SEA-RAFT(L) on Sintel Clean (1.31) and SEA-RAFT(M) on KITTI (4.64%), but runs 1.7× slower than L and 2.6× slower than M.'},
  {name:'GMFlow+',short:'GMFlow+',ms:249.6,clean:1.03,final:2.37,kitti:4.49,note:'Strong Sintel accuracy (1.03 Clean / 2.37 Final) at 2.3× the latency of SEA-RAFT(L), while still slightly higher on KITTI Fl-all (4.49% vs. 4.30%).'},
  {name:'SKFlow',short:'SKFlow',ms:331.9,clean:1.28,final:2.23,kitti:4.85,sMark:'⋆',note:'Warm-start on Sintel. Lower Sintel Final EPE (2.23) at 3.1× the latency of SEA-RAFT(L), with higher KITTI Fl-all (4.85% vs. 4.30%).'},
  {name:'FlowFormer++',short:'FF++',ms:373.4,clean:1.07,final:1.94,kitti:4.52,kMark:'†',note:'Extra YouTube-VOS data and KITTI tiling. Best Sintel Final (1.94) at 3.5× the latency of SEA-RAFT(L), while SEA-RAFT(L) still leads on KITTI Fl-all (4.30% vs. 4.52%†).'}
 ];
 const metrics=[
  {key:'final',label:'Sintel Final / px ↓',zoomMin:2.4,zoomMax:3.0,zoomStep:.1,sotaMin:1.8,sotaMax:3.0,sotaStep:.2,
   below:[0,1,0,1,0,0,0,0]},
  {key:'kitti',label:'KITTI Fl-all / % ↓',zoomMin:4.0,zoomMax:5.0,zoomStep:.2,sotaMin:4.0,sotaMax:5.4,sotaStep:.2,
   below:[0,1,1,0,1,1,0,1]},
  {key:'clean',label:'Sintel Clean / px ↓',zoomMin:1.2,zoomMax:1.6,zoomStep:.1,sotaMin:.9,sotaMax:1.7,sotaStep:.2,
   below:[0,1,0,0,1,0,0,1]}
 ];
 let benchMetric=0,benchScope=0,selectedModel=0;
 function bench(){
  const m=metrics[benchMetric],zoom=benchScope===1;
  const rows=zoom?sota.slice(0,2):sota;
  if(selectedModel>=rows.length)selectedModel=0;
  const min=zoom?m.zoomMin:m.sotaMin,max=zoom?m.zoomMax:m.sotaMax,step=zoom?m.zoomStep:m.sotaStep;
  const X=zoom?t=>56+(t-60)*6:t=>56+(t-50)/350*380;
  const Y=v=>220-(v-min)*180/(max-min);
  const right=zoom?416:436;
  let art=txt(12,20,m.label,K,16,'start');
  if(!zoom)art+=txt(right,20,'Faster & more accurate ↙',M,12,'end');
  const ticks=Math.round((max-min)/step);
  for(let j=0;j<=ticks;j++){
   const v=min+j*step,y=Y(v);art+=path('M56 '+y+'H'+right)+txt(45,y+5,fix(v,1),M,14,'end')
  }
  const xTicks=zoom?[60,70,80,90,100,110,120]:[50,100,150,200,250,300,350,400];
  for(const t of xTicks)art+=txt(X(t),241,t,M,14);
  art+=txt((56+right)/2,266,'Latency / ms',M,14)+path('M56 40V220H'+right,M);
  art+=path('M'+X(sota[0].ms)+' '+Y(sota[0][m.key])+'L'+X(sota[1].ms)+' '+Y(sota[1][m.key]),C,2,'none','stroke-dasharray="5 5"');
  rows.forEach((r,j)=>{
   const x=X(r.ms),y=Y(r[m.key]),col=r.ours===1?C:r.ours===2?O:'#73849e',rad=r.ours?7:5;
   const dy=zoom?-14:(m.below[j]?19:-11);
   const lbl=zoom?(r.short+' · '+fix(r[m.key],2)):(r.ours?r.short+' · '+fix(r[m.key],2):r.short);
   art+=dot(x,y,rad,col)+txt(x,y+dy,lbl,r.ours?K:M,zoom?16:(r.ours?13:12));
  });
  $('ml').innerHTML='<svg viewBox="0 0 '+(zoom?450:464)+' 274">'+art+'</svg>';
  const fVal=(r,k)=>fix(r[k],2)+(k==='kitti'?'%'+(r.kMark||''):(r.sMark||''));
  $('mlTable').innerHTML=zoom
   ?table(['Model','ms','Clean','Final','Fl-all'],[['M · 4 steps','70.96','1.44','2.86','4.64%'],['L · 12 steps','108.0','1.31','2.60','4.30%']])
   :table(['Method','ms','Clean','Final','Fl-all'],rows.map(r=>[r.ours?'<strong>'+r.name+'</strong>':r.name,r.ms===108?'108.0':fix(r.ms,r.ms<100?2:1),fVal(r,'clean'),fVal(r,'final'),fVal(r,'kitti')]));
  function pick(k){
   selectedModel=k;
   const r=rows[k];
   $('mlNote').textContent=zoom
    ?('Eight extra updates add 37.04 ms (+52.2%). '+(benchMetric===1?'KITTI Fl-all drops by 0.34 percentage points (7.3% relative).':benchMetric===2?'Sintel Clean EPE drops by 0.13 px (9.0%).':'Sintel Final EPE drops by 0.26 px (9.1%).'))
    :(r.name+' ('+(r.ms===108?'108.0':fix(r.ms,r.ms<100?2:1))+' ms): '+r.note);
   for(let sel of ['#ml circle','#mlTable tbody tr'])$$(sel).forEach((el,j)=>{el.classList.toggle('lit',j===k);el.setAttribute('aria-pressed',j===k)})
  }
  for(let sel of ['#ml circle','#mlTable tbody tr'])$$(sel).forEach((p,j)=>{
   p.setAttribute('role','button');p.setAttribute('tabindex',0);p.setAttribute('aria-label',rows[j].name+' '+rows[j].ms+' ms, '+rows[j][m.key]);
   p.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();pick(j)}};p.onclick=()=>pick(j);p.onpointerenter=()=>pick(j)
  });
  pick(selectedModel)
 }
 buttons('benchScope',['Selected baselines','M vs. L zoom'],0,i=>{benchScope=i;selectedModel=0;bench()});
 buttons('bench',['Sintel Final','KITTI Fl-all','Sintel Clean'],0,i=>{benchMetric=i;bench()});
 bench()
}
