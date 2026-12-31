"""Draws quotations on the company letterhead as an A4 PDF. Empty fields leave no trace on the page."""
import io
from datetime import date
from functools import lru_cache
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    BaseDocTemplate, CondPageBreak, Frame, KeepTogether, NextPageTemplate, PageTemplate, Paragraph, Spacer, Table, TableStyle,
)

from app.core.config import STATIC_DIR
from app.models.quotation import DOCUMENT_TYPES
from app.services import brand
from app.services.quotation_math import in_words, naira


INK, SOFT, RULE = HexColor("#17130C"), HexColor("#655D50"), HexColor("#DDD5C6")
GOLD, GOLD_DARK, TINT = HexColor("#A6700C"), HexColor("#7B5008"), HexColor("#F8F4EB")
PAGE_W, PAGE_H = A4
MARGIN = 17 * mm
WIDTH = PAGE_W - 2 * MARGIN
TEXT_BLOCKS = (
    ("scope", "Scope of work"), ("timeline", "Timeline"), ("payment_terms", "Payment terms"),
    ("warranty", "Warranty"), ("notes", "Notes"),
)


@lru_cache
def _fonts() -> None:
    for name, file in (("Archivo", "Regular"), ("Archivo-Bold", "Bold"), ("Archivo-Display", "Display")):
        pdfmetrics.registerFont(TTFont(name, str(STATIC_DIR / "fonts" / f"archivo-{file}.ttf")))
    pdfmetrics.registerFontFamily("Archivo", normal="Archivo", bold="Archivo-Bold")


def _style(name: str, size: float, leading: float, color=INK, font: str = "Archivo", **kw) -> ParagraphStyle:
    return ParagraphStyle(name, fontName=font, fontSize=size, leading=leading, textColor=color, **kw)


BODY = _style("body", 9, 13)
SMALL = _style("small", 7.8, 11, SOFT)
LABEL = _style("label", 7.6, 11, SOFT)
STRONG = _style("strong", 9.6, 13, font="Archivo-Bold")
CELL = _style("cell", 8.6, 11.4)
RIGHT = _style("right", 8.6, 11.4, alignment=TA_RIGHT)
HEAD = _style("head", 7.8, 10, white, "Archivo-Bold")
HEAD_R = _style("headr", 7.8, 10, white, "Archivo-Bold", alignment=TA_RIGHT)
SECTION = _style("section", 9, 12, GOLD_DARK, "Archivo-Bold")
SECTION_R = _style("sectionr", 9, 12, GOLD_DARK, "Archivo-Bold", alignment=TA_RIGHT)
H2 = _style("h2", 9.6, 13, GOLD_DARK, "Archivo-Bold", spaceAfter=3)


def _p(text: str, style: ParagraphStyle = BODY) -> Paragraph:
    return Paragraph(escape(text).replace("\r\n", "\n").replace("\n", "<br/>"), style)


def _day(value: str) -> str:
    d = date.fromisoformat(value)
    return f"{d.day} {d:%B %Y}"


class _NumberedCanvas(Canvas):
    """Writes 'Page 2 of 3' once the number of pages is known."""

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self._pages: list[dict] = []

    def showPage(self):
        self._pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        for state in self._pages:
            self.__dict__.update(state)
            self.setFont("Archivo", 7.4)
            self.setFillColor(SOFT)
            self.drawRightString(PAGE_W - MARGIN, 9.5 * mm, f"Page {self._pageNumber} of {len(self._pages)}")
            super().showPage()
        super().save()


class _Letterhead:
    def __init__(self, company: dict, quotation: dict, doc: dict, logo: ImageReader, wide: bool):
        self.company, self.quotation, self.doc, self.logo, self.wide = company, quotation, doc, logo, wide

    def _draw_logo(self, canvas: Canvas, x: float, top: float, height: float) -> float:
        w, h = self.logo.getSize()
        width = min(height * w / h, 62 * mm)
        height = width * h / w
        canvas.drawImage(self.logo, x, top - height, width, height, mask="auto")
        return width

    def _address(self) -> str:
        c = self.company
        place = ", ".join(filter(None, (c["city"], f"{c['state']} State" if c["state"] and c["state"] != "FCT Abuja" else c["state"])))
        return ", ".join(filter(None, (c["street"], place)))

    def first(self, canvas: Canvas, _doc) -> None:
        canvas.saveState()
        c = self.company
        canvas.setFillColor(GOLD)
        canvas.rect(0, PAGE_H - 3.2 * mm, PAGE_W, 3.2 * mm, stroke=0, fill=1)
        top = PAGE_H - 13 * mm
        used = self._draw_logo(canvas, MARGIN, top, 17 * mm)
        x = MARGIN + used + 5 * mm
        if not self.wide:  # a square mark needs the name beside it; a wide logo already contains it
            canvas.setFillColor(INK)
            canvas.setFont("Archivo-Display", 17)
            canvas.drawString(x, top - 7.4 * mm, c["name"])
            canvas.setFillColor(SOFT)
            canvas.setFont("Archivo", 8.4)
            canvas.drawString(x, top - 12.6 * mm, c["tagline"][:64])
        contact = [v for v in (
            " / ".join(filter(None, (c["phone"], c["phone_alt"]))), c["email"], self._address(),
            f"RC {c['registration_number'].removeprefix('RC').strip()}" if c["registration_number"] else "",
            f"TIN {self.quotation['tax_id']}" if self.quotation["tax_id"] else "",
        ) if v]
        canvas.setFillColor(INK)
        y = top - 3.4 * mm
        for line in contact:
            for piece in _wrap(line, 74 * mm, 8.2):
                canvas.setFont("Archivo", 8.2)
                canvas.drawRightString(PAGE_W - MARGIN, y, piece)
                y -= 3.9 * mm
        canvas.setStrokeColor(GOLD)
        canvas.setLineWidth(0.8)
        canvas.line(MARGIN, PAGE_H - 36 * mm, PAGE_W - MARGIN, PAGE_H - 36 * mm)
        self._footer(canvas)
        canvas.restoreState()

    def later(self, canvas: Canvas, _doc) -> None:
        canvas.saveState()
        canvas.setFillColor(GOLD)
        canvas.rect(0, PAGE_H - 3.2 * mm, PAGE_W, 3.2 * mm, stroke=0, fill=1)
        used = self._draw_logo(canvas, MARGIN, PAGE_H - 9 * mm, 8 * mm)
        canvas.setFillColor(INK)
        canvas.setFont("Archivo-Bold", 9)
        canvas.drawString(MARGIN + used + 3 * mm, PAGE_H - 14 * mm, self.company["name"])
        canvas.setFont("Archivo", 8.2)
        canvas.setFillColor(SOFT)
        canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 14 * mm, f"{DOCUMENT_TYPES[self.doc['document_type']]} {self.doc['number']}")
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.6)
        canvas.line(MARGIN, PAGE_H - 20 * mm, PAGE_W - MARGIN, PAGE_H - 20 * mm)
        self._footer(canvas)
        canvas.restoreState()

    def _footer(self, canvas: Canvas) -> None:
        c = self.company
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.6)
        canvas.line(MARGIN, 14 * mm, PAGE_W - MARGIN, 14 * mm)
        canvas.setFont("Archivo", 7.4)
        canvas.setFillColor(SOFT)
        parts = [c["name"], c["phone"], c["email"], f"WhatsApp {c['whatsapp']}" if c["whatsapp"] and c["whatsapp"] != c["phone"] else ""]
        canvas.drawString(MARGIN, 9.5 * mm, "   |   ".join(p for p in parts if p))


def _wrap(text: str, width: float, size: float) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and pdfmetrics.stringWidth(trial, "Archivo", size) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


def _heading(doc: dict) -> list:
    title = Paragraph(DOCUMENT_TYPES[doc["document_type"]], _style("title", 20, 24, font="Archivo-Display"))
    facts = [("Number", doc["number"]), ("Date", _day(doc["issue_date"]))]
    if doc["valid_until"]:
        facts.append(("Valid until", _day(doc["valid_until"])))
    client = [_p("Prepared for", LABEL), _p(doc["client_company"] or doc["client_name"], STRONG)]
    if doc["client_company"]:
        client.append(_p(f"Attention: {doc['client_name']}"))
    client += [_p(doc[k]) for k in ("client_address", "client_phone", "client_email") if doc[k]]
    if doc["project_title"] or doc["project_location"]:
        client += [Spacer(1, 5), _p("Project", LABEL)]
        if doc["project_title"]:
            client.append(_p(doc["project_title"], STRONG))
        if doc["project_location"]:
            client.append(_p(doc["project_location"]))
    fact_table = Table([[_p(k, LABEL), _p(v, STRONG)] for k, v in facts], colWidths=[22 * mm, 46 * mm])
    fact_table.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    layout = Table([[client, fact_table]], colWidths=[WIDTH - 68 * mm, 68 * mm])
    layout.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    parts = [title, Spacer(1, 9), layout, Spacer(1, 13)]
    if doc["introduction"].strip():
        parts += [_p(doc["introduction"].strip()), Spacer(1, 11)]
    return parts


def _items_table(doc: dict) -> Table:
    many = len(doc["sections"]) > 1
    rows = [[_p("No.", HEAD), _p("Description", HEAD), _p("Qty", HEAD_R), _p("Unit", HEAD), _p("Rate", HEAD_R), _p("Amount", HEAD_R)]]
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), INK), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 1), (-1, -1), 0.5, RULE), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    number = 0
    for section in doc["sections"]:
        if section["title"]:
            r = len(rows)
            rows.append([_p(section["title"], SECTION), "", "", "", "", ""])
            style += [("SPAN", (0, r), (-1, r)), ("BACKGROUND", (0, r), (-1, r), TINT), ("NOSPLIT", (0, r), (-1, r + 1))]
        for item in section["items"]:
            number += 1
            text = f"<b>{escape(item['name'])}</b>"
            detail = " | ".join(filter(None, (item["category"], item["description"])))
            if detail:
                text += f'<br/><font size="7.8" color="#655D50">{escape(detail)}</font>'
            rows.append([
                _p(str(number), CELL), Paragraph(text, CELL), _p(f"{_quantity(item['quantity'])}", RIGHT), _p(item["unit"], CELL),
                _p(naira(item["unit_price"]), RIGHT), _p(naira(item["amount"]), RIGHT),
            ])
        if many:
            r = len(rows)
            rows.append([_p(f"Subtotal{': ' + section['title'] if section['title'] else ''}", SECTION_R), "", "", "", "", _p(naira(section["subtotal"]), SECTION_R)])
            style += [("SPAN", (0, r), (4, r)), ("NOSPLIT", (0, r - 1), (-1, r))]
    table = Table(rows, colWidths=[10 * mm, WIDTH - 110 * mm, 16 * mm, 18 * mm, 32 * mm, 34 * mm], repeatRows=1)
    table.setStyle(TableStyle(style))
    return table


def _quantity(value: str) -> str:
    whole, _, fraction = value.partition(".")
    return f"{int(whole):,}" + (f".{fraction}" if fraction else "")


def _totals(doc: dict) -> KeepTogether:
    t = doc["totals"]
    rows = []
    if doc["discount_type"] != "none" and float(t["discount"]):
        label = f"Discount ({doc['discount_value']}%)" if doc["discount_type"] == "percent" else "Discount"
        rows += [("Subtotal", naira(t["subtotal"])), (label, f"-{naira(t['discount'])}")]
    if doc["vat_enabled"]:
        rows += [("Total before VAT" if rows else "Subtotal", naira(t["taxable"])), (f"VAT ({doc['vat_rate']}%)", naira(t["vat"]))]
    data = [[_p(a, CELL), _p(b, RIGHT)] for a, b in rows]
    data.append([
        _p("Grand total", _style("gt", 11, 14, white, "Archivo-Bold")),
        _p(naira(t["total"]), _style("gta", 12, 14, white, "Archivo-Bold", alignment=TA_RIGHT)),
    ])
    table = Table(data, colWidths=[36 * mm, 50 * mm], hAlign="RIGHT")
    table.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -2), 0.5, RULE), ("BACKGROUND", (0, -1), (-1, -1), GOLD_DARK), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, -1), (-1, -1), 7), ("BOTTOMPADDING", (0, -1), (-1, -1), 9),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    words = Table([[_p("Amount in words", LABEL)], [_p(in_words(t["total"]), STRONG)]], colWidths=[WIDTH - 92 * mm])
    words.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    row = Table([[words, table]], colWidths=[WIDTH - 86 * mm, 86 * mm])
    row.setStyle(TableStyle([("VALIGN", (0, 0), (0, 0), "BOTTOM"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    return KeepTogether([Spacer(1, 8), row, Spacer(1, 14)])


def _closing(doc: dict, company: dict, quotation: dict) -> list:
    parts: list = []
    for key, title in TEXT_BLOCKS:
        text = doc[key].strip()
        if text:
            parts += [CondPageBreak(24 * mm), _p(title, H2), _p(text), Spacer(1, 10)]
    if doc["show_bank_details"] and quotation["account_number"]:
        lines = [("Bank", quotation["bank_name"]), ("Account name", quotation["account_name"]), ("Account number", quotation["account_number"])]
        table = Table([[_p(k, LABEL), _p(v, STRONG)] for k, v in lines if v], colWidths=[30 * mm, WIDTH - 30 * mm])
        table.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ]))
        parts.append(KeepTogether([_p("Payment details", H2), table, Spacer(1, 10)]))
    signature = [_p(f"For {company['name']}", STRONG)]
    if quotation["signatory_name"]:
        signature.append(_p(", ".join(filter(None, (quotation["signatory_name"], quotation["signatory_title"])))))
    accepted = [_p("Accepted by client", STRONG), _p("Name, signature and date")]
    rule = Table([[""]], colWidths=[70 * mm], rowHeights=[11 * mm])
    rule.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.7, INK)]))
    table = Table([[rule, "", rule], [signature, "", accepted]], colWidths=[70 * mm, WIDTH - 140 * mm, 70 * mm])
    table.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    parts.append(KeepTogether([Spacer(1, 6), table]))
    return parts


async def build_pdf(doc: dict, settings: dict) -> bytes:
    _fonts()
    company, quotation = settings["company"], settings["quotation"]
    current = await brand.refresh(company)
    letterhead = _Letterhead(company, quotation, doc, ImageReader(current.on_light), current.wide)
    buffer = io.BytesIO()
    template = BaseDocTemplate(
        buffer, pagesize=A4, title=f"{DOCUMENT_TYPES[doc['document_type']]} {doc['number']}", author=company["name"],
        subject=doc["project_title"] or doc["client_name"], creator=company["name"],
    )
    template.addPageTemplates([
        PageTemplate("first", Frame(MARGIN, 18 * mm, WIDTH, PAGE_H - 18 * mm - 41 * mm, 0, 0, 0, 0), onPage=letterhead.first),
        PageTemplate("later", Frame(MARGIN, 18 * mm, WIDTH, PAGE_H - 18 * mm - 26 * mm, 0, 0, 0, 0), onPage=letterhead.later),
    ])
    story = [NextPageTemplate("later"), *_heading(doc), _items_table(doc), _totals(doc), *_closing(doc, company, quotation)]
    template.build(story, canvasmaker=_NumberedCanvas)
    return buffer.getvalue()
