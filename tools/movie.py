"""Render the subtitled & narrated SEA-RAFT experiment walkthrough from packaged measurements.

Narration audio is synthesized offline with the open-source Kokoro-82M v1.0 voice model
(Apache 2.0, kokoro-onnx, voice `af_heart`) and muxed as 48 kHz AAC into `assets/experiments.mp4`.
"""
from __future__ import annotations

import argparse
import colorsys
import csv
import io
import json
import math
import subprocess
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
MEASUREMENTS_ZIP = ASSETS / 'measurements.zip'
EXTENDED_JS = ASSETS / 'extended.js'

W, H = 1280, 720
BG = '#f5f8fc'
CARD = '#ffffff'
ICE = '#eef4ff'
WARN_BG = '#fff4ec'
LINE = '#dce4f1'
INK = '#142540'
BLUE = '#3158bc'
LIGHT_BLUE = '#7fa2e0'
ORANGE = '#bd5126'
GREEN = '#08776e'
GRAY = '#586c89'

FONT_FILES = {
    'sans': ['C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/arial.ttf'],
    'sans_b': ['C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/arialbd.ttf'],
    'serif_b': ['C:/Windows/Fonts/georgiab.ttf', 'C:/Windows/Fonts/arialbd.ttf'],
    'mono': ['C:/Windows/Fonts/consola.ttf', 'C:/Windows/Fonts/arial.ttf'],
    'mono_b': ['C:/Windows/Fonts/consolab.ttf', 'C:/Windows/Fonts/arialbd.ttf'],
}


@lru_cache(None)
def font(size: int, style: str = 'sans') -> ImageFont.FreeTypeFont:
    for candidate in FONT_FILES[style]:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


@lru_cache(None)
def load_img(rel: str, width: int) -> Image.Image:
    im = Image.open(ASSETS / rel).convert('RGB')
    return im.resize((width, round(width * im.height / im.width)), Image.Resampling.LANCZOS)


def ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def rfix(val: float, digits: int = 3) -> str:
    q = Decimal('1') if digits == 0 else Decimal('1.' + '0' * digits)
    return str(Decimal(str(val)).quantize(q, rounding=ROUND_HALF_UP))


DEFAULT_TIMELINE = {
    'model': 'Kokoro-82M v1.0 (ONNX, Apache-2.0)',
    'voice': 'af_heart',
    'lang': 'en-us',
    'speed': 1.04,
    'sample_rate': 24000,
    'total_duration': 185,
    'audio_path': r'd:\DLtesk\tmp\kokoro-tts\build\narration.wav',
    'chapters': [
        {'index': 0, 'id': 'nose', 'label': 'Nose', 'title': 'Where does this point move in the next frame?',
         'caption': 'At the dog’s nose, SEA-RAFT predicts a shift of 1.12 px left and 10.73 px up.',
         'start': 0, 'duration': 11, 'end': 11, 'cue_offset': 3.863},
        {'index': 1, 'id': 'direction', 'label': 'Direction', 'title': 'Reading direction from optical flow',
         'caption': 'Hue shows direction and lighter colors indicate less motion; the road stays nearly still.',
         'start': 11, 'duration': 10, 'end': 21, 'cue_offset': 5.368},
        {'index': 2, 'id': 'bear', 'label': 'Bear', 'title': 'Measuring error against ground truth',
         'caption': 'The bear moves 28 px right. We score only matching foreground pixels.',
         'start': 21, 'duration': 11, 'end': 32, 'cue_offset': 5.28},
        {'index': 3, 'id': 'endpoint', 'label': 'Endpoint', 'title': 'One pair of frames, five predictions',
         'caption': 'On a 24 px paired crop, all five predictions estimate the same endpoint for the same frames.',
         'start': 32, 'duration': 13, 'end': 45, 'cue_offset': 7.362},
        {'index': 4, 'id': 'book', 'label': 'Book', 'title': 'Book cover  /  From color to error',
         'caption': 'On the book cover, center EPE rises from 0.2045 to 0.9631 px (mean 0.1560 to 0.4792 px).',
         'start': 45, 'duration': 16, 'end': 61, 'cue_offset': 4.784},
        {'index': 5, 'id': 'scissors', 'label': 'Scissors', 'title': 'Scissors  /  A different outcome',
         'caption': 'For the scissors, mean EPE falls from 0.0359 to 0.0204 px; the 0.10 px scale reveals fine gains.',
         'start': 61, 'duration': 17, 'end': 78, 'cue_offset': 9.379},
        {'index': 6, 'id': 'images', 'label': '50 Images', 'title': 'Why does mean EPE fall when most images worsen?',
         'caption': 'Across 50 images, 24 improve and 26 worsen; excluding Moon flips mean ΔEPE from −0.0110 to +0.0625 px.',
         'start': 78, 'duration': 20, 'end': 98, 'cue_offset': 6.153},
        {'index': 7, 'id': 'extended', 'label': 'Steps 0–12', 'title': 'What happens beyond four updates?',
         'caption': 'From step 4 to 12, EPE rises on 48 of 50 images; across 49 images, high-gradient pixels drift more.',
         'start': 98, 'duration': 18, 'end': 116, 'cue_offset': 9.565},
        {'index': 8, 'id': 'uncertainty', 'label': 'Uncertainty', 'title': 'Does lower uncertainty imply lower error?',
         'caption': 'On the book center pixel, U drops from 0.0571 to 5.86 × 10⁻⁶ while EPE rises; across 44 images, U↓ & EPE↑ hits 27.13%.',
         'start': 116, 'duration': 22, 'end': 138, 'cue_offset': 10.462},
        {'index': 9, 'id': 'middlebury', 'label': 'Middlebury', 'title': 'Checking eight Middlebury flow pairs',
         'caption': 'On eight Middlebury pairs, 7 of 8 improve (step 2 → 4), 6 edge up (step 4 → 12), and 21.51% show U↓ & EPE↑.',
         'start': 138, 'duration': 23, 'end': 161, 'cue_offset': 8.568},
        {'index': 10, 'id': 'timing', 'label': 'Timing', 'title': 'Latency cost and main takeaway',
         'caption': 'Two extra updates add 22.34 ms (2 → 4), and 4 → 12 adds 75.17 ms in a separate run; lower U alone is unreliable.',
         'start': 161, 'duration': 24, 'end': 185, 'cue_offset': 12.249},
    ],
}


def load_data() -> dict:
    raw_ext = EXTENDED_JS.read_text(encoding='utf8').strip()
    if raw_ext.startswith('window.EXTENDED='):
        raw_ext = raw_ext[len('window.EXTENDED='):]
    if raw_ext.endswith(';'):
        raw_ext = raw_ext[:-1]
    ext = json.loads(raw_ext)

    with ZipFile(MEASUREMENTS_ZIP) as zf:
        def read_csv(name: str) -> list[dict[str, str]]:
            text = zf.read(name).decode('utf-8-sig')
            return list(csv.DictReader(io.StringIO(text)))

        anchors = read_csv('anchors.csv')
        changes = read_csv('changes.csv')
        summary = read_csv('summary.csv')
        change_summary = read_csv('change_summary.csv')
        latency = read_csv('latency.csv')
        loo = read_csv('leave_one_out.csv')
        sea_json = json.loads(zf.read('sea.json').decode('utf8'))

    book_rows = [r for r in anchors if r['name'] == 'book']
    book_rows.sort(key=lambda r: int(r['step']))
    all50_changes = sorted(
        [r for r in changes if r['region'] == 'full'],
        key=lambda r: float(r['delta_epe']),
    )
    extra44_summary = sorted(
        [r for r in summary if r['group'] == 'extra44' and r['region'] == 'full'],
        key=lambda r: int(r['step']),
    )
    all50_cs = next(r for r in change_summary if r['group'] == 'all50' and r['region'] == 'full')
    no_moon_loo = next(
        r for r in loo if r['group'] == 'all50' and r['region'] == 'full' and r['excluded'] == 'fullmoon'
    )
    lat_map = {r['path']: float(r['median']) for r in latency}

    return {
        'ext': ext,
        'book_rows': book_rows,
        'changes': all50_changes,
        'extra44_summary': extra44_summary,
        'all50_mean_delta': float(all50_cs['mean_delta']),
        'no_moon_mean_delta': float(no_moon_loo['delta_epe']),
        'lat_step2': lat_map['2'],
        'lat_step4': lat_map['4'],
        'motion_epe4': float(sea_json['object_epe'][4]),
    }


def fmt_mmss(seconds: float) -> str:
    s = max(0, int(seconds))
    return f'{s // 60:02d}:{s % 60:02d}'


class Renderer:
    def __init__(self, data: dict, timeline: dict):
        self.data = data
        self.timeline = timeline
        self.chapters = timeline['chapters']
        self.total = float(timeline['total_duration'])
        self.wheel_img = self._build_wheel(140)

    @staticmethod
    def _build_wheel(size: int) -> Image.Image:
        # Crisp RGBA HSV optical-flow color wheel (white center = zero motion).
        y, x = np.mgrid[0:size, 0:size]
        cx = cy = (size - 1) / 2.0
        dx = (x - cx) / (size / 2.0)
        dy = (y - cy) / (size / 2.0)
        r = np.hypot(dx, dy)
        ang = (np.degrees(np.arctan2(dy, dx)) % 360.0) / 360.0
        out = np.zeros((size, size, 4), dtype=np.uint8)
        inside = r <= 1.0
        ys, xs = np.where(inside)
        for py, px in zip(ys, xs):
            rgb = colorsys.hsv_to_rgb(float(ang[py, px]), float(min(1.0, r[py, px])), 1.0)
            out[py, px] = (round(rgb[0] * 255), round(rgb[1] * 255), round(rgb[2] * 255), 255)
        img = Image.fromarray(out, 'RGBA')
        d = ImageDraw.Draw(img)
        d.ellipse((1, 1, size - 2, size - 2), outline=(255, 255, 255, 230), width=3)
        return img

    def txt(self, draw: ImageDraw.ImageDraw, x: float, y: float, s: str,
            size: int = 20, color: str = INK, style: str = 'sans', anchor: str = 'lm') -> None:
        draw.text((x, y), s, font=font(size, style), fill=color, anchor=anchor)

    def badge(self, draw: ImageDraw.ImageDraw, x: float, y: float, title: str,
              bg: str = INK, fg: str = 'white', size: int = 18) -> float:
        f = font(size, 'sans_b')
        tw = f.getlength(title)
        w = tw + 26
        draw.rounded_rectangle((x, y, x + w, y + 36), 8, fill=bg)
        draw.text((x + 13, y + 18), title, font=f, fill=fg, anchor='lm')
        return w

    def card(self, draw: ImageDraw.ImageDraw, box: tuple[float, float, float, float],
             fill: str = CARD, outline: str = LINE, radius: int = 14) -> None:
        draw.rounded_rectangle(box, radius, fill=fill, outline=outline, width=2)

    def point(self, draw: ImageDraw.ImageDraw, x: float, y: float, color: str = BLUE, r: int = 9) -> None:
        draw.ellipse((x - r, y - r, x + r, y + r), fill=color, outline='white', width=3)

    def cross(self, draw: ImageDraw.ImageDraw, x: float, y: float, d: int = 10) -> None:
        for col, w in [(INK, 4), ('white', 2)]:
            draw.line((x - d, y, x + d, y), fill=col, width=w)
            draw.line((x, y - d, x, y + d), fill=col, width=w)

    def arrow(self, draw: ImageDraw.ImageDraw, x: float, y: float, u: float, v: float) -> None:
        if math.hypot(u, v) < 1.5:
            return
        a = math.atan2(v, u)
        X, Y = x + u, y + v
        draw.line((x, y, X, Y), fill=INK, width=9)
        draw.line((x, y, X, Y), fill='white', width=4)
        for w in (a - 0.5, a + 0.5):
            draw.line((X, Y, X - 13 * math.cos(w), Y - 13 * math.sin(w)), fill=INK, width=7)
            draw.line((X, Y, X - 13 * math.cos(w), Y - 13 * math.sin(w)), fill='white', width=4)

    def dashed_line(self, draw: ImageDraw.ImageDraw, x0: float, y0: float, x1: float, y1: float,
                    color: str, width: int = 2, dash: int = 8, gap: int = 6) -> None:
        dist = math.hypot(x1 - x0, y1 - y0)
        if dist < 1:
            return
        dx, dy = (x1 - x0) / dist, (y1 - y0) / dist
        pos = 0.0
        while pos < dist:
            end = min(dist, pos + dash)
            draw.line((x0 + dx * pos, y0 + dy * pos, x0 + dx * end, y0 + dy * end), fill=color, width=width)
            pos += dash + gap

    def paste_pair(self, frame: Image.Image, draw: ImageDraw.ImageDraw, scene: str,
                   left_file: str, right_file: str, left_label: str, right_label: str) -> tuple[int, int, int, int]:
        pw = 500 if scene == 'motion' else 568
        l_img = load_img(f'{scene}/{left_file}', pw)
        r_img = load_img(f'{scene}/{right_file}', pw)
        ph = l_img.height
        y0 = 328 - ph // 2
        if scene == 'motion':
            xs = (86, 694)
        else:
            xs = (52, 660)
        for x0, im, lbl in ((xs[0], l_img, left_label), (xs[1], r_img, right_label)):
            draw.rounded_rectangle((x0 - 2, y0 - 2, x0 + pw + 2, y0 + ph + 2), 10, outline=LINE, width=2)
            frame.paste(im, (x0, y0))
            self.badge(draw, x0 + 12, y0 + 12, lbl)
        return xs[0], xs[1], y0, ph

    def draw_caption(self, draw: ImageDraw.ImageDraw, text: str) -> None:
        f = font(24, 'sans_b')
        max_w = 1140
        if f.getlength(text) <= max_w:
            draw.text((W / 2, 584), text, font=f, fill=INK, anchor='mm')
            return
        # Balance two lines cleanly around the visual midpoint so no orphan words trail.
        words = text.split(' ')
        best_pair = (text, '')
        best_score = float('inf')
        for i in range(1, len(words)):
            l1 = ' '.join(words[:i])
            l2 = ' '.join(words[i:])
            w1, w2 = f.getlength(l1), f.getlength(l2)
            if w1 <= max_w and w2 <= max_w:
                bonus = -60 if l1.endswith((';', ',')) else 0
                score = abs(w1 - w2) + bonus
                if score < best_score:
                    best_score = score
                    best_pair = (l1, l2)
        draw.text((W / 2, 568), best_pair[0], font=f, fill=INK, anchor='mm')
        draw.text((W / 2, 600), best_pair[1], font=f, fill=INK, anchor='mm')

    def render(self, t: float) -> Image.Image:
        t = max(0.0, min(self.total - 1e-4, t))
        k = 0
        for idx, ch in enumerate(self.chapters):
            if t >= ch['start']:
                k = idx
        ch = self.chapters[k]
        dt = t - ch['start']
        dur = float(ch['duration'])
        cue = float(ch['cue_offset'])
        cid = ch['id']

        frame = Image.new('RGB', (W, H), BG)
        draw = ImageDraw.Draw(frame)

        # Header
        self.txt(draw, 52, 32, 'SEA-RAFT   /   OPTICAL FLOW', 16, BLUE, 'mono_b', 'lm')
        self.txt(draw, 1228, 32, f'EXPERIMENTS   /   {k + 1:02d} — {len(self.chapters):02d}', 16, GRAY, 'mono_b', 'rm')
        self.txt(draw, 52, 78, ch['title'], 33, INK, 'serif_b', 'lm')
        draw.line((52, 114, 1228, 114), fill=LINE, width=2)

        # Scene dispatch
        if cid == 'nose':
            self._scene_nose(frame, draw, dt, cue)
        elif cid == 'direction':
            self._scene_direction(frame, draw, dt, cue)
        elif cid == 'bear':
            self._scene_bear(frame, draw, dt, dur, cue)
        elif cid == 'endpoint':
            self._scene_endpoint(frame, draw, dt, dur, cue)
        elif cid == 'book':
            self._scene_book(frame, draw, dt, cue)
        elif cid == 'scissors':
            self._scene_scissors(frame, draw, dt, cue)
        elif cid == 'images':
            self._scene_images(frame, draw, dt, cue)
        elif cid == 'extended':
            self._scene_extended(frame, draw, dt, dur, cue)
        elif cid == 'uncertainty':
            self._scene_uncertainty(frame, draw, dt, dur, cue)
        elif cid == 'middlebury':
            self._scene_middlebury(frame, draw, dt, dur, cue)
        elif cid == 'timing':
            self._scene_timing(frame, draw, dt, cue)

        # Caption
        self.draw_caption(draw, ch['caption'])

        # Progress bar with chapter ticks
        bar_x0, bar_x1, bar_y0, bar_y1 = 52, 1228, 650, 657
        bar_w = bar_x1 - bar_x0
        draw.rounded_rectangle((bar_x0, bar_y0, bar_x1, bar_y1), 3, fill=LINE)
        prog_w = max(6, bar_w * (t / self.total))
        draw.rounded_rectangle((bar_x0, bar_y0, bar_x0 + prog_w, bar_y1), 3, fill=BLUE)
        for c in self.chapters[1:]:
            tx = bar_x0 + bar_w * (c['start'] / self.total)
            draw.line((tx, bar_y0 - 1, tx, bar_y1 + 1), fill=BG, width=2)

        self.txt(draw, 52, 680, f'{k + 1:02d} · {ch["label"]}', 15, BLUE, 'sans_b', 'lm')
        self.txt(draw, 1228, 680, f'{fmt_mmss(t)}  /  {fmt_mmss(self.total)}', 15, GRAY, 'mono_b', 'rm')
        return frame

    def _scene_nose(self, frame: Image.Image, draw: ImageDraw.ImageDraw, dt: float, cue: float) -> None:
        lx, rx, y0, ph = self.paste_pair(frame, draw, 'real', 'a.webp', 'b.webp', 'A   Source', 'B   Target')
        sx = 440 * 568 / 768
        sy = 200 * 568 / 768
        # Source point on A
        self.point(draw, lx + sx, y0 + sy, BLUE)
        draw.ellipse((lx + sx - 22, y0 + sy - 22, lx + sx + 22, y0 + sy + 22), outline='white', width=2)

        # Target prediction on B
        if dt >= 1.0:
            p = ease_out((dt - 1.0) / 0.8)
            u, v = -1.1225 * 568 / 768 * p, -10.7304 * 568 / 768 * p
            self.arrow(draw, rx + sx, y0 + sy, u, v)
            tx, ty = rx + sx + u, y0 + sy + v
            self.point(draw, tx, ty, '#df621c')
            draw.ellipse((tx - 22, ty - 22, tx + 22, ty + 22), outline='white', width=2)

        if dt >= max(2.0, cue - 0.4):
            zp = ease_out((dt - max(2.0, cue - 0.4)) / 0.9)
            z = load_img('real/b.webp', 768).crop((408, 158, 470, 220)).resize((180, 180), Image.Resampling.LANCZOS)
            zx, zy = rx + 372, y0 + 124
            draw.rounded_rectangle((zx - 3, zy - 3, zx + 183, zy + 183), 10, fill='white', outline='white', width=3)
            frame.paste(z, (zx, zy))
            self.arrow(draw, zx + 93, zy + 122, -3.29 * zp, -31.5 * zp)
            self.badge(draw, zx + 8, zy + 136, 'Zoom · ~3×', size=16)

    def _scene_direction(self, frame: Image.Image, draw: ImageDraw.ImageDraw, dt: float, cue: float) -> None:
        lx, rx, y0, ph = self.paste_pair(frame, draw, 'real', 'a.webp', 'flow4.png', 'A   Source', 'Flow   /   Step 4')
        road = dt >= cue
        px = (300 if road else 440) * 568 / 768
        py = (320 if road else 200) * 568 / 768
        for j, x0 in enumerate((lx, rx)):
            self.point(draw, x0 + px, y0 + py, '#df621c' if j else BLUE)
            draw.ellipse((x0 + px - 22, y0 + py - 22, x0 + px + 22, y0 + py + 22), outline='white', width=2)
        wx, wy = rx + 402, y0 + 154
        frame.paste(self.wheel_img, (wx, wy), self.wheel_img)
        cx, cy = wx + 70, wy + 70
        if not road:
            self.arrow(draw, cx, cy, -5, -48)
            self.badge(draw, rx + 12, y0 + ph - 48, 'Dog nose · 10.79 px up-left', bg=BLUE, size=17)
        else:
            self.point(draw, cx, cy, 'white', r=7)
            self.badge(draw, rx + 12, y0 + ph - 48, 'Road · Motion near zero', bg=GRAY, size=17)

    def _scene_bear(self, frame: Image.Image, draw: ImageDraw.ImageDraw, dt: float, dur: float, cue: float) -> None:
        p = dt / dur
        if dt < cue * 0.55:
            rfile, rlbl = 'b.webp', 'Target   /   +28 px right'
        elif dt < cue:
            rfile, rlbl = 'flow4.png', 'Rightward flow   /   Step 4'
        else:
            rfile, rlbl = 'error4.png', 'Error map   /   Gray excluded'
        lx, rx, y0, ph = self.paste_pair(frame, draw, 'motion', 'a.webp', rfile, 'Moving foreground', rlbl)
        self.arrow(draw, lx + 250, y0 + ph // 2, 28, 0)
        if dt >= cue:
            self.badge(draw, rx + 12, y0 + ph - 48,
                       f'Foreground mean EPE · {self.data["motion_epe4"]:.4f} px', bg=INK, size=16)

    def _scene_endpoint(self, frame: Image.Image, draw: ImageDraw.ImageDraw, dt: float, dur: float, cue: float) -> None:
        rows = self.data['book_rows']
        reveal_t = 2.0
        if dt < reveal_t:
            lx, rx, y0, ph = self.paste_pair(frame, draw, 'book', 'a.webp', 'b.webp',
                                             'Source   /   True shift +24 px', 'Target   /   Overlap 488 × 320')
            draw.rectangle((lx, y0, lx + 541, y0 + ph), outline=BLUE, width=4)
            draw.rectangle((rx + 27, y0, rx + 568, y0 + ph), outline=BLUE, width=4)
            self.arrow(draw, rx + 266, y0 + ph // 2, 27, 0)
            self.point(draw, lx + 266, y0 + ph // 2, BLUE)
            self.point(draw, rx + 293, y0 + ph // 2, '#df621c')
            return

        step_span = max(1.0, (dur - reveal_t - 0.6) / 5.0)
        step_idx = min(4, max(0, int((dt - reveal_t) / step_span)))
        lbl = ('Initial' if step_idx == 0 else f'Step {step_idx}') + '   /   Yellow ≥ 1 px'
        lx, rx, y0, ph = self.paste_pair(frame, draw, 'book', 'a.webp', f'error{step_idx}.png',
                                         'Source   /   True shift +24 px', lbl)
        self.point(draw, lx + 266, y0 + ph // 2, BLUE)
        self.badge(draw, rx + 14, y0 + ph - 50, f'Center pixel EPE   {float(rows[step_idx]["epe"]):.4f} px', bg=INK, size=18)

        # Mini offset-from-truth inset on left bottom
        bx0, by0, bx1, by1 = lx + 16, y0 + ph - 196, lx + 236, y0 + ph - 14
        draw.rounded_rectangle((bx0, by0, bx1, by1), 10, fill='white', outline=LINE, width=2)
        self.txt(draw, (bx0 + bx1) / 2, by0 + 20, 'Offset from truth', 16, GRAY, 'sans_b', 'mm')
        ox, oy = bx0 + 142, by0 + 98
        draw.line((bx0 + 14, oy, bx1 - 14, oy), fill=LINE, width=2)
        draw.line((ox, by0 + 38, ox, by1 - 14), fill=LINE, width=2)
        for j in range(step_idx + 1):
            r = rows[j]
            px = max(bx0 + 20, min(bx1 - 18, ox + (float(r['u']) - 24.0) * 5.0))
            py = max(by0 + 44, min(by1 - 18, oy + float(r['v']) * 5.0))
            self.point(draw, px, py, ORANGE if j == step_idx else BLUE if j < step_idx else GRAY, r=6 if j == step_idx else 4)

    def _scene_book(self, frame: Image.Image, draw: ImageDraw.ImageDraw, dt: float, cue: float) -> None:
        show_err = dt >= cue
        layer = 'error' if show_err else 'flow'
        scale = '0 – 1 px' if show_err else 'Flow'
        lx, rx, y0, ph = self.paste_pair(frame, draw, 'book', f'{layer}2.png', f'{layer}4.png',
                                         f'Step 2   /   {scale}', f'Step 4   /   {scale}')
        if show_err:
            t_in = dt - cue
            rad = 22 + 44 * max(0.0, 1.0 - t_in / 1.1)
            for j, x0 in enumerate((lx, rx)):
                cx, cy = x0 + 266, y0 + 178
                draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline='white', width=3)
                if t_in >= 0.9:
                    b_rows = self.data['book_rows']
                    b_epe = self.data['ext']['featured']['book']['epe']
                    epe_pt = (f'{float(b_rows[2]["epe"]):.4f}', f'{float(b_rows[4]["epe"]):.4f}')[j]
                    epe_mn = (f'{b_epe[2]:.4f}', f'{b_epe[4]:.4f}')[j]
                    bg = BLUE if j == 0 else ORANGE
                    self.badge(draw, x0 + 14, y0 + ph - 50, f'Center {epe_pt} px  ·  Mean {epe_mn} px', bg=bg, size=17)

    def _scene_scissors(self, frame: Image.Image, draw: ImageDraw.ImageDraw, dt: float, cue: float) -> None:
        detail = dt >= cue
        layer = 'detail' if detail else 'error'
        scale = '0 – 0.10 px' if detail else '0 – 1 px'
        lx, rx, y0, ph = self.paste_pair(frame, draw, 'scissors', f'{layer}2.png', f'{layer}4.png',
                                         f'Step 2   /   {scale}', f'Step 4   /   {scale}')
        s_epe = self.data['ext']['featured']['scissors']['epe']
        s_lbls = (f'{s_epe[2]:.4f}', f'{s_epe[4]:.4f}')
        if detail:
            self.badge(draw, 768, 60, 'Scale limit 1 → 0.10 px  /  Same predictions', bg=BLUE, size=16)
            t_in = dt - cue
            rad = 20 + 42 * max(0.0, 1.0 - t_in / 1.0)
            crop_rivet = load_img('scissors/a.webp', 512).crop((195, 87, 285, 177)).resize((132, 132), Image.Resampling.LANCZOS)
            for j, x0 in enumerate((lx, rx)):
                cx, cy = x0 + 266, y0 + 146
                draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline='white', width=3)
                if t_in >= 0.7:
                    zx, zy = x0 + 418, y0 + ph - 146
                    draw.rounded_rectangle((zx - 3, zy - 3, zx + 135, zy + 135), 8, fill='white', outline='white', width=3)
                    frame.paste(crop_rivet, (zx, zy))
                    self.point(draw, zx + 66, zy + 66, BLUE if j == 0 else GREEN, r=7)
                    self.badge(draw, x0 + 14, y0 + ph - 50,
                               f'Mean EPE  {s_lbls[j]} px', bg=BLUE if j == 0 else GREEN, size=17)
        else:
            for j, x0 in enumerate((lx, rx)):
                self.badge(draw, x0 + 14, y0 + ph - 50,
                           f'Mean EPE  {s_lbls[j]} px', bg=BLUE if j == 0 else GREEN, size=17)

    def _scene_images(self, frame: Image.Image, draw: ImageDraw.ImageDraw, dt: float, cue: float) -> None:
        changes = self.data['changes']
        # Left card: 50 tiles
        self.card(draw, (52, 136, 624, 518))
        self.txt(draw, 76, 164, 'Step 2 → Step 4  ·  50 shifted images (+24 px)', 18, INK, 'sans_b', 'lm')
        n_show = min(50, int(dt * 18) + 1)
        x0, y0, cell, gap = 78, 192, 44, 8
        for i in range(n_show):
            row = changes[i]
            cx = x0 + (i % 10) * (cell + gap)
            cy = y0 + (i // 10) * (cell + gap)
            col = GREEN if float(row['delta_epe']) < 0 else ORANGE
            draw.rounded_rectangle((cx, cy, cx + cell, cy + cell), 7, fill=col)
            self.txt(draw, cx + cell / 2, cy + cell / 2, '−' if float(row['delta_epe']) < 0 else '+',
                     21, 'white', 'sans_b', 'mm')
            if row['name'] == 'fullmoon' and dt >= cue - 0.6:
                draw.ellipse((cx + 5, cy + 5, cx + cell - 5, cy + cell - 5), outline='white', width=4)

        self.txt(draw, 78, 482, '24 improved (−)', 24, GREEN, 'sans_b', 'lm')
        self.txt(draw, 590, 482, '26 worsened (+)', 24, ORANGE, 'sans_b', 'rm')

        # Right card: Moon outlier + leave-one-out flip
        self.card(draw, (652, 136, 1228, 518))
        moon_im = load_img('fullmoon/a.webp', 250)
        frame.paste(moon_im, (674, 158))
        draw.rounded_rectangle((674, 158, 674 + moon_im.width, 158 + moon_im.height), 6, outline=LINE, width=2)
        self.txt(draw, 944, 174, 'OUTLIER CASE', 13, ORANGE, 'mono_b', 'lm')
        self.txt(draw, 944, 202, 'Moon image', 24, INK, 'sans_b', 'lm')
        moon_epe = self.data['ext']['featured']['fullmoon']['epe']
        self.txt(draw, 944, 238, f'Step 2: {moon_epe[2]:.4f} px', 17, GRAY, 'mono', 'lm')
        self.txt(draw, 944, 264, f'Step 4:  {moon_epe[4]:.4f} px', 17, GRAY, 'mono', 'lm')
        self.txt(draw, 944, 298, f'ΔEPE  {moon_epe[4] - moon_epe[2]:+.4f} px'.replace('-', '−'), 19, GREEN, 'mono_b', 'lm')

        draw.line((674, 336, 1204, 336), fill=LINE, width=2)
        self.txt(draw, 674, 362, 'Leave-one-out  ·  Mean ΔEPE (step 2 → 4)', 18, INK, 'sans_b', 'lm')

        p_bar = ease_out((dt - (cue - 0.3)) / 1.1) if dt >= cue - 0.3 else 0.0
        zx = 928
        span = 148  # maps 0.08 px -> 148 px
        self.dashed_line(draw, zx, 386, zx, 496, GRAY, width=2, dash=5, gap=4)
        self.txt(draw, zx, 505, '0', 13, GRAY, 'mono_b', 'mm')

        all_d = self.data['all50_mean_delta']
        nom_d = self.data['no_moon_mean_delta']
        rows_loo = [
            ('All 50 images', all_d, GREEN, 416),
            ('49 excl. Moon', nom_d, ORANGE, 466),
        ]
        for label, val, col, ry in rows_loo:
            self.txt(draw, 674, ry, label, 17, INK, 'sans_b', 'lm')
            bar_dx = (val / 0.08) * span * p_bar
            x_a, x_b = min(zx, zx + bar_dx), max(zx, zx + bar_dx)
            if abs(bar_dx) > 1.5:
                draw.rounded_rectangle((x_a, ry - 11, x_b, ry + 11), 5, fill=col)
                self.point(draw, zx + bar_dx, ry, col, r=7)
            if p_bar > 0.15:
                self.txt(draw, 1204, ry, f'{val:+.4f} px', 18, col, 'mono_b', 'rm')

    def _scene_extended(self, frame: Image.Image, draw: ImageDraw.ImageDraw, dt: float, dur: float, cue: float) -> None:
        ext = self.data['ext']
        all50 = ext['groups']['all50']
        no_moon = ext['groups']['all49_no_moon']
        diag = ext['diag']['all49_no_moon']

        # Left card: Steps 1-12 EPE trajectory
        self.card(draw, (52, 136, 624, 518))
        self.txt(draw, 76, 162, 'Mean EPE across updates 1–12 (px)', 19, INK, 'sans_b', 'lm')
        # Legend
        draw.line((76, 190, 102, 190), fill=BLUE, width=4)
        self.txt(draw, 110, 190, '49 excl. Moon', 15, BLUE, 'sans_b', 'lm')
        self.dashed_line(draw, 250, 190, 276, 190, GRAY, width=3, dash=6, gap=4)
        self.txt(draw, 284, 190, 'All 50', 15, GRAY, 'sans_b', 'lm')

        px0, py0, px1, py1 = 114, 214, 590, 420
        ymax = 0.60
        X = lambda s: px0 + (s - 1) * (px1 - px0) / 11.0
        Y = lambda v: py1 - (v / ymax) * (py1 - py0)

        # Grid & axes
        for gv in (0.0, 0.2, 0.4, 0.6):
            gy = Y(gv)
            draw.line((px0, gy, px1, gy), fill='#edf1f8', width=1)
            self.txt(draw, px0 - 10, gy, f'{gv:.1f}', 13, GRAY, 'mono', 'rm')
        draw.line((px0, py0, px0, py1), fill=GRAY, width=2)
        draw.line((px0, py1, px1, py1), fill=GRAY, width=2)

        # Trained iters=4 marker
        x4 = X(4)
        self.dashed_line(draw, x4, py0, x4, py1, ORANGE, width=2, dash=6, gap=5)
        self.txt(draw, x4 + 6, py0 + 10, 'Trained iters = 4', 13, ORANGE, 'sans_b', 'lm')

        prog = ease_out(dt / 2.2)
        max_step_f = 1.0 + 11.0 * prog

        def draw_series(vals: list[float], color: str, dashed: bool = False) -> None:
            pts = []
            for s in range(1, 13):
                if s <= max_step_f:
                    pts.append((X(s), Y(vals[s])))
                elif s - 1 < max_step_f:
                    frac = max_step_f - (s - 1)
                    v = vals[s - 1] + (vals[s] - vals[s - 1]) * frac
                    pts.append((X(max_step_f), Y(v)))
            for a, b in zip(pts, pts[1:]):
                if dashed:
                    self.dashed_line(draw, a[0], a[1], b[0], b[1], color, width=3, dash=6, gap=5)
                else:
                    draw.line((a[0], a[1], b[0], b[1]), fill=color, width=4)
            for s in (1, 2, 4, 8, 12):
                if s <= max_step_f + 0.01:
                    r = 6 if s in (2, 4, 12) else 4
                    c = ORANGE if s == 4 else (INK if s == 12 else color)
                    draw.ellipse((X(s) - r, Y(vals[s]) - r, X(s) + r, Y(vals[s]) + r), fill=c, outline='white', width=2)

        draw_series(all50['epe'], GRAY, dashed=True)
        draw_series(no_moon['epe'], BLUE, dashed=False)
        if max_step_f >= 2:
            self.txt(draw, X(2), Y(no_moon['epe'][2]) + 18, f'{no_moon["epe"][2]:.3f}', 13, BLUE, 'mono_b', 'mm')
        if max_step_f >= 4:
            self.txt(draw, X(4) + 28, Y(no_moon['epe'][4]) + 16, f'{no_moon["epe"][4]:.3f}', 13, ORANGE, 'mono_b', 'mm')
        if max_step_f >= 11.9:
            self.txt(draw, X(12) - 4, Y(no_moon['epe'][12]) - 18, f'{no_moon["epe"][12]:.3f}', 13, INK, 'mono_b', 'rm')
            self.txt(draw, X(12) - 4, Y(all50['epe'][12]) - 16, f'{all50["epe"][12]:.3f}', 13, GRAY, 'mono_b', 'rm')
        for s in (1, 2, 4, 6, 8, 10, 12):
            self.txt(draw, X(s), py1 + 16, str(s), 13, GRAY, 'mono', 'mm')

        draw.rounded_rectangle((74, 464, 602, 504), 8, fill=WARN_BG)
        self.txt(draw, 338, 484, 'Step 4 → 12:  48 / 50 images worsen (48 / 49 excl. Moon)', 16, ORANGE, 'sans_b', 'mm')

        # Right card: Phase 1 = Best-step histogram, Phase 2 = Gradient Q25 vs Q75
        self.card(draw, (652, 136, 1228, 518))
        if dt < cue:
            self.txt(draw, 676, 162, 'Best step per image (0–12)  ·  All 50', 19, INK, 'sans_b', 'lm')
            counts = all50['best']
            hx0, hy0, hx1, hy1 = 702, 206, 1200, 420
            draw.line((hx0, hy0, hx0, hy1), fill=GRAY, width=2)
            draw.line((hx0, hy1, hx1, hy1), fill=GRAY, width=2)
            for gv in (0, 5, 10, 15, 20):
                gy = hy1 - (gv / 21.0) * (hy1 - hy0)
                draw.line((hx0, gy, hx1, gy), fill='#edf1f8', width=1)
                self.txt(draw, hx0 - 10, gy, str(gv), 13, GRAY, 'mono', 'rm')
            bp = ease_out(dt / 1.4)
            bw = 26
            gap = 11
            for i, c in enumerate(counts):
                bx = hx0 + 12 + i * (bw + gap)
                bh = (c / 21.0) * (hy1 - hy0) * bp
                col = BLUE if 1 <= i <= 5 else ORANGE
                if c > 0 and bh > 2:
                    draw.rounded_rectangle((bx, hy1 - bh, bx + bw, hy1), 4, fill=col)
                    if bp > 0.7:
                        self.txt(draw, bx + bw / 2, hy1 - bh - 12, str(c), 14, INK, 'mono_b', 'mm')
                else:
                    draw.rectangle((bx, hy1 - 3, bx + bw, hy1), fill=LINE)
                self.txt(draw, bx + bw / 2, hy1 + 16, str(i), 13, GRAY, 'mono', 'mm')
            draw.rounded_rectangle((674, 464, 1206, 504), 8, fill=ICE)
            self.txt(draw, 940, 484, '47 / 50 reach lowest EPE at steps 1–5 (19 at step 2)', 16, BLUE, 'sans_b', 'mm')
        else:
            self.txt(draw, 676, 162, 'Gradient groups  ·  49 images (excl. Moon)', 19, INK, 'sans_b', 'lm')
            draw.rounded_rectangle((676, 184, 694, 198), 3, fill=LIGHT_BLUE)
            self.txt(draw, 702, 191, 'Gradient ≤ Q25', 15, GRAY, 'sans_b', 'lm')
            draw.rounded_rectangle((846, 184, 864, 198), 3, fill=ORANGE)
            self.txt(draw, 872, 191, 'Gradient ≥ Q75', 15, GRAY, 'sans_b', 'lm')
            self.txt(draw, 1204, 191, 'Mean EPE (px)', 14, GRAY, 'sans', 'rm')

            gx0, gy0, gx1, gy1 = 710, 214, 1196, 416
            gmax = 0.44
            for gv in (0.0, 0.1, 0.2, 0.3, 0.4):
                gy = gy1 - (gv / gmax) * (gy1 - gy0)
                draw.line((gx0, gy, gx1, gy), fill='#edf1f8', width=1)
                self.txt(draw, gx0 - 10, gy, f'{gv:.1f}', 13, GRAY, 'mono', 'rm')
            draw.line((gx0, gy0, gx0, gy1), fill=GRAY, width=2)
            draw.line((gx0, gy1, gx1, gy1), fill=GRAY, width=2)

            bp = ease_out((dt - cue) / 0.9)
            labels = ['Step 2', 'Step 4', 'Step 12']
            bw = 46
            for i, lbl in enumerate(labels):
                cx = gx0 + (i + 0.5) * (gx1 - gx0) / 3.0
                for j, (val, col) in enumerate(((diag['low'][i], LIGHT_BLUE), (diag['high'][i], ORANGE))):
                    bx = cx - bw - 4 if j == 0 else cx + 4
                    bh = (val / gmax) * (gy1 - gy0) * bp
                    draw.rounded_rectangle((bx, gy1 - bh, bx + bw, gy1), 5, fill=col)
                    if bp > 0.6:
                        self.txt(draw, bx + bw / 2, gy1 - bh - 12, rfix(val, 3), 13, INK, 'mono_b', 'mm')
                self.txt(draw, cx, gy1 + 18, lbl, 15, INK, 'sans_b', 'mm')

            draw.rounded_rectangle((674, 450, 1206, 506), 8, fill=WARN_BG)
            self.txt(draw, 940, 469, f'Step 2 → 4:  +{diag["delta24"][1]:.4f} px (≥ Q75)  vs.  +{diag["delta24"][0]:.4f} px (≤ Q25)',
                     15, ORANGE, 'sans_b', 'mm')
            self.txt(draw, 940, 492, 'Moon excluded from gradient comparison (Q25 = Q75 = 0)', 13, GRAY, 'sans', 'mm')

    def _scene_uncertainty(self, frame: Image.Image, draw: ImageDraw.ImageDraw, dt: float, dur: float, cue: float) -> None:
        # Left card: Book counterexample (rank4 + error4 + KPI tiles)
        self.card(draw, (52, 136, 624, 518))
        self.txt(draw, 76, 162, 'Single-pixel counterexample  ·  Book (240, 160)', 18, INK, 'sans_b', 'lm')

        mw = 258
        u_img = load_img('book/rank4.png', mw)
        e_img = load_img('book/error4.png', mw)
        mh = u_img.height
        my = 188
        for ix, im, lbl in ((74, u_img, 'U rank · Q1–Q5'), (344, e_img, 'EPE · Yellow ≥ 1 px')):
            frame.paste(im, (ix, my))
            draw.rounded_rectangle((ix, my, ix + mw, my + mh), 6, outline=LINE, width=2)
            self.badge(draw, ix + 8, my + 8, lbl, size=14)
            cx = ix + 240 * mw / 512
            cy = my + 160 * mh / 320
            self.cross(draw, cx, cy, d=10)

        # KPI box 1: U drop
        draw.rounded_rectangle((74, 372, 332, 498), 10, fill=ICE, outline='#c9d8f7', width=2)
        self.txt(draw, 90, 394, 'Uncertainty U  (step 2 → 4)', 14, GRAY, 'sans_b', 'lm')
        # Draw "0.0571 → 5.86 × 10^-6" with crisp manual superscript
        f_num = font(18, 'mono_b')
        base_str = '0.0571 → 5.86 × 10'
        draw.text((90, 434), base_str, font=f_num, fill=BLUE, anchor='lm')
        sup_x = 90 + f_num.getlength(base_str) + 1
        draw.text((sup_x, 424), '−6', font=font(13, 'mono_b'), fill=BLUE, anchor='lm')
        self.txt(draw, 90, 474, '↓ Nearly 10,000× lower U', 15, BLUE, 'sans_b', 'lm')

        # KPI box 2: EPE rise
        draw.rounded_rectangle((344, 372, 602, 498), 10, fill=WARN_BG, outline='#f0ccb8', width=2)
        self.txt(draw, 360, 394, 'Endpoint error  (step 2 → 4)', 14, GRAY, 'sans_b', 'lm')
        self.txt(draw, 360, 434, '0.2045 → 0.9631 px', 18, ORANGE, 'mono_b', 'lm')
        self.txt(draw, 360, 474, '↑ 4.7× higher error', 15, ORANGE, 'sans_b', 'lm')

        # Right card: 44-image Spearman rho trajectory
        self.card(draw, (652, 136, 1228, 518))
        self.txt(draw, 676, 162, '44 new images  ·  Mean Spearman ρ(U, EPE)', 18, INK, 'sans_b', 'lm')
        self.txt(draw, 676, 186, 'Shading shows 95% bootstrap interval across images', 14, GRAY, 'sans', 'lm')

        rows = self.data['extra44_summary']
        px0, py0, px1, py1 = 716, 212, 1192, 412
        ymin, ymax = -0.25, 0.68
        X = lambda i: px0 + 44 + i * (px1 - px0 - 74) / 4.0
        Y = lambda v: py1 - (v - ymin) / (ymax - ymin) * (py1 - py0)

        for gv in (-0.2, 0.0, 0.2, 0.4, 0.6):
            gy = Y(gv)
            if abs(gv) < 1e-6:
                self.dashed_line(draw, px0, gy, px1, gy, GRAY, width=2, dash=6, gap=4)
            else:
                draw.line((px0, gy, px1, gy), fill='#edf1f8', width=1)
            self.txt(draw, px0 - 10, gy, f'{gv:+.1f}' if gv else '0.0', 13, GRAY, 'mono', 'rm')
        draw.line((px0, py0, px0, py1), fill=GRAY, width=2)

        rp = ease_out((dt - max(0.0, cue - 0.6)) / 1.5) if dt >= max(0.0, cue - 0.6) else ease_out(dt / 2.4) * 0.4
        n_pts = max(2, int(round(1 + 4 * rp)))
        # Bootstrap confidence band
        upper = [(X(i), Y(float(rows[i]['rho_hi']))) for i in range(n_pts)]
        lower = [(X(i), Y(float(rows[i]['rho_lo']))) for i in reversed(range(n_pts))]
        if len(upper) >= 2:
            draw.polygon(upper + lower, fill='#dce9ff')
        pts = [(X(i), Y(float(rows[i]['rho_mean']))) for i in range(n_pts)]
        for a, b in zip(pts, pts[1:]):
            draw.line((a[0], a[1], b[0], b[1]), fill=BLUE, width=4)
        step_lbls = ['Init', 'Step 1', 'Step 2', 'Step 3', 'Step 4']
        for i in range(5):
            self.txt(draw, X(i), py1 + 18, step_lbls[i], 14, GRAY, 'sans_b', 'mm')
        for i in range(n_pts):
            val = float(rows[i]['rho_mean'])
            col = ORANGE if i == 4 else BLUE
            self.point(draw, X(i), Y(val), col, r=7 if i == 4 else 5)
            ly = Y(float(rows[i]['rho_hi'])) - 14 if val >= 0 else Y(float(rows[i]['rho_lo'])) + 15
            self.txt(draw, X(i), ly, f'{val:+.3f}', 14, col, 'mono_b', 'mm')

        draw.rounded_rectangle((674, 456, 1206, 504), 8, fill=WARN_BG)
        self.txt(draw, 940, 480, 'Step 2 → 4:  27.13% of valid pixels show U↓ while EPE↑', 16, ORANGE, 'sans_b', 'mm')

    def _scene_middlebury(self, frame: Image.Image, draw: ImageDraw.ImageDraw, dt: float, dur: float, cue: float) -> None:
        mb = self.data['ext']['middlebury']
        mb_s = mb['summary']
        scenes = mb['scenes']
        all50 = self.data['ext']['groups']['all50']
        extra44 = self.data['ext']['groups']['extra44']

        # Left card: 8-scene dumbbell chart (Steps 2, 4, 12)
        self.card(draw, (52, 136, 676, 518))
        self.txt(draw, 74, 162, 'Eight Middlebury pairs  ·  Mean EPE (px)', 18, INK, 'sans_b', 'lm')
        # Vector legend markers (avoids missing diamond glyph in system fonts)
        ly = 187
        draw.ellipse((74, ly - 5, 84, ly + 5), fill=BLUE)
        self.txt(draw, 90, ly, 'Step 2', 14, GRAY, 'sans_b', 'lm')
        draw.rectangle((158, ly - 5, 168, ly + 5), fill=ORANGE)
        self.txt(draw, 174, ly, 'Step 4', 14, GRAY, 'sans_b', 'lm')
        draw.polygon([(248, ly - 6), (254, ly), (248, ly + 6), (242, ly)], fill=INK)
        self.txt(draw, 260, ly, 'Step 12', 14, GRAY, 'sans_b', 'lm')
        self.txt(draw, 654, ly, 'Δ(2 → 4)', 14, GRAY, 'mono_b', 'rm')

        x0, x1 = 204, 540
        emax = 0.52
        X = lambda v: x0 + (v / emax) * (x1 - x0)
        for gv in (0.0, 0.25, 0.5):
            gx = X(gv)
            draw.line((gx, 204, gx, 474), fill='#edf1f8', width=1)
            self.txt(draw, gx, 486, f'{gv:.2f}', 12, GRAY, 'mono', 'mm')

        n_vis = min(8, int(dt * 4.5) + 1)
        for i in range(n_vis):
            s = scenes[i]
            ry = 220 + i * 33
            if i % 2 == 0:
                draw.rounded_rectangle((66, ry - 14, 662, ry + 14), 5, fill='#f7f9fd')
            self.txt(draw, 192, ry, s['name'], 15, INK, 'sans_b', 'rm')
            x2, x4, x12 = X(s['epe'][2]), X(s['epe'][4]), X(s['epe'][12])
            draw.line((min(x2, x4, x12), ry, max(x2, x4, x12), ry), fill='#8ba1c5', width=3)
            draw.ellipse((x2 - 5, ry - 5, x2 + 5, ry + 5), fill=BLUE)
            draw.rectangle((x4 - 5, ry - 5, x4 + 5, ry + 5), fill=ORANGE)
            draw.polygon([(x12, ry - 6), (x12 + 6, ry), (x12, ry + 6), (x12 - 6, ry)], fill=INK)
            d24 = s['delta'][0]
            self.txt(draw, 654, ry, f'{d24:+.4f}', 14, GREEN if d24 < 0 else ORANGE, 'mono_b', 'rm')

        self.txt(draw, 364, 505, 'Native resolution · 3 hidden-texture · 4 synthetic · 1 stereo', 12, GRAY, 'sans', 'mm')

        # Right panel: 2x2 KPI cards + bottom mean summary
        cards = [
            ('Step 2 → 4 improved', f'{mb_s["imp24"]} / {mb_s["count"]}', f'vs. All 50 · {all50["imp24"]}/50', GREEN),
            ('Step 4 → 12 worsened', f'{mb_s["wors412"]} / {mb_s["count"]}', f'Mean {mb_s["epe"][4]:.4f} → {mb_s["epe"][12]:.4f} px', ORANGE),
            ('Step 4 mean ρ(U, EPE)', f'{mb_s["rho"][4]:+.3f}', f'{mb_s["rho_pos"][4]} positive · {mb_s["count"] - mb_s["rho_pos"][4]} negative', BLUE),
            ('U↓ & EPE↑ (2 → 4)', f'{mb_s["u_down_e_up"]:.2f}%', f'vs. New 44 · {extra44["u_down_e_up"]:.2f}%', ORANGE),
        ]
        highlight_u = dt >= cue
        for idx, (lbl, big, sub, col) in enumerate(cards):
            cx = 700 + (idx % 2) * 272
            cy = 136 + (idx // 2) * 162
            lit = highlight_u and idx >= 2
            self.card(draw, (cx, cy, cx + 256, cy + 144), fill=ICE if lit else CARD, outline=BLUE if lit else LINE)
            self.txt(draw, cx + 18, cy + 28, lbl, 15, GRAY, 'sans_b', 'lm')
            self.txt(draw, cx + 18, cy + 76, big, 36, col, 'mono_b', 'lm')
            self.txt(draw, cx + 18, cy + 120, sub, 14, GRAY, 'mono', 'lm')

        self.card(draw, (700, 460, 1228, 518), fill=CARD, outline=BLUE)
        self.txt(draw, 964, 489,
                 f'Mean EPE:  {mb_s["epe"][2]:.4f} (2)  →  {mb_s["epe"][4]:.4f} (4)  →  {mb_s["epe"][12]:.4f} px (12)',
                 14, INK, 'mono_b', 'mm')

    def _scene_timing(self, frame: Image.Image, draw: ImageDraw.ImageDraw, dt: float, cue: float) -> None:
        ext_t = {t['iters']: float(t['median']) for t in self.data['ext']['timing']}
        s2, s4 = self.data['lat_step2'], self.data['lat_step4']
        e4, e12 = ext_t[4], ext_t[12]

        # Top card: Two clearly separated timing runs sharing one ms scale
        self.card(draw, (52, 136, 1228, 386))
        draw.line((640, 154, 640, 336), fill=LINE, width=2)
        bp = ease_out(dt / 1.3)
        ms_max = 180.0

        def draw_run(x0: int, title: str, delta_lbl: str, items: list[tuple[str, float, str]]) -> None:
            self.txt(draw, x0, 166, title, 19, INK, 'sans_b', 'lm')
            self.badge(draw, x0 + 340, 148, delta_lbl, bg=WARN_BG, fg=ORANGE, size=15)
            bar_x = x0 + 96
            bar_max_w = 342
            for i, (lbl, ms, col) in enumerate(items):
                ry = 228 + i * 66
                self.txt(draw, x0, ry, lbl, 19, INK, 'sans_b', 'lm')
                draw.rounded_rectangle((bar_x, ry - 18, bar_x + bar_max_w, ry + 18), 6, fill='#edf1f8')
                bw = max(8, bar_max_w * (ms / ms_max) * bp)
                draw.rounded_rectangle((bar_x, ry - 18, bar_x + bw, ry + 18), 6, fill=col)
                self.txt(draw, x0 + 540, ry, f'{ms:.2f} ms', 19, INK, 'mono_b', 'rm')

        draw_run(78, 'Original run  ·  Steps 2 → 4', f'+{s4 - s2:.2f} ms',
                 [('Step 2', s2, BLUE), ('Step 4', s4, ORANGE)])
        draw_run(666, 'Extended run  ·  Steps 4 → 12', f'+{e12 - e4:.2f} ms (+{(e12 / e4 - 1) * 100:.0f}%)',
                 [('Step 4', e4, BLUE), ('Step 12', e12, ORANGE)])
        self.txt(draw, 640, 362,
                 'Two independent timing runs · RTX 3050 Laptop GPU · 512 × 320 · FP32 · 30 passes per setting · Original 6 images',
                 15, GRAY, 'sans', 'mm')

        # Bottom Takeaway card
        self.card(draw, (52, 404, 1228, 518), fill=ICE, outline=BLUE if dt >= cue else '#c9d8f7')
        draw.rounded_rectangle((62, 416, 68, 506), 3, fill=BLUE)
        self.txt(draw, 86, 428, 'TAKEAWAY   ·   SEA-RAFT-S (SPRING CHECKPOINT)', 14, BLUE, 'mono_b', 'lm')
        self.txt(draw, 86, 464,
                 'Two extra updates helped 24 of 50 shifted pairs and 7 of 8 Middlebury pairs.',
                 23, INK, 'serif_b', 'lm')
        self.txt(draw, 86, 496,
                 'Lower uncertainty U alone did not guarantee a more accurate prediction.',
                 19, '#324565', 'sans_b', 'lm')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timeline', type=Path, help='Optional timeline.json override (defaults to built-in 185s Kokoro timeline)')
    parser.add_argument('--audio', type=Path, help='Optional audio WAV override (defaults to timeline audio_path)')
    parser.add_argument('--no-audio', action='store_true', help='Render silent video without audio track')
    parser.add_argument('--fps', type=int, default=24)
    parser.add_argument('--preview-dir', type=Path, help='Save early/late PNG previews per chapter and exit')
    args = parser.parse_args()

    timeline = json.loads(args.timeline.read_text(encoding='utf8')) if args.timeline else DEFAULT_TIMELINE
    data = load_data()
    renderer = Renderer(data, timeline)

    if args.preview_dir:
        args.preview_dir.mkdir(parents=True, exist_ok=True)
        for ch in timeline['chapters']:
            idx = ch['index'] + 1
            t_early = ch['start'] + min(1.8, ch['cue_offset'] * 0.6)
            t_late = ch['start'] + min(ch['duration'] - 0.6, ch['cue_offset'] + 1.8)
            renderer.render(t_early).save(args.preview_dir / f'{idx:02d}_{ch["id"]}_a.png')
            renderer.render(t_late).save(args.preview_dir / f'{idx:02d}_{ch["id"]}_b.png')
        print(f'Wrote {len(timeline["chapters"]) * 2} preview frames to {args.preview_dir}')
        return

    # Save poster from Chapter 2 (Direction, nose on dog flow with color wheel)
    ch2 = timeline['chapters'][1]
    renderer.render(ch2['start'] + 1.5).save(ASSETS / 'poster.webp', quality=93)

    fps = args.fps
    total_dur = int(timeline['total_duration'])
    audio_path = None if args.no_audio else (args.audio or Path(timeline['audio_path']))
    if audio_path is not None and not audio_path.exists():
        raise FileNotFoundError(f'Audio file not found: {audio_path}')

    cmd = [
        'ffmpeg', '-loglevel', 'error', '-y',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
    ]
    if audio_path is not None:
        cmd += ['-i', str(audio_path), '-map', '0:v:0', '-map', '1:a:0',
                '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11',
                '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-ac', '1']
    else:
        cmd += ['-an']
    cmd += [
        '-c:v', 'libx264', '-threads', '4', '-preset', 'medium', '-crf', '19',
        '-g', str(fps * 2), '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
        '-t', str(total_dur),
        str(ASSETS / 'experiments.mp4'),
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    total_frames = total_dur * fps
    for i in range(total_frames):
        proc.stdin.write(renderer.render(i / fps).tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f'ffmpeg failed with exit code {rc}')
    size_mb = (ASSETS / 'experiments.mp4').stat().st_size / (1024 * 1024)
    print(f'Rendered {ASSETS / "experiments.mp4"} ({total_dur}s, {size_mb:.2f} MB)')


if __name__ == '__main__':
    main()
