"""Render an original 55-second subtitled experiment walkthrough from stored measurements."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,csv,subprocess
from functools import lru_cache
A=Path(__file__).resolve().parents[1]/'assets'
D=A.parents[1]/'pilot/supplement/data'
ink='#142540'; blue='#3459c3';gray='#62718b'; bg='#f6f7fc'
@lru_cache(None)
def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/arial'+('bd' if bold else '')+'.ttf',size)
@lru_cache(None)
def img(src,w):
    p=Image.open(A/src).convert('RGB')
    return p.resize((w,round(w*p.height/p.width)),Image.Resampling.LANCZOS)
def text(x,y,s,size=22,color=ink,b=False,anchor='lm'):
    draw.text((x,y),s,font=font(size,b),fill=color,anchor=anchor)
def point(x,y,c=blue):
    draw.ellipse((x-10,y-10,x+10,y+10),c,'white',3)
def tag(x,y,title):
    draw.rounded_rectangle((x,y,x+font(21,True).getlength(title)+30,y+40),7,ink)
    text(x+15,y+19,title,21,'white',True)
def pair(n,l,r,a,b):
    for i,(src,label) in enumerate([(l,a),(r,b)]):
        p=img(n+'/'+src,512 if n=='motion' else 568)
        x=336+608*i-p.width//2
        y=340-p.height//2
        frame.paste(p,(x,y))
        tag(x+10,y+10,label)
def arrow(x,y,u,v):
    a=np.arctan2(v,u)
    X,Y=x+u,y+v
    draw.line((x,y,X,Y),ink,10)
    draw.line((x,y,X,Y),'white',5)
    for w in (a-.5,a+.5):
        draw.line((X,Y,X-14*np.cos(w),Y-14*np.sin(w)),'white',5)
def render(t):
    global frame,draw
    frame=Image.new('RGB',(1280,720),'#f5f8fc')
    draw=ImageDraw.Draw(frame)
    cuts=[0,6,12,18,26,34,41,48]
    k=sum(t>=s for s in cuts)-1
    dt=t-cuts[k]
    text(52,40,'SEA-RAFT    /    OPTICAL FLOW',19,blue,True)
    text(1228,40,f'EXPERIMENTS    /    0{k+1}    —    08',19,gray,True,'rm')
    text(52,99,['Where does this point move in the next frame?','Reading direction from optical flow','Measuring error against ground truth','One pair of frames, five predictions','Book cover  /  From color to error','Scissors  /  A different outcome','What happens across 50 images?','How much time do two more updates take?'][k],36,ink,True)
    sub=['The model predicts a shift of 1.12 px left and 10.73 px up at the dog’s nose.','Hue shows direction. Lighter colors indicate less motion.','The bear moves 28 px right. We score only matching foreground pixels.','All five predictions estimate the same endpoint for the same pair of frames.','At the center of the book, the error rises from 0.2045 to 0.9631 px.','For the scissors, mean error falls from 0.0359 to 0.0204 px.','With a 24 px shift to the right, 24 images improve and 26 get worse.','Two more updates cost 22.34 ms on the original six images. Gains vary by scene.'][k]
    if k<2:
        pair('real','a.webp','b.webp' if not k else 'flow4.png','A   Source','B   Target' if not k else 'Flow    /    Step 4')
        for j in range(2):
            road=k==1 and dt>3.7
            x=52+608*j+(300 if road else 440)*568/768
            y=180+(320 if road else 200)*568/768
            if j and not k:
                if dt<1:continue
                arrow(x,y,-.83,-7.94)
                x-=.83;y-=7.94
            point(x,y,'#df621c' if j else blue)
            draw.ellipse((x-23,y-23,x+23,y+23),outline='white',width=2)
        if k==0 and dt>=2:
            z=img('real/b.webp',768).crop((408,158,470,220)).resize((182,182))
            frame.paste(z,(1028,300))
            arrow(1122,423,-3.29*min(1,dt-2),-31.5*min(1,dt-2))
            tag(1028,441,'Zoom · ~3×')
        if k:
            import colorsys
            for a in range(360):
                draw.pieslice((1052,335,1184,467),a,a+1,fill=tuple(round(v*255) for v in colorsys.hsv_to_rgb(a/360,1,1)))
            if not road:arrow(1118,401,-5,-48)
            else:point(1118,401,'white')
    elif k==2:
        pair('motion','a.webp','b.webp' if dt<2 else 'flow4.png' if dt<4 else 'error4.png','Moving foreground','Target' if dt<2 else 'Rightward flow' if dt<4 else 'Gray pixels excluded')
        arrow(336,340,28,0)
    elif k==3:
        i=min(4,max(0,int(dt-2)))
        pair('book','a.webp','b.webp' if dt<2 else 'error%d.png'%i,'Source   /   True shift +24 px','Target' if dt<2 else ('Initial' if not i else f'Step {i}')+'   /   Yellow ≥ 1 px')
        if dt<2:
            for xx in [52,660]:
                draw.rectangle((xx+26 if xx>52 else xx,163,xx+568 if xx>52 else xx+542,517),outline=blue,width=4)
            arrow(926,340,27,0)
        point(318,340)
        if dt<2:point(953,340)
        else:
            tag(690,452,'Point error   %.4f px'%float(rows[i]['epe']))
            draw.rounded_rectangle((78,312,286,504),10,'white')
            text(182,334,'Offset from truth',18,gray,True,'mm')
            draw.line((90,406,270,406),gray,1)
            draw.line((210,360,210,490),gray,1)
            for j in range(i+1):
                r=rows[j];point(210+(float(r['u'])-24)*5,406+float(r['v'])*5,blue if j==i else gray)
    elif k in [4,5]:
        n=['book','scissors'][k-4]
        layer=('flow' if dt<2 else 'error') if k==4 else ('error' if dt<2 else 'detail')
        scale={'flow':'Flow','error':'0 – 1 px','detail':'0 – 0.10 px'}[layer]
        pair(n,layer+'2.png',layer+'4.png','Step 2   /   '+scale,'Step 4   /   '+scale)
        if k==5 and dt>=2:
            tag(748,82,'Scale limit 1 → 0.10 px   /   Same predictions')
        if dt>=2:
            for j in range(2):
                x=318+608*j;y=340 if k==4 else 309
                radius=20+48*max(0,1-(dt-2)/1.4)
                draw.ellipse((x-radius,y-radius,x+radius,y+radius),outline='white',width=3)
                if dt>4:
                    if k==4:tag(x-90,450,'Point error   '+['0.2045','0.9631'][j]+' px')
                    else:
                        p=img('scissors/a.webp',512).crop((195,87,285,177)).resize((142,142))
                        frame.paste(p,(x+84,353))
                        point(x+155,424)
    elif k==6:
        for i,row in enumerate(changes[:int(dt*15)+1]):
            x,y=66+i%10*53,186+i//10*54
            c='#08776e' if float(row['delta_epe'])<0 else '#b94725'
            draw.rounded_rectangle((x,y,x+42,y+42),7,c)
            text(x+21,y+19,'−' if float(row['delta_epe'])<0 else '+',21,'white',True,'mm')
            if row['name']=='fullmoon' and dt>3.5:draw.ellipse((x+6,y+6,x+36,y+36),outline='white',width=4)
        text(66,488,'24 improved',29,'#08776e',True);text(333,488,'26 worsened',29,'#b94725',True)
        if dt>3.5:
            frame.paste(img('fullmoon/a.webp',425),(719,166))
            text(719,476,'Moon image · Mean error fell by 3.6119 px',25,ink,True)
    else:
        for j,(label,ms) in enumerate([('Step 2',81.92),('Step 4',104.26)]):
            y=225+105*j
            text(85,y,label,28,ink,True)
            draw.rounded_rectangle((222,y-22,223+ms*7.6*min(1,dt/1.2),y+22),6,[blue,'#b94725'][j])
            text(1200,y,f'{ms} ms',29,ink,True,'rm')
        text(85,441,'RTX 3050 Laptop   ·   512 × 320   ·   30 runs per setting',24,gray)
        text(85,493,'Spring-S    /    Synthetic translations',21,blue,True)
    text(640,573,sub,28,ink,True,'mm')
    draw.rectangle((54,634,1226,639),'#dce4f1')
    draw.rectangle((54,634,54+1172*t/55,639),blue)
    return frame
def read(file):
    with open(D/file,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
rows=[r for r in read('anchors.csv') if r['name']=='book']
changes=sorted([r for r in read('changes.csv') if r['region']=='full'],key=lambda r:float(r['delta_epe']))
render(7).save(A/'poster.webp',quality=93)
fps=24
proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(fps),'-i','-','-an','-c:v','libx264','-threads','4','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(A/'experiments.mp4')],stdin=subprocess.PIPE)
for i in range(55*fps):
    proc.stdin.write(render(i/fps).tobytes())
proc.stdin.close()
assert proc.wait()==0
