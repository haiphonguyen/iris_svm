"""Minimal .docx writer on top of reference/report/Template.docx (read only).

The template supplies the cover page, styles, fonts and page setup. This module adds
heading / caption / TOC styles, numbering for bullet lists, a page-number footer,
and writes paragraphs, tables, images and fields as raw WordprocessingML.
Only the Python standard library is used.

Inline markup inside text strings:
  **bold**   *italic*   `code`   [[TODO: text]] (yellow highlight, for missing content)
"""
import re
import struct
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

FONT = "Times New Roman"
MONO = "Consolas"
W_NS = ('xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas" '
        'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
        'xmlns:o="urn:schemas-microsoft-com:office:office" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
        'xmlns:v="urn:schemas-microsoft-com:vml" '
        'xmlns:wp14="http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        'xmlns:w10="urn:schemas-microsoft-com:office:word" '
        'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" '
        'xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup" '
        'xmlns:wpi="http://schemas.microsoft.com/office/word/2010/wordprocessingInk" '
        'xmlns:wne="http://schemas.microsoft.com/office/word/2006/wordml" '
        'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" '
        'mc:Ignorable="w14 wp14"')

EXTRA_STYLES = """
<w:style w:type="paragraph" w:customStyle="1" w:styleId="BodyText1"><w:name w:val="Report Body"/><w:qFormat/>
 <w:pPr><w:spacing w:before="0" w:after="120" w:line="312" w:lineRule="auto"/><w:ind w:firstLine="425"/><w:jc w:val="both"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}" w:eastAsia="{F}" w:cs="{F}"/><w:sz w:val="26"/><w:szCs w:val="26"/><w:lang w:val="en-US"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="RptHeading1"><w:name w:val="Report Heading 1"/><w:next w:val="BodyText1"/><w:qFormat/>
 <w:pPr><w:keepNext/><w:keepLines/><w:pageBreakBefore/><w:spacing w:before="0" w:after="360"/><w:jc w:val="center"/><w:outlineLvl w:val="0"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}" w:eastAsia="{F}" w:cs="{F}"/><w:b/><w:bCs/><w:sz w:val="32"/><w:szCs w:val="32"/><w:lang w:val="en-US"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="RptHeading2"><w:name w:val="Report Heading 2"/><w:next w:val="BodyText1"/><w:qFormat/>
 <w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="240" w:after="120"/><w:outlineLvl w:val="1"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}" w:eastAsia="{F}" w:cs="{F}"/><w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/><w:lang w:val="en-US"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="RptHeading3"><w:name w:val="Report Heading 3"/><w:next w:val="BodyText1"/><w:qFormat/>
 <w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="180" w:after="100"/><w:outlineLvl w:val="2"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}" w:eastAsia="{F}" w:cs="{F}"/><w:b/><w:bCs/><w:i/><w:iCs/><w:sz w:val="26"/><w:szCs w:val="26"/><w:lang w:val="en-US"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="FrontHeading"><w:name w:val="Front Heading"/><w:next w:val="BodyText1"/><w:qFormat/>
 <w:pPr><w:keepNext/><w:pageBreakBefore/><w:spacing w:before="0" w:after="360"/><w:jc w:val="center"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}" w:eastAsia="{F}" w:cs="{F}"/><w:b/><w:bCs/><w:sz w:val="32"/><w:szCs w:val="32"/><w:lang w:val="en-US"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="RptCaption"><w:name w:val="Report Caption"/><w:next w:val="BodyText1"/><w:qFormat/>
 <w:pPr><w:spacing w:before="60" w:after="240"/><w:jc w:val="center"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}" w:eastAsia="{F}" w:cs="{F}"/><w:i/><w:iCs/><w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="en-US"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="FigurePara"><w:name w:val="Figure Paragraph"/>
 <w:pPr><w:keepNext/><w:spacing w:before="120" w:after="0"/><w:jc w:val="center"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}"/><w:sz w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="TableText"><w:name w:val="Table Text"/>
 <w:pPr><w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}" w:eastAsia="{F}" w:cs="{F}"/><w:sz w:val="20"/><w:szCs w:val="20"/><w:lang w:val="en-US"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="CodeBlock"><w:name w:val="Code Block"/>
 <w:pPr><w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:ind w:left="284"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{M}" w:hAnsi="{M}" w:cs="{M}"/><w:sz w:val="18"/><w:szCs w:val="18"/><w:lang w:val="en-US"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="ListPara1"><w:name w:val="Report List"/>
 <w:pPr><w:spacing w:before="0" w:after="60" w:line="300" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}" w:eastAsia="{F}" w:cs="{F}"/><w:sz w:val="26"/><w:szCs w:val="26"/><w:lang w:val="en-US"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="RefItem"><w:name w:val="Reference Item"/>
 <w:pPr><w:spacing w:before="0" w:after="80" w:line="260" w:lineRule="auto"/><w:ind w:left="567" w:hanging="567"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}" w:eastAsia="{F}" w:cs="{F}"/><w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="en-US"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="TOC1"><w:name w:val="toc 1"/><w:next w:val="BodyText1"/>
 <w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9026"/></w:tabs><w:spacing w:before="120" w:after="40"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}"/><w:b/><w:sz w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="TOC2"><w:name w:val="toc 2"/><w:next w:val="BodyText1"/>
 <w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9026"/></w:tabs><w:spacing w:before="0" w:after="30"/><w:ind w:left="284"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}"/><w:sz w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="TOC3"><w:name w:val="toc 3"/><w:next w:val="BodyText1"/>
 <w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9026"/></w:tabs><w:spacing w:before="0" w:after="20"/><w:ind w:left="567"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}"/><w:sz w:val="22"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="TableofFigures"><w:name w:val="table of figures"/><w:next w:val="BodyText1"/>
 <w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9026"/></w:tabs><w:spacing w:before="0" w:after="40"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}"/><w:sz w:val="22"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="RptFooter"><w:name w:val="Report Footer"/>
 <w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}"/><w:sz w:val="22"/></w:rPr></w:style>
<w:style w:type="table" w:customStyle="1" w:styleId="ReportTable"><w:name w:val="Report Table"/>
 <w:tblPr><w:tblBorders>
  <w:top w:val="single" w:sz="6" w:space="0" w:color="7F7F7F"/><w:left w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>
  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="7F7F7F"/><w:right w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>
  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>
 </w:tblBorders><w:tblCellMar><w:top w:w="30" w:type="dxa"/><w:left w:w="80" w:type="dxa"/><w:bottom w:w="30" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>
""".replace("{F}", FONT).replace("{M}", MONO)

NUMBERING = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:abstractNum w:abstractNumId="1"><w:multiLevelType w:val="hybridMultilevel"/>
 <w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/>
  <w:pPr><w:ind w:left="709" w:hanging="284"/></w:pPr><w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}"/></w:rPr></w:lvl>
 <w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="–"/><w:lvlJc w:val="left"/>
  <w:pPr><w:ind w:left="1134" w:hanging="284"/></w:pPr><w:rPr><w:rFonts w:ascii="{F}" w:hAnsi="{F}"/></w:rPr></w:lvl>
</w:abstractNum>
{DEC}
<w:num w:numId="1"><w:abstractNumId w:val="1"/></w:num>
{NUMS}
</w:numbering>
"""

DEC_ABS = """<w:abstractNum w:abstractNumId="{ID}"><w:multiLevelType w:val="hybridMultilevel"/>
 <w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/><w:lvlJc w:val="left"/>
  <w:pPr><w:ind w:left="709" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>"""


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    w, h = struct.unpack(">II", head[16:24])
    return w, h


def rpr(bold=False, italic=False, code=False, size=None, highlight=False, color=None, sup=False, sub=False):
    parts = []
    if code:
        parts.append('<w:rFonts w:ascii="%s" w:hAnsi="%s" w:cs="%s"/>' % (MONO, MONO, MONO))
    if bold:
        parts.append("<w:b/><w:bCs/>")
    if italic:
        parts.append("<w:i/><w:iCs/>")
    if color:
        parts.append('<w:color w:val="%s"/>' % color)
    if size or code:
        s = size or 22
        parts.append('<w:sz w:val="%d"/><w:szCs w:val="%d"/>' % (s, s))
    if highlight:
        parts.append('<w:highlight w:val="yellow"/>')
    if sup:
        parts.append('<w:vertAlign w:val="superscript"/>')
    if sub:
        parts.append('<w:vertAlign w:val="subscript"/>')
    return "<w:rPr>%s</w:rPr>" % "".join(parts) if parts else ""


def run(text, **kw):
    out = []
    pieces = text.split("\n")
    for i, piece in enumerate(pieces):
        if i:
            out.append("<w:r>%s<w:br/></w:r>" % rpr(**kw))
        if piece:
            out.append('<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rpr(**kw), escape(piece)))
    return "".join(out)


TOKEN = re.compile(r"(\*\*.+?\*\*|\[\[.+?\]\]|`[^`]+`|\*[^*\s][^*]*?\*|\^\{[^}]*\}|_\{[^}]*\})")


def inline(text, base_size=None, bold=False):
    """Text with inline markup -> runs."""
    out = []
    for part in TOKEN.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            out.append(run(part[2:-2], bold=True, size=base_size))
        elif part.startswith("[[") and part.endswith("]]"):
            out.append(run("[" + part[2:-2] + "]", bold=True, highlight=True, size=base_size))
        elif part.startswith("^{") and part.endswith("}"):
            out.append(run(part[2:-1], size=base_size, sup=True))
        elif part.startswith("_{") and part.endswith("}"):
            out.append(run(part[2:-1], size=base_size, sub=True))
        elif part.startswith("`") and part.endswith("`"):
            out.append(run(part[1:-1], code=True, size=(base_size - 2) if base_size else 22, bold=bold))
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            out.append(run(part[1:-1], italic=True, size=base_size, bold=bold))
        else:
            out.append(run(part, size=base_size, bold=bold))
    return "".join(out)


def plain(text):
    """Caption text for the lists of figures and tables: no markup, 2^{12} -> 2^12, x_{0} -> x0."""
    text = re.sub(r"\^\{([^}]*)\}", r"^\1", text)
    text = re.sub(r"_\{([^}]*)\}", r"\1", text)
    return re.sub(r"[*`\[\]]", "", text)


class Doc:
    def __init__(self, template):
        self.template = Path(template)
        self.body = []
        self.media = []            # (name, bytes)
        self.n_fig = 0
        self.n_tab = 0
        self.n_num = 1             # numbering instances (1 = bullets)
        self.dec_nums = []
        self.bookmark = 100
        self.toc_entries = []      # (level, text)
        self.fig_entries = []
        self.tab_entries = []
        self.todo = []             # placeholders, for the notes file
        self.labels = {}           # "T:name" / "F:name" -> number, resolved at save()
        self.section = "front matter"

    # ------------------------------------------------------------ paragraphs
    def raw(self, xml):
        self.body.append(xml)

    def p(self, text, style="BodyText1", align=None, indent_first=True, keep_next=False, size=None, bold=False,
          spacing_after=None):
        ppr = ['<w:pStyle w:val="%s"/>' % style]
        if keep_next:
            ppr.append("<w:keepNext/>")
        if spacing_after is not None:
            ppr.append('<w:spacing w:after="%d"/>' % spacing_after)
        if not indent_first:
            ppr.append('<w:ind w:firstLine="0"/>')
        if align:
            ppr.append('<w:jc w:val="%s"/>' % align)
        for m in re.findall(r"\[\[(.+?)\]\]", text):
            self.note_todo(m)
        self.body.append("<w:p><w:pPr>%s</w:pPr>%s</w:p>" % ("".join(ppr), inline(text, size, bold)))

    def h(self, level, text):
        self.toc_entries.append((level, text))
        self.section = text
        # Chapter headings also carry the page break as direct formatting, so it survives when the
        # content is inserted into another document whose styles take precedence.
        pb = "<w:keepNext/><w:pageBreakBefore/>" if level == 1 else ""
        self.body.append('<w:p><w:pPr><w:pStyle w:val="RptHeading%d"/>%s</w:pPr>%s</w:p>' % (level, pb, run(text)))

    def note_todo(self, text):
        self.todo.append("%s: %s" % (self.section, text))

    def front_heading(self, text):
        self.section = text
        self.body.append('<w:p><w:pPr><w:pStyle w:val="FrontHeading"/><w:keepNext/><w:pageBreakBefore/></w:pPr>%s</w:p>'
                         % run(text))

    def bullets(self, items, level=0, align=None):
        jc = '<w:jc w:val="%s"/>' % align if align else ""
        for it in items:
            if isinstance(it, (list, tuple)):
                self.bullets(it, level + 1, align)
                continue
            for m in re.findall(r"\[\[(.+?)\]\]", it):
                self.note_todo(m)
            self.body.append('<w:p><w:pPr><w:pStyle w:val="ListPara1"/><w:numPr><w:ilvl w:val="%d"/>'
                             '<w:numId w:val="1"/></w:numPr>%s</w:pPr>%s</w:p>' % (level, jc, inline(it)))

    def numbered(self, items):
        self.n_num += 1
        self.dec_nums.append(self.n_num)
        for it in items:
            self.body.append('<w:p><w:pPr><w:pStyle w:val="ListPara1"/><w:numPr><w:ilvl w:val="0"/>'
                             '<w:numId w:val="%d"/></w:numPr></w:pPr>%s</w:p>' % (self.n_num, inline(it)))

    def code(self, lines):
        for ln in lines.split("\n"):
            self.body.append('<w:p><w:pPr><w:pStyle w:val="CodeBlock"/></w:pPr>%s</w:p>'
                             % ('<w:r><w:t xml:space="preserve">%s</w:t></w:r>' % escape(ln) if ln else ""))
        self.body.append('<w:p><w:pPr><w:pStyle w:val="BodyText1"/><w:spacing w:after="0"/></w:pPr></w:p>')

    def equation(self, text):
        """Centered formula; x_{i} gives a subscript, x^{2} a superscript."""
        parts = re.split(r"([_^]\{[^}]*\})", text)
        xml = []
        for part in parts:
            if part.startswith("_{"):
                xml.append(run(part[2:-1], italic=True, sub=True))
            elif part.startswith("^{"):
                xml.append(run(part[2:-1], italic=True, sup=True))
            elif part:
                xml.append(run(part, italic=True))
        self.body.append('<w:p><w:pPr><w:pStyle w:val="BodyText1"/><w:spacing w:before="60" w:after="120"/>'
                         '<w:ind w:firstLine="0"/><w:jc w:val="center"/></w:pPr>%s</w:p>' % "".join(xml))

    def page_break(self):
        self.body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    # ------------------------------------------------------------ fields
    def field_par(self, instr, cached_xml, style="BodyText1"):
        """A paragraph holding one complex field with a cached result."""
        self.body.append(
            '<w:p><w:pPr><w:pStyle w:val="%s"/><w:ind w:firstLine="0"/></w:pPr>'
            '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
            '<w:r><w:instrText xml:space="preserve"> %s </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r>%s'
            '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>' % (style, escape(instr), cached_xml))

    def toc_placeholder(self, kind):
        """Remember where the TOC / list of figures / list of tables goes; filled in at save()."""
        self.body.append("@@%s@@" % kind)

    # ------------------------------------------------------------ captions
    def _caption(self, label, num, text):
        return ('<w:p><w:pPr><w:pStyle w:val="RptCaption"/></w:pPr>%s'
                '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                '<w:r><w:instrText xml:space="preserve"> SEQ %s \\* ARABIC </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r>%s'
                '<w:r><w:fldChar w:fldCharType="end"/></w:r>%s</w:p>'
                % (run(label + " ", italic=True, bold=True), label, run(str(num), italic=True, bold=True),
                   run(". ", italic=True, bold=True) + inline(text)))

    def figure(self, path, caption, width_in=6.0, label=None):
        path = Path(path)
        self.n_fig += 1
        if label:
            self.labels["F:" + label] = self.n_fig
        name = "fig%02d_%s" % (self.n_fig, path.name)
        self.media.append((name, path.read_bytes()))
        rid = "rIdImg%d" % len(self.media)
        pw, ph = png_size(path)
        cx = int(min(width_in, 6.25) * 914400)      # text width of the template: 6.27 in
        cy = int(cx * ph / pw)
        max_h = int(8.2 * 914400)
        if cy > max_h:
            cy = max_h
            cx = int(cy * pw / ph)
        n = len(self.media)
        drawing = (
            '<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
            '<wp:extent cx="%d" cy="%d"/><wp:docPr id="%d" name="Picture %d"/>'
            '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic><pic:nvPicPr><pic:cNvPr id="%d" name="%s"/><pic:cNvPicPr/></pic:nvPicPr>'
            '<pic:blipFill><a:blip r:embed="%s"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
            '</wp:inline></w:drawing></w:r>' % (cx, cy, 1000 + n, n, 1000 + n, escape(name), rid, cx, cy))
        self.body.append('<w:p><w:pPr><w:pStyle w:val="FigurePara"/></w:pPr>%s</w:p>' % drawing)
        self.body.append(self._caption("Figure", self.n_fig, caption))
        self.fig_entries.append("Figure %d. %s" % (self.n_fig, plain(caption)))
        return self.n_fig

    def figure_placeholder(self, what, caption, height_in=2.6, label=None):
        """Empty framed box: a figure the team must add (photo, screenshot...)."""
        self.n_fig += 1
        if label:
            self.labels["F:" + label] = self.n_fig
        self.note_todo("Figure %d: %s" % (self.n_fig, what))
        h = int(height_in * 1440)
        self.body.append(
            '<w:tbl><w:tblPr><w:tblW w:w="7000" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>'
            '<w:top w:val="dashed" w:sz="8" w:space="0" w:color="808080"/><w:left w:val="dashed" w:sz="8" w:space="0" w:color="808080"/>'
            '<w:bottom w:val="dashed" w:sz="8" w:space="0" w:color="808080"/><w:right w:val="dashed" w:sz="8" w:space="0" w:color="808080"/>'
            '</w:tblBorders></w:tblPr><w:tblGrid><w:gridCol w:w="7000"/></w:tblGrid>'
            '<w:tr><w:trPr><w:trHeight w:val="%d" w:hRule="exact"/><w:cantSplit/></w:trPr><w:tc><w:tcPr><w:tcW w:w="7000" w:type="dxa"/>'
            '<w:vAlign w:val="center"/></w:tcPr><w:p><w:pPr><w:pStyle w:val="TableText"/><w:keepNext/><w:jc w:val="center"/></w:pPr>%s</w:p></w:tc></w:tr></w:tbl>'
            % (h, run("[TO BE ADDED: " + what + "]", bold=True, highlight=True)))
        self.body.append(self._caption("Figure", self.n_fig, caption))
        self.fig_entries.append("Figure %d. %s" % (self.n_fig, plain(caption)))
        return self.n_fig

    # ------------------------------------------------------------ tables
    def table(self, rows, widths, caption=None, header=True, font_size=None, align=None, col_align=None, label=None):
        """rows: list of lists of strings (inline markup allowed). widths: relative column widths."""
        total = 9000
        ws = [int(total * w / sum(widths)) for w in widths]
        if caption:
            self.n_tab += 1
            if label:
                self.labels["T:" + label] = self.n_tab
            self.tab_entries.append("Table %d. %s" % (self.n_tab, plain(caption)))
            cap = self._caption("Table", self.n_tab, caption).replace(
                '<w:pStyle w:val="RptCaption"/>', '<w:pStyle w:val="RptCaption"/><w:keepNext/><w:spacing w:before="200" w:after="80"/>')
            self.body.append(cap)
        grid = "".join('<w:gridCol w:w="%d"/>' % w for w in ws)
        out = ['<w:tbl><w:tblPr><w:tblStyle w:val="ReportTable"/><w:tblW w:w="%d" w:type="dxa"/>'
               '<w:jc w:val="center"/><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>%s</w:tblGrid>' % (sum(ws), grid)]
        fs = font_size or 20
        for ri, row in enumerate(rows):
            is_head = header and ri == 0
            trpr = "<w:trPr><w:cantSplit/>%s</w:trPr>" % ("<w:tblHeader/>" if is_head else "")
            cells = []
            for ci, cell in enumerate(row):
                for m in re.findall(r"\[\[(.+?)\]\]", cell):
                    self.note_todo("%s (table row '%s')" % (m, re.sub(r"[*`]", "", row[0])))
                shd = '<w:shd w:val="clear" w:color="auto" w:fill="DCE6F2"/>' if is_head else ""
                jc = ""
                if col_align and col_align[ci]:
                    jc = '<w:jc w:val="%s"/>' % col_align[ci]
                paras = []
                for line in cell.split("\n"):
                    paras.append('<w:p><w:pPr><w:pStyle w:val="TableText"/>%s</w:pPr>%s</w:p>'
                                 % (jc, inline(line, base_size=fs, bold=is_head)))
                cells.append('<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/>%s</w:tcPr>%s</w:tc>'
                             % (ws[ci], shd, "".join(paras)))
            out.append("<w:tr>%s%s</w:tr>" % (trpr, "".join(cells)))
        out.append("</w:tbl>")
        self.body.append("".join(out))
        self.body.append('<w:p><w:pPr><w:pStyle w:val="BodyText1"/><w:spacing w:after="60"/></w:pPr></w:p>')
        return self.n_tab

    # ------------------------------------------------------------ sections
    def section_break(self, fmt="lowerRoman", start=1, footer=True):
        """Ends the current section (the properties describe the section that ends here)."""
        foot = '<w:footerReference w:type="default" r:id="rIdFooter1"/>' if footer else ""
        num = '<w:pgNumType w:fmt="%s" w:start="%d"/>' % (fmt, start) if fmt else ""
        self.body.append('<w:p><w:pPr><w:sectPr>%s<w:pgSz w:w="11906" w:h="16838"/>'
                         '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" '
                         'w:footer="720" w:gutter="0"/>%s<w:cols w:space="720"/></w:sectPr></w:pPr></w:p>' % (foot, num))

    # ------------------------------------------------------------ output
    @staticmethod
    def _entry(text, page):
        return run(text) + ('<w:r><w:tab/></w:r>' + run(page) if page else "")

    def _list_xml(self, entries, pages, style):
        return "".join('<w:p><w:pPr><w:pStyle w:val="%s"/></w:pPr>%s</w:p>'
                       % (style, self._entry(e, pages[i] if pages else "")) for i, e in enumerate(entries))

    def save(self, cover_xml, out_path, final_sect, pages=None):
        """pages: dict with lists 'toc', 'fig', 'tab' of page labels (same order as the entries)."""
        pages = pages or {}
        body = "".join(self.body)
        toc_cached = "".join('<w:p><w:pPr><w:pStyle w:val="TOC%d"/></w:pPr>%s</w:p>'
                             % (lvl, self._entry(t, pages["toc"][i] if pages.get("toc") else ""))
                             for i, (lvl, t) in enumerate(self.toc_entries))
        def fld(instr, cached):
            # a multi-paragraph field: begin in the first paragraph, end in a last empty one
            return ('<w:p><w:pPr><w:pStyle w:val="TOC1"/></w:pPr><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                    '<w:r><w:instrText xml:space="preserve"> %s </w:instrText></w:r>'
                    '<w:r><w:fldChar w:fldCharType="separate"/></w:r></w:p>%s'
                    '<w:p><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>' % (escape(instr), cached))
        body = body.replace("@@TOC@@", fld('TOC \\h \\z \\u \\t "Report Heading 1,1,Report Heading 2,2,Report Heading 3,3"', toc_cached))
        body = body.replace("@@LOF@@", fld('TOC \\h \\z \\c "Figure"',
                                           self._list_xml(self.fig_entries, pages.get("fig"), "TableofFigures")))
        body = body.replace("@@LOT@@", fld('TOC \\h \\z \\c "Table"',
                                           self._list_xml(self.tab_entries, pages.get("tab"), "TableofFigures")))
        def ref(m):
            key = m.group(1)
            if key not in self.labels:
                raise KeyError("unresolved reference {%s}" % key)
            return str(self.labels[key])
        body = re.sub(r"\{([TF]:[a-z0-9_]+)\}", ref, body)
        doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document %s><w:body>%s%s%s</w:body></w:document>'
               % (W_NS, cover_xml, body, final_sect))

        zin = zipfile.ZipFile(self.template)
        files = {i.filename: zin.read(i.filename) for i in zin.infolist() if not i.filename.endswith("/")}
        styles = files["word/styles.xml"].decode("utf-8-sig")
        styles = styles.replace("</w:styles>", EXTRA_STYLES + "</w:styles>")
        files["word/styles.xml"] = styles.encode("utf-8")
        # No w:updateFields: the document opens without any "update fields" prompt. The TOC, list of
        # figures and list of tables carry their page numbers as cached field results (see pages).
        dec = "".join(DEC_ABS.replace("{ID}", str(10 + n)) for n in self.dec_nums)
        nums = "".join('<w:num w:numId="%d"><w:abstractNumId w:val="%d"/></w:num>' % (n, 10 + n) for n in self.dec_nums)
        files["word/numbering.xml"] = NUMBERING.replace("{F}", FONT).replace("{DEC}", dec).replace("{NUMS}", nums).encode("utf-8")
        files["word/footer1.xml"] = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr %s><w:p><w:pPr><w:pStyle w:val="RptFooter"/></w:pPr>'
            '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>'
            '</w:p></w:ftr>' % W_NS).encode("utf-8")
        rels = files["word/_rels/document.xml.rels"].decode("utf-8-sig")
        add = ['<Relationship Id="rIdNumbering1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>',
               '<Relationship Id="rIdFooter1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>']
        for i, (name, data) in enumerate(self.media, 1):
            files["word/media/" + name] = data
            add.append('<Relationship Id="rIdImg%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/%s"/>' % (i, name))
        rels = rels.replace("</Relationships>", "".join(add) + "</Relationships>")
        files["word/_rels/document.xml.rels"] = rels.encode("utf-8")
        ct = files["[Content_Types].xml"].decode("utf-8-sig")
        ct = ct.replace("</Types>",
                        '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
                        '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>')
        files["[Content_Types].xml"] = ct.encode("utf-8")
        files["word/document.xml"] = doc.encode("utf-8")
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
            order = ["[Content_Types].xml", "_rels/.rels"] + [k for k in files if k not in ("[Content_Types].xml", "_rels/.rels")]
            for k in order:
                z.writestr(k, files[k])
        return out_path
