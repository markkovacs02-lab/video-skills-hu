"""PIL overlay renderer for pro-looking captions, badges, logo pills and CTA cards (1080x1920 canvas coordinates)."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FD=os.path.expanduser("~/video-assets/fonts")
F_XB=os.path.join(FD,"Poppins-ExtraBold.ttf"); F_B=os.path.join(FD,"Poppins-Bold.ttf"); F_SB=os.path.join(FD,"Poppins-SemiBold.ttf")
YEL=(255,212,0,255); WHITE=(255,255,255,255); BLACK=(0,0,0,255); NAVY=(11,31,58,255)
def font(path,size): return ImageFont.truetype(path,size)
def _shadow(img, off=(0,6), blur=10, alpha=140):
    sh=Image.new("RGBA",(img.width+60,img.height+60),(0,0,0,0)); a=img.split()[3]
    s=Image.new("RGBA",img.size,(0,0,0,alpha)); s.putalpha(a)
    sh.paste(s,(30+off[0],30+off[1]),s); sh=sh.filter(ImageFilter.GaussianBlur(blur))
    sh.paste(img,(30,30),img); return sh
def pill_text(text, size=60, fill=WHITE, bg=(0,0,0,150), fpath=F_SB, padx=28, pady=14, radius=28, max_w=940, highlight=None, hl_color=YEL, shadow=True):
    """Single line on a rounded pill. highlight = word index to color differently. Returns RGBA image."""
    f=font(fpath,size); words=text.split(" ")
    # measure
    sp=f.getlength(" "); ws=[f.getlength(w) for w in words]; tw=sum(ws)+sp*(len(words)-1)
    if tw>max_w:  # shrink
        size=int(size*max_w/tw); f=font(fpath,size); sp=f.getlength(" "); ws=[f.getlength(w) for w in words]; tw=sum(ws)+sp*(len(words)-1)
    asc,desc=f.getmetrics(); th=asc+desc
    W=int(tw+2*padx); H=int(th+2*pady)
    img=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(img)
    if bg: d.rounded_rectangle((0,0,W-1,H-1),radius=radius,fill=bg)
    x=padx
    for i,w in enumerate(words):
        d.text((x,pady),w,font=f,fill=(hl_color if highlight==i else fill)); x+=ws[i]+sp
    return _shadow(img) if shadow else img
def stack(lines, gap=14):
    """Vertically stack RGBA images, centered."""
    W=max(i.width for i in lines); H=sum(i.height for i in lines)+gap*(len(lines)-1)
    out=Image.new("RGBA",(W,H),(0,0,0,0)); y=0
    for i in lines: out.paste(i,((W-i.width)//2,y),i); y+=i.height+gap
    return out
def logo_pill(logo_path, width=300, pad=16, radius=26, alpha=235):
    lg=Image.open(logo_path).convert("RGBA"); lg=lg.resize((width,int(lg.height*width/lg.width)),Image.LANCZOS)
    W=lg.width+2*pad; H=lg.height+2*pad; img=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(img)
    d.rounded_rectangle((0,0,W-1,H-1),radius=radius,fill=(255,255,255,alpha)); img.paste(lg,(pad,pad),lg)
    return _shadow(img,off=(0,4),blur=8,alpha=90)
def cta_card(lines, logo_path=None, accent=YEL, top=(11,31,58), bottom=(18,53,102)):
    """Full 1080x1920 card: gradient, logo pill, headline, phone pill button, small lines."""
    W,H=1080,1920; img=Image.new("RGBA",(W,H)); d=ImageDraw.Draw(img)
    for y in range(H):
        t=y/H; d.line([(0,y),(W,y)],fill=tuple(int(top[i]+(bottom[i]-top[i])*t) for i in range(3))+(255,))
    y=int(H*0.30)
    if logo_path:
        lp=logo_pill(logo_path,width=420,pad=22,radius=34); img.paste(lp,((W-lp.width)//2,int(H*0.19)),lp); y=int(H*0.19)+lp.height+40
    head=pill_text(lines[0],size=100,fill=WHITE,bg=None,fpath=F_XB,shadow=True); img.paste(head,((W-head.width)//2,y),head); y+=head.height+10
    if len(lines)>1:
        ph=pill_text(lines[1],size=78,fill=BLACK,bg=accent,fpath=F_XB,padx=44,pady=18,radius=44); img.paste(ph,((W-ph.width)//2,y),ph); y+=ph.height+26
    for ln in lines[2:]:
        s=pill_text(ln,size=48,fill=(235,235,235,255),bg=None,fpath=F_SB,shadow=False); img.paste(s,((W-s.width)//2,y),s); y+=s.height+4
    return img
