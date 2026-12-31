"""Run with Playwright. Uses local files only."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from urllib.parse import unquote, urlsplit
import os, sys
BASE=Path(__file__).resolve().parents[1]
SITE_URI=BASE.as_uri()+'/'
out=Path(os.environ.get('SEA_RAFT_QA',BASE.parent/'tmp'/'sea-raft-page-qa'))
out.mkdir(parents=True,exist_ok=True)
def audit(browser,w):
    errors=[]
    t=browser.new_page(viewport={'width':w,'height':{1440:900,1366:768,768:1024,390:844,360:800}.get(w,840)},device_scale_factor=1 if w<800 else .8,reduced_motion='reduce',has_touch=w<800)
    t.on('pageerror',lambda e:errors.append(e.stack))
    t.on('requestfailed',lambda r:errors.append(r.url) if r.failure!='net::ERR_ABORTED' else None)
    t.set_default_timeout(4000)
    uris=set()
    t.on('request',lambda r:uris.add(r.url))
    t.goto((BASE/'index.html').as_uri(),wait_until='networkidle')
    assert t.locator('html').get_attribute('lang')=='en'
    def snap(file,id=None):
        if id:t.locator(id).first.evaluate('el=>el.scrollIntoView()')
        t.wait_for_timeout(170)
        t.screenshot(path=out/(str(w)+file+'.png'))
        assert not t.evaluate(r"""()=>/[\u3400-\u9fff]/.test(document.body.innerText)"""),file
        width=t.evaluate('document.documentElement.scrollWidth')
        if width>w:
            print('overflow',file,width,t.evaluate("Array.from(document.querySelectorAll('body *')).filter(x=>x.getBoundingClientRect().right>innerWidth+1).slice(0,6).map(x=>x.tagName+'.'+x.id+'.'+x.className)"))
            errors.append('overflow'+file)
    def check(id,word):
        t.wait_for_function('(arg)=>document.getElementById(arg[0]).textContent.includes(arg[1])',arg=[id,word])
    def click(sel):
        t.click(sel)
        t.wait_for_timeout(45)
    def aligned(selector,*dimensions,count=2):
        if w<951:return
        boxes=[el.bounding_box() for el in t.locator(selector).all()]
        assert len(boxes)==count and all(boxes), (selector,boxes)
        for dim in dimensions:
            values=[box[dim] for box in boxes]
            assert max(values)-min(values)<1, (selector,dim,values)
    def chart_pair(name):
        aligned(name+' svg','y','width','height')
        aligned(name+' figcaption','y','height')
        overlaps=t.locator(name+' svg').evaluate_all("""charts=>charts.flatMap(chart=>{
            const labels=Array.from(chart.querySelectorAll('text'));
            const conflicts=[];
            for(const [i,label] of labels.entries()){
                const a=label.getBoundingClientRect();
                for(const next of labels.slice(i+1)){
                    const b=next.getBoundingClientRect();
                    if(Math.min(a.right,b.right)>Math.max(a.left,b.left)+1 &&
                       Math.min(a.bottom,b.bottom)>Math.max(a.top,b.top)+1)
                        conflicts.push([label.textContent,next.textContent]);
                }
            }
            return conflicts;
        })""")
        assert not overlaps, (name,overlaps)
    def point(x,y,canvas='#lc',size=320):
        box=t.locator(canvas).bounding_box()
        t.locator(canvas).click(position={'x':box['width']*(x+.4)/512,'y':box['height']*(y+.4)/size})
        t.wait_for_timeout(90)
    try:
        t.wait_for_function("document.querySelectorAll('#trail circle').length===6")
        snap('home')
        files={BASE/unquote(urlsplit(url[len(SITE_URI):]).path) for url in uris if url.startswith(SITE_URI)}
        print('initial',w,sum(path.stat().st_size for path in files),flush=True)
        assert t.locator('#flow').bounding_box()['y']>=t.viewport_size['height']-1
        assert t.is_visible('#overview .waves')
        assert not any(x.endswith(('numbers.js','extended.js','poster.webp','experiments.mp4')) for x in uris)
        assert t.locator('.explore').bounding_box()['y']<t.viewport_size['height']
        assert not t.locator('nav .current').count()
        click('.explore')
        t.wait_for_selector('nav a.current[href="#flow"]',state='attached')
        snap('flow')
        aligned('#flowTitle,#labHeading,#method h2,#paper h2,#stats h2,#resources h2','x',count=8)
        aligned('.photoPair canvas','y','width','height')
        assert t.is_visible('#coords') and t.locator('#coordTable tbody tr').count()==5
        assert '4' in t.inner_text('#coordTable [aria-current]')
        t.locator('#coordTable tbody tr:nth-child(2)').press('Enter')
        t.wait_for_selector('#coordTable tbody tr:nth-child(2)[aria-current]:focus')
        assert '1' in t.inner_text('#coordTable [aria-current]')
        click('#coordTable tbody tr:nth-child(5)')
        assert '4' in t.inner_text('#coordTable [aria-current]')
        click('#expand')
        assert t.is_visible('.viewer.large') and t.evaluate("document.querySelector('header').inert")
        t.keyboard.press('Escape')
        assert t.evaluate("document.activeElement.id==='expand' && !document.querySelector('header').inert")
        snap('coordinates','#coordinates')
        click('#coordinates summary')
        assert not t.is_visible('#coords')
        click('#coordinates summary')
        t.locator('#flow').evaluate('el=>el.scrollIntoView()')
        target={1366:496,1440:528,390:358}.get(w)
        if target:assert abs(t.locator('#lc').bounding_box()['width']-target)<1
        if w<700:
            click('#views button[data-v=b]');click('#spots button:last-child')
            assert t.is_visible('#bCanvas') and not t.is_visible('#aCanvas')
            click('#homeFlow')
        assert t.locator('#fsteps').bounding_box()['y']+t.locator('#fsteps').bounding_box()['height']<=t.viewport_size['height']+5
        click('#fsteps button:first-child');check('pointRead','2.21')
        assert 'Initial' in t.inner_text('#coordTable [aria-current]')
        click('#spots button:nth-child(2)');click('#fsteps button:last-child');check('pointRead','10.73')
        click('#spots button:last-child');check('pointRead','near')
        click('#views button:last-child');check('flowlegend','No ground truth')
        click('#homeFlow');t.focus('#aCanvas');t.keyboard.press('ArrowRight');check('coords','424')
        assert t.is_visible('#architecture') and t.is_visible('#firstLookup')
        assert t.locator('#parallel, #pathsCompare, #compareExamples, #guideBar, #allNumbers, #detailTable').count()==0
        click('#model button:last-child');click('#nextNet');check('netDesc','only frame A')
        assert t.is_visible('#firstLookup.raft')
        click('#resetNet');check('net','ground truth')
        assert t.is_visible('#firstLookup:not(.raft)');snap('architecture','#architecture')
        aligned('#net .network,#firstLookup','y')
        aligned('#corrStep,#texture','y')
        click('#choices button:last-child');check('calc','√4 = 0')
        click('#corrNext');click('#corrNext');check('corrDesc','324');snap('lookup','#query')
        aligned('#mapGrid svg','y','height','width',count=4)
        aligned('#corrStep,#texture','y')
        click('#selectLvl button:last-child');check('mapGrid','8 × 5')
        click('#corrNext');check('corrTitle','residual')
        lesson_width=t.locator('#lesson img').first.bounding_box()['width']
        for case in range(1,4):
            click(f'#situation button:nth-child({case})')
            # Repeated texture zooms inside the second fixed-size viewport.
            aligned('#lesson .example > *','y','width','height')
            if w>=951:assert abs(t.locator('#lesson img').first.bounding_box()['width']-lesson_width)<1
        check('loss','5.650')
        assert t.is_visible('#alpha')
        t.focus('#alpha');t.keyboard.press('End');check('loss','8.693');click('#function button:last-child');snap('mol','#training')
        click('#alphaReset');check('loss','0.856')
        check('rigid','48.0');t.focus('#camera');t.keyboard.press('Home');check('rigid','0.0')
        assert t.locator('#ml circle').count()==8
        aligned('.paperNotes h3','y')
        aligned('#pretrain .eyebrow,#rigid','y')
        click('#abChart button:first-child');check('abName','-0.008')
        click('#bench button:nth-child(2)');check('ml','4.30');snap('paper','#paper')
        click('#benchScope button:last-child')
        assert all(abs(float(v)-x)<.01 for v,x in zip(t.locator('#ml circle').evaluate_all('els=>els.map(e=>e.getAttribute("cy"))'),[104.8,166]))
        click('#bench button:first-child')
        assert all(abs(float(v)-x)<.01 for v,x in zip(t.locator('#ml circle').evaluate_all('els=>els.map(e=>e.getAttribute("cy"))'),[82,160]))
        click('#benchScope button:first-child')
        if w<=950:click('#menu')
        click('nav a[href="#lab"]');snap('highlights','#lab')
        aligned('#preview img','y','width','height')
        aligned('#preview strong','y')
        aligned('#lc,#rc','y','height','width')
        aligned('.endpointPlots svg','y','height','width')
        assert t.locator('#lab #preview button').count()==2
        assert t.locator('#lab h2').count()==1
        assert t.locator('#lab #preview button:first-child[aria-pressed=true]').count()==1
        check('preview','0.0359');check('preview','0.4792')
        assert t.locator('#preview strong:visible').count()==2
        assert t.locator('#resources details[open]').count()==0
        check('numbers','0.9631')
        assert t.is_visible('#solution') and t.is_visible('#trajectory')
        click('#layers button:first-child');check('labLegend','Red points right');check('numbers','0.9631')
        assert t.is_visible('#vectors') and t.locator('#vectors').get_attribute('aria-pressed')=='true'
        click('#vectors');assert t.locator('#vectors').get_attribute('aria-pressed')=='false'
        click('#vectors');assert t.locator('#vectors').get_attribute('aria-pressed')=='true'
        snap('lab_flow','#compare')
        click('#layers button:nth-child(2)');check('labLegend','Endpoint error')
        snap('truth','#truthBlock');check('truthRead','Ground truth')
        def check_crop_alignment():
            crop=t.locator('#truthBlock .crop').bounding_box()
            frame=t.locator('#truth').bounding_box()
            if w<700:
                assert crop['y']+crop['height']<frame['y']
                assert abs(crop['x']+crop['width']/2-frame['x']-frame['width']/2)<1
            else:
                assert abs(crop['y']-frame['y'])<1, (crop,frame)
            assert abs(crop['height']-frame['height'])<1, (crop,frame)
            assert abs(crop['width']/frame['width']-536/512)<.001
        check_crop_alignment()
        click('#truthViews button:nth-child(2)');check_crop_alignment();point(8,140,'#truth');check('truthRead','No match')
        click('#truthMode button:last-child');check('truthTitle','28 px')
        point(8,100,'#truth',384);check('truthRead','Excluded')
        snap('bear','#truthBlock')
        assert not t.is_visible('#cropLabel') and not t.is_visible('#truthBlock .crop')
        click('#truthMode button:first-child');check('truthTitle','24 px')
        click('#truthViews button:last-child');check('truthMeans','Purple');check_crop_alignment()
        click('#truthViews button:first-child');check('truthRead','Ground truth');check_crop_alignment()
        check('numbers','0.4792');snap('book','#compare')
        assert t.locator('#numbers tbody tr').count()==5
        assert t.locator('#numbers .leftStep, #numbers .rightStep').count()==2
        snap('steps','#magnify')
        click('#guideCases button:nth-child(2)');check('numbers','0.0271')
        if w==1366:
            t.evaluate("()=>{window.normalPicture=picture;window.picture=(n,f)=>n==='scissors'&&f==='error4'?Promise.reject(Error('forced')):normalPicture(n,f)}")
            click('#preview button:last-child')
            t.wait_for_selector('#labStatus button')
            assert not t.is_visible('#solution') and not t.text_content('#verdict')
            t.evaluate("()=>{window.picture=normalPicture}")
            click('#labStatus button')
        else:click('#preview button:last-child')
        check('numbers','0.0206');check('labScope','Scissors')
        assert t.locator('#guideCases button:visible').count()==1
        assert t.locator('#preview button:last-child[aria-pressed=true]').count()==1
        point(140,120);click('#guideCases button:last-child');check('origin','240, 132')
        click('#detail');check('labLegend','0.10');snap('scissors','#compare')
        click('#labMode button:last-child')
        if w<700:click('#swapSample')
        click('#samples button:first-child');check('labLegend','≥ 1')
        point(487,120);check('origin','484')
        point(490,120);check('origin','No match')
        assert t.is_visible('#inputLayers') and t.is_visible('#left')
        click('#inputLayers button:last-child');point(8,140);check('origin','No match');assert '—' in t.inner_text('#numbers')
        click('#restore');check('trajectory','Step 4');snap('explore','#compare')
        click('#inputLayers button:last-child')
        point(26,140);check('origin','Source')
        click('#layers button:nth-child(2)');click('#mobileSides button:last-child' if w<700 else '#compareMode')
        t.select_option('#zoom',label='2×');t.focus('#curtain');t.keyboard.press('ArrowRight')
        click('#move');click('#move');click('#mobileSides button:first-child' if w<700 else '#compareMode');click('#restore')
        t.select_option('#left','4');assert t.input_value('#right')=='2'
        t.evaluate("()=>{for(let i=0;i<10;i++)document.querySelectorAll('#samples button')[i%7].click()}")
        check('verdict','Sheep')
        click('#labMode button:first-child');check('labScope','Scissors');check('labLegend','0.10')
        click('#preview button:first-child');check('numbers','0.9631');check('labScope','Book')
        assert t.locator('#guideCases button:visible').count()==2
        click('#labMode button:last-child');check('labScope','Sheep')
        click('#preview button:last-child');check('labScope','Scissors')
        click('#labMode button:last-child');check('labScope','Sheep')
        snap('stats','#stats')
        assert t.is_visible('#timeChart')
        aligned('#selectedImage .moonPair > img','y','height','width')
        click('#shiftDetails summary')
        assert t.is_visible('#dxChart')
        for i in range(1,5):
            click(f'#dx button:nth-child({i})')
            chart_pair('#dxChart')
        snap('shift','#dxChart')
        click('#shiftDetails summary')
        assert t.locator('#dist tbody tr').count()==50
        assert t.is_visible('#borderNote')
        first_before=t.locator('#dist tbody tr:first-child button').get_attribute('data-name')
        click('#sortDist');assert 'Worsened' in t.inner_text('#sortDist')
        assert t.locator('#dist tbody tr:first-child button').get_attribute('data-name')!=first_before
        click('#sortDist');assert 'Improved' in t.inner_text('#sortDist')
        check('groupRead','-0.0110');check('recheck','+0.0625');snap('leave','#loo')
        click('#cohort button:nth-child(2)');click('#interior');check('groupRead','+0.0003')
        assert t.locator('#dist tbody tr').count()==44
        click('#cohort button:last-child');click('#interior');check('finding','50 images');assert not t.is_checked('#interior')
        click('#interior');check('groupRead','+0.0175')
        click('#cohort button:first-child')
        assert t.locator('#dist tbody tr').count()==6
        click('#sixChart button[data-name=book]');check('verdict','0.4408');check('numbers','0.6072')
        click('#returnTo');t.wait_for_timeout(190);assert t.is_checked('#interior')
        t.select_option('#border','reflect');assert t.locator('#sixChart button').count()==0
        click('#interior');click('#cohort button:nth-child(2)');check('groupRead','-0.0284')
        check('recheck','+0.0549')
        t.select_option('#omit','banana1');check('recheck','-0.0282');check('selectedImage','banana1')
        assert t.locator('#selectedImage img').count()==0
        assert t.is_visible('#dist')
        click('#localRange');snap('dist','#changes')
        assert 0<t.locator('#dist tbody tr').count()<44
        click('#dist tbody tr:first-child button')
        assert t.locator('#dist button.picked').get_attribute('data-name')==t.input_value('#omit')
        assert t.is_checked('#compareCost')
        chart_pair('#timeChart')
        click('#compareCost');click('#compareCost');click('#initial');click('#timeSteps button:last-child');check('timeRead','104.26');snap('cost','#cost')
        chart_pair('#timeChart')
        assert t.is_visible('#uCounter') and t.is_visible('#uToLab')
        aligned('.rankMaps canvas,#rankBars','y','height',count=3)
        snap('quintiles','#rankLesson');click('#rankBars button:last-child');check('rankRead','Q5')
        assert t.is_visible('#qChart')
        click('#uSteps button:first-child');check('uNote','+0.532')
        click('#uSteps button:last-child');check('uNote','-0.092')
        click('#uMetric button:last-child');check('uNote','+2.2811')
        t.select_option('#uCase','except');check('uNote','+0.1616');check('rhoPicked','43 images')
        snap('u','#trend')
        assert t.is_visible('#extCurve svg') and t.is_visible('#extHist svg')
        check('extSummary','48 of the 49')
        check('extTiming','91.29 ms');check('extTiming','166.47 ms');check('extTiming','75.17 ms')
        click('#extSeries button:nth-child(4)');check('extRead','0.0214 px at step 5');check('extRead','step 12 (0.0177 px)')
        click('#extSeries button:nth-child(2)');check('extRead','0.3752')
        click('#extSeries button:first-child');check('extRead','0.5156')
        snap('extended','#extended')
        click('#extTab button:last-child')
        assert t.locator('#diagMode button').count()==2
        check('diagRead','0.0701');check('diagRead','0.0469')
        check('diagChart','Gradient ≤ Q25');check('diagChart','Gradient ≥ Q75')
        assert t.locator('#diagTable tbody tr:last-child td').all_inner_texts()[2:4]==['N/A','N/A']
        snap('thresholds','#extended')
        click('#diagMode button:last-child');check('diagRead','0.7454')
        assert t.locator('#diagTable tbody tr').count()==6 and 'Moon' not in t.inner_text('#diagTable')
        snap('diag','#extended')
        click('#extTab button:first-child')
        assert t.locator('#mbTable tbody tr').count()==8
        check('mbCompare','7 / 8');check('mbCompare','+0.168')
        check('mbCompare','vs. All 50');check('mbCompare','vs. New 44')
        check('mbUncertainty','21.51%');check('mbUncertainty','Dimetrodon, RubberWhale, Venus')
        click('#mbMetric button:nth-child(2)');check('mbChart','ΔEPE')
        t.locator('#mbTable button').nth(5).press('Enter');check('mbRead','Urban2')
        t.keyboard.press('Tab');t.keyboard.press('Space');check('mbRead','Urban3')
        assert t.locator('#mbTable button[aria-pressed=true]:focus').inner_text()=='Urban3'
        snap('deltas','#realCheck')
        click('#mbMetric button:last-child');check('mbChart','Hydrangea')
        click('#mbMetric button:first-child');snap('middlebury','#realCheck')
        assert not t.eval_on_selector('video','v=>v.muted')
        for i,sec in enumerate([0,11,21,32,45,61,78,98,116,138,161]):
            click(f'#chapters button:nth-child({i+1})')
            t.wait_for_function('s=>document.querySelector("video").currentTime>=s+.12',arg=sec)
            assert t.eval_on_selector('video','v=>Math.abs(v.duration-185)<.05')
        snap('film','#video')
        click('#revisit');check('timeRead','104.26')
        snap('foot','#resources')
    finally:
        print('QA',w,errors,flush=True)
        t.close()
    assert not errors
with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in map(int,sys.argv[1:] or [1366,1440]):audit(browser,width)
    browser.close()
