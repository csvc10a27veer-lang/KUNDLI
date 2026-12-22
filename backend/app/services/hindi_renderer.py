"""HarfBuzz/libraqm-shaped Devanagari (Hindi) ReportLab Flowables, Tables, and North-Indian Charts."""

from contextvars import ContextVar
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable

DPI_SCALE = 3.0  # 216 DPI crisp rendering mapped into 72pt/inch PDF units

_DIAMOND_CENTERS: dict[int, tuple[float, float]] = {
    1: (0.50, 0.74),
    2: (0.25, 0.855),
    3: (0.125, 0.74),
    4: (0.26, 0.50),
    5: (0.125, 0.26),
    6: (0.25, 0.145),
    7: (0.50, 0.26),
    8: (0.75, 0.145),
    9: (0.875, 0.26),
    10: (0.74, 0.50),
    11: (0.875, 0.74),
    12: (0.75, 0.855),
}

_FONT_REGISTERED = False
_ACTIVE_INDIC_LANG: ContextVar[str] = ContextVar("active_indic_lang", default="hi")


def set_active_indic_language(language: str):
    """Set the active Indic script code for the current PDF build context."""
    return _ACTIVE_INDIC_LANG.set(language or "hi")


def reset_active_indic_language(token) -> None:
    """Restore previous Indic script code after PDF build completes."""
    _ACTIVE_INDIC_LANG.reset(token)


_LINUX_NOTO_BY_LANG: dict[str, str] = {
    "hi": "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
    "mr": "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
    "sa": "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
    "gu": "/usr/share/fonts/truetype/noto/NotoSansGujarati-Regular.ttf",
    "bn": "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
    "pa": "/usr/share/fonts/truetype/noto/NotoSansGurmukhi-Regular.ttf",
    "or": "/usr/share/fonts/truetype/noto/NotoSansOriya-Regular.ttf",
    "ta": "/usr/share/fonts/truetype/noto/NotoSansTamil-Regular.ttf",
    "te": "/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf",
    "kn": "/usr/share/fonts/truetype/noto/NotoSansKannada-Regular.ttf",
    "ml": "/usr/share/fonts/truetype/noto/NotoSansMalayalam-Regular.ttf",
}


def resolve_indic_font(language: str = "hi") -> tuple[str, int, int] | None:
    """Locate an OpenType/TrueType font supporting the requested Indic script."""
    here = Path(__file__).resolve().parent.parent
    candidates: list[tuple[Path, int, int]] = [
        (here / "assets" / "fonts" / "Nirmala.ttc", 0, 1),
        (Path(r"C:\Windows\Fonts\Nirmala.ttc"), 0, 1),
    ]
    linux_noto = _LINUX_NOTO_BY_LANG.get(language)
    if linux_noto:
        candidates.append((Path(linux_noto), 0, 0))
    candidates.extend([
        (Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"), 0, 0),
        (Path("/usr/share/fonts/truetype/lohit-devanagari/Lohit-Devanagari.ttf"), 0, 0),
    ])
    for path, reg_idx, bold_idx in candidates:
        if path.exists():
            return (str(path), reg_idx, bold_idx)
    return None


def resolve_devanagari_font() -> tuple[str, int, int] | None:
    """Locate an OpenType/TrueType font supporting Devanagari (path, regular_index, bold_index)."""
    return resolve_indic_font("hi")


def ensure_reportlab_hindi_font() -> str | None:
    """Register Unicode Devanagari TTFont once for invisible searchable PDF text layers."""
    global _FONT_REGISTERED
    info = resolve_devanagari_font()
    if not info:
        return None
    if not _FONT_REGISTERED:
        path, reg_idx, _ = info
        try:
            pdfmetrics.registerFont(TTFont("VjspHindi", path, subfontIndex=reg_idx))
            _FONT_REGISTERED = True
        except Exception:
            return None
    return "VjspHindi"


def resolve_latin_font() -> tuple[str, int, int] | None:
    """Locate an OpenType/TrueType font with full Latin, digits, and symbol glyphs (•, °, —)."""
    here = Path(__file__).resolve().parent.parent
    candidates: list[tuple[Path, int, int]] = [
        (here / "assets" / "fonts" / "Nirmala.ttc", 0, 1),
        (Path(r"C:\Windows\Fonts\Nirmala.ttc"), 0, 1),
        (Path("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"), 0, 0),
        (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), 0, 0),
        (Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"), 0, 0),
    ]
    for path, reg_idx, bold_idx in candidates:
        if path.exists():
            return (str(path), reg_idx, bold_idx)
    return None


@lru_cache(maxsize=64)
def _get_pil_font(px_size: int, bold: bool, language: str = "hi") -> ImageFont.FreeTypeFont:
    info = resolve_indic_font(language)
    if not info:
        return ImageFont.load_default()
    path, reg_idx, bold_idx = info
    if bold and reg_idx == bold_idx and path.endswith("-Regular.ttf"):
        bold_candidate = Path(path.replace("-Regular.ttf", "-Bold.ttf"))
        if bold_candidate.exists():
            return ImageFont.truetype(str(bold_candidate), size=px_size, index=0)
    idx = bold_idx if bold else reg_idx
    return ImageFont.truetype(path, size=px_size, index=idx)


@lru_cache(maxsize=64)
def _get_latin_pil_font(px_size: int, bold: bool, language: str = "hi") -> ImageFont.FreeTypeFont:
    # Single multi-script fonts like Nirmala.ttc already cover Latin, bullets, and degree signs cleanly.
    indic_info = resolve_indic_font(language)
    if indic_info and indic_info[0].lower().endswith("nirmala.ttc"):
        return _get_pil_font(px_size, bold, language)

    latin_info = resolve_latin_font()
    if not latin_info:
        return _get_pil_font(px_size, bold, language)
    path, reg_idx, bold_idx = latin_info
    if bold and reg_idx == bold_idx:
        if path.endswith("-Regular.ttf"):
            bold_candidate = Path(path.replace("-Regular.ttf", "-Bold.ttf"))
            if bold_candidate.exists():
                return ImageFont.truetype(str(bold_candidate), size=px_size, index=0)
        elif path.endswith("DejaVuSans.ttf"):
            bold_candidate = Path(path.replace("DejaVuSans.ttf", "DejaVuSans-Bold.ttf"))
            if bold_candidate.exists():
                return ImageFont.truetype(str(bold_candidate), size=px_size, index=0)
    idx = bold_idx if bold else reg_idx
    return ImageFont.truetype(path, size=px_size, index=idx)


def _needs_latin_font(ch: str) -> bool | None:
    """Return True for Latin/symbol chars missing in Noto Indic fonts, False for Indic, None for neutral."""
    cp = ord(ch)
    if 0x0900 <= cp <= 0x0DFF or 0x1CD0 <= cp <= 0x1CFF:
        return False
    if ("A" <= ch <= "Z") or ("a" <= ch <= "z") or (0x00A0 <= cp <= 0x024F) or ch in "•°—–₹·×÷±≈≠≤≥→←↑↓":
        return True
    return None


def _split_font_runs(
    text: str,
    primary_font: ImageFont.FreeTypeFont,
    latin_font: ImageFont.FreeTypeFont,
) -> list[tuple[str, ImageFont.FreeTypeFont]]:
    """Split mixed Indic/Latin strings into script runs so Noto Indic fonts never draw tofu boxes."""
    if not text or primary_font is latin_font:
        return [(text, primary_font)] if text else []

    runs: list[tuple[str, ImageFont.FreeTypeFont]] = []
    cur_chars: list[str] = []
    cur_is_latin = False

    for ch in text:
        cls = _needs_latin_font(ch)
        if cls is None:
            cur_chars.append(ch)
            continue
        if not cur_chars:
            cur_is_latin = cls
            cur_chars.append(ch)
        elif cls == cur_is_latin:
            cur_chars.append(ch)
        else:
            runs.append(("".join(cur_chars), latin_font if cur_is_latin else primary_font))
            cur_chars = [ch]
            cur_is_latin = cls

    if cur_chars:
        runs.append(("".join(cur_chars), latin_font if cur_is_latin else primary_font))
    return runs


def _measure_mixed_text(
    text: str,
    primary_font: ImageFont.FreeTypeFont,
    latin_font: ImageFont.FreeTypeFont,
) -> float:
    return sum(font.getlength(part) for part, font in _split_font_runs(text, primary_font, latin_font))


def _draw_mixed_text(
    draw: ImageDraw.ImageDraw,
    x: float,
    baseline_y: float,
    text: str,
    primary_font: ImageFont.FreeTypeFont,
    latin_font: ImageFont.FreeTypeFont,
    fill: str,
) -> None:
    cur_x = x
    for part, font in _split_font_runs(text, primary_font, latin_font):
        draw.text((cur_x, baseline_y), part, font=font, fill=fill, anchor="ls")
        cur_x += font.getlength(part)


def _wrap_text(
    text: str,
    font: ImageFont.FreeTypeFont,
    max_px: float,
    latin_font: ImageFont.FreeTypeFont | None = None,
) -> list[str]:
    """Word-wrap text (preserving explicit newlines) to fit max_px."""
    lf = latin_font or font
    lines: list[str] = []
    for raw_line in (text or "").split("\n"):
        if not raw_line:
            lines.append("")
            continue
        words = raw_line.split(" ")
        cur = ""
        for w in words:
            cand = f"{cur} {w}".strip() if cur else w
            if _measure_mixed_text(cand, font, lf) <= max_px or not cur:
                cur = cand
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines or [""]


@lru_cache(maxsize=512)
def _render_strip_cached(
    text: str,
    font_size: float,
    bold: bool,
    color_hex: str,
    bg_hex: str | None,
    language: str = "hi",
) -> tuple[bytes, float, float]:
    """Render a compact single-line text image strip (cached for headers/footers/labels)."""
    px = max(12, int(round(font_size * DPI_SCALE)))
    font = _get_pil_font(px, bold, language)
    latin_font = _get_latin_pil_font(px, bold, language)
    w_px = max(8, int(round(_measure_mixed_text(text, font, latin_font) + 8)))
    h_px = max(14, int(round(px * 1.48)))
    if bg_hex:
        img = Image.new("RGB", (w_px, h_px), bg_hex)
    else:
        img = Image.new("RGBA", (w_px, h_px), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    _draw_mixed_text(draw, 2.0, float(int(round(px * 1.04))), text, font, latin_font, color_hex)
    bio = BytesIO()
    img.save(bio, format="PNG")
    return bio.getvalue(), w_px / DPI_SCALE, h_px / DPI_SCALE


def draw_hindi_text_strip(
    c,
    text: str,
    x_pt: float,
    y_baseline_pt: float,
    font_size: float = 9.0,
    bold: bool = False,
    color_hex: str = "#1C1917",
    align: str = "left",
    bg_hex: str | None = None,
    language: str | None = None,
) -> None:
    """Draw single-line Indic text onto a ReportLab canvas at exact coordinates."""
    if not text:
        return
    lang = language or _ACTIVE_INDIC_LANG.get()
    png_bytes, w_pt, h_pt = _render_strip_cached(text, round(font_size, 2), bold, color_hex, bg_hex, lang)
    draw_x = x_pt
    if align == "center":
        draw_x = x_pt - w_pt / 2.0
    elif align == "right":
        draw_x = x_pt - w_pt
    draw_y = y_baseline_pt - h_pt * 0.28

    rl_font = ensure_reportlab_hindi_font()
    if rl_font:
        c.saveState()
        t = c.beginText(draw_x, y_baseline_pt)
        t.setFont(rl_font, font_size)
        t.setTextRenderMode(3)
        t.textOut(text)
        c.drawText(t)
        c.restoreState()

    c.drawImage(
        ImageReader(BytesIO(png_bytes)),
        draw_x,
        draw_y,
        width=w_pt,
        height=h_pt,
        mask="auto" if bg_hex is None else None,
    )


class HindiParagraph(Flowable):
    """Word-wrapped HarfBuzz-shaped Devanagari paragraph Flowable with searchable text layer."""

    def __init__(
        self,
        text: str,
        font_size: float = 9.2,
        bold: bool = False,
        color_hex: str = "#1C1917",
        align: str = "left",
        line_mult: float = 1.42,
        space_before: float = 0.0,
        space_after: float = 3.0,
        bg_hex: str = "#FFFFFF",
        width_pt: float = 180 * mm,
    ):
        super().__init__()
        self.text = text
        self.font_size = font_size
        self.bold = bold
        self.color_hex = color_hex
        self.align = align
        self.line_mult = line_mult
        self.spaceBefore = space_before
        self.spaceAfter = space_after
        self.bg_hex = bg_hex
        self.fixed_width = width_pt
        self._language = _ACTIVE_INDIC_LANG.get()
        self._lines: list[str] = []
        self._line_h_pt = font_size * line_mult
        self._w_pt = width_pt
        self._h_pt = self._line_h_pt

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        w_pt = min(self.fixed_width, availWidth) if availWidth else self.fixed_width
        px = max(12, int(round(self.font_size * DPI_SCALE)))
        font = _get_pil_font(px, self.bold, self._language)
        latin_font = _get_latin_pil_font(px, self.bold, self._language)
        self._lines = _wrap_text(self.text, font, max(40.0, (w_pt - 4) * DPI_SCALE), latin_font)
        self._line_h_pt = self.font_size * self.line_mult
        self._w_pt = w_pt
        self._h_pt = max(self._line_h_pt, len(self._lines) * self._line_h_pt + 2.0)
        return self._w_pt, self._h_pt

    def draw(self) -> None:
        c = self.canv
        px = max(12, int(round(self.font_size * DPI_SCALE)))
        font = _get_pil_font(px, self.bold, self._language)
        latin_font = _get_latin_pil_font(px, self.bold, self._language)
        w_px = max(16, int(round(self._w_pt * DPI_SCALE)))
        line_h_px = self._line_h_pt * DPI_SCALE
        h_px = max(16, int(round(self._h_pt * DPI_SCALE)))

        img = Image.new("RGB", (w_px, h_px), self.bg_hex)
        draw = ImageDraw.Draw(img)
        for idx, line in enumerate(self._lines):
            if not line:
                continue
            lw = _measure_mixed_text(line, font, latin_font)
            if self.align == "center":
                tx = max(0.0, (w_px - lw) / 2.0)
            elif self.align == "right":
                tx = max(0.0, w_px - lw - 4.0)
            else:
                tx = 2.0
            baseline_y = idx * line_h_px + px * 1.02
            _draw_mixed_text(draw, tx, baseline_y, line, font, latin_font, self.color_hex)

        bio = BytesIO()
        img.save(bio, format="PNG")
        bio.seek(0)

        # Invisible Unicode text layer so pypdf/search works on Hindi PDFs
        rl_font = ensure_reportlab_hindi_font()
        if rl_font:
            c.saveState()
            for idx, line in enumerate(self._lines):
                if not line:
                    continue
                t = c.beginText(2, self._h_pt - (idx + 1) * self._line_h_pt + 2)
                t.setFont(rl_font, self.font_size * 0.85)
                t.setTextRenderMode(3)
                t.textOut(line)
                c.drawText(t)
            c.restoreState()

        c.drawImage(ImageReader(bio), 0, 0, width=self._w_pt, height=self._h_pt)


class HindiTable(Flowable):
    """High-DPI HarfBuzz-shaped styled table with page-splitting and header repetition."""

    def __init__(
        self,
        rows: list[list[str]],
        col_widths: list[float],
        primary_hex: str = "#6B211B",
        accent_hex: str = "#FAF4E6",
        border_hex: str = "#D6D3D1",
        font_size: float = 7.4,
        pad_x: float = 4.0,
        pad_y: float = 2.5,
        header_rows: int = 1,
        alt_rows: bool = True,
        bold_col0: bool = False,
        header_cols: set[int] | None = None,
        space_after: float = 4.0,
    ):
        super().__init__()
        self.rows = rows
        self.col_widths = col_widths
        self.primary_hex = primary_hex
        self.accent_hex = accent_hex
        self.border_hex = border_hex
        self.font_size = font_size
        self.pad_x = pad_x
        self.pad_y = pad_y
        self.header_rows = header_rows
        self.alt_rows = alt_rows
        self.bold_col0 = bold_col0
        self.header_cols = header_cols or set()
        self.spaceAfter = space_after
        self._language = _ACTIVE_INDIC_LANG.get()
        self._layout: list[tuple[float, list[list[str]]]] = []
        self._total_w = sum(col_widths)
        self._total_h = 0.0
        self._compute_layout()

    def _compute_layout(self) -> None:
        px = max(10, int(round(self.font_size * DPI_SCALE)))
        reg_font = _get_pil_font(px, False, self._language)
        bold_font = _get_pil_font(px, True, self._language)
        reg_latin = _get_latin_pil_font(px, False, self._language)
        bold_latin = _get_latin_pil_font(px, True, self._language)
        line_h_pt = self.font_size * 1.38
        self._layout = []
        total_h = 0.0
        for r_idx, row in enumerate(self.rows):
            is_hdr = r_idx < self.header_rows
            wrapped_cells: list[list[str]] = []
            max_lines = 1
            for c_idx, cell_val in enumerate(row):
                w_pt = self.col_widths[c_idx]
                use_bold = is_hdr or (self.bold_col0 and c_idx == 0) or (c_idx in self.header_cols)
                f = bold_font if use_bold else reg_font
                lf = bold_latin if use_bold else reg_latin
                max_px = max(14.0, (w_pt - 2 * self.pad_x) * DPI_SCALE)
                wlines = _wrap_text(str(cell_val), f, max_px, lf)
                wrapped_cells.append(wlines)
                if len(wlines) > max_lines:
                    max_lines = len(wlines)
            row_h_pt = max_lines * line_h_pt + 2 * self.pad_y
            self._layout.append((row_h_pt, wrapped_cells))
            total_h += row_h_pt
        self._total_h = max(12.0, total_h)

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        return self._total_w, self._total_h

    def split(self, availWidth: float, availHeight: float) -> list[Flowable]:
        if self._total_h <= availHeight or len(self.rows) <= self.header_rows + 1:
            return []
        hdr_h = sum(self._layout[i][0] for i in range(self.header_rows))
        if hdr_h >= availHeight:
            return []
        cur_h = hdr_h
        split_at = self.header_rows
        for i in range(self.header_rows, len(self.rows)):
            rh = self._layout[i][0]
            if cur_h + rh > availHeight:
                break
            cur_h += rh
            split_at = i + 1
        if split_at <= self.header_rows:
            return []
        top_rows = self.rows[:split_at]
        bot_rows = (self.rows[: self.header_rows] if self.header_rows else []) + self.rows[split_at:]
        return [
            HindiTable(
                top_rows,
                self.col_widths,
                self.primary_hex,
                self.accent_hex,
                self.border_hex,
                self.font_size,
                self.pad_x,
                self.pad_y,
                self.header_rows,
                self.alt_rows,
                self.bold_col0,
                self.header_cols,
                self.spaceAfter,
            ),
            HindiTable(
                bot_rows,
                self.col_widths,
                self.primary_hex,
                self.accent_hex,
                self.border_hex,
                self.font_size,
                self.pad_x,
                self.pad_y,
                self.header_rows,
                self.alt_rows,
                self.bold_col0,
                self.header_cols,
                self.spaceAfter,
            ),
        ]

    def draw(self) -> None:
        c = self.canv
        px = max(10, int(round(self.font_size * DPI_SCALE)))
        reg_font = _get_pil_font(px, False, self._language)
        bold_font = _get_pil_font(px, True, self._language)
        reg_latin = _get_latin_pil_font(px, False, self._language)
        bold_latin = _get_latin_pil_font(px, True, self._language)
        line_h_px = self.font_size * 1.38 * DPI_SCALE

        w_px = max(20, int(round(self._total_w * DPI_SCALE)) + 2)
        h_px = max(20, int(round(self._total_h * DPI_SCALE)) + 2)
        img = Image.new("RGB", (w_px, h_px), "#FFFFFF")
        draw = ImageDraw.Draw(img)

        y_px = 0.0
        for r_idx, (row_h_pt, wrapped_cells) in enumerate(self._layout):
            rh_px = row_h_pt * DPI_SCALE
            is_hdr = r_idx < self.header_rows
            if is_hdr:
                row_bg = "#E7E5E4"
            elif self.alt_rows and ((r_idx - self.header_rows) % 2 == 1):
                row_bg = "#FAF7F0"
            else:
                row_bg = "#FFFFFF"

            x_px = 0.0
            for c_idx, wlines in enumerate(wrapped_cells):
                cw_px = self.col_widths[c_idx] * DPI_SCALE
                cell_bg = "#F5F2EB" if (not is_hdr and c_idx in self.header_cols) else row_bg
                draw.rectangle([x_px, y_px, x_px + cw_px, y_px + rh_px], fill=cell_bg, outline=self.border_hex, width=1)
                use_bold = is_hdr or (self.bold_col0 and c_idx == 0) or (c_idx in self.header_cols)
                f = bold_font if use_bold else reg_font
                lf = bold_latin if use_bold else reg_latin
                txt_color = "#1C1917"
                for li, line in enumerate(wlines):
                    if not line:
                        continue
                    tx = x_px + self.pad_x * DPI_SCALE
                    baseline_y = y_px + self.pad_y * DPI_SCALE + li * line_h_px + px * 0.96
                    _draw_mixed_text(draw, tx, baseline_y, line, f, lf, txt_color)
                x_px += cw_px
            y_px += rh_px

        draw.rectangle([0, 0, w_px - 2, h_px - 2], outline="#78716C", width=2)

        bio = BytesIO()
        img.save(bio, format="PNG")
        bio.seek(0)

        # Searchable invisible Unicode layer
        rl_font = ensure_reportlab_hindi_font()
        if rl_font:
            c.saveState()
            y_pt = self._total_h
            for r_idx, (row_h_pt, wrapped_cells) in enumerate(self._layout):
                x_pt = 0.0
                for c_idx, wlines in enumerate(wrapped_cells):
                    t = c.beginText(x_pt + 2, y_pt - row_h_pt + 3)
                    t.setFont(rl_font, max(5.0, self.font_size * 0.75))
                    t.setTextRenderMode(3)
                    t.textOut(" ".join(wlines))
                    c.drawText(t)
                    x_pt += self.col_widths[c_idx]
                y_pt -= row_h_pt
            c.restoreState()

        c.drawImage(ImageReader(bio), 0, 0, width=self._total_w, height=self._total_h)


class HindiDiamondChart(Flowable):
    """Vector North-Indian Kundli Diamond Chart with crisp HarfBuzz Hindi planet & sign labels."""

    def __init__(
        self,
        title: str,
        asc_sign_num: int,
        house_map_hi: dict[int, list[str]],
        primary_hex: str = "#6B211B",
        accent_hex: str = "#FAF4E6",
        size_pt: float = 195.0,
        ashtak_sarva: list[int] | None = None,
    ):
        super().__init__()
        self.title = title
        self.asc_sign_num = asc_sign_num
        self.house_map_hi = house_map_hi
        self.primary_hex = primary_hex
        self.accent_hex = accent_hex
        self.size_pt = size_pt
        self.ashtak_sarva = ashtak_sarva
        self.title_h = 15.0 if title else 0.0
        self._language = _ACTIVE_INDIC_LANG.get()

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        return self.size_pt, self.size_pt + self.title_h

    def draw(self) -> None:
        c = self.canv
        s = self.size_pt
        pad = 2.0
        bx = pad
        by = pad
        bw = s - 2 * pad
        bh = s - 2 * pad

        primary = colors.HexColor(self.primary_hex)
        accent = colors.HexColor(self.accent_hex)

        c.saveState()
        c.setFillColor(accent)
        c.setStrokeColor(primary)
        c.setLineWidth(1.0)
        c.rect(bx, by, bw, bh, stroke=1, fill=1)

        # North Indian diagonals + inner diamond
        c.setLineWidth(0.75)
        c.line(bx, by, bx + bw, by + bh)
        c.line(bx, by + bh, bx + bw, by)
        c.line(bx + bw / 2, by + bh, bx, by + bh / 2)
        c.line(bx, by + bh / 2, bx + bw / 2, by)
        c.line(bx + bw / 2, by, bx + bw, by + bh / 2)
        c.line(bx + bw, by + bh / 2, bx + bw / 2, by + bh)
        c.restoreState()

        if self.title:
            draw_hindi_text_strip(
                c,
                self.title,
                s / 2.0,
                s + 3.0,
                font_size=8.4 if s >= 150 else 7.2,
                bold=True,
                color_hex=self.primary_hex,
                align="center",
                language=self._language,
            )

        r_fs = 6.5 if s < 175 else 7.2
        p_fs = 6.5 if s < 175 else 7.4
        dy_rashi = 5.0 if s < 175 else 6.5
        dy_row = 9.0 if s < 175 else 11.0
        for house in range(1, 13):
            cx_rel, cy_rel = _DIAMOND_CENTERS[house]
            cx = bx + cx_rel * bw
            cy = by + cy_rel * bh
            sign_num = ((self.asc_sign_num - 1 + house - 1) % 12) + 1
            c.saveState()
            c.setFont("Helvetica-Bold", r_fs)
            c.setFillColor(colors.HexColor("#78716C"))
            c.drawCentredString(cx, cy + dy_rashi, str(sign_num))
            c.restoreState()

            if self.ashtak_sarva is not None:
                c.saveState()
                c.setFont("Helvetica-Bold", max(7.0, 8.2 * (s / 220.0)))
                c.setFillColor(colors.HexColor("#1C1917"))
                c.drawCentredString(cx, cy - 4, str(self.ashtak_sarva[sign_num - 1]))
                c.restoreState()
            else:
                planets = self.house_map_hi.get(house, [])
                if planets:
                    line1 = " ".join(planets[:3])
                    line2 = " ".join(planets[3:6])
                    draw_hindi_text_strip(
                        c,
                        line1,
                        cx,
                        cy - 3,
                        font_size=p_fs,
                        bold=True,
                        color_hex="#1C1917",
                        align="center",
                        bg_hex=self.accent_hex,
                        language=self._language,
                    )
                    if line2:
                        draw_hindi_text_strip(
                            c,
                            line2,
                            cx,
                            cy - dy_row - 2,
                            font_size=p_fs,
                            bold=True,
                            color_hex="#1C1917",
                            align="center",
                            bg_hex=self.accent_hex,
                            language=self._language,
                        )


def draw_hindi_chrome(
    c,
    page_number: int,
    total_pages: int,
    org_settings,
    person_name: str,
    logo_bytes: bytes | None,
    has_cover: bool,
    page_fmt: str = "पृष्ठ {page} / {total}",
    footer_rule: str = "समीक्षक द्वारा अनुमोदित नियम",
    language: str | None = None,
) -> None:
    """Draw Indic cover borders or running page headers & footers with proper HarfBuzz shaping."""
    width, height = A4
    primary = colors.HexColor(org_settings.primary_color)
    secondary = colors.HexColor(org_settings.secondary_color)
    lang = language or _ACTIVE_INDIC_LANG.get()

    c.saveState()
    if has_cover and page_number == 1:
        c.setStrokeColor(primary)
        c.setLineWidth(1.5)
        c.rect(10 * mm, 10 * mm, width - 20 * mm, height - 20 * mm)
        c.setStrokeColor(secondary)
        c.setLineWidth(0.6)
        c.rect(12.5 * mm, 12.5 * mm, width - 25 * mm, height - 25 * mm)
        c.restoreState()
        return

    top_y = height - 13 * mm
    draw_hindi_text_strip(c, person_name, 15 * mm, top_y, font_size=9.2, bold=False, color_hex="#1C1917", align="left", language=lang)
    draw_hindi_text_strip(
        c,
        org_settings.organization_name,
        width - 15 * mm,
        top_y,
        font_size=8.5,
        bold=True,
        color_hex=org_settings.primary_color,
        align="right",
        language=lang,
    )

    c.setStrokeColor(colors.HexColor("#44403C"))
    c.setLineWidth(0.6)
    c.line(15 * mm, top_y - 2.5 * mm, width - 15 * mm, top_y - 2.5 * mm)

    foot_y = 11 * mm
    c.setStrokeColor(colors.HexColor("#D6D3D1"))
    c.setLineWidth(0.5)
    c.line(15 * mm, foot_y + 4.5 * mm, width - 15 * mm, foot_y + 4.5 * mm)

    left_footer = (
        f"{org_settings.organization_name}"
        + (f" ({org_settings.phone})" if org_settings.phone else "")
        + f" — {footer_rule}"
    )
    draw_hindi_text_strip(c, left_footer, 15 * mm, foot_y, font_size=7.4, bold=False, color_hex="#57534E", align="left", language=lang)
    draw_hindi_text_strip(
        c,
        page_fmt.format(page=page_number, total=total_pages),
        width - 15 * mm,
        foot_y,
        font_size=7.4,
        bold=False,
        color_hex="#57534E",
        align="right",
        language=lang,
    )
    c.restoreState()
