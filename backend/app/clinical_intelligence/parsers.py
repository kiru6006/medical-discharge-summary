"""
Modular Multiformat Document Adapter Architecture (Section 9 & Stages 2-6).
Supports: PDF, DOCX, TXT, RTF, HTML, XLSX, CSV, JSON, JPEG, PNG, TIFF.
Preserves original files and stores preprocessed images separately.
Never fabricates content when files are unreadable or corrupted.
"""

import csv
import io
import json
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional

import fitz  # PyMuPDF
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

try:
    import pytesseract
except ImportError:
    pytesseract = None


@dataclass
class ParsedPage:
    page_number: int
    native_text: str = ""
    ocr_text: str = ""
    ocr_confidence: Optional[float] = None
    tables: List[Dict[str, Any]] = field(default_factory=list)
    charts: List[Dict[str, Any]] = field(default_factory=list)
    original_image_path: Optional[str] = None
    processed_image_path: Optional[str] = None
    has_text: bool = False
    has_tables: bool = False
    has_handwriting: bool = False
    has_images: bool = False
    has_charts: bool = False
    extraction_status: str = "EXTRACTED"


@dataclass
class ParseResult:
    pages: List[ParsedPage] = field(default_factory=list)
    parser_used: str = "unknown"
    text_stage_status: str = "COMPLETED"
    table_stage_status: str = "COMPLETED"
    chart_stage_status: str = "COMPLETED"
    warnings: List[str] = field(default_factory=list)
    error: Optional[str] = None


class _SafeHTMLTextExtractor(HTMLParser):
    """Strips script/style tags and extracts clean visible text + basic tables."""
    def __init__(self):
        super().__init__()
        self._skip_depth = 0
        self.chunks: List[str] = []
        self._in_cell = False
        self._current_row: List[str] = []
        self._current_cell: List[str] = []
        self._current_table: List[List[str]] = []
        self.tables: List[List[List[str]]] = []

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t in {"script", "style", "noscript", "iframe", "object"}:
            self._skip_depth += 1
        elif t == "table":
            self._current_table = []
        elif t == "tr":
            self._current_row = []
        elif t in {"td", "th"}:
            self._in_cell = True
            self._current_cell = []
        elif t in {"p", "br", "div", "li", "h1", "h2", "h3", "h4"}:
            self.chunks.append("\n")

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in {"script", "style", "noscript", "iframe", "object"} and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t in {"td", "th"} and self._in_cell:
            self._in_cell = False
            self._current_row.append("".join(self._current_cell).strip())
        elif t == "tr" and self._current_row:
            self._current_table.append(self._current_row)
            self._current_row = []
        elif t == "table" and self._current_table:
            self.tables.append(self._current_table)
            self._current_table = []

    def handle_data(self, data):
        if self._skip_depth > 0:
            return
        if self._in_cell:
            self._current_cell.append(data)
        text = data.strip()
        if text:
            self.chunks.append(text + " ")


def _detect_handwriting_and_charts(text: str, ocr_conf: Optional[float] = None) -> tuple[bool, List[Dict[str, Any]]]:
    """Detect handwriting cues and chart/graph references without fabricating unreadable values."""
    lowered = (text or "").lower()
    has_handwriting = (
        "handwritten" in lowered
        or "[unclear" in lowered
        or "illegible" in lowered
        or "???" in lowered
        or (ocr_conf is not None and 0.0 < ocr_conf < 0.72)
    )

    charts: List[Dict[str, Any]] = []
    chart_trigger = re.search(
        r"\b(graph|chart|trend\s+plot|ecg\s+strip|waveform|vital\s+signs?\s+chart|intake[\s/-]+output\s+chart)\b",
        lowered,
    )
    if chart_trigger:
        unreadable = bool(
            re.search(r"\b(unclear\s+scale|unreadable|no\s+axis|blurry|unlabeled\s+axis|illegible\s+scale)\b", lowered)
        )
        # Extract axis/unit metadata if explicitly documented
        x_match = re.search(r"x-?axis\s*[:\-]\s*([^\n,;]+)", text, flags=re.IGNORECASE)
        y_match = re.search(r"y-?axis\s*[:\-]\s*([^\n,;]+)", text, flags=re.IGNORECASE)
        trend_match = re.search(r"\b(increasing|decreasing|rising|falling|declining|improving|stable)\b", lowered)
        charts.append({
            "chart_type": chart_trigger.group(1),
            "x_axis": x_match.group(1).strip() if x_match else None,
            "y_axis": y_match.group(1).strip() if y_match else None,
            "direction_of_change": trend_match.group(1) if trend_match else None,
            "value_source": "UNREADABLE_SCALE" if unreadable else "ESTIMATED_FROM_CHART",
            "readable": not unreadable,
            "plotted_observations": [],
            "uncertainty_note": (
                "Chart scale unreadable; exact values intentionally NOT inferred."
                if unreadable
                else "Chart metadata detected; plotted points marked as estimated unless explicitly printed."
            ),
        })
    return has_handwriting, charts


def _preprocess_image(img: Image.Image, processed_out_path: Optional[Path] = None) -> Image.Image:
    """Stage 2 preprocessing: EXIF orientation fix, grayscale, denoise, contrast boost. Original kept intact."""
    oriented = ImageOps.exif_transpose(img)
    gray = ImageOps.grayscale(oriented)
    if min(gray.size) < 1000:
        scale = max(1, int(1200 / max(1, min(gray.size))))
        if scale > 1:
            gray = gray.resize((gray.width * scale, gray.height * scale), Image.Resampling.LANCZOS)
    denoised = gray.filter(ImageFilter.MedianFilter(size=3))
    enhanced = ImageEnhance.Contrast(denoised).enhance(1.8)
    if processed_out_path is not None:
        processed_out_path.parent.mkdir(parents=True, exist_ok=True)
        enhanced.save(processed_out_path)
    return enhanced


def _run_tesseract_ocr(img: Image.Image) -> tuple[str, Optional[float]]:
    if pytesseract is None:
        return "", None
    try:
        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        words = []
        confs = []
        for txt, conf in zip(data.get("text", []), data.get("conf", [])):
            t = (txt or "").strip()
            if t:
                words.append(t)
            try:
                c = float(conf)
                if c >= 0:
                    confs.append(c / 100.0)
            except (TypeError, ValueError):
                pass
        full_text = pytesseract.image_to_string(img).strip()
        avg_conf = round(sum(confs) / len(confs), 3) if confs else None
        return full_text, avg_conf
    except Exception:
        return "", None


def _rows_to_table_dict(rows: List[List[Any]], page_number: int, table_index: int, source: str) -> Optional[Dict[str, Any]]:
    cleaned_rows = []
    for r in rows:
        vals = [str(c).strip() if c is not None else "" for c in r]
        if any(vals):
            cleaned_rows.append(vals)
    if not cleaned_rows:
        return None
    headers = cleaned_rows[0]
    body = cleaned_rows[1:] if len(cleaned_rows) > 1 else []
    return {
        "page_number": page_number,
        "table_index": table_index,
        "source": source,
        "headers": headers,
        "rows": body,
        "raw_rows": cleaned_rows,
    }


def parse_document(file_path: Path, file_type: str, processed_dir: Optional[Path] = None) -> ParseResult:
    """Dispatch document to appropriate modular format adapter."""
    try:
        if file_type == "pdf":
            return _parse_pdf(file_path, processed_dir)
        if file_type in {"jpeg", "png", "tiff"}:
            return _parse_image(file_path, processed_dir)
        if file_type == "docx":
            return _parse_docx(file_path)
        if file_type == "xlsx":
            return _parse_xlsx(file_path)
        if file_type == "csv":
            return _parse_csv(file_path)
        if file_type == "json":
            return _parse_json(file_path)
        if file_type == "html":
            return _parse_html(file_path)
        if file_type == "rtf":
            return _parse_rtf(file_path)
        if file_type == "txt":
            return _parse_txt(file_path)
        return ParseResult(
            parser_used="unsupported",
            text_stage_status="FAILED",
            table_stage_status="SKIPPED",
            chart_stage_status="SKIPPED",
            error=f"No parser adapter registered for file_type='{file_type}'.",
        )
    except Exception as exc:
        return ParseResult(
            parser_used=f"{file_type}_adapter",
            text_stage_status="FAILED",
            table_stage_status="FAILED",
            chart_stage_status="FAILED",
            error=f"Parsing failed: {exc}",
        )


def _parse_pdf(file_path: Path, processed_dir: Optional[Path]) -> ParseResult:
    pages: List[ParsedPage] = []
    warnings: List[str] = []
    table_status = "COMPLETED"
    plumber_tables_by_page: Dict[int, List[Dict[str, Any]]] = {}

    if pdfplumber is not None:
        try:
            with pdfplumber.open(str(file_path)) as pdf:
                for idx, p in enumerate(pdf.pages, start=1):
                    extracted = p.extract_tables() or []
                    t_list = []
                    for t_idx, raw_t in enumerate(extracted):
                        td = _rows_to_table_dict(raw_t, idx, t_idx, "pdfplumber")
                        if td:
                            t_list.append(td)
                    if t_list:
                        plumber_tables_by_page[idx] = t_list
        except Exception as exc:
            table_status = "PARTIAL"
            warnings.append(f"pdfplumber table pass warning: {exc}")

    doc = fitz.open(str(file_path))
    try:
        for idx in range(len(doc)):
            p_num = idx + 1
            page = doc[idx]
            native = (page.get_text("text") or "").strip()
            images = page.get_images()
            ocr_text = ""
            ocr_conf = None
            orig_img_path = None
            proc_img_path = None

            # Scanned PDF page fallback: render + preprocess + OCR while preserving original image separately
            if len(native) < 30:
                pix = page.get_pixmap(dpi=220)
                pil_img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                if processed_dir is not None:
                    processed_dir.mkdir(parents=True, exist_ok=True)
                    o_path = processed_dir / f"{file_path.stem}_p{p_num}_orig.png"
                    p_path = processed_dir / f"{file_path.stem}_p{p_num}_proc.png"
                    pil_img.save(o_path)
                    orig_img_path = str(o_path)
                    proc_img = _preprocess_image(pil_img, p_path)
                    proc_img_path = str(p_path)
                else:
                    proc_img = _preprocess_image(pil_img)
                ocr_text, ocr_conf = _run_tesseract_ocr(proc_img)

            combined = native or ocr_text
            t_list = plumber_tables_by_page.get(p_num, [])
            has_hw, charts = _detect_handwriting_and_charts(combined, ocr_conf)
            pages.append(ParsedPage(
                page_number=p_num,
                native_text=native,
                ocr_text=ocr_text,
                ocr_confidence=ocr_conf,
                tables=t_list,
                charts=charts,
                original_image_path=orig_img_path,
                processed_image_path=proc_img_path,
                has_text=bool(combined),
                has_tables=bool(t_list),
                has_handwriting=has_hw,
                has_images=bool(images) or bool(orig_img_path),
                has_charts=bool(charts),
                extraction_status="EXTRACTED" if combined or t_list else "EXTRACTION_FAILED",
            ))
    finally:
        doc.close()

    return ParseResult(
        pages=pages,
        parser_used="pymupdf+pdfplumber+ocr",
        text_stage_status="COMPLETED" if any(p.has_text for p in pages) else "PARTIAL",
        table_stage_status=table_status,
        chart_stage_status="COMPLETED",
        warnings=warnings,
    )


def _parse_image(file_path: Path, processed_dir: Optional[Path]) -> ParseResult:
    pages: List[ParsedPage] = []
    with Image.open(file_path) as img:
        n_frames = getattr(img, "n_frames", 1)
        for frame_idx in range(n_frames):
            if n_frames > 1:
                img.seek(frame_idx)
            p_num = frame_idx + 1
            proc_path = None
            if processed_dir is not None:
                processed_dir.mkdir(parents=True, exist_ok=True)
                proc_path = processed_dir / f"{file_path.stem}_p{p_num}_proc.png"
            proc_img = _preprocess_image(img.convert("RGB"), proc_path)
            ocr_text, ocr_conf = _run_tesseract_ocr(proc_img)
            has_hw, charts = _detect_handwriting_and_charts(ocr_text, ocr_conf)
            pages.append(ParsedPage(
                page_number=p_num,
                native_text="",
                ocr_text=ocr_text,
                ocr_confidence=ocr_conf,
                charts=charts,
                original_image_path=str(file_path),
                processed_image_path=str(proc_path) if proc_path else None,
                has_text=bool(ocr_text),
                has_tables=False,
                has_handwriting=has_hw,
                has_images=True,
                has_charts=bool(charts),
                extraction_status="EXTRACTED" if ocr_text else "PARTIALLY_EXTRACTED",
            ))
    return ParseResult(
        pages=pages,
        parser_used="pillow+pytesseract",
        text_stage_status="COMPLETED" if any(p.has_text for p in pages) else "PARTIAL",
        table_stage_status="SKIPPED",
        chart_stage_status="COMPLETED",
    )


def _parse_docx(file_path: Path) -> ParseResult:
    """Zero-dependency secure OOXML Word (.docx) parser preserving paragraphs and tables."""
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paragraphs: List[str] = []
    tables: List[Dict[str, Any]] = []
    with zipfile.ZipFile(file_path, "r") as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    body = root.find("w:body", ns)
    if body is not None:
        t_idx = 0
        for child in body:
            tag = child.tag.split("}")[-1]
            if tag == "p":
                texts = [t.text for t in child.findall(".//w:t", ns) if t.text]
                line = "".join(texts).strip()
                if line:
                    paragraphs.append(line)
            elif tag == "tbl":
                rows: List[List[str]] = []
                for tr in child.findall("w:tr", ns):
                    row_cells = []
                    for tc in tr.findall("w:tc", ns):
                        cell_txt = " ".join(
                            "".join(t.text or "" for t in p.findall(".//w:t", ns)).strip()
                            for p in tc.findall("w:p", ns)
                        ).strip()
                        row_cells.append(cell_txt)
                    if any(row_cells):
                        rows.append(row_cells)
                td = _rows_to_table_dict(rows, 1, t_idx, "docx_xml")
                if td:
                    tables.append(td)
                    t_idx += 1
                    paragraphs.append("\n".join(" | ".join(r) for r in rows))
    full_text = "\n".join(paragraphs)
    has_hw, charts = _detect_handwriting_and_charts(full_text)
    page = ParsedPage(
        page_number=1,
        native_text=full_text,
        tables=tables,
        charts=charts,
        has_text=bool(full_text),
        has_tables=bool(tables),
        has_handwriting=has_hw,
        has_charts=bool(charts),
    )
    return ParseResult(pages=[page], parser_used="ooxml_docx_stdlib")


def _parse_xlsx(file_path: Path) -> ParseResult:
    """Zero-dependency secure OOXML Excel (.xlsx) parser preserving sheet tables."""
    ns_main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    pages: List[ParsedPage] = []
    with zipfile.ZipFile(file_path, "r") as zf:
        shared_strings: List[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            s_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in s_root.findall(f"{{{ns_main}}}si"):
                shared_strings.append("".join(t.text or "" for t in si.iter(f"{{{ns_main}}}t")))

        sheet_names = sorted(n for n in zf.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n))
        for idx, s_path in enumerate(sheet_names, start=1):
            root = ET.fromstring(zf.read(s_path))
            rows: List[List[str]] = []
            for row_el in root.findall(f".//{{{ns_main}}}sheetData/{{{ns_main}}}row"):
                row_vals: List[str] = []
                for c in row_el.findall(f"{{{ns_main}}}c"):
                    c_type = c.attrib.get("t")
                    v_el = c.find(f"{{{ns_main}}}v")
                    is_el = c.find(f"{{{ns_main}}}is")
                    val = ""
                    if c_type == "s" and v_el is not None and v_el.text is not None:
                        s_i = int(v_el.text)
                        val = shared_strings[s_i] if 0 <= s_i < len(shared_strings) else ""
                    elif is_el is not None:
                        val = "".join(t.text or "" for t in is_el.iter(f"{{{ns_main}}}t"))
                    elif v_el is not None and v_el.text is not None:
                        val = v_el.text
                    row_vals.append(val.strip())
                if any(row_vals):
                    rows.append(row_vals)
            td = _rows_to_table_dict(rows, idx, 0, "xlsx_xml")
            text_repr = "\n".join(" | ".join(r) for r in rows)
            pages.append(ParsedPage(
                page_number=idx,
                native_text=text_repr,
                tables=[td] if td else [],
                has_text=bool(text_repr),
                has_tables=bool(td),
            ))
    return ParseResult(pages=pages, parser_used="ooxml_xlsx_stdlib")


def _parse_csv(file_path: Path) -> ParseResult:
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    rows = [r for r in csv.reader(io.StringIO(raw)) if any(c.strip() for c in r)]
    td = _rows_to_table_dict(rows, 1, 0, "csv")
    text_repr = "\n".join(" | ".join(r) for r in rows)
    page = ParsedPage(
        page_number=1,
        native_text=text_repr,
        tables=[td] if td else [],
        has_text=bool(text_repr),
        has_tables=bool(td),
    )
    return ParseResult(pages=[page], parser_used="csv_stdlib")


def _parse_json(file_path: Path) -> ParseResult:
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    parsed = json.loads(raw)
    lines: List[str] = []

    def _flatten(obj: Any, prefix: str = ""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                _flatten(v, f"{prefix}{k}: " if not prefix else f"{prefix}.{k}: ")
        elif isinstance(obj, list):
            for item in obj:
                _flatten(item, prefix)
        else:
            lines.append(f"{prefix}{obj}")

    _flatten(parsed)
    text = "\n".join(lines)
    page = ParsedPage(page_number=1, native_text=text, has_text=bool(text))
    return ParseResult(pages=[page], parser_used="json_stdlib")


def _parse_html(file_path: Path) -> ParseResult:
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    parser = _SafeHTMLTextExtractor()
    parser.feed(raw)
    text = re.sub(r"\n{3,}", "\n\n", "".join(parser.chunks)).strip()
    tables = []
    for idx, t in enumerate(parser.tables):
        td = _rows_to_table_dict(t, 1, idx, "html_table")
        if td:
            tables.append(td)
    has_hw, charts = _detect_handwriting_and_charts(text)
    page = ParsedPage(
        page_number=1,
        native_text=text,
        tables=tables,
        charts=charts,
        has_text=bool(text),
        has_tables=bool(tables),
        has_handwriting=has_hw,
        has_charts=bool(charts),
    )
    return ParseResult(pages=[page], parser_used="html_safe_parser")


def _parse_rtf(file_path: Path) -> ParseResult:
    raw = file_path.read_text(encoding="latin-1", errors="replace")
    # Strip RTF control groups & control words safely
    cleaned = re.sub(r"\\par\b", "\n", raw)
    cleaned = re.sub(r"\\line\b", "\n", cleaned)
    cleaned = re.sub(r"\\tab\b", " ", cleaned)
    cleaned = re.sub(r"\{\\\*[^{}]*\}", "", cleaned)
    cleaned = re.sub(r"\\[a-zA-Z]+-?\d* ?", "", cleaned)
    cleaned = cleaned.replace("{", "").replace("}", "")
    text = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    has_hw, charts = _detect_handwriting_and_charts(text)
    page = ParsedPage(
        page_number=1,
        native_text=text,
        charts=charts,
        has_text=bool(text),
        has_handwriting=has_hw,
        has_charts=bool(charts),
    )
    return ParseResult(pages=[page], parser_used="rtf_text_stripper")


def _parse_txt(file_path: Path) -> ParseResult:
    text = file_path.read_text(encoding="utf-8", errors="replace").strip()
    has_hw, charts = _detect_handwriting_and_charts(text)
    page = ParsedPage(
        page_number=1,
        native_text=text,
        charts=charts,
        has_text=bool(text),
        has_handwriting=has_hw,
        has_charts=bool(charts),
    )
    return ParseResult(pages=[page], parser_used="txt_reader")
