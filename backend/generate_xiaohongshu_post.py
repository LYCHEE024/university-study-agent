#!/usr/bin/env python3
"""
Xiaohongshu Post Generator for Magic Learning
Generates 9 ready-to-post PNG images + caption from existing bilingual JSON + PDF.

Output per post:
  01_cover.png           - Title card
  02_content_pX.png      - Notes preview (page 1)
  03_content_pX.png      - Notes preview (page 2)
  04_content_pX.png      - Notes preview (page 3)
  05_content_pX.png      - Notes preview (page 4)
  06_comparison_pX.png   - Before/After comparison 1
  07_comparison_pX.png   - Before/After comparison 2
  08_comparison_pX.png   - Before/After comparison 3
  09_cta.png             - Call to action
  caption.txt            - Headline + concept intro + promo + hashtags

All images: 1080x1440px vertical (optimal for Xiaohongshu feed).
"""

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
WIDTH = 1080
HEIGHT = 1440
BG_WHITE = (255, 255, 255)

# Brand colors
COLOR_PRIMARY = (88, 86, 214)       # Purple accent
COLOR_SECONDARY = (255, 90, 95)     # Xiaohongshu red
COLOR_TEXT_DARK = (30, 30, 40)
COLOR_TEXT_MID = (100, 100, 115)
COLOR_TEXT_LIGHT = (180, 180, 195)
COLOR_CARD_BG = (248, 248, 252)
COLOR_TAG_BG = (235, 234, 255)
COLOR_TAG_TEXT = (88, 86, 214)

DATA_DIR = Path(__file__).parent / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
COMP_DIR = DATA_DIR / "comprehensive_learning"
OUTPUT_BASE = DATA_DIR / "xiaohongshu_posts"

# ---------------------------------------------------------------------------
# Font loading
# ---------------------------------------------------------------------------

def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = []
    if bold:
        candidates = [
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/Supplemental/Songti.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
        ]
    else:
        candidates = [
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


FONT_TITLE = None
FONT_SUBTITLE = None
FONT_BODY = None
FONT_SMALL = None
FONT_TAG = None
FONT_HERO = None


def _init_fonts():
    global FONT_TITLE, FONT_SUBTITLE, FONT_BODY, FONT_SMALL, FONT_TAG, FONT_HERO
    FONT_TITLE = _load_font(64, bold=True)
    FONT_SUBTITLE = _load_font(40, bold=True)
    FONT_BODY = _load_font(30)
    FONT_SMALL = _load_font(24)
    FONT_TAG = _load_font(22, bold=True)
    FONT_HERO = _load_font(80, bold=True)


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def _draw_rounded_rect(draw, xy, radius, fill):
    draw.rounded_rectangle(xy, radius=radius, fill=fill)


def _draw_pill(draw, xy, text, font, bg_color, text_color, padding=(16, 8)):
    bbox = font.getbbox(text)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    px, py = padding
    x, y = xy
    pill_w = tw + px * 2
    pill_h = th + py * 2
    _draw_rounded_rect(draw, (x, y, x + pill_w, y + pill_h), radius=pill_h // 2, fill=bg_color)
    draw.text((x + px, y + py - 2), text, font=font, fill=text_color)
    return pill_w, pill_h


def _draw_gradient_bg(img, color_top, color_bottom):
    draw = ImageDraw.Draw(img)
    for y in range(HEIGHT):
        ratio = y / HEIGHT
        r = int(color_top[0] + (color_bottom[0] - color_top[0]) * ratio)
        g = int(color_top[1] + (color_bottom[1] - color_top[1]) * ratio)
        b = int(color_top[2] + (color_bottom[2] - color_top[2]) * ratio)
        draw.line([(0, y), (WIDTH, y)], fill=(r, g, b))


def _draw_decorative_circles(img, circles):
    for cx, cy, r, alpha in circles:
        overlay = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.ellipse((cx-r, cy-r, cx+r, cy+r), fill=(255, 255, 255, alpha))
        img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
    return img


def _wrap_text(text, font, max_width):
    lines = []
    for paragraph in text.split('\n'):
        if not paragraph.strip():
            lines.append('')
            continue
        current_line = ''
        for char in paragraph:
            test = current_line + char
            bbox = font.getbbox(test)
            if bbox[2] - bbox[0] > max_width:
                if current_line:
                    lines.append(current_line)
                current_line = char
            else:
                current_line = test
        if current_line:
            lines.append(current_line)
    return lines


def _draw_multiline(draw, xy, text, font, fill, max_width, max_lines=None, line_spacing=1.4):
    lines = _wrap_text(text, font, max_width)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        if lines:
            lines[-1] = lines[-1][:-1] + '...'
    x, y = xy
    line_h = font.getbbox('测试Ag')[3] - font.getbbox('测试Ag')[1]
    total_h = 0
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += int(line_h * line_spacing)
        total_h += int(line_h * line_spacing)
    return total_h


def _center_text(draw, y, text, font, fill):
    bbox = font.getbbox(text)
    tw = bbox[2] - bbox[0]
    draw.text(((WIDTH - tw) // 2, y), text, font=font, fill=fill)


def _extract_technical_terms(content):
    terms = re.findall(r'\(([A-Z][A-Za-z\s,]+(?:\s*,\s*[A-Z]+)?)\)', content)
    seen = set()
    unique = []
    for t in terms:
        t = t.strip()
        if t not in seen and len(t) > 2:
            seen.add(t)
            unique.append(t)
    return unique[:8]


def _clean_content_for_display(content):
    text = content
    text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    text = re.sub(r'^[\-\*]\s+', '- ', text, flags=re.MULTILINE)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


# ---------------------------------------------------------------------------
# Content scoring & selection
# ---------------------------------------------------------------------------

def score_page(page):
    content = page.get('content', '')
    title = page.get('title', '')
    terms = page.get('technical_terms', [])
    word_count = len(content)

    skip_keywords = ['目录', '大纲', 'Table of Contents', 'Outline', 'Agenda',
                     '课程安排', '封面', 'Cover']
    for kw in skip_keywords:
        if kw.lower() in title.lower():
            return -1

    if word_count < 300:
        return -1

    score = 0.0
    if 1500 <= word_count <= 4000:
        score += 30
    elif 800 <= word_count < 1500:
        score += 15
    elif word_count > 4000:
        score += 20

    score += min(len(terms), 6) * 5

    if page.get('formulas'):
        score += 15
    if re.search(r'[=×÷∑∏∫√]', content):
        score += 10
    if page.get('case_study_info'):
        score += 10

    num_count = len(re.findall(r'\$[\d,]+', content))
    score += min(num_count, 5) * 3

    bilingual_count = len(re.findall(r'\([A-Z][A-Za-z\s,]+\)', content))
    score += min(bilingual_count, 8) * 2

    return score


def _find_concept_cluster(pages, size=4):
    """
    Find a cluster of consecutive pages that together explain one complete concept.
    Returns the best contiguous group of `size` pages.
    """
    valid_pages = [p for p in pages if score_page(p) > 0]
    if len(valid_pages) < size:
        return valid_pages[:size] if valid_pages else pages[:size]

    # Build page number -> page lookup
    pnum_map = {p['page_number']: p for p in valid_pages}
    all_pnums = sorted(pnum_map.keys())

    # Score each possible window of consecutive pages
    best_score = -1
    best_window = None

    for i in range(len(all_pnums)):
        # Collect a window: start from all_pnums[i], take `size` pages
        # that are within a span of size+3 pages (allow small gaps)
        window = [all_pnums[i]]
        for j in range(i + 1, len(all_pnums)):
            if all_pnums[j] - all_pnums[i] <= size + 4:
                window.append(all_pnums[j])
            if len(window) >= size:
                break
        if len(window) < size:
            continue

        window = window[:size]
        window_pages = [pnum_map[pn] for pn in window]

        # Score: total content quality + bonus for topic coherence
        total_score = sum(score_page(p) for p in window_pages)

        # Bonus: pages close together likely share a topic
        span = window[-1] - window[0]
        total_score += max(0, 20 - span * 2)  # closer = better

        # Bonus: shared technical terms across pages = same concept
        all_terms = []
        for p in window_pages:
            all_terms.extend(p.get('technical_terms', []))
        unique = set(all_terms)
        repeated = len(all_terms) - len(unique)
        total_score += repeated * 5  # shared terms = coherent topic

        if total_score > best_score:
            best_score = total_score
            best_window = window_pages

    return best_window or valid_pages[:size]


def select_comparison_pages(pages, exclude_pnums, count=3):
    """Select pages for comparison slides, avoiding already-used pages."""
    scored = [(score_page(p), p) for p in pages]
    scored = [(s, p) for s, p in scored if s > 0 and p['page_number'] not in exclude_pnums]
    scored.sort(key=lambda x: x[0], reverse=True)

    selected = []
    used = set()
    for _, page in scored:
        pn = page['page_number']
        if any(abs(pn - u) < 3 for u in used):
            continue
        selected.append(page)
        used.add(pn)
        if len(selected) >= count:
            break

    if len(selected) < count:
        for _, page in scored:
            if page not in selected:
                selected.append(page)
            if len(selected) >= count:
                break

    return selected


def _extract_concept_summary(pages):
    """
    Extract a 3-4 sentence concept explanation from a cluster of pages.
    Picks clean, readable sentences that teach the core concept.
    """
    all_content = ""
    for p in pages:
        all_content += p.get('content', '') + "\n"

    # Clean: remove markdown, bullets, page refs
    clean = re.sub(r'^#+\s+', '', all_content, flags=re.MULTILINE)
    clean = re.sub(r'\*\*([^*]+)\*\*', r'\1', clean)
    clean = re.sub(r'\*([^*]+)\*', r'\1', clean)
    clean = re.sub(r'^[\-\*]\s+', '', clean, flags=re.MULTILINE)
    clean = re.sub(r'第\d+页[^。]*', '', clean)  # remove page references

    sentences = re.split(r'[。\n]', clean)

    # Filter to clean, readable sentences
    good_sentences = []
    for s in sentences:
        s = s.strip()
        if len(s) < 30 or len(s) > 150:
            continue
        # Skip sentences with markdown artifacts, bullets, references
        if any(bad in s for bad in ['```', '|', '---', '页提供', '页显示',
                                     '图 ', '图2', '如下图', '见图']):
            continue
        good_sentences.append(s)

    # Prioritize: definitions > explanations > others
    definitions = []
    explanations = []
    others = []

    for s in good_sentences:
        if any(kw in s for kw in ['是指', '是一种', '是一个', '定义', '称为', '表示的是']):
            definitions.append(s)
        elif any(kw in s for kw in ['因此', '所以', '这意味着', '换句话说',
                                     '简单来说', '通俗', '本质上', '核心',
                                     '关键在于', '重要的是', '意味着']):
            explanations.append(s)
        else:
            others.append(s)

    # Build 3-4 sentences: 1 definition + 2-3 explanations
    result = []
    for s in definitions[:1]:
        result.append(s + '。')
    for s in explanations:
        if len(result) >= 4:
            break
        # Skip if too similar to existing
        if any(s[:20] in existing for existing in result):
            continue
        result.append(s + '。')
    for s in others:
        if len(result) >= 4:
            break
        if any(s[:20] in existing for existing in result):
            continue
        result.append(s + '。')

    return '\n'.join(result[:4]) if result else '这一讲包含了很多核心概念，值得反复学习。'


# ---------------------------------------------------------------------------
# Image generators
# ---------------------------------------------------------------------------

def generate_cover(course_name, university, total_pages, week_number=None, marketing_style=None):
    # Marketing styles get an emotional hook cover; standard gets course info cover
    if marketing_style == 'pain':
        return _generate_cover_pain(university, total_pages)
    elif marketing_style == 'transform':
        return _generate_cover_transform(university, total_pages)
    elif marketing_style == 'story':
        return _generate_cover_story(university, total_pages)
    elif marketing_style == 'callout':
        return _generate_cover_callout(university, total_pages)
    return _generate_cover_standard(course_name, university, total_pages, week_number)


def _generate_cover_standard(course_name, university, total_pages, week_number):
    img = Image.new('RGB', (WIDTH, HEIGHT))
    _draw_gradient_bg(img, (30, 20, 80), (88, 86, 214))
    img = _draw_decorative_circles(img, [
        (900, 200, 180, 40), (150, 1100, 120, 30), (800, 1300, 90, 25)
    ])
    draw = ImageDraw.Draw(img)

    _draw_pill(draw, (60, 60), "Magic Learning", FONT_TAG, (100, 97, 160), (255, 255, 255), padding=(20, 10))

    y = 320
    course_lines = _wrap_text(course_name, FONT_TITLE, WIDTH - 120)
    for line in course_lines[:3]:
        draw.text((60, y), line, font=FONT_TITLE, fill=(255, 255, 255))
        y += 85

    y += 30
    if university:
        _draw_pill(draw, (60, y), university, FONT_SMALL, (100, 97, 160), (255, 255, 255), padding=(20, 10))
        y += 60
    if week_number:
        _draw_pill(draw, (60, y), f"第{week_number}讲", FONT_SMALL, COLOR_SECONDARY, (255, 255, 255), padding=(20, 10))
        y += 60

    y += 40
    draw.line([(60, y), (WIDTH - 60, y)], fill=(140, 138, 200), width=2)
    y += 50
    draw.text((60, y), f"{total_pages}页课件 --> 完整学习笔记", font=FONT_SUBTITLE, fill=(255, 255, 255))
    y += 70
    draw.text((60, y), "中英双语 / 深度解析 / 考点提炼", font=FONT_BODY, fill=(200, 200, 230))
    _draw_rounded_rect(draw, (60, HEIGHT - 160, WIDTH - 60, HEIGHT - 60), radius=20, fill=(108, 106, 219))
    draw.text((100, HEIGHT - 140), "期末复习必备 | 看完这套笔记就够了", font=FONT_BODY, fill=(240, 240, 255))
    return img


def _generate_cover_pain(university, total_pages):
    """Red urgent cover — pain point style"""
    img = Image.new('RGB', (WIDTH, HEIGHT))
    _draw_gradient_bg(img, (120, 20, 40), (200, 60, 80))
    img = _draw_decorative_circles(img, [
        (950, 150, 200, 35), (100, 1200, 150, 25), (850, 1350, 100, 20)
    ])
    draw = ImageDraw.Draw(img)

    # Urgent badge
    _draw_pill(draw, (60, 60), "期末救命", FONT_TAG, (255, 255, 255, 60), (255, 255, 255), padding=(20, 10))

    # Big emotional headline
    y = 260
    lines = ["期末前2天", f"还有{total_pages}页没复习", "怎么办？"]
    for line in lines:
        draw.text((60, y), line, font=FONT_TITLE, fill=(255, 255, 255))
        y += 100

    y += 20
    draw.line([(60, y), (WIDTH - 60, y)], fill=(255, 255, 255, 80), width=2)
    y += 40

    # Solution hint
    sol_lines = _wrap_text(f"上传课件 → 几分钟生成完整笔记", FONT_SUBTITLE, WIDTH - 120)
    for line in sol_lines:
        draw.text((60, y), line, font=FONT_SUBTITLE, fill=(255, 230, 230))
        y += 65

    y += 20
    if university:
        _draw_pill(draw, (60, y), university, FONT_SMALL, (180, 40, 60), (255, 255, 255), padding=(20, 10))
        y += 60
    _draw_pill(draw, (60, y), "中英双语笔记", FONT_SMALL, (180, 40, 60), (255, 255, 255), padding=(20, 10))

    _draw_rounded_rect(draw, (60, HEIGHT - 160, WIDTH - 60, HEIGHT - 60), radius=20, fill=(160, 30, 50))
    _center_text(draw, HEIGHT - 135, "magic-study.cn", FONT_BODY, (255, 200, 200))
    return img


def _generate_cover_transform(university, total_pages):
    """Clean before/after contrast cover"""
    img = Image.new('RGB', (WIDTH, HEIGHT))
    _draw_gradient_bg(img, (10, 40, 80), (20, 100, 160))
    img = _draw_decorative_circles(img, [
        (900, 180, 160, 35), (120, 1150, 130, 25)
    ])
    draw = ImageDraw.Draw(img)

    _draw_pill(draw, (60, 60), "效率对比", FONT_TAG, (20, 80, 140), (255, 255, 255), padding=(20, 10))

    y = 240
    draw.text((60, y), "同一门课", font=FONT_TITLE, fill=(255, 255, 255))
    y += 100
    draw.text((60, y), "两种复习方式", font=FONT_TITLE, fill=(255, 255, 255))
    y += 110

    # Before box
    _draw_rounded_rect(draw, (60, y, WIDTH - 60, y + 130), radius=16, fill=(255, 80, 80, 80))
    draw.text((90, y + 15), "❌  自己整理PPT", font=FONT_SUBTITLE, fill=(255, 180, 180))
    draw.text((90, y + 65), f"   {total_pages}页 = 数小时整理", font=FONT_BODY, fill=(255, 200, 200))
    y += 150

    # After box
    _draw_rounded_rect(draw, (60, y, WIDTH - 60, y + 130), radius=16, fill=(80, 200, 120, 80))
    draw.text((90, y + 15), "✅  上传生成笔记", font=FONT_SUBTITLE, fill=(180, 255, 200))
    draw.text((90, y + 65), f"   {total_pages}页 = 几分钟搞定", font=FONT_BODY, fill=(200, 255, 220))
    y += 160

    if university:
        _draw_pill(draw, (60, y), university, FONT_SMALL, (20, 80, 140), (255, 255, 255), padding=(20, 10))

    _draw_rounded_rect(draw, (60, HEIGHT - 160, WIDTH - 60, HEIGHT - 60), radius=20, fill=(15, 70, 130))
    _center_text(draw, HEIGHT - 135, "magic-study.cn  |  免费试用30页", FONT_BODY, (180, 220, 255))
    return img


def _generate_cover_story(university, total_pages):
    """Warm personal story cover"""
    img = Image.new('RGB', (WIDTH, HEIGHT))
    _draw_gradient_bg(img, (40, 30, 10), (120, 80, 20))
    img = _draw_decorative_circles(img, [
        (920, 200, 170, 35), (100, 1200, 140, 25)
    ])
    draw = ImageDraw.Draw(img)

    _draw_pill(draw, (60, 60), "留学真实经历", FONT_TAG, (100, 70, 10), (255, 230, 150), padding=(20, 10))

    y = 240
    lines = ["差点挂科的我", "是怎么在期末", "逆袭的"]
    for line in lines:
        draw.text((60, y), line, font=FONT_TITLE, fill=(255, 240, 180))
        y += 100

    y += 30
    draw.line([(60, y), (WIDTH - 60, y)], fill=(200, 160, 80), width=2)
    y += 40

    sub = _wrap_text(f"从看不懂PPT到考前胸有成竹", FONT_SUBTITLE, WIDTH - 120)
    for line in sub:
        draw.text((60, y), line, font=FONT_SUBTITLE, fill=(255, 220, 140))
        y += 65

    y += 20
    if university:
        _draw_pill(draw, (60, y), university, FONT_SMALL, (100, 70, 10), (255, 230, 150), padding=(20, 10))

    _draw_rounded_rect(draw, (60, HEIGHT - 160, WIDTH - 60, HEIGHT - 60), radius=20, fill=(100, 65, 10))
    _center_text(draw, HEIGHT - 135, "magic-study.cn", FONT_BODY, (255, 220, 140))
    return img


def _generate_cover_callout(university, total_pages):
    """Direct university callout cover"""
    img = Image.new('RGB', (WIDTH, HEIGHT))
    _draw_gradient_bg(img, (10, 60, 40), (20, 140, 80))
    img = _draw_decorative_circles(img, [
        (930, 190, 170, 35), (110, 1180, 130, 25)
    ])
    draw = ImageDraw.Draw(img)

    uni_label = university or "留学生"
    _draw_pill(draw, (60, 60), "学长学姐推荐", FONT_TAG, (15, 100, 55), (200, 255, 220), padding=(20, 10))

    y = 220
    draw.text((60, y), f"{uni_label}", font=FONT_TITLE, fill=(180, 255, 210))
    y += 100
    draw.text((60, y), "商科同学", font=FONT_TITLE, fill=(255, 255, 255))
    y += 100
    draw.text((60, y), "注意了 👇", font=FONT_TITLE, fill=(255, 255, 255))
    y += 110

    draw.line([(60, y), (WIDTH - 60, y)], fill=(100, 200, 140), width=2)
    y += 40

    sub = _wrap_text(f"这门课的完整笔记整理好了", FONT_SUBTITLE, WIDTH - 120)
    for line in sub:
        draw.text((60, y), line, font=FONT_SUBTITLE, fill=(200, 255, 225))
        y += 65

    y += 20
    _draw_pill(draw, (60, y), f"共{total_pages}页 中英双语", FONT_SMALL, (15, 100, 55), (200, 255, 220), padding=(20, 10))

    _draw_rounded_rect(draw, (60, HEIGHT - 160, WIDTH - 60, HEIGHT - 60), radius=20, fill=(15, 110, 60))
    _center_text(draw, HEIGHT - 135, "magic-study.cn  |  免费试用30页", FONT_BODY, (180, 255, 210))
    return img


def generate_content_card(page, card_index):
    img = Image.new('RGB', (WIDTH, HEIGHT), BG_WHITE)
    draw = ImageDraw.Draw(img)

    content = _clean_content_for_display(page.get('content', ''))
    title = page.get('title', f'Page {page["page_number"]}')
    terms = page.get('technical_terms', [])
    page_num = page['page_number']

    # Top accent bar
    draw.rectangle([(0, 0), (WIDTH, 8)], fill=COLOR_PRIMARY)

    # Page badge only (no "AI" label)
    y = 40
    _draw_pill(draw, (60, y), f"P{page_num}", FONT_TAG, COLOR_TAG_BG, COLOR_TAG_TEXT, padding=(16, 8))

    # Title
    y = 110
    title_clean = re.sub(r'^第?\d+页?\s*[:：]?\s*', '', title)
    if len(title_clean) > 30:
        title_clean = title_clean[:28] + '...'
    draw.text((60, y), title_clean, font=FONT_SUBTITLE, fill=COLOR_TEXT_DARK)

    # Separator
    y += 65
    draw.line([(60, y), (WIDTH - 60, y)], fill=(230, 230, 240), width=2)
    y += 25

    # Content card
    card_top = y
    card_bottom = HEIGHT - 140
    _draw_rounded_rect(draw, (40, card_top, WIDTH - 40, card_bottom), radius=16, fill=COLOR_CARD_BG)

    # Content text
    content_y = card_top + 25
    max_content_h = card_bottom - card_top - 50
    content_width = WIDTH - 140
    lines = _wrap_text(content, FONT_BODY, content_width)
    line_h = 42
    max_lines = max_content_h // line_h
    if len(lines) > max_lines:
        lines = lines[:max_lines - 1]
        if lines:
            lines.append('......')

    for line in lines:
        draw.text((70, content_y), line, font=FONT_BODY, fill=COLOR_TEXT_DARK)
        content_y += line_h

    # Technical term tags at bottom
    tag_y = HEIGHT - 110
    tag_x = 60
    display_terms = (terms or _extract_technical_terms(content))[:5]
    for term in display_terms:
        if len(term) > 25:
            term = term[:23] + '...'
        pw, ph = _draw_pill(draw, (tag_x, tag_y), term, FONT_TAG, COLOR_TAG_BG, COLOR_TAG_TEXT, padding=(12, 6))
        tag_x += pw + 10
        if tag_x > WIDTH - 150:
            break

    return img


def generate_comparison(pdf_path, page_number, ai_content, page_title):
    """Generate before/after comparison slide."""
    img = Image.new('RGB', (WIDTH, HEIGHT), BG_WHITE)
    draw = ImageDraw.Draw(img)

    # Header
    draw.rectangle([(0, 0), (WIDTH, 100)], fill=COLOR_PRIMARY)
    # Clean title for header
    title_clean = re.sub(r'^第?\d+页?\s*[:：]?\s*', '', page_title)
    if len(title_clean) > 20:
        title_clean = title_clean[:18] + '...'
    draw.text((60, 25), f"P{page_number}  {title_clean}", font=FONT_SUBTITLE, fill=(255, 255, 255))

    mid_x = WIDTH // 2
    label_y = 120

    # Labels
    _draw_pill(draw, (60, label_y), "原始课件", FONT_TAG, (240, 240, 240), COLOR_TEXT_MID, padding=(16, 8))
    _draw_pill(draw, (mid_x + 40, label_y), "学习笔记", FONT_TAG, COLOR_TAG_BG, COLOR_TAG_TEXT, padding=(16, 8))

    content_top = 180
    content_bottom = HEIGHT - 80
    content_h = content_bottom - content_top

    # Left: PDF page
    _draw_rounded_rect(draw, (40, content_top, mid_x - 20, content_bottom), radius=12, fill=(245, 245, 248))
    try:
        import fitz
        doc = fitz.open(pdf_path)
        if 1 <= page_number <= len(doc):
            page = doc[page_number - 1]
            target_w = mid_x - 80
            target_h = content_h - 20
            scale = min(target_w / page.rect.width, target_h / page.rect.height)
            mat = fitz.Matrix(scale, scale)
            pix = page.get_pixmap(matrix=mat)
            pdf_img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            paste_x = 50 + (target_w - pdf_img.width) // 2
            paste_y = content_top + 10 + (target_h - pdf_img.height) // 2
            img.paste(pdf_img, (paste_x, paste_y))
        doc.close()
    except Exception:
        draw.text((80, content_top + 50), "PDF预览不可用", font=FONT_BODY, fill=COLOR_TEXT_MID)

    # Divider
    draw.line([(mid_x, content_top), (mid_x, content_bottom)], fill=(220, 220, 230), width=2)

    # Right: notes
    right_x = mid_x + 30
    right_w = WIDTH - mid_x - 70
    ai_clean = _clean_content_for_display(ai_content)
    _draw_multiline(draw, (right_x, content_top + 15), ai_clean, FONT_SMALL,
                    COLOR_TEXT_DARK, right_w, max_lines=38, line_spacing=1.35)

    return img


def generate_cta(course_name, total_pages):
    """Generate engaging CTA slide — reads like an ad, not a tech demo."""
    img = Image.new('RGB', (WIDTH, HEIGHT))
    _draw_gradient_bg(img, (25, 15, 70), (88, 86, 214))
    img = _draw_decorative_circles(img, [
        (WIDTH - 200, 100, 250, 25), (-80, HEIGHT - 200, 200, 20),
        (WIDTH // 2, HEIGHT // 2, 400, 8),
    ])
    draw = ImageDraw.Draw(img)

    # Top tagline
    y = 160
    _center_text(draw, y, "还在自己整理课件笔记?", FONT_SUBTITLE, (180, 180, 220))
    y += 80

    # Hero text
    _center_text(draw, y, "一键生成", FONT_HERO, (255, 255, 255))
    y += 110
    _center_text(draw, y, "完整学习笔记", FONT_HERO, (255, 255, 255))
    y += 130

    # Value props
    props = [
        "上传课件 -> 中英双语详细笔记",
        "公式推导 + 计算步骤全覆盖",
        "期末复习一份笔记就够了",
    ]
    for prop in props:
        _center_text(draw, y, prop, FONT_BODY, (200, 200, 235))
        y += 55

    y += 30

    # Free trial highlight
    _draw_rounded_rect(draw, (WIDTH // 2 - 220, y, WIDTH // 2 + 220, y + 75),
                       radius=38, fill=COLOR_SECONDARY)
    _center_text(draw, y + 15, "免费试用30页", FONT_SUBTITLE, (255, 255, 255))
    y += 110

    # Website
    url = "magic-study.cn"
    url_bbox = FONT_SUBTITLE.getbbox(url)
    url_w = url_bbox[2] - url_bbox[0] + 80
    url_x = (WIDTH - url_w) // 2
    _draw_rounded_rect(draw, (url_x, y, url_x + url_w, y + 70), radius=35, fill=(255, 255, 255))
    _center_text(draw, y + 12, url, FONT_SUBTITLE, COLOR_PRIMARY)

    # Bottom brand
    _center_text(draw, HEIGHT - 80, "Magic Learning", FONT_BODY, (150, 150, 190))

    return img


# ---------------------------------------------------------------------------
# Caption generator
# ---------------------------------------------------------------------------

def generate_caption(course_name, university, week_number, total_pages,
                     content_pages, post_index=0, marketing_style=None):
    """
    Generate caption.
    marketing_style: None = standard (course code + week), or one of:
      'pain'       — pain-point hook
      'transform'  — before/after transformation
      'story'      — relatable student story
      'callout'    — university-specific callout
    """
    import re as _re
    week_str = f"Week {week_number}" if week_number else ""

    # Build standard headline (used in non-marketing mode and as fallback)
    uni_has_code = bool(_re.search(r'\d{3,6}', university)) if university else False
    if uni_has_code:
        std_headline = f"{university} {week_str}".strip()
    else:
        course_num_match = _re.search(r'\b(\d{4,6})\b', course_name)
        course_num = course_num_match.group(1) if course_num_match else None
        if university and course_num:
            std_headline = f"{university} {course_num} {week_str}".strip()
        elif university:
            std_headline = f"{university} {week_str}".strip()
        else:
            std_headline = f"{course_num or ''} {week_str}".strip()

    concept_text = _extract_concept_summary(content_pages)

    promos = [
        "上传课件，一键生成完整中英双语笔记，期末不慌\n免费试用30页 --> magic-study.cn",
        "还在自己整理课件?上传PPT/PDF，秒出详细笔记\n前30页免费体验 --> magic-study.cn",
        "考前复习效率翻倍!上传课件，一键得到完整学习笔记\n免费试用 --> magic-study.cn",
        "中英双语+公式推导+考点提炼，一份笔记搞定复习\n免费体验30页 --> magic-study.cn",
        "别再抄PPT了!上传课件，秒出超详细双语笔记\n免费试用30页 --> magic-study.cn",
        "期末周救星!课件秒变学习笔记，考点一目了然\n免费体验 --> magic-study.cn",
        "学霸都在用的复习神器，上传课件即得笔记\n前30页免费 --> magic-study.cn",
    ]
    promo = promos[post_index % len(promos)]

    uni_label = university or "留学生"

    if marketing_style == 'pain':
        headlines = [
            f"期末前2天，还有{total_pages}页课件没复习怎么办",
            f"商科留学生期末崩溃现场，这门课救了我",
            f"看PPT就犯困？{uni_label}学姐的复习方法",
            f"每次期末都后悔没早点开始复习",
            f"留学Party太多，期末复习时间不够用怎么办",
        ]
        headline = headlines[post_index % len(headlines)]
        body = (
            f"说实话，{uni_label}的课件又长又难，自己整理笔记要花好几个小时。\n"
            f"后来发现直接把PPT上传，几分钟就能得到完整的中英双语笔记。\n"
            f"{concept_text}\n"
            "这种方法期末前两天开始复习也来得及。"
        )

    elif marketing_style == 'transform':
        headlines = [
            f"{total_pages}页PPT → 10分钟看完的笔记，真的可以",
            f"同样一门课，这两种复习方式差距有多大",
            f"留学生复习效率对比：自己整理 vs 直接用笔记",
            f"我把{uni_label}的课件变成了这样",
        ]
        headline = headlines[post_index % len(headlines)]
        body = (
            f"❌ 之前：对着{total_pages}页PPT发呆，不知道考点在哪里\n"
            f"✅ 现在：上传课件，自动生成中英双语深度笔记\n\n"
            f"{concept_text}\n\n"
            f"每个知识点都有中文解析+英文术语，公式推导一步步讲清楚。"
        )

    elif marketing_style == 'story':
        headlines = [
            f"上{uni_label}的课差点挂科，后来我这样做",
            f"留学第一年，我是怎么从看不懂课件到期末高分的",
            f"商科留学生真实经历：这门课让我找到了复习方法",
            f"差点交白卷的期末，被这个方法救了",
        ]
        headline = headlines[post_index % len(headlines)]
        body = (
            f"刚开始上{uni_label}的课，教授PPT全是英文，根本不知道重点在哪。\n"
            f"每次考前只能硬背，效果很差。\n\n"
            f"后来试了把课件直接上传生成笔记，{concept_text}\n\n"
            f"现在每门课都这样复习，再也不怕期末了。\n"
            f"感觉找到了留学正确的打开方式。"
        )

    elif marketing_style == 'callout':
        headlines = [
            f"{uni_label}的同学注意了，这个复习方法要早点知道",
            f"专门为{uni_label}商科生整理的期末复习攻略",
            f"{uni_label}学生都在用的笔记神器，你知道吗",
            f"给{uni_label}的学弟学妹：这门课这样复习",
        ]
        headline = headlines[post_index % len(headlines)]
        body = (
            f"专门为{uni_label}的同学整理了这门课的核心笔记👇\n\n"
            f"{concept_text}\n\n"
            f"中英双语对照，考点全覆盖，期末前反复看几遍就够了。\n"
            f"课件直接上传就能生成，{total_pages}页变成可以快速阅读的笔记。"
        )

    else:
        # Standard mode
        lines = [
            std_headline, "",
            concept_text, "",
            promo, "",
            "#大学生 #留学生 #商科 #金融 #高效学习",
        ]
        return '\n'.join(lines)

    lines = [
        headline, "",
        body, "",
        promo, "",
        "#大学生 #留学生 #商科 #金融 #高效学习",
    ]
    return '\n'.join(lines)


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def generate_post(upload_id, week_number=None, university="", date_str=None,
                  post_index=0, **kwargs):
    _init_fonts()

    # Load bilingual JSON
    short_id = upload_id[:8]
    json_path = COMP_DIR / f"bilingual-comp-{short_id}.json"
    if not json_path.exists():
        json_path = COMP_DIR / f"bilingual-comp-{upload_id}.json"
    if not json_path.exists():
        print(f"JSON not found: {json_path}")
        sys.exit(1)

    print(f"Loading {json_path.name}...")
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    metadata = data.get('metadata', {})
    pages = data.get('pages', [])
    course_name = metadata.get('subject', 'Unknown Course')
    total_pages = len(pages)
    week = week_number or metadata.get('week_number', 1)

    # PDF path
    pdf_path = UPLOADS_DIR / f"{upload_id}.pdf"
    if not pdf_path.exists():
        candidates = list(UPLOADS_DIR.glob(f"{short_id}*.pdf"))
        pdf_path = candidates[0] if candidates else None

    # Output directory
    if not date_str:
        date_str = datetime.now().strftime('%Y-%m-%d')
    slug = re.sub(r'[^a-zA-Z0-9\-]', '-', course_name.lower().replace(' ', '-'))
    slug = re.sub(r'-+', '-', slug).strip('-')[:40]
    out_dir = OUTPUT_BASE / f"{date_str}_{slug}"
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Output: {out_dir}")
    print(f"Course: {course_name}, {total_pages} pages, Week {week}")

    # Select content pages: find coherent concept cluster
    content_pages = _find_concept_cluster(pages, size=4)
    content_pnums = {p['page_number'] for p in content_pages}

    # Select comparison pages: different pages, spread out
    comparison_pages = select_comparison_pages(pages, content_pnums, count=3)

    print(f"Content pages (concept cluster): {[p['page_number'] for p in content_pages]}")
    print(f"Comparison pages: {[p['page_number'] for p in comparison_pages]}")

    idx = 1

    # 1. Cover
    print(f"Generating {idx:02d}_cover...")
    cover = generate_cover(course_name, university, total_pages, week,
                           marketing_style=kwargs.get('marketing_style'))
    cover.save(out_dir / f"{idx:02d}_cover.png", "PNG")
    idx += 1

    # 2-5. Content cards
    for page in content_pages:
        pn = page['page_number']
        fname = f"{idx:02d}_content_p{pn}.png"
        print(f"Generating {fname}...")
        card = generate_content_card(page, idx - 2)
        card.save(out_dir / fname, "PNG")
        idx += 1

    # 6-8. Comparison slides
    for page in comparison_pages:
        pn = page['page_number']
        fname = f"{idx:02d}_comparison_p{pn}.png"
        print(f"Generating {fname}...")
        comp = generate_comparison(
            str(pdf_path) if pdf_path and pdf_path.exists() else "",
            pn,
            page.get('content', '')[:2000],
            page.get('title', '')
        )
        comp.save(out_dir / fname, "PNG")
        idx += 1

    # 9. CTA
    print(f"Generating {idx:02d}_cta...")
    cta = generate_cta(course_name, total_pages)
    cta.save(out_dir / f"{idx:02d}_cta.png", "PNG")

    # Caption
    print("Generating caption...")
    marketing_style = kwargs.get('marketing_style', None)
    caption = generate_caption(course_name, university, week, total_pages, content_pages,
                               post_index=post_index, marketing_style=marketing_style)
    (out_dir / "caption.txt").write_text(caption, encoding='utf-8')

    # Summary
    files = sorted(out_dir.glob("*.png"))
    print(f"\nDONE!")
    print(f"{'='*60}")
    print(f"  {out_dir}")
    for f in files:
        size_kb = f.stat().st_size / 1024
        print(f"   {f.name:35s} ({size_kb:.0f} KB)")
    print(f"   {'caption.txt':35s}")
    print(f"{'='*60}")
    return out_dir


# ---------------------------------------------------------------------------
# Batch mode
# ---------------------------------------------------------------------------

def generate_batch(posts):
    for i, post in enumerate(posts):
        print(f"\n{'='*60}")
        print(f"Post {i+1}/{len(posts)}")
        print(f"{'='*60}")
        generate_post(
            upload_id=post['upload_id'],
            week_number=post.get('week_number'),
            university=post.get('university', ''),
            date_str=post.get('date'),
            post_index=i,
        )


if __name__ == "__main__":
    import argparse as _ap
    _parser = _ap.ArgumentParser()
    _parser.add_argument("--upload-id", default="ad612f2d-d206-4f62-9d23-4ebcb69dfb34")
    _parser.add_argument("--week", type=int, default=2)
    _parser.add_argument("--university", default="Applied Corporate Finance")
    _parser.add_argument("--style", default=None, choices=['pain', 'transform', 'story', 'callout'],
                         help="Marketing style for caption")
    _args = _parser.parse_args()

    generate_post(
        upload_id=_args.upload_id,
        week_number=_args.week,
        university=_args.university,
        marketing_style=_args.style,
    )
