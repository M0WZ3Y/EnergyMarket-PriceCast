"""Patch the titles of two slide_assets figures (stand-in for editing make_slide_assets.py, which is not in this sandbox)."""
from PIL import Image, ImageDraw, ImageFont, features
import numpy as np
assert features.check('raqm')
R='/home/claude/rev/'; A=R+'assets/slide_assets/'
BOLD='/root/.fonts/Vazirmatn-Bold.ttf'; REG='/root/.fonts/Vazirmatn-Regular.ttf'
BG=(245,242,236)

def ink_box(a, y0, y1):
    m=(np.abs(a[y0:y1].astype(int)-np.array(BG)).sum(axis=2)>200)
    ys=np.where(m.any(axis=1))[0]; xs=np.where(m.any(axis=0))[0]
    return y0+ys.min(), y0+ys.max(), xs.min(), xs.max()

def ink_color(a, box):
    y0,y1,x0,x1=box; reg=a[y0:y1+1,x0:x1+1].reshape(-1,3).astype(int)
    d=np.abs(reg-np.array(BG)).sum(axis=1); return tuple(int(v) for v in reg[d>=np.percentile(d,95)].mean(axis=0))

def fit_size(font_path, text, target_h):
    for sz in range(20,80):
        f=ImageFont.truetype(font_path, sz, layout_engine=ImageFont.Layout.RAQM)
        b=f.getbbox(text, direction='rtl', language='fa')
        if b[3]-b[1] >= target_h: return sz
    return 40

def redraw(img, box, text, font_path, ref_text_h, color, pad=6):
    y0,y1,x0,x1=box
    d=ImageDraw.Draw(img); d.rectangle((0,y0-pad,img.width,y1+pad),fill=BG)
    f=ImageFont.truetype(font_path, ref_text_h, layout_engine=ImageFont.Layout.RAQM)
    b=f.getbbox(text, direction='rtl', language='fa'); w=b[2]-b[0]
    cy=(y0+y1)/2; x=(img.width-w)/2-b[0]; y=cy-(b[1]+b[3])/2
    d.text((x,y), text, font=f, fill=color, direction='rtl', language='fa')

# --- SHAP figure: new title (subtitle already removed in shap_share_nosub.png)
img=Image.open(A+'shap_share_by_regime.png').convert('RGB'); a=np.array(img)
tb=ink_box(a,30,88); col=ink_color(a,tb)
old_title='در روزهای پرتنش سهم قیمت روز قبل بیشتر است'
sz=fit_size(BOLD, old_title, tb[1]-tb[0]+1)
d=ImageDraw.Draw(img); d.rectangle((0,86,img.width,125),fill=BG)          # old subtitle
redraw(img, tb, 'سهم خانواده‌های ویژگی در روزهای آرام و پرتنش', BOLD, sz, col)
img.save(R+'shap_share_v2.png')

# --- OOD figure: title says «مدل‌های برازشی»; subtitle redrawn (its ZWNJ shaping was broken)
img=Image.open(A+'ood_rescore.png').convert('RGB'); a=np.array(img)
tb=ink_box(a,30,90); sb=ink_box(a,95,135); tcol=ink_color(a,tb); scol=ink_color(a,sb)
tsz=fit_size(BOLD,'اصلاح مقیاس بار خطا را کم نمی‌کند؛ همه مدل‌ها بدتر می‌شوند', tb[1]-tb[0]+1)
ssz=fit_size(REG,'آزمون خارج از توزیع بر ۱۷۳ روز داده ۲۰۲۶؛ مدل‌ها بازآموزی نشده‌اند', sb[1]-sb[0]+1)
redraw(img, tb, 'اصلاح مقیاس بار خطا را کم نمی‌کند؛ همه مدل‌های برازشی بدتر می‌شوند', BOLD, tsz, tcol)
redraw(img, sb, 'آزمون خارج از توزیع بر ۱۷۳ روز داده ۲۰۲۶؛ مدل‌ها بازآموزی نشده‌اند', REG, ssz, scol, pad=3)
img.save(R+'ood_rescore_v2.png')
print('sizes', sz, tsz, ssz)
