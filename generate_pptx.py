#!/usr/bin/env python3
"""
依據 PPT_OUTLINE.md 自動生成 16:9 寬螢幕簡報 final_presentation.pptx。
- 讀取 PPT_OUTLINE.md 的標題、重點條列與口頭講稿（寫入每頁 Notes 備忘稿）。
- 依層次配色（總覽深藍、底層硬體藍色、系統軟體與 EDA 綠色、作業系統橘色）。
- 關鍵程式碼區塊採用深色底框與等寬字體（Consolas / Noto Sans Mono CJK TC）。
- 內建邊界與文字框溢位靜態檢查。
"""

from __future__ import annotations

import io
import math
import re
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent
OUTLINE_PATH = ROOT / "PPT_OUTLINE.md"
OUTPUT_PATH = ROOT / "final_presentation.pptx"
CPU_IMG_PATH = ROOT / "redmemid" / "1.jpeg"

SLIDE_W_IN = 13.333
SLIDE_H_IN = 7.500

FONT_SANS = "Noto Sans CJK TC"
FONT_MONO = "Consolas"
FONT_MONO_EA = "Noto Sans Mono CJK TC"

# 色彩系統
C_BG = RGBColor(0xF8, 0xFA, 0xFC)          # 淺灰白背景
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_TEXT = RGBColor(0x0F, 0x17, 0x2A)        # 主文字深藍灰
C_MUTED = RGBColor(0x47, 0x55, 0x69)       # 次要文字
C_SUBTLE = RGBColor(0x64, 0x74, 0x8B)      # 頁尾文字
C_BORDER = RGBColor(0xCB, 0xD5, 0xE1)      # 卡片邊框
C_DIVIDER = RGBColor(0xE2, 0xE8, 0xF0)

# 深色程式碼區塊配色
C_CODE_BG = RGBColor(0x0F, 0x17, 0x2A)
C_CODE_HDR = RGBColor(0x1E, 0x29, 0x3B)
C_CODE_BORDER = RGBColor(0x33, 0x41, 0x55)
C_CODE_FG = RGBColor(0xF1, 0xF5, 0xF9)
C_CODE_KW = RGBColor(0x93, 0xC5, 0xFD)
C_CODE_CMT = RGBColor(0x94, 0xA3, 0xB8)
C_CODE_STR = RGBColor(0x86, 0xEF, 0xAC)

# 警告／待補配色
C_WARN_BG = RGBColor(0xFF, 0xFB, 0xEB)
C_WARN_BD = RGBColor(0xF5, 0x9E, 0x0B)
C_WARN_FG = RGBColor(0xB4, 0x53, 0x09)


@dataclass(frozen=True)
class ThemePalette:
    label: str
    primary: RGBColor
    soft_bg: RGBColor
    soft_bd: RGBColor
    chip_bg: RGBColor


THEMES = {
    "overview": ThemePalette(
        "課程總覽",
        RGBColor(0x1E, 0x3A, 0x8A),
        RGBColor(0xEF, 0xF6, 0xFF),
        RGBColor(0x93, 0xC5, 0xFD),
        RGBColor(0xDB, 0xEA, 0xFE),
    ),
    "hw": ThemePalette(
        "底層硬體 · Hardware",
        RGBColor(0x1D, 0x4E, 0xD8),
        RGBColor(0xEF, 0xF6, 0xFF),
        RGBColor(0x93, 0xC5, 0xFD),
        RGBColor(0xDB, 0xEA, 0xFE),
    ),
    "sw": ThemePalette(
        "系統軟體與 EDA · Toolchain",
        RGBColor(0x04, 0x78, 0x57),
        RGBColor(0xEC, 0xFD, 0xF5),
        RGBColor(0x6E, 0xE7, 0xB7),
        RGBColor(0xD1, 0xFA, 0xE5),
    ),
    "os": ThemePalette(
        "作業系統 · Jack OS",
        RGBColor(0xC2, 0x41, 0x0C),
        RGBColor(0xFF, 0xF7, 0xED),
        RGBColor(0xFD, 0xBA, 0x74),
        RGBColor(0xFF, 0xED, 0xD5),
    ),
}

SLIDE_THEME_MAP = {
    1: ("overview", "115-1 計算機結構"),
    2: ("overview", "全學期學習地圖"),
    3: ("hw", "第一階段｜Ch 01 邏輯閘"),
    4: ("hw", "第一階段｜Ch 02 算術與 ALU"),
    5: ("hw", "第一階段｜Ch 03 時序與記憶體"),
    6: ("hw", "第二階段｜Ch 04–05 記憶體映射"),
    7: ("hw", "第二階段｜Ch 05 CPU 與期中手繪圖"),
    8: ("sw", "第三階段｜Ch 06 組譯器"),
    9: ("sw", "第三階段｜Ch 06 IC EDA 流程"),
    10: ("sw", "第三階段｜veryl2chip 狀態機實作"),
    11: ("sw", "第四階段｜Ch 07–08 VM 轉譯器"),
    12: ("sw", "第四階段｜Ch 08 函式呼叫機制"),
    13: ("sw", "第五階段｜Ch 10–11 Jack 編譯器架構"),
    14: ("sw", "第五階段｜Ch 11 程式碼生成"),
    15: ("os", "第六階段｜Ch 12 Jack 作業系統"),
    16: ("overview", "第六階段｜14hw 跨層總結"),
    17: ("overview", "期末總結與未來展望"),
}


@dataclass
class SlideSpec:
    num: int
    title: str
    bullets: list[str]
    code_lang: str
    code_lines: list[str]
    notes: str


def parse_outline(md_text: str) -> list[SlideSpec]:
    slides: list[SlideSpec] = []
    chunks = re.split(r"^## 第\s*(\d+)\s*頁｜", md_text, flags=re.MULTILINE)
    # chunks: [preamble, num1, body1, num2, body2, ...]
    for idx in range(1, len(chunks), 2):
        num = int(chunks[idx])
        body = chunks[idx + 1]
        lines = body.splitlines()
        title = lines[0].strip()

        # 擷取重點 bullets
        m_bullets = re.search(
            r"\*\*重點\*\*\s*\n(.*?)(?=\n\*\*視覺建議\*\*)",
            body,
            flags=re.DOTALL,
        )
        bullets: list[str] = []
        if m_bullets:
            for raw in m_bullets.group(1).splitlines():
                s = raw.strip()
                if s.startswith("- "):
                    bullets.append(s[2:].strip())

        # 擷取程式碼區塊（若有）
        m_code = re.search(r"```(\w*)\n(.*?)```", body, flags=re.DOTALL)
        code_lang = m_code.group(1).strip() if m_code else ""
        code_lines = m_code.group(2).rstrip("\n").splitlines() if m_code else []

        # 擷取講稿
        m_notes = re.search(r"\*\*講稿\*\*\s*\n(.*?)(?:\n---|\Z)", body, flags=re.DOTALL)
        notes_lines: list[str] = []
        if m_notes:
            for raw in m_notes.group(1).splitlines():
                s = raw.strip()
                if s.startswith(">"):
                    s = s[1:].strip()
                if s:
                    notes_lines.append(s)
        notes = "\n".join(notes_lines)

        slides.append(
            SlideSpec(
                num=num,
                title=title,
                bullets=bullets,
                code_lang=code_lang,
                code_lines=code_lines,
                notes=notes,
            )
        )
    return slides


# ---------------- 字型與底層繪圖輔助 ----------------

def set_run_font(
    run,
    size_pt: float,
    color: RGBColor = C_TEXT,
    bold: bool = False,
    mono: bool = False,
) -> None:
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = color
    latin_name = FONT_MONO if mono else FONT_SANS
    ea_name = FONT_MONO_EA if mono else FONT_SANS
    run.font.name = latin_name
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = OxmlElement("a:ea")
        rPr.append(ea)
    ea.set("typeface", ea_name)


def add_rich_runs(
    p,
    text: str,
    size_pt: float,
    color: RGBColor = C_TEXT,
    code_color: RGBColor | None = None,
    bold_prefix: bool = True,
) -> None:
    """解析行內 `code` 與 **粗體**，自動套用等寬與強調色。"""
    # 若有「標題：內容」結構（不含 URL 冒號），可加粗冒號前文字
    prefix = ""
    rest = text
    if bold_prefix and "：" in text:
        cand, after = text.split("：", 1)
        if len(cand) <= 14 and "`" not in cand and "**" not in cand:
            prefix = cand + "："
            rest = after

    if prefix:
        r = p.add_run()
        r.text = prefix
        set_run_font(r, size_pt, color=color, bold=True, mono=False)

    token_re = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*)")
    pos = 0
    for m in token_re.finditer(rest):
        if m.start() > pos:
            r = p.add_run()
            r.text = rest[pos : m.start()]
            set_run_font(r, size_pt, color=color, bold=False, mono=False)
        tok = m.group(0)
        if tok.startswith("`"):
            r = p.add_run()
            r.text = tok[1:-1]
            set_run_font(
                r,
                max(size_pt - 0.5, 10.5),
                color=code_color or RGBColor(0x0F, 0x17, 0x2A),
                bold=True,
                mono=True,
            )
        else:
            r = p.add_run()
            r.text = tok[2:-2]
            set_run_font(r, size_pt, color=color, bold=True, mono=False)
        pos = m.end()

    if pos < len(rest):
        r = p.add_run()
        r.text = rest[pos:]
        set_run_font(r, size_pt, color=color, bold=False, mono=False)


def add_box(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: RGBColor | None = C_WHITE,
    border: RGBColor | None = C_BORDER,
    border_pt: float = 1.0,
    rounded: bool = True,
    radius: float = 0.04,
    dashed: bool = False,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(
        shape_type, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    if rounded and shp.adjustments:
        shp.adjustments[0] = radius
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if border is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = border
        shp.line.width = Pt(border_pt)
        if dashed:
            from pptx.enum.dml import MSO_LINE

            shp.line.dash_style = MSO_LINE.DASH
    return shp


def add_label(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    size_pt: float = 13.0,
    color: RGBColor = C_TEXT,
    bold: bool = False,
    mono: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    anchor: MSO_ANCHOR = MSO_ANCHOR.MIDDLE,
    fill: RGBColor | None = None,
    border: RGBColor | None = None,
    rounded: bool = True,
    radius: float = 0.08,
    dashed: bool = False,
    pad_x: float = 0.08,
    pad_y: float = 0.04,
):
    if fill is not None or border is not None:
        shp = add_box(
            slide,
            x,
            y,
            w,
            h,
            fill=fill,
            border=border,
            rounded=rounded,
            radius=radius,
            dashed=dashed,
        )
    else:
        shp = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shp.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(pad_x)
    tf.margin_right = Inches(pad_x)
    tf.margin_top = Inches(pad_y)
    tf.margin_bottom = Inches(pad_y)

    lines = text.split("\n")
    tok_re = re.compile(r"(`[^`]+`)")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = 1.15
        if "`" in line and not mono:
            pos = 0
            for m in tok_re.finditer(line):
                if m.start() > pos:
                    r = p.add_run()
                    r.text = line[pos : m.start()]
                    set_run_font(r, size_pt, color=color, bold=bold, mono=False)
                r = p.add_run()
                r.text = m.group(0)[1:-1]
                set_run_font(r, size_pt, color=color, bold=True, mono=True)
                pos = m.end()
            if pos < len(line):
                r = p.add_run()
                r.text = line[pos:]
                set_run_font(r, size_pt, color=color, bold=bold, mono=False)
        else:
            r = p.add_run()
            r.text = line
            set_run_font(r, size_pt, color=color, bold=bold, mono=mono)
    return shp


def add_arrow_line(
    slide,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: RGBColor = C_MUTED,
    width_pt: float = 1.75,
) -> None:
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    conn.line.color.rgb = color
    conn.line.width = Pt(width_pt)
    ln = conn.line._get_or_add_ln()
    tail = OxmlElement("a:tailEnd")
    tail.set("type", "triangle")
    tail.set("w", "med")
    tail.set("len", "med")
    ln.append(tail)


# ---------------- 共用版型元件 ----------------

def set_slide_bg(slide, color: RGBColor = C_BG) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_slide_chrome(slide, spec: SlideSpec, total_slides: int) -> ThemePalette:
    theme_key, badge_text = SLIDE_THEME_MAP[spec.num]
    palette = THEMES[theme_key]
    set_slide_bg(slide, C_BG)

    # 頂部色條
    add_box(
        slide,
        0.0,
        0.0,
        SLIDE_W_IN,
        0.09,
        fill=palette.primary,
        border=None,
        rounded=False,
    )

    # 階段膠囊標籤
    badge_w = max(2.1, min(3.8, 0.22 * len(badge_text) + 0.65))
    add_label(
        slide,
        0.60,
        0.26,
        badge_w,
        0.34,
        badge_text,
        size_pt=11.0,
        color=palette.primary,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.chip_bg,
        border=palette.soft_bd,
        rounded=True,
        radius=0.45,
        pad_x=0.10,
        pad_y=0.02,
    )

    # 標題
    add_label(
        slide,
        0.60,
        0.64,
        12.13,
        0.62,
        spec.title,
        size_pt=24.0,
        color=C_TEXT,
        bold=True,
        align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.MIDDLE,
        pad_x=0.02,
        pad_y=0.02,
    )

    # 分隔線
    line = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(0.60),
        Inches(1.34),
        Inches(12.73),
        Inches(1.34),
    )
    line.line.color.rgb = C_DIVIDER
    line.line.width = Pt(1.2)

    # 頁尾
    add_label(
        slide,
        0.60,
        7.06,
        8.50,
        0.30,
        "計算機結構期末總結｜金門大學資工系｜張鎧任 (111410547)",
        size_pt=9.5,
        color=C_SUBTLE,
        align=PP_ALIGN.LEFT,
        pad_x=0.02,
        pad_y=0.0,
    )
    add_label(
        slide,
        11.20,
        7.06,
        1.53,
        0.30,
        f"{spec.num} / {total_slides}",
        size_pt=10.0,
        color=C_SUBTLE,
        bold=True,
        align=PP_ALIGN.RIGHT,
        pad_x=0.02,
        pad_y=0.0,
    )
    return palette


def add_bullets_card(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    bullets: list[str],
    palette: ThemePalette,
    header: str = "核心重點",
    font_pt: float = 14.5,
    space_after_pt: float = 10.0,
) -> None:
    add_box(slide, x, y, w, h, fill=C_WHITE, border=C_BORDER, radius=0.03)
    # 左側色條裝飾
    add_box(
        slide,
        x,
        y + 0.16,
        0.07,
        h - 0.32,
        fill=palette.primary,
        border=None,
        rounded=False,
    )
    add_label(
        slide,
        x + 0.22,
        y + 0.14,
        w - 0.40,
        0.36,
        header,
        size_pt=12.0,
        color=palette.primary,
        bold=True,
        pad_x=0.02,
        pad_y=0.0,
    )

    tb = slide.shapes.add_textbox(
        Inches(x + 0.20), Inches(y + 0.54), Inches(w - 0.36), Inches(h - 0.68)
    )
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.04)

    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = 1.25
        p.space_after = Pt(space_after_pt if i < len(bullets) - 1 else 0)

        is_warn = b.startswith("⚠️")
        clean_b = b[2:].strip() if is_warn else b

        marker = p.add_run()
        marker.text = "⚠ " if is_warn else "▸ "
        set_run_font(
            marker,
            font_pt,
            color=C_WARN_FG if is_warn else palette.primary,
            bold=True,
        )
        add_rich_runs(
            p,
            clean_b,
            size_pt=font_pt,
            color=C_WARN_FG if is_warn else C_TEXT,
            code_color=palette.primary,
            bold_prefix=not is_warn,
        )


def add_code_card(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    code_lines: list[str],
    font_pt: float = 11.5,
    line_spacing: float = 1.28,
) -> None:
    add_box(
        slide,
        x,
        y,
        w,
        h,
        fill=C_CODE_BG,
        border=C_CODE_BORDER,
        border_pt=1.2,
        rounded=True,
        radius=0.03,
    )
    # 標題列
    hdr_h = 0.38
    add_box(
        slide,
        x + 0.02,
        y + 0.02,
        w - 0.04,
        hdr_h,
        fill=C_CODE_HDR,
        border=None,
        rounded=False,
    )
    for idx, dot_c in enumerate(
        (
            RGBColor(0xEF, 0x44, 0x44),
            RGBColor(0xF5, 0x9E, 0x0B),
            RGBColor(0x22, 0xC5, 0x5E),
        )
    ):
        dot = slide.shapes.add_shape(
            MSO_SHAPE.OVAL,
            Inches(x + 0.16 + idx * 0.18),
            Inches(y + 0.15),
            Inches(0.11),
            Inches(0.11),
        )
        dot.fill.solid()
        dot.fill.fore_color.rgb = dot_c
        dot.line.fill.background()

    add_label(
        slide,
        x + 0.76,
        y + 0.03,
        w - 0.90,
        hdr_h - 0.02,
        title,
        size_pt=10.5,
        color=C_CODE_CMT,
        bold=True,
        mono=True,
        align=PP_ALIGN.LEFT,
        pad_x=0.02,
        pad_y=0.0,
    )

    tb = slide.shapes.add_textbox(
        Inches(x + 0.14),
        Inches(y + hdr_h + 0.08),
        Inches(w - 0.28),
        Inches(h - hdr_h - 0.16),
    )
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)

    kw_set = {
        "if",
        "elif",
        "else",
        "for",
        "in",
        "def",
        "return",
        "assign",
        "Mux16",
        "Not16",
        "Add16",
        "And16",
        "Or",
        "And",
        "Mux",
        "DFF",
        "DMux4Way",
        "Mux4Way16",
        "RAM16K",
        "Screen",
        "Keyboard",
    }

    for i, line in enumerate(code_lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = line_spacing
        p.space_after = Pt(2)

        # 拆出尾端註解（// 或 #）
        cmt_idx = -1
        if "//" in line:
            cmt_idx = line.index("//")
        elif " #" in line:
            cmt_idx = line.index(" #") + 1
        elif line.lstrip().startswith("#"):
            cmt_idx = line.index("#")

        code_part = line if cmt_idx < 0 else line[:cmt_idx]
        cmt_part = "" if cmt_idx < 0 else line[cmt_idx:]

        # 簡易語法著色：關鍵字與字串
        tok_re = re.compile(r'("[^"]*"|\'[^\']*\'|\b[A-Za-z_]\w*\b)')
        pos = 0
        for m in tok_re.finditer(code_part):
            if m.start() > pos:
                r = p.add_run()
                r.text = code_part[pos : m.start()]
                set_run_font(r, font_pt, color=C_CODE_FG, mono=True)
            tok = m.group(0)
            r = p.add_run()
            r.text = tok
            if tok.startswith(('"', "'")):
                set_run_font(r, font_pt, color=C_CODE_STR, mono=True)
            elif tok in kw_set:
                set_run_font(r, font_pt, color=C_CODE_KW, bold=True, mono=True)
            else:
                set_run_font(r, font_pt, color=C_CODE_FG, mono=True)
            pos = m.end()
        if pos < len(code_part):
            r = p.add_run()
            r.text = code_part[pos:]
            set_run_font(r, font_pt, color=C_CODE_FG, mono=True)
        if cmt_part:
            r = p.add_run()
            r.text = cmt_part
            set_run_font(r, font_pt, color=C_CODE_CMT, mono=True)


# ---------------- 各頁專屬視覺排版 ----------------

def build_slide_1_cover(slide, spec: SlideSpec) -> None:
    set_slide_bg(slide, RGBColor(0x0F, 0x17, 0x2A))

    # 頂部三色進度條（硬體藍 → 軟體綠 → 作業系統橘）
    add_box(slide, 0.0, 0.0, 4.45, 0.10, fill=THEMES["hw"].primary, border=None, rounded=False)
    add_box(slide, 4.45, 0.0, 4.45, 0.10, fill=THEMES["sw"].primary, border=None, rounded=False)
    add_box(slide, 8.90, 0.0, 4.433, 0.10, fill=THEMES["os"].primary, border=None, rounded=False)

    # 左側標題與課程資訊
    add_label(
        slide,
        0.75,
        0.85,
        2.90,
        0.38,
        "NAND2TETRIS 全學期總結",
        size_pt=11.5,
        color=RGBColor(0x93, 0xC5, 0xFD),
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=RGBColor(0x1E, 0x29, 0x3B),
        border=RGBColor(0x3B, 0x82, 0xF6),
        radius=0.45,
    )

    add_label(
        slide,
        0.75,
        1.42,
        7.10,
        1.15,
        "從 NAND 閘到作業系統",
        size_pt=38.0,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.LEFT,
    )
    add_label(
        slide,
        0.75,
        2.55,
        7.10,
        0.55,
        "由下而上親手建構硬體電路、虛擬機、編譯器與系統架構",
        size_pt=15.5,
        color=RGBColor(0x94, 0xA3, 0xB8),
        align=PP_ALIGN.LEFT,
    )

    # 課程資訊卡（對應第 1 頁 4 點重點）
    add_box(
        slide,
        0.75,
        3.38,
        6.75,
        3.18,
        fill=RGBColor(0x1E, 0x29, 0x3B),
        border=RGBColor(0x33, 0x41, 0x55),
        radius=0.04,
    )
    tb = slide.shapes.add_textbox(Inches(1.00), Inches(3.60), Inches(6.25), Inches(2.75))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    for i, b in enumerate(spec.bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.35
        p.space_after = Pt(10 if i < len(spec.bullets) - 1 else 0)
        dot = p.add_run()
        dot.text = "▸ "
        set_run_font(dot, 14.5, color=RGBColor(0x60, 0xA5, 0xFA), bold=True)
        txt = p.add_run()
        txt.text = b
        set_run_font(txt, 14.5, color=RGBColor(0xF1, 0xF5, 0xF9), bold=(i == 0))

    # 右側視覺：從一顆 NAND 閘 → 工具鏈 → Pong 遊戲畫面
    add_box(
        slide,
        7.85,
        1.15,
        4.75,
        5.41,
        fill=RGBColor(0x16, 0x20, 0x33),
        border=RGBColor(0x33, 0x41, 0x55),
        radius=0.04,
    )
    add_label(
        slide,
        8.10,
        1.35,
        4.25,
        0.38,
        "由下而上的系統建構脈絡",
        size_pt=12.5,
        color=RGBColor(0x93, 0xC5, 0xFD),
        bold=True,
        align=PP_ALIGN.CENTER,
    )

    # 1) NAND 閘卡片
    add_label(
        slide,
        8.25,
        1.92,
        3.95,
        0.82,
        "01 基礎邏輯閘：NAND(a, b)\n一切數位電路的唯一起點",
        size_pt=12.5,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=RGBColor(0x1D, 0x4E, 0xD8),
        border=RGBColor(0x60, 0xA5, 0xFA),
        radius=0.08,
    )
    add_arrow_line(slide, 10.22, 2.82, 10.22, 3.16, color=RGBColor(0x60, 0xA5, 0xFA), width_pt=2.0)

    # 2) 中間層：CPU + VM + Compiler
    add_label(
        slide,
        8.25,
        3.22,
        3.95,
        0.88,
        "ALU → RAM → Hack CPU\n組譯器 → VM 轉譯器 → Jack 編譯器",
        size_pt=12.0,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=RGBColor(0x04, 0x78, 0x57),
        border=RGBColor(0x34, 0xD3, 0x99),
        radius=0.08,
    )
    add_arrow_line(slide, 10.22, 4.18, 10.22, 4.52, color=RGBColor(0x34, 0xD3, 0x99), width_pt=2.0)

    # 3) Pong 遊戲畫面模擬框
    add_box(
        slide,
        8.25,
        4.58,
        3.95,
        1.68,
        fill=RGBColor(0x09, 0x0D, 0x16),
        border=RGBColor(0xFB, 0x92, 0x3C),
        border_pt=1.5,
        radius=0.05,
    )
    add_label(
        slide,
        8.40,
        4.66,
        3.65,
        0.32,
        "11–12 Pong Game on Hack VM & OS",
        size_pt=10.5,
        color=RGBColor(0xFD, 0xBA, 0x74),
        bold=True,
        mono=True,
        align=PP_ALIGN.CENTER,
    )
    # 球拍與球
    add_box(slide, 8.55, 5.18, 0.12, 0.58, fill=C_WHITE, border=None, rounded=False)
    add_box(slide, 11.78, 5.32, 0.12, 0.58, fill=C_WHITE, border=None, rounded=False)
    ball = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(10.05), Inches(5.36), Inches(0.18), Inches(0.18)
    )
    ball.fill.solid()
    ball.fill.fore_color.rgb = RGBColor(0xFB, 0x92, 0x3C)
    ball.line.fill.background()
    add_box(slide, 9.55, 6.02, 1.35, 0.10, fill=RGBColor(0x38, 0xBD, 0xF8), border=None, rounded=False)


def build_slide_2_map(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(
        slide,
        0.60,
        1.55,
        5.35,
        3.90,
        spec.bullets,
        palette,
        header="分層抽象架構",
        font_pt=14.0,
        space_after_pt=10.0,
    )

    # 圖例卡
    add_box(slide, 0.60, 5.62, 5.35, 1.25, fill=C_WHITE, border=C_BORDER, radius=0.04)
    add_label(
        slide,
        0.80,
        5.74,
        2.35,
        0.40,
        "實心框：已完成實作／驗證",
        size_pt=11.2,
        color=THEMES["hw"].primary,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=THEMES["hw"].soft_bg,
        border=THEMES["hw"].primary,
        radius=0.12,
    )
    add_label(
        slide,
        3.30,
        5.74,
        2.45,
        0.40,
        "虛線框：官方範本／設計文件",
        size_pt=11.2,
        color=C_MUTED,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=C_BG,
        border=C_MUTED,
        dashed=True,
        radius=0.12,
    )
    add_label(
        slide,
        0.80,
        6.22,
        4.95,
        0.54,
        "色彩區分：藍色＝底層硬體 ｜ 綠色＝軟體工具鏈 ｜ 橘色＝OS 與應用",
        size_pt=10.5,
        color=C_MUTED,
        align=PP_ALIGN.LEFT,
    )

    # 右側十層堆疊金字塔（由上而下顯示高層到底層，右側箭頭標示由下而上建構）
    layers = [
        ("09  Jack 應用程式（Pong、Square 官方範例）", "os", True),
        ("12  Jack OS 八大模組（README 演算法設計文件）", "os", True),
        ("10–11  Jack 編譯器（jack/ 五大 Python 模組 → .vm）", "sw", False),
        ("07–08  VM 轉譯器（vmtranslator.py → 11 測試全對齊）", "sw", False),
        ("06  Hack 組譯器 & IC EDA（readme + Seq101 驗證）", "sw", False),
        ("04  Hack 機器語言（mult / Fill 待補實作）", "hw", True),
        ("05  Hack 電腦系統（CPU + Memory + Computer + 手繪圖）", "hw", False),
        ("03  時序與階層式記憶體（Bit → RAM16K；PC/RAM4K 待補）", "hw", False),
        ("02  算術邏輯單元（HalfAdder → Add16 → ALU；Inc16 待補）", "hw", False),
        ("01  基礎布林邏輯閘（Nand → 15 顆晶片全數完成）", "hw", False),
    ]
    rx, ry, rw = 6.25, 1.55, 5.60
    row_h, gap = 0.47, 0.065
    for idx, (txt, tkey, is_dashed) in enumerate(layers):
        th = THEMES[tkey]
        yy = ry + idx * (row_h + gap)
        add_label(
            slide,
            rx,
            yy,
            rw,
            row_h,
            txt,
            size_pt=11.8,
            color=C_MUTED if is_dashed else th.primary,
            bold=not is_dashed,
            align=PP_ALIGN.LEFT,
            fill=C_WHITE if is_dashed else th.soft_bg,
            border=C_MUTED if is_dashed else th.primary,
            dashed=is_dashed,
            radius=0.10,
            pad_x=0.16,
            pad_y=0.02,
        )
    # 右側向上箭頭與文字分開不重疊
    add_arrow_line(slide, 12.06, 6.75, 12.06, 1.68, color=THEMES["hw"].primary, width_pt=2.2)
    add_label(
        slide,
        12.20,
        3.55,
        0.52,
        1.35,
        "由\n下\n而\n上",
        size_pt=11.5,
        color=THEMES["hw"].primary,
        bold=True,
        align=PP_ALIGN.CENTER,
        pad_x=0.0,
    )


def build_slide_3_gates(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(slide, 0.60, 1.55, 5.55, 5.32, spec.bullets, palette, font_pt=14.0)

    # 右上：NAND 推導樹
    add_box(slide, 6.45, 1.55, 6.28, 2.12, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.65,
        1.64,
        5.88,
        0.34,
        "從單一 NAND 閘推導基礎邏輯閘",
        size_pt=12.5,
        color=palette.primary,
        bold=True,
    )
    add_label(
        slide,
        6.70,
        2.22,
        1.30,
        0.66,
        "NAND\n唯一基石",
        size_pt=12.0,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.primary,
        border=None,
    )
    add_arrow_line(slide, 8.05, 2.55, 8.45, 2.55, color=palette.primary)
    add_label(
        slide,
        8.50,
        2.22,
        1.35,
        0.66,
        "Not\nNand(a,a)",
        size_pt=11.5,
        color=palette.primary,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.soft_bg,
        border=palette.soft_bd,
    )
    add_arrow_line(slide, 9.90, 2.40, 10.35, 2.22, color=palette.primary)
    add_arrow_line(slide, 9.90, 2.70, 10.35, 3.04, color=palette.primary)
    add_label(
        slide,
        10.40,
        1.96,
        2.10,
        0.54,
        "And = Not(Nand(a,b))",
        size_pt=10.8,
        color=C_TEXT,
        bold=True,
        mono=True,
        align=PP_ALIGN.CENTER,
        fill=palette.soft_bg,
        border=palette.soft_bd,
    )
    add_label(
        slide,
        10.40,
        2.74,
        2.10,
        0.68,
        "Or = Nand(¬a, ¬b)\n（德摩根定律）",
        size_pt=10.8,
        color=C_TEXT,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.soft_bg,
        border=palette.soft_bd,
    )

    # 右下：Mux8Way16 分組淘汰賽 + 程式碼
    add_box(slide, 6.45, 3.80, 6.28, 3.07, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.65,
        3.90,
        5.88,
        0.34,
        "Mux8Way16 兩層淘汰賽架構（01/Mux8Way16.hdl）",
        size_pt=12.5,
        color=palette.primary,
        bold=True,
    )
    add_label(
        slide,
        6.70,
        4.32,
        2.50,
        0.48,
        "上半 a..d ─► Mux4Way16 (sel[0..1])",
        size_pt=10.5,
        color=palette.primary,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.soft_bg,
        border=palette.soft_bd,
    )
    add_label(
        slide,
        6.70,
        4.90,
        2.50,
        0.48,
        "下半 e..h ─► Mux4Way16 (sel[0..1])",
        size_pt=10.5,
        color=palette.primary,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.soft_bg,
        border=palette.soft_bd,
    )
    add_arrow_line(slide, 9.24, 4.56, 9.72, 4.78, color=palette.primary)
    add_arrow_line(slide, 9.24, 5.14, 9.72, 4.94, color=palette.primary)
    add_label(
        slide,
        9.78,
        4.52,
        2.70,
        0.68,
        "總決賽 Mux16 (sel[2])\n─► 16-bit out",
        size_pt=11.2,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.primary,
        border=None,
    )
    add_code_card(
        slide,
        6.65,
        5.52,
        5.88,
        1.22,
        "01/Mux8Way16.hdl",
        [
            "Mux4Way16(a=a,b=b,c=c,d=d, sel=sel[0..1], out=outABCD);",
            "Mux16(a=outABCD, b=outEFGH, sel=sel[2], out=out);",
        ],
        font_pt=10.2,
        line_spacing=1.22,
    )


def build_slide_4_alu(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(slide, 0.60, 1.55, 5.45, 5.32, spec.bullets, palette, font_pt=14.0)

    # 右上：ALU 方塊與 6 控制訊號圖
    add_box(slide, 6.35, 1.55, 6.38, 2.05, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.55,
        1.64,
        5.98,
        0.32,
        "Hack ALU 資料流與 6 個控制位元",
        size_pt=12.5,
        color=palette.primary,
        bold=True,
    )
    bits = ["zx", "nx", "zy", "ny", "f", "no"]
    for idx, bname in enumerate(bits):
        bx = 7.45 + idx * 0.62
        add_label(
            slide,
            bx,
            2.02,
            0.52,
            0.34,
            bname,
            size_pt=10.5,
            color=palette.primary,
            bold=True,
            mono=True,
            align=PP_ALIGN.CENTER,
            fill=palette.chip_bg,
            border=palette.soft_bd,
        )
    add_label(
        slide,
        6.55,
        2.56,
        1.20,
        0.74,
        "x[16]\ny[16]",
        size_pt=11.5,
        color=C_TEXT,
        bold=True,
        mono=True,
        align=PP_ALIGN.CENTER,
        fill=C_BG,
        border=C_BORDER,
    )
    add_arrow_line(slide, 7.80, 2.93, 8.20, 2.93, color=palette.primary)
    add_label(
        slide,
        8.25,
        2.48,
        2.25,
        0.88,
        "ALU 運算核心\nf=1: x+y ｜ f=0: x&y",
        size_pt=12.0,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.primary,
        border=None,
    )
    add_arrow_line(slide, 10.55, 2.93, 10.95, 2.93, color=palette.primary)
    add_label(
        slide,
        11.00,
        2.48,
        1.52,
        0.88,
        "out[16]\nzr (==0)\nng (<0)",
        size_pt=11.0,
        color=palette.primary,
        bold=True,
        mono=True,
        align=PP_ALIGN.CENTER,
        fill=palette.soft_bg,
        border=palette.soft_bd,
    )

    # 右下：深色程式碼區塊
    add_code_card(
        slide,
        6.35,
        3.78,
        6.38,
        3.09,
        "02/ALU.hdl — 核心多工選擇與旗標擷取",
        spec.code_lines,
        font_pt=11.5,
        line_spacing=1.32,
    )


def build_slide_5_memory(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(slide, 0.60, 1.55, 5.45, 3.65, spec.bullets, palette, font_pt=13.8)
    add_code_card(
        slide,
        0.60,
        5.36,
        5.45,
        1.51,
        "03/a/Bit.hdl — 1-bit 時序記憶單元",
        [
            "Mux(a=prev, b=in, sel=load, out=muxOut);",
            "DFF(in=muxOut, out=prev, out=out); // 回授記憶",
        ],
        font_pt=11.0,
        line_spacing=1.30,
    )

    # 右側：俄羅斯娃娃階層式記憶體與位址切分
    add_box(slide, 6.35, 1.55, 6.38, 5.32, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.58,
        1.68,
        5.90,
        0.36,
        "階層式記憶體堆疊與位址解碼切分",
        size_pt=13.0,
        color=palette.primary,
        bold=True,
    )
    levels = [
        ("Bit (1-bit)", "Mux + DFF 時脈回授", False),
        ("Register (16-bit)", "16 顆 Bit 並聯共用 load", False),
        ("RAM8 (8 words)", "DMux8Way 分流 load + 8×Register + Mux8Way16", False),
        ("RAM64 (64 words)", "address[3..5] 選區塊 ｜ address[0..2] 傳入 RAM8", False),
        ("RAM512 (512 words)", "address[6..8] 選區塊 ｜ 8×RAM64", False),
        ("RAM4K / PC", "目前為官方空白範本（待補實作）", True),
        ("RAM16K (16K words)", "address[12..13] + DMux4Way / Mux4Way16 整合 4×RAM4K", False),
    ]
    for idx, (name, desc, is_warn) in enumerate(levels):
        yy = 2.16 + idx * 0.64
        add_label(
            slide,
            6.60,
            yy,
            1.95,
            0.52,
            name,
            size_pt=11.5,
            color=C_WARN_FG if is_warn else C_WHITE,
            bold=True,
            align=PP_ALIGN.CENTER,
            fill=C_WARN_BG if is_warn else palette.primary,
            border=C_WARN_BD if is_warn else None,
            dashed=is_warn,
        )
        add_label(
            slide,
            8.68,
            yy,
            3.82,
            0.52,
            desc,
            size_pt=11.2,
            color=C_WARN_FG if is_warn else C_TEXT,
            align=PP_ALIGN.LEFT,
            fill=C_WARN_BG if is_warn else palette.soft_bg,
            border=C_WARN_BD if is_warn else palette.soft_bd,
            dashed=is_warn,
            pad_x=0.12,
        )


def build_slide_6_mmio(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(slide, 0.60, 1.55, 5.45, 3.65, spec.bullets, palette, font_pt=13.8)

    # 左下：A / C 指令格式對照卡
    add_box(slide, 0.60, 5.36, 5.45, 1.51, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        0.80,
        5.46,
        5.05,
        0.32,
        "Hack 16-bit 指令編碼格式",
        size_pt=12.0,
        color=palette.primary,
        bold=True,
    )
    add_label(
        slide,
        0.80,
        5.84,
        5.05,
        0.42,
        "A 指令：0 vvvvvvvvvvvvvvv  (15-bit 常數或位址)",
        size_pt=10.2,
        color=palette.primary,
        bold=True,
        mono=True,
        fill=palette.soft_bg,
        border=palette.soft_bd,
    )
    add_label(
        slide,
        0.80,
        6.34,
        5.05,
        0.42,
        "C 指令：111 a c1..c6 d1..d3 j1..j3 (dest=comp;jump)",
        size_pt=10.0,
        color=C_TEXT,
        bold=True,
        mono=True,
        fill=C_BG,
        border=C_BORDER,
    )

    # 右上：位址空間三段映射長條
    add_box(slide, 6.35, 1.55, 6.38, 2.55, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.55,
        1.66,
        5.98,
        0.34,
        "Hack Memory 位址空間映射（0 ～ 24576）",
        size_pt=12.5,
        color=palette.primary,
        bold=True,
    )
    add_label(
        slide,
        6.55,
        2.12,
        5.98,
        0.62,
        "0x0000 – 0x3FFF (0 – 16383)｜RAM16K 資料記憶體｜sel = 00, 01",
        size_pt=11.5,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.LEFT,
        fill=palette.primary,
        border=None,
        pad_x=0.16,
    )
    add_label(
        slide,
        6.55,
        2.82,
        5.98,
        0.56,
        "0x4000 – 0x5FFF (16384 – 24575)｜Screen 螢幕映射 (8K)｜sel = 10",
        size_pt=11.5,
        color=THEMES["sw"].primary,
        bold=True,
        align=PP_ALIGN.LEFT,
        fill=THEMES["sw"].soft_bg,
        border=THEMES["sw"].primary,
        pad_x=0.16,
    )
    add_label(
        slide,
        6.55,
        3.44,
        5.98,
        0.52,
        "0x6000 (24576)｜Keyboard 鍵盤暫存器（唯讀 1 word）｜sel = 11",
        size_pt=11.5,
        color=THEMES["os"].primary,
        bold=True,
        align=PP_ALIGN.LEFT,
        fill=THEMES["os"].soft_bg,
        border=THEMES["os"].primary,
        pad_x=0.16,
    )

    # 右下：05/Memory.hdl 程式碼
    add_code_card(
        slide,
        6.35,
        4.22,
        6.38,
        2.65,
        "05/Memory.hdl — Memory-Mapped I/O 分流與選擇",
        [
            "DMux4Way(in=load, sel=address[13..14],",
            "         a=loadRam1, b=loadRam2, c=loadScreen, d=loadKbd);",
            "Or(a=loadRam1, b=loadRam2, out=loadRam);",
            "RAM16K(in=in, load=loadRam, address=address[0..13], out=ramOut);",
            "Screen(in=in, load=loadScreen, address=address[0..12], out=screenOut);",
            "Mux4Way16(a=ramOut, b=ramOut, c=screenOut, d=kbdOut,",
            "          sel=address[13..14], out=out);",
        ],
        font_pt=9.6,
        line_spacing=1.18,
    )


def build_slide_7_cpu(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    # 左側：嵌入期中手繪 CPU 圖（壓縮至適當解析度）
    add_box(slide, 0.60, 1.55, 5.55, 5.32, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        0.78,
        1.65,
        5.18,
        0.34,
        "期中手繪 HackCPU 資料路徑圖（redmemid/1.jpeg）",
        size_pt=12.0,
        color=palette.primary,
        bold=True,
    )
    if CPU_IMG_PATH.exists():
        with Image.open(CPU_IMG_PATH) as im:
            im_upright = ImageOps.exif_transpose(im).convert("RGB")
            im_small = im_upright.resize((1440, 1080), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            im_small.save(buf, format="JPEG", quality=86)
            buf.seek(0)
            # 4:3 圖片：寬 5.15 in × 高 3.8625 in，完全落在卡片內
            slide.shapes.add_picture(
                buf, Inches(0.80), Inches(2.06), width=Inches(5.15)
            )
    add_label(
        slide,
        0.80,
        6.02,
        5.15,
        0.72,
        "先在紙上推導每條控制訊號（A.load、D.load、writeM、PC.load），\n再一對一寫成右方 CPU.hdl 邏輯閘連線。",
        size_pt=11.0,
        color=C_MUTED,
        align=PP_ALIGN.LEFT,
        fill=palette.soft_bg,
        border=palette.soft_bd,
        pad_x=0.12,
    )

    # 右上：4 點核心重點
    add_bullets_card(
        slide,
        6.40,
        1.55,
        6.33,
        2.52,
        spec.bullets,
        palette,
        header="控制邏輯與電腦整合",
        font_pt=12.5,
        space_after_pt=5.0,
    )
    # 右下：CPU.hdl 程式碼
    add_code_card(
        slide,
        6.40,
        4.20,
        6.33,
        2.67,
        "05/CPU.hdl — 控制訊號與 7 種跳躍條件合成",
        spec.code_lines,
        font_pt=11.2,
        line_spacing=1.28,
    )


def build_slide_8_assembler(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(slide, 0.60, 1.55, 5.50, 5.32, spec.bullets, palette, font_pt=13.8)

    # 右側：D=A 逐步拆解流程卡
    add_box(slide, 6.40, 1.55, 6.33, 5.32, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.62,
        1.68,
        5.90,
        0.36,
        "組譯流程實例：把 `D=A` 變成 16 位元機器碼",
        size_pt=13.0,
        color=palette.primary,
        bold=True,
    )
    steps = [
        ("Pass 1｜掃描標籤", "遇到 (LABEL) 記錄下一條 ROM 位址（解決向前參照 @LOOP）"),
        ("Step 1｜Parser 清理", "去除 // 註解與空白字元 ──► 得到乾淨指令字串 \"D=A\""),
        ("Step 2｜欄位拆解", "dest = \"D\"  ｜  comp = \"A\" (a=0)  ｜  jump = \"null\""),
        ("Step 3｜Code 查表", "comp(\"A\") → 0 110000 ｜ dest(\"D\") → 010 ｜ jump → 000"),
    ]
    for idx, (st, desc) in enumerate(steps):
        yy = 2.18 + idx * 0.78
        add_label(
            slide,
            6.62,
            yy,
            1.85,
            0.58,
            st,
            size_pt=11.2,
            color=C_WHITE,
            bold=True,
            align=PP_ALIGN.CENTER,
            fill=palette.primary,
            border=None,
        )
        add_label(
            slide,
            8.58,
            yy,
            3.92,
            0.58,
            desc,
            size_pt=11.2,
            color=C_TEXT,
            align=PP_ALIGN.LEFT,
            fill=palette.soft_bg,
            border=palette.soft_bd,
            pad_x=0.12,
        )

    add_code_card(
        slide,
        6.62,
        5.38,
        5.88,
        1.32,
        "最終拼接輸出（.hack）",
        [
            "prefix   a   comp     dest  jump      16-bit machine code",
            " 111   + 0 + 110000 + 010 + 000  ==>  1110110000010000",
        ],
        font_pt=10.5,
        line_spacing=1.30,
    )


def build_slide_9_eda_flow(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    # 上半部：4 點重點（雙欄或寬卡）
    add_bullets_card(
        slide,
        0.60,
        1.55,
        12.13,
        2.38,
        spec.bullets,
        palette,
        header="IC 設計與電子設計自動化（06/edareport）",
        font_pt=13.5,
        space_after_pt=5.0,
    )

    # 下半部：9 步橫向／雙排流程圖 + FPGA/ASIC 分支
    add_box(slide, 0.60, 4.10, 12.13, 2.77, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        0.82,
        4.20,
        5.50,
        0.34,
        "從 RTL 到晶片的 9 個階段",
        size_pt=12.5,
        color=palette.primary,
        bold=True,
    )
    # 標示 nand2tetris 涵蓋範圍
    add_label(
        slide,
        6.60,
        4.20,
        5.90,
        0.34,
        "藍色框＝nand2tetris 涵蓋（HDL + .tst）｜綠色框＝EDA 後段流程",
        size_pt=11.0,
        color=C_MUTED,
        bold=True,
        align=PP_ALIGN.RIGHT,
    )

    row1 = [
        ("1. 設計輸入\nHDL / RTL", True),
        ("2. 功能模擬\nTestbench", True),
        ("3. 邏輯合成\nGate Netlist", False),
        ("4. 技術映射\nLUT / StdCell", False),
        ("5. 佈局\nPlacement", False),
    ]
    for idx, (txt, is_n2t) in enumerate(row1):
        bx = 0.85 + idx * 2.36
        th = THEMES["hw"] if is_n2t else palette
        add_label(
            slide,
            bx,
            4.70,
            2.05,
            0.78,
            txt,
            size_pt=11.2,
            color=th.primary,
            bold=True,
            align=PP_ALIGN.CENTER,
            fill=th.soft_bg,
            border=th.primary,
        )
        if idx < len(row1) - 1:
            add_arrow_line(slide, bx + 2.08, 5.09, bx + 2.33, 5.09, color=palette.primary)

    row2 = [
        "6. 時脈樹與繞線\nCTS / Routing",
        "7. 靜態時序分析\nSTA 頻率收斂",
        "8. 功耗分析\nPower / IR Drop",
    ]
    for idx, txt in enumerate(row2):
        bx = 0.85 + idx * 2.36
        add_label(
            slide,
            bx,
            5.82,
            2.05,
            0.78,
            txt,
            size_pt=11.2,
            color=palette.primary,
            bold=True,
            align=PP_ALIGN.CENTER,
            fill=palette.soft_bg,
            border=palette.soft_bd,
        )
        add_arrow_line(slide, bx + 2.08, 6.21, bx + 2.33, 6.21, color=palette.primary)

    # 第 9 步分叉：FPGA 與 ASIC
    add_label(
        slide,
        7.93,
        5.74,
        4.55,
        0.42,
        "9A. FPGA 簽核輸出 ──► Bitstream (iCE40UP5K)",
        size_pt=11.0,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.primary,
        border=None,
    )
    add_label(
        slide,
        7.93,
        6.24,
        4.55,
        0.42,
        "9B. ASIC 簽核輸出 ──► DEF / GDSII 光罩佈局",
        size_pt=11.0,
        color=THEMES["os"].primary,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=THEMES["os"].soft_bg,
        border=THEMES["os"].primary,
    )


def build_slide_10_seq101(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(slide, 0.60, 1.55, 5.45, 5.32, spec.bullets, palette, font_pt=13.8)

    # 右上：3 狀態轉移圖
    add_box(slide, 6.35, 1.55, 6.38, 2.58, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.55,
        1.65,
        5.98,
        0.34,
        "Seq101 狀態轉移圖（偵測輸入序列 \"101\"）",
        size_pt=12.5,
        color=palette.primary,
        bold=True,
    )
    states = [
        (6.65, "S0\n未比對", False),
        (8.75, "S1\n已見 '1'", False),
        (10.85, "S2\n已見 '10'", True),
    ]
    for sx, stxt, hi in states:
        shp = slide.shapes.add_shape(
            MSO_SHAPE.OVAL, Inches(sx), Inches(2.22), Inches(1.45), Inches(1.05)
        )
        shp.fill.solid()
        shp.fill.fore_color.rgb = palette.primary if hi else palette.soft_bg
        shp.line.color.rgb = palette.primary
        shp.line.width = Pt(1.8)
        tf = shp.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for i, ln in enumerate(stxt.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = ln
            set_run_font(r, 11.5, color=C_WHITE if hi else palette.primary, bold=True)

    add_arrow_line(slide, 8.15, 2.74, 8.70, 2.74, color=palette.primary, width_pt=2.0)
    add_label(slide, 8.18, 2.34, 0.50, 0.30, "1", size_pt=11.5, color=palette.primary, bold=True, align=PP_ALIGN.CENTER)
    add_arrow_line(slide, 10.25, 2.74, 10.80, 2.74, color=palette.primary, width_pt=2.0)
    add_label(slide, 10.28, 2.34, 0.50, 0.30, "0", size_pt=11.5, color=palette.primary, bold=True, align=PP_ALIGN.CENTER)
    add_label(
        slide,
        6.60,
        3.44,
        5.90,
        0.52,
        "S0 遇 0 留 S0 ｜ S1 遇 1 留 S1 ｜ S2 遇 1 回 S1 並觸發 o_hit = 1（遇 0 回 S0）",
        size_pt=10.8,
        color=C_TEXT,
        align=PP_ALIGN.CENTER,
        fill=C_BG,
        border=C_BORDER,
    )

    # 右下：Veryl 狀態輸出與 testbench 斷言
    add_code_card(
        slide,
        6.35,
        4.28,
        6.38,
        2.59,
        "seq101.veryl — 輸出邏輯與 Testbench 驗證（10 ms 通過）",
        [
            "assign o_hit = (st == SeqPkg::St::S2) && i_sig;",
            "",
            "// #[test(seq101_test)] 三組關鍵斷言：",
            "$assert(hit,  \"101 detected\");              // 餵入 1,0,1",
            "$assert(!hit, \"no hit after break\");        // 中斷為 0",
            "$assert(hit,  \"101 detected across restart\"); // 餵入 1,1,0,1",
        ],
        font_pt=10.5,
        line_spacing=1.24,
    )


def build_slide_11_vm_basic(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(slide, 0.60, 1.55, 5.45, 5.32, spec.bullets, palette, font_pt=13.5)

    # 右上：左右對照 .vm → .asm
    add_code_card(
        slide,
        6.35,
        1.55,
        2.65,
        3.25,
        "SimpleAdd.vm",
        [
            "push constant 7",
            "push constant 8",
            "add",
        ],
        font_pt=11.5,
        line_spacing=1.45,
    )
    add_arrow_line(slide, 9.05, 3.15, 9.42, 3.15, color=palette.primary, width_pt=2.2)
    add_code_card(
        slide,
        9.48,
        1.55,
        3.25,
        3.25,
        "SimpleAdd.asm (add 片段)",
        [
            "// push 7, push 8 後執行 add：",
            "@SP",
            "AM=M-1",
            "D=M",
            "A=A-1",
            "M=D+M",
        ],
        font_pt=11.2,
        line_spacing=1.28,
    )

    # 右下：堆疊狀態變化圖
    add_box(slide, 6.35, 4.98, 6.38, 1.89, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.55,
        5.08,
        5.98,
        0.34,
        "Stack 與 SP 變化驗證（SimpleAdd.out == SimpleAdd.cmp）",
        size_pt=12.0,
        color=palette.primary,
        bold=True,
    )
    stages = [
        ("初始狀態", "SP = 256\n堆疊為空"),
        ("push 7, push 8", "RAM[256]=7, [257]=8\nSP = 258"),
        ("執行 add 後", "RAM[256] = 15\nSP = 257 ✓"),
    ]
    for idx, (st, val) in enumerate(stages):
        bx = 6.58 + idx * 2.04
        hi = idx == 2
        add_label(
            slide,
            bx,
            5.52,
            1.86,
            1.16,
            f"{st}\n{val}",
            size_pt=11.0,
            color=C_WHITE if hi else C_TEXT,
            bold=hi,
            align=PP_ALIGN.CENTER,
            fill=palette.primary if hi else palette.soft_bg,
            border=None if hi else palette.soft_bd,
        )


def build_slide_12_vm_call(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(slide, 0.60, 1.55, 5.25, 5.32, spec.bullets, palette, font_pt=13.5)

    # 右上：堆疊 Call Frame 結構圖
    add_box(slide, 6.12, 1.55, 6.61, 2.48, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.32,
        1.64,
        6.20,
        0.32,
        "VM 函式呼叫堆疊框架（Call Frame：由左至右位址遞增）",
        size_pt=12.0,
        color=palette.primary,
        bold=True,
    )
    slots = [
        ("arg 0..n-1\n← ARG", THEMES["hw"].soft_bg, THEMES["hw"].primary),
        ("retAddr\n*(FRAME-5)", palette.soft_bg, palette.primary),
        ("saved LCL\nARG/THIS/THAT", palette.soft_bg, palette.primary),
        ("local 0..k-1\n← LCL (FRAME)", THEMES["os"].soft_bg, THEMES["os"].primary),
        ("working stack\n← SP", C_BG, C_MUTED),
    ]
    for idx, (txt, bg, fg) in enumerate(slots):
        bx = 6.28 + idx * 1.27
        add_label(
            slide,
            bx,
            2.08,
            1.21,
            1.02,
            txt,
            size_pt=9.8,
            color=fg,
            bold=True,
            align=PP_ALIGN.CENTER,
            fill=bg,
            border=fg,
            pad_x=0.04,
        )
    add_label(
        slide,
        6.28,
        3.24,
        6.28,
        0.62,
        "關鍵陷阱：0 參數呼叫時 ARG 與 retAddr 同格！write_return 必須先把 *(FRAME-5) 存入 R14，再執行 *ARG = pop()。",
        size_pt=10.8,
        color=C_WARN_FG,
        bold=True,
        align=PP_ALIGN.LEFT,
        fill=C_WARN_BG,
        border=C_WARN_BD,
        pad_x=0.12,
    )

    # 右下：write_call 程式碼（71 字元單行不折行 → 10.0 pt）
    add_code_card(
        slide,
        6.12,
        4.18,
        6.61,
        2.69,
        "08/vmtranslator.py — CodeWriter.write_call",
        spec.code_lines,
        font_pt=10.0,
        line_spacing=1.28,
    )


def build_slide_13_compiler_arch(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(slide, 0.60, 1.55, 5.55, 5.32, spec.bullets, palette, font_pt=13.5)

    # 右側：jack/ 五大模組資料流圖
    add_box(slide, 6.45, 1.55, 6.28, 5.32, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.65,
        1.68,
        5.88,
        0.36,
        "jack/ 五大 Python 模組架構與資料流（共 516 行）",
        size_pt=12.8,
        color=palette.primary,
        bold=True,
    )

    add_label(
        slide,
        6.70,
        2.22,
        5.78,
        0.54,
        "jackcompiler.py（36 行）｜CLI 入口：批次掃描資料夾內所有 .jack",
        size_pt=11.2,
        color=C_TEXT,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=C_BG,
        border=C_BORDER,
    )
    add_arrow_line(slide, 8.20, 2.80, 8.20, 3.10, color=palette.primary)

    add_label(
        slide,
        6.70,
        3.14,
        3.00,
        0.84,
        "JackTokenizer（88 行）\nre.VERBOSE 切 5 種 Token\nadvance() / peek()",
        size_pt=11.0,
        color=palette.primary,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.soft_bg,
        border=palette.primary,
    )
    add_arrow_line(slide, 8.20, 4.02, 8.20, 4.34, color=palette.primary)

    add_label(
        slide,
        6.70,
        4.38,
        3.00,
        1.05,
        "CompilationEngine（307 行）\n遞迴下降語法剖析\ncompileClass / Statement / Expr",
        size_pt=11.0,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.primary,
        border=None,
    )

    # 右側雙向互動 SymbolTable
    add_arrow_line(slide, 9.74, 4.76, 10.15, 4.76, color=THEMES["os"].primary)
    add_arrow_line(slide, 10.15, 5.04, 9.74, 5.04, color=THEMES["os"].primary)
    add_label(
        slide,
        10.20,
        4.38,
        2.28,
        1.05,
        "SymbolTable（42 行）\nclass / sub 雙層範圍\nkind / type / index",
        size_pt=10.8,
        color=THEMES["os"].primary,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=THEMES["os"].soft_bg,
        border=THEMES["os"].primary,
    )

    add_arrow_line(slide, 8.20, 5.47, 8.20, 5.79, color=palette.primary)
    add_label(
        slide,
        6.70,
        5.84,
        3.00,
        0.82,
        "VMWriter（43 行）\n輸出 push / pop / call / label",
        size_pt=11.0,
        color=palette.primary,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.soft_bg,
        border=palette.primary,
    )
    add_arrow_line(slide, 9.74, 6.25, 10.16, 6.25, color=THEMES["hw"].primary)
    add_label(
        slide,
        10.20,
        5.84,
        2.28,
        0.82,
        "輸出 Xxx.vm\n6 大專案全數通過",
        size_pt=11.2,
        color=THEMES["hw"].primary,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=THEMES["hw"].soft_bg,
        border=THEMES["hw"].primary,
    )


def build_slide_14_codegen(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(slide, 0.60, 1.55, 5.45, 5.32, spec.bullets, palette, font_pt=13.5)

    add_code_card(
        slide,
        6.35,
        1.55,
        6.38,
        3.20,
        "jack/compilationengine.py — constructor 與 method 的 this 綁定",
        spec.code_lines,
        font_pt=10.8,
        line_spacing=1.28,
    )

    # 右下：6 個官方測試專案驗證通過面板
    add_box(slide, 6.35, 4.92, 6.38, 1.95, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.55,
        5.02,
        5.98,
        0.34,
        "11/ 六大測試專案編譯與 VM Emulator 驗證（重編譯 git diff 零差異）",
        size_pt=11.8,
        color=palette.primary,
        bold=True,
    )
    projs = [
        ("Seven", "算術優先順序 → 印出 7"),
        ("ConvertToBin", "位元遮罩轉 16 位二進位"),
        ("Square", "物件導向方向鍵控制方塊"),
        ("Average", "動態陣列輸入與平均值"),
        ("ComplexArrays", "巢狀陣列索引 a[b[i]]"),
        ("Pong", "完整雙物件互動乒乓球遊戲"),
    ]
    for idx, (pname, pdesc) in enumerate(projs):
        col = idx % 3
        row = idx // 3
        bx = 6.55 + col * 2.02
        by = 5.46 + row * 0.64
        add_label(
            slide,
            bx,
            by,
            1.92,
            0.54,
            f"✓ {pname}\n{pdesc}",
            size_pt=9.8,
            color=palette.primary,
            bold=True,
            align=PP_ALIGN.LEFT,
            fill=palette.soft_bg,
            border=palette.soft_bd,
            pad_x=0.10,
        )


def build_slide_15_os(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(slide, 0.60, 1.55, 5.45, 5.32, spec.bullets, palette, font_pt=13.5)

    # 右側：Jack OS 八大模組與硬體映射圖
    add_box(slide, 6.35, 1.55, 6.38, 5.32, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.55,
        1.66,
        5.98,
        0.34,
        "Jack OS 八大標準類別與啟動／硬體互動架構（12/README.md）",
        size_pt=12.2,
        color=palette.primary,
        bold=True,
    )
    add_label(
        slide,
        6.58,
        2.10,
        5.92,
        0.54,
        "Sys.init() ──► 依序初始化 Memory → Math → Screen → Output → Keyboard → Main.main()",
        size_pt=10.8,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.primary,
        border=None,
    )

    mods = [
        ("Math", "O(16) 位移加法乘法\n遞迴除法、二分 sqrt"),
        ("Memory", "peek / poke 直接讀寫\nFree-list First-fit 配置"),
        ("Array", "向 Memory.alloc 取空間\ndispose 歸還區塊"),
        ("String", "可變長度字元陣列\nintValue / setInt 互轉"),
        ("Screen", "16384 + y*32 + x/16\n累積誤差畫線、水平填圓"),
        ("Output", "8×11 字元點陣表\n23 列 × 64 字游標管理"),
        ("Keyboard", "讀取位址 24576\n防彈跳 readChar/readLine"),
        ("Sys", "halt 無窮迴圈停機\nwait 忙碌等待延遲"),
    ]
    for idx, (mname, mdesc) in enumerate(mods):
        col = idx % 2
        row = idx // 2
        bx = 6.58 + col * 3.02
        by = 2.78 + row * 0.84
        add_label(
            slide,
            bx,
            by,
            2.90,
            0.74,
            f"{mname} 類別\n{mdesc}",
            size_pt=10.5,
            color=C_TEXT,
            bold=False,
            align=PP_ALIGN.LEFT,
            fill=palette.soft_bg,
            border=palette.soft_bd,
            pad_x=0.12,
        )

    add_label(
        slide,
        6.58,
        6.20,
        5.92,
        0.50,
        "硬體介面：RAM[2048..16383] Heap ｜ RAM[16384..24575] Screen ｜ RAM[24576] Keyboard",
        size_pt=10.5,
        color=THEMES["hw"].primary,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=THEMES["hw"].soft_bg,
        border=THEMES["hw"].soft_bd,
    )


def build_slide_16_waterfall(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    add_bullets_card(slide, 0.60, 1.55, 5.20, 5.32, spec.bullets, palette, font_pt=13.8)

    # 右側：五層垂直瀑布圖（一行 c = a + b; 走到底）
    add_box(slide, 6.08, 1.55, 6.65, 5.32, fill=C_WHITE, border=C_BORDER, radius=0.03)
    add_label(
        slide,
        6.28,
        1.66,
        6.25,
        0.34,
        "一行 `let c = a + b;` 穿越五個抽象層（14hw/readme.md）",
        size_pt=12.5,
        color=palette.primary,
        bold=True,
    )
    stages = [
        ("1. Jack / Compiler", "let c = a + b;   // 詞法剖析 + 符號表查詢", "os"),
        ("2. Virtual Machine", "push local 0  →  push local 1  →  add  →  pop local 2", "sw"),
        ("3. Hack 組合語言", "@SP, AM=M-1, D=M, A=A-1, M=D+M  // 展開為暫存器操作", "sw"),
        ("4. 16-bit 機器碼", "1111110010110000 ...  // 組譯器查表輸出 0 與 1", "hw"),
        ("5. CPU / ALU / Gates", "Add16 (HalfAdder + 15×FullAdder) 運算 → 下個 Clock 寫回 RAM", "hw"),
    ]
    for idx, (layer, rep, tkey) in enumerate(stages):
        th = THEMES[tkey]
        yy = 2.14 + idx * 0.92
        add_label(
            slide,
            6.28,
            yy,
            1.95,
            0.68,
            layer,
            size_pt=11.0,
            color=C_WHITE,
            bold=True,
            align=PP_ALIGN.CENTER,
            fill=th.primary,
            border=None,
        )
        add_label(
            slide,
            8.33,
            yy,
            4.20,
            0.68,
            rep,
            size_pt=10.5,
            color=C_TEXT,
            mono=True,
            align=PP_ALIGN.LEFT,
            fill=th.soft_bg,
            border=th.soft_bd,
            pad_x=0.12,
        )
        if idx < len(stages) - 1:
            add_arrow_line(slide, 7.25, yy + 0.70, 7.25, yy + 0.90, color=th.primary)


def build_slide_17_closing(slide, spec: SlideSpec, palette: ThemePalette) -> None:
    # 左欄：已完成成果清單
    done_items = [
        "Ch 01–03：15 顆基礎閘、Add16、ALU、Bit～RAM16K 晶片",
        "Ch 05 & 期中：手繪 HackCPU 電路圖一對一實現 CPU / Memory / Computer",
        "Ch 06：完整組譯器設計文件與 veryl2chip Seq101 狀態機模擬通過",
        "Ch 07–08：Python VM 轉譯器（11 項官方測試與 .cmp 全數一致）",
        "Ch 11–14：Python Jack 編譯器（6 專案全過）、OS 演算法分析與跨層總結",
    ]
    add_bullets_card(
        slide,
        0.60,
        1.55,
        5.88,
        4.45,
        done_items,
        THEMES["sw"],
        header="✓ 已完成學習成果盤點",
        font_pt=13.0,
        space_after_pt=8.0,
    )

    # 右欄：PPT_OUTLINE.md 第 17 頁的 5 點心得與下一步
    add_bullets_card(
        slide,
        6.80,
        1.55,
        5.93,
        4.45,
        spec.bullets,
        palette,
        header="→ 核心體會與下一步路線圖",
        font_pt=13.0,
        space_after_pt=8.0,
    )

    # 底部致謝橫幅
    add_label(
        slide,
        0.60,
        6.18,
        12.13,
        0.68,
        "謝謝聆聽，歡迎提問！   ｜   Thank You & Q&A",
        size_pt=18.0,
        color=C_WHITE,
        bold=True,
        align=PP_ALIGN.CENTER,
        fill=palette.primary,
        border=None,
        radius=0.06,
    )


# ---------------- 主建構與自動邊界檢查 ----------------

def estimate_text_height_in(shp) -> tuple[float, float]:
    """估算文字框內文字折行後的總高度（吋），回傳 (estimated_h, available_h)。"""
    tf = shp.text_frame
    w_in = shp.width.inches - tf.margin_left.inches - tf.margin_right.inches
    h_in = shp.height.inches - tf.margin_top.inches - tf.margin_bottom.inches
    if w_in <= 0.05:
        return (0.0, h_in)

    total_pt = 0.0
    for p in tf.paragraphs:
        txt = "".join(r.text for r in p.runs)
        max_pt = max(
            (r.font.size.pt for r in p.runs if r.font.size is not None),
            default=12.0,
        )
        # 估算單行寬度（CJK 約 1.03 em，ASCII 約 0.58 em）
        em_units = 0.0
        for ch in txt:
            em_units += 1.03 if ord(ch) > 127 else 0.58
        line_w_in = (em_units * max_pt) / 72.0
        n_lines = max(1, math.ceil(line_w_in / max(w_in, 0.1))) if txt else 1
        spacing = p.line_spacing if isinstance(p.line_spacing, (int, float)) else 1.2
        space_after = p.space_after.pt if p.space_after is not None else 0.0
        total_pt += n_lines * max_pt * spacing + space_after

    return (total_pt / 72.0, h_in)


def verify_presentation(prs: Presentation, specs: list[SlideSpec]) -> None:
    assert len(prs.slides) == len(specs), f"頁數不符：{len(prs.slides)} != {len(specs)}"
    sw = prs.slide_width.inches
    sh = prs.slide_height.inches
    issues: list[str] = []

    for idx, (slide, spec) in enumerate(zip(prs.slides, specs), start=1):
        notes_txt = slide.notes_slide.notes_text_frame.text.strip()
        if not notes_txt:
            issues.append(f"Slide {idx}: 備忘稿為空")
        elif spec.notes[:20] not in notes_txt:
            issues.append(f"Slide {idx}: 備忘稿內容與 PPT_OUTLINE.md 不一致")

        for s_idx, shp in enumerate(slide.shapes):
            x, y = shp.left.inches, shp.top.inches
            w, h = shp.width.inches, shp.height.inches
            if x < -0.02 or y < -0.02 or x + w > sw + 0.05 or y + h > sh + 0.05:
                issues.append(
                    f"Slide {idx} shape#{s_idx} ({shp.name}): 超出投影片邊界 "
                    f"({x:.2f},{y:.2f},{x+w:.2f},{y+h:.2f})"
                )
            if getattr(shp, "has_text_frame", False):
                txt = shp.text_frame.text.strip()
                if txt:
                    est_h, avail_h = estimate_text_height_in(shp)
                    if est_h > avail_h * 1.06:
                        issues.append(
                            f"Slide {idx} shape#{s_idx}: 文字可能溢位 "
                            f"est={est_h:.2f}in > avail={avail_h:.2f}in | {txt[:32]!r}"
                        )

    if issues:
        print("發現版面問題：")
        for it in issues:
            print("  -", it)
        raise SystemExit(1)
    print(f"靜態檢查通過：共 {len(prs.slides)} 頁（16:9），所有邊界、文字框高度與備忘稿均正常。")


def generate() -> None:
    specs = parse_outline(OUTLINE_PATH.read_text(encoding="utf-8"))
    if len(specs) != 17:
        raise RuntimeError(f"預期解析出 17 頁，實際得到 {len(specs)} 頁")

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W_IN)
    prs.slide_height = Inches(SLIDE_H_IN)
    blank_layout = prs.slide_layouts[6]

    builders = {
        2: build_slide_2_map,
        3: build_slide_3_gates,
        4: build_slide_4_alu,
        5: build_slide_5_memory,
        6: build_slide_6_mmio,
        7: build_slide_7_cpu,
        8: build_slide_8_assembler,
        9: build_slide_9_eda_flow,
        10: build_slide_10_seq101,
        11: build_slide_11_vm_basic,
        12: build_slide_12_vm_call,
        13: build_slide_13_compiler_arch,
        14: build_slide_14_codegen,
        15: build_slide_15_os,
        16: build_slide_16_waterfall,
        17: build_slide_17_closing,
    }

    for spec in specs:
        slide = prs.slides.add_slide(blank_layout)
        if spec.num == 1:
            build_slide_1_cover(slide, spec)
        else:
            palette = add_slide_chrome(slide, spec, len(specs))
            builders[spec.num](slide, spec, palette)

        # 寫入備忘稿（Speaker Notes）
        notes_tf = slide.notes_slide.notes_text_frame
        notes_tf.text = spec.notes

    prs.save(str(OUTPUT_PATH))
    print(f"已生成簡報：{OUTPUT_PATH} ({OUTPUT_PATH.stat().st_size / 1024:.1f} KB)")
    verify_presentation(Presentation(str(OUTPUT_PATH)), specs)


if __name__ == "__main__":
    generate()
