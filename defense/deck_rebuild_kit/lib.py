import copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree

INK="13202B"; PAPER="F5F3EE"; CARD="EBE7DF"; MUTED="56616B"; BLUE="2A5D9F"; ORT="9A4F08"; OR="E89A3C"; HL="F4DFC3"; LINE="D8D2C6"; WHITE="FFFFFF"; RED="C0392B"
X0=0.54; X1=12.44; W=X1-X0; TOP=1.78; BOT=6.62
FONT="Vazirmatn"
PD=str.maketrans("0123456789.","۰۱۲۳۴۵۶۷۸۹٫")
def fa(s): return str(s).translate(PD)

def _rgb(h): return RGBColor.from_string(h)

def _strip_style(shape):
    st=shape._element.find(qn('p:style'))
    if st is not None: shape._element.remove(st)

def _font(run, size, color, bold=False, italic=False):
    f=run.font; f.size=Pt(size); f.bold=bold; f.italic=italic; f.color.rgb=_rgb(color); f.name=FONT
    rPr=run._r.get_or_add_rPr()
    for tag in ('a:ea','a:cs'):
        el=rPr.find(qn(tag))
        if el is None:
            el=etree.SubElement(rPr, qn(tag))
        el.set('typeface',FONT)
    rPr.set('lang','fa-IR')

def fill_tf(tf, paras, size=16, color=INK, bold=False, align='r', lsp=1.12, after=0, bullet=False, anchor='t'):
    tf.word_wrap=True
    bp=tf._txBody.find(qn('a:bodyPr'))
    for k in ('lIns','tIns','rIns','bIns'): bp.set(k,'0')
    bp.set('anchor', {'t':'t','m':'ctr','b':'b'}[anchor])
    for c in list(bp): bp.remove(c)
    # clear paragraphs
    txBody=tf._txBody
    for p_ in txBody.findall(qn('a:p'))[1:]: txBody.remove(p_)
    first=True
    for para in paras:
        if isinstance(para, dict):
            opts=para; para=opts['t']
        else: opts={}
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        if first:
            for r in list(p._p): 
                if r.tag!=qn('a:pPr'): p._p.remove(r)
        first=False
        pPr=p._p.get_or_add_pPr()
        pPr.set('rtl','1'); pPr.set('algn', {'r':'r','c':'ctr','l':'l'}[opts.get('align',align)])
        p.line_spacing=opts.get('lsp',lsp)
        if opts.get('after',after): p.space_after=Pt(opts.get('after',after))
        if opts.get('before'): p.space_before=Pt(opts['before'])
        if opts.get('bullet',bullet):
            pPr.set('marL',str(Emu(Inches(0.28)))); pPr.set('indent',str(-Emu(Inches(0.22))))
            bf=etree.SubElement(pPr,qn('a:buFont')); bf.set('typeface','Arial')
            bc=etree.SubElement(pPr,qn('a:buChar')); bc.set('char','•')
        else:
            etree.SubElement(pPr,qn('a:buNone'))
        runs = para if isinstance(para, list) else [para]
        for rr in runs:
            if isinstance(rr, tuple): txt, ro = rr
            else: txt, ro = rr, {}
            r=p.add_run(); r.text=txt
            _font(r, ro.get('size',opts.get('size',size)), ro.get('color',opts.get('color',color)), ro.get('bold',opts.get('bold',bold)))
    return tf

def text(slide, x,y,w,h, paras, **kw):
    tb=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    fill_tf(tb.text_frame, paras if isinstance(paras,list) else [paras], **kw)
    return tb

def rect(slide,x,y,w,h,fill=CARD,rounded=True,line=None):
    s=slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h))
    _strip_style(s)
    if rounded:
        r=min(w,h); s.adjustments[0]=min(0.5, 0.09/r)
    s.fill.solid(); s.fill.fore_color.rgb=_rgb(fill)
    if line: s.line.color.rgb=_rgb(line); s.line.width=Pt(0.75)
    else: s.line.fill.background()
    return s

def band(slide,x,y,w,color):
    """top accent band of the original card style (custGeom copied from the deck)"""
    ew=int(Emu(Inches(w))); eh=int(Emu(Inches(0.2)))
    R=88900; t=38100
    xml=f'''<p:sp xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:nvSpPr><p:cNvPr id="0" name="Card band"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{int(Emu(Inches(x)))}" y="{int(Emu(Inches(y)))}"/><a:ext cx="{ew}" cy="{eh}"/></a:xfrm><a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="l" t="t" r="r" b="b"/><a:pathLst><a:path w="{ew}" h="{eh}"><a:moveTo><a:pt x="0" y="{R}"/></a:moveTo><a:arcTo hR="{R}" wR="{R}" stAng="10800000" swAng="5400000"/><a:lnTo><a:pt x="{ew-R}" y="0"/></a:lnTo><a:arcTo hR="{R}" wR="{R}" stAng="16200000" swAng="5400000"/><a:arcTo hR="{R-t}" wR="{R}" stAng="0" swAng="-5400000"/><a:lnTo><a:pt x="{R}" y="{t}"/></a:lnTo><a:arcTo hR="{R-t}" wR="{R}" stAng="16200000" swAng="-5400000"/><a:close/></a:path></a:pathLst></a:custGeom><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr></p:sp>'''
    el=etree.fromstring(xml)
    tree=slide.shapes._spTree
    ids=[int(e.get('id')) for e in tree.iter(qn('p:cNvPr'))]
    el.find('.//'+qn('p:cNvPr')).set('id',str(max(ids)+1))
    tree.append(el)

def card(slide,x,y,w,h,title=None,lines=(),accent=None,tcolor=None,size=15,tsize=17,fill=CARD,pad=0.16,bullet=False,lsp=1.12,after=3,anchor='t'):
    rect(slide,x,y,w,h,fill)
    if accent: band(slide,x,y,w,accent)
    paras=[]
    if title: paras.append({'t':title,'size':tsize,'bold':True,'color':tcolor or (accent if accent and accent not in (MUTED,) else INK),'after':4})
    for l in lines:
        if isinstance(l,dict): paras.append(l)
        else: paras.append({'t':l,'size':size,'color':INK,'bullet':bullet,'after':after})
    text(slide,x+pad,y+pad+(0.04 if accent else 0),w-2*pad,h-2*pad,paras,lsp=lsp,anchor=anchor)

def rtl_xs(n, w_each, gap, x1=X1):
    return [x1-(i+1)*w_each-i*gap for i in range(n)]

def picture(slide, path, x,y,w,h, frame=False):
    from PIL import Image
    im=Image.open(path); r=im.width/im.height
    if w/h>r: nw=h*r; nh=h
    else: nw=w; nh=w/r
    px=x+(w-nw)/2; py=y+(h-nh)/2
    if frame: rect(slide,px-0.04,py-0.04,nw+0.08,nh+0.08,WHITE,rounded=True,line=LINE)
    return slide.shapes.add_picture(path,Inches(px),Inches(py),Inches(nw),Inches(nh)), (px,py,nw,nh)

def table(slide,x,y,w,rows,fracs,rh=0.42,size=15,hl=(),aligns=None,header=True,bold_first=False):
    nr=len(rows); nc=len(rows[0])
    gs=slide.shapes.add_table(nr,nc,Inches(x),Inches(y),Inches(w),Inches(rh*nr))
    tbl=gs.table
    tblPr=tbl._tbl.tblPr
    tblPr.set('rtl','1'); tblPr.set('firstRow','0'); tblPr.set('bandRow','0')
    sid=tblPr.find(qn('a:tableStyleId'))
    if sid is None: sid=etree.SubElement(tblPr,qn('a:tableStyleId'))
    sid.text='{2D5ABB26-0587-4C30-8999-92F81FD0307C}'
    tot=sum(fracs)
    for j,f in enumerate(fracs): tbl.columns[j].width=Inches(w*f/tot)
    aligns=aligns or (['r']+['c']*(nc-1))
    for i,row in enumerate(rows):
        tbl.rows[i].height=Inches(rh)
        for j,val in enumerate(row):
            c=tbl.cell(i,j)
            c.margin_left=c.margin_right=Inches(0.08); c.margin_top=c.margin_bottom=Inches(0.03)
            c.vertical_anchor=MSO_ANCHOR.MIDDLE
            ishead = header and i==0
            if ishead: c.fill.solid(); c.fill.fore_color.rgb=_rgb(INK)
            elif i in hl: c.fill.solid(); c.fill.fore_color.rgb=_rgb(HL)
            else: c.fill.solid(); c.fill.fore_color.rgb=_rgb(WHITE)
            fill_tf(c.text_frame,[{'t':val,'size':size,'bold':ishead or (bold_first and j==0),'color':PAPER if ishead else INK,'align':aligns[j]}],anchor='m')
            # restore cell anchor (fill_tf sets bodyPr only for text frames)
            tcPr=c._tc.get_or_add_tcPr()
            for side in ('a:lnL','a:lnR','a:lnT','a:lnB'):
                ln=etree.SubElement(tcPr,qn(side)); ln.set('w','9525')
                sf=etree.SubElement(ln,qn('a:solidFill')); clr=etree.SubElement(sf,qn('a:srgbClr')); clr.set('val',LINE)
            # lnX must precede fill in schema: move fills after borders
            for fe in tcPr.findall(qn('a:solidFill')):
                tcPr.remove(fe); tcPr.append(fe)
    return gs

def notes(slide, s):
    slide.notes_slide.notes_text_frame.text=s

class Builder:
    def __init__(self, prs, layout):
        self.prs=prs; self.layout=layout; self.slides=[]
    def new(self, eyebrow, title, page=0, posthoc=False):
        page=len(self.slides)+2+(1 if eyebrow.startswith('پیوست') else 0)
        s=self.prs.slides.add_slide(self.layout)
        from pptx.enum.shapes import PP_PLACEHOLDER
        for ph in list(s.placeholders):
            if ph.placeholder_format.type not in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE):
                ph._element.getparent().remove(ph._element)
        bg=s.background.fill; bg.solid(); bg.fore_color.rgb=_rgb(PAPER)
        text(s,X0,0.70,W,0.3,[{'t':eyebrow,'size':12,'bold':True,'color':ORT}])
        t=s.shapes.title
        t.left,t.top,t.width,t.height=Inches(X0),Inches(1.0),Inches(W),Inches(0.62)
        fill_tf(t.text_frame,[{'t':title,'size':24,'bold':True,'color':INK}],lsp=1.05,anchor='t')
        # footer
        text(s,X0,6.86,0.7,0.28,[{'t':fa(page),'size':12,'color':MUTED,'align':'l'}])
        text(s,6.0,6.86,X1-6.0,0.28,[{'t':'پیش‌بینی قیمت روزانه و ساعتی انرژی الکتریکی — دفاع کارشناسی ارشد','size':12,'color':MUTED}])
        self.slides.append(s)
        return s
