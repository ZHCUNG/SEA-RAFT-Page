"""Desktop regression checks on a case-sensitive, loopback-only Pages path."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
import mimetypes
import re

from playwright.sync_api import expect, sync_playwright

SITE = Path(__file__).resolve().parents[1]
PREFIX = '/SEA-RAFT-Page/'
FILES = {PREFIX + p.relative_to(SITE).as_posix(): p
         for p in [*SITE.glob('*.*'), *(SITE / 'assets').rglob('*')]
         if p.is_file() and (p.parent != SITE or p.suffix in ('.html', '.js', '.css', '.svg'))}
FILES[PREFIX] = SITE / 'index.html'


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = FILES.get(urlsplit(self.path).path)
        if not path:
            return self.send_error(404)
        payload = path.read_bytes()
        size = len(payload)
        # Chromium seeks in the walkthrough using byte ranges.
        match = re.fullmatch(r'bytes=(\d+)-(\d*)', self.headers.get('Range', ''))
        if match:
            start = int(match[1])
            end = min(int(match[2] or size - 1), size - 1)
            if not 0 <= start <= end:
                return self.send_error(416)
            payload = payload[start:end + 1]
            self.send_response(206)
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        else:
            self.send_response(200)
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Type', mimetypes.guess_type(path)[0] or 'application/octet-stream')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        try:
            self.wfile.write(payload)
        except ConnectionError:
            pass


def video_jump(page, seconds):
    page.locator('video').evaluate("""(v, t) => {
        v.pause();
        if (v.readyState === 0) v.load();
        v.currentTime = t;
    }""", seconds)
    page.wait_for_function("""t => {
        const v = document.querySelector('video');
        return v.readyState >= 2 && !v.seeking && Math.abs(v.currentTime - t) < .02
    }""", arg=seconds)
    page.click('#revisit')
    expect(page.locator('#returnTo')).to_be_visible()


def check_target(page, name):
    page.wait_for_function("""id => {
        const y = document.getElementById(id).getBoundingClientRect().top;
        return location.hash === '#' + id && y >= 0 && y < 125;
    }""", arg=name)
    expect(page.locator(f'nav a[href="#{name}"]')).to_have_class('current')
    expect(page.locator('#returnTo')).to_be_hidden()


def exercise(page, url):
    page.goto(url, wait_until='networkidle')
    initial = page.evaluate('performance.getEntriesByType("resource").map(x=>x.name)')
    assert not any(s.endswith(('extended.js', 'numbers.js', '.mp4')) for s in initial)
    page.click('nav a[href="#video"]')
    for seconds, check_kind in [(12.5, 'nose'), (18.0, 'road'), (72.0, 'scissors'), (109.0, 'texture'), (142.0, 'middlebury')]:
        video_jump(page, seconds)
        if check_kind in ('nose', 'road'):
            expect(page.locator('#sourceCoord')).to_contain_text('(440, 200)' if check_kind == 'nose' else '(300, 320)')
            expect(page.locator('#views [data-v="flow"]')).to_have_attribute('aria-pressed', 'true')
        elif check_kind == 'scissors':
            expect(page.locator('#labLegend')).to_contain_text('0.10')
            expect(page.locator('#detail')).to_have_text('Use 0–1 px scale')
        elif check_kind == 'texture':
            expect(page.locator('#extPane1')).to_be_visible()
            expect(page.locator('#diagRead')).to_contain_text('0.0701')
        else:
            expect(page.locator('#mbTable tbody tr')).to_have_count(8)
            expect(page.locator('#realCheck h3')).to_be_in_viewport()
        if check_kind == 'road':
            page.go_back()
        else:
            page.click('#returnTo')
        expect(page.locator('#revisit')).to_be_focused()
        expect(page.locator('#revisit')).to_be_in_viewport()
        assert abs(page.locator('video').evaluate('v=>v.currentTime') - seconds) < .05
    video_jump(page, 162.5)
    expect(page.locator('#cost h3')).to_be_in_viewport()
    page.click('nav a[href="#paper"]')
    check_target(page, 'paper')

    page.click('nav a[href="#stats"]')
    expect(page.locator('#dist tbody tr')).to_have_count(50)
    expect(page.locator('#finding')).to_contain_text('+0.0625')
    page.click('#interior')
    page.fill('#search', 'Moon')
    expect(page.locator('#omit')).to_have_value('fullmoon')
    page.click('#openCase')
    expect(page.locator('#labScope')).to_contain_text('Moon')
    page.click('#samples button:first-child')
    page.go_back()
    expect(page.locator('#openCase')).to_be_focused()
    expect(page.locator('#openCase')).to_be_in_viewport()
    expect(page.locator('#omit')).to_have_value('fullmoon')
    expect(page.locator('#interior')).to_be_checked()
    expect(page.locator('#search')).to_have_value('Moon')
    page.click('#openCase')
    expect(page.locator('#labScope')).to_contain_text('Moon')
    page.click('nav a[href="#paper"]')
    check_target(page, 'paper')

    page.click('#samples button:nth-child(2)')
    if page.is_checked('#inside'):
        page.click('#inside')
    expect(page.locator('#labLegend')).to_contain_text('Most errors')
    page.select_option('#left', '0')
    expect(page.locator('#labLegend')).to_contain_text('Stripes')
    expect(page.locator('#labLegend')).not_to_contain_text('Most errors')
    page.select_option('#left', '2')
    expect(page.locator('#labLegend')).to_contain_text('Most errors')
    page.locator('#camera').press('Home')
    expect(page.locator('#above')).to_contain_text('A = B')
    page.locator('#camera').press('ArrowRight')
    expect(page.locator('#above')).not_to_contain_text('A = B')
    assert page.locator('#above text').evaluate_all("""labels=>{
        const [a,b]=labels.slice(1,3).map(t=>t.getBoundingClientRect());
        return a.right < b.left
    }""")
    page.click('nav a[href="#resources"]')
    links = page.locator('#resources a[download]')
    expect(links).to_have_count(3)
    for link in links.all():
        with page.expect_download() as result:
            link.click()
        assert result.value.path().read_bytes() == (SITE / link.get_attribute('href')).read_bytes()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')


def fault(page, url, script):
    pattern = '**/assets/' + script
    page.route(pattern, lambda route: route.abort())
    page.goto(url + '#video', wait_until='networkidle')
    video_jump(page, 162.5)
    if script == 'extended.js':
        expect(page.locator('#dist tbody tr')).to_have_count(50)
        expect(page.locator('#timeRead')).to_contain_text('104.26')
        expect(page.locator('#cost h3')).to_be_in_viewport()
        expect(page.locator('#uSteps button')).to_have_count(5)
        expect(page.locator('#middleburyStatus button')).to_be_visible()
        retry = '#extendedStatus button'
    else:
        expect(page.locator('#mbTable tbody tr')).to_have_count(8)
        expect(page.locator('#statsStatus')).to_be_in_viewport()
        retry = '#statsStatus button'
    page.unroute(pattern)
    page.click(retry)
    expect(page.locator('#dist tbody tr')).to_have_count(50)
    expect(page.locator('#mbTable tbody tr')).to_have_count(8)
    expect(page.locator('#extCurve svg')).to_be_visible()
    expect(page.locator('#statsStatus button,#extendedStatus button,#middleburyStatus button')).to_have_count(0)


def main():
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server, sync_playwright() as p:
        Thread(target=server.serve_forever, daemon=True).start()
        url = 'http://127.0.0.1:' + str(server.server_port) + PREFIX
        browser = p.chromium.launch()
        try:
            for width, height, blocked in [(1280, 720, None), (1920, 1080, None),
                                           (1366, 768, 'extended.js'), (1366, 768, 'numbers.js')]:
                errors = []
                page = browser.new_page(viewport={'width': width, 'height': height}, reduced_motion='reduce')
                page.set_default_timeout(8000)
                page.on('pageerror', lambda e: errors.append(e.stack))
                page.on('response', lambda r: errors.append((r.url, r.status)) if r.status >= 400 else None)
                if blocked:
                    fault(page, url, blocked)
                else:
                    exercise(page, url)
                assert not errors, errors
                print(f'Passed at {width}x{height}, blocked script: {blocked}', flush=True)
                page.close()
        finally:
            browser.close()
            server.shutdown()


if __name__ == '__main__':
    main()
