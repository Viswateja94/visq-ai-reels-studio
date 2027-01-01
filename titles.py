from fonts import pick
from PIL import Image,ImageFont,ImageDraw,ImageFilter,ImageChops,features
import random

def title(line, sub, w, h, path,face='SreeKrushnadevaraya'):
    if not features.check('raqm'):
        raise RuntimeError('Install Pillow with RAQM text shaping support.')
    size=min(w,h)
    width=int(min(w*.94,size*1.38))//2*2
    height=int(size*.39)//2*2
    x,y=width//2,height//2
    im=Image.new('RGBA',(width,height))
    def glyphs(text,main):
        filename=pick(text,main,face)
        length=int(size*(.123 if main else .045))
        while True:
            font=ImageFont.truetype(filename,length)
            a,b,c,d=font.getbbox(text)
            if c-a<width*.9 and d-b<size*(.16 if main else .066): break
            length-=1
            if length<16: raise ValueError('Shorten title')
        mask=Image.new('L',im.size)
        ImageDraw.Draw(mask).text((x-(c+a)//2,y-(b+d)//2+int(size*(-.034 if main else .102))),text,font=font,fill=255)
        return mask
    mask=glyphs(line,True)
    if sub: mask2=glyphs(sub,False)
    else: mask2=Image.new('L',im.size)
    both=ImageChops.lighter(mask,mask2)
    def layer(color,m):
        im.paste(color,(0,0,width,height),m)
    shadow=ImageChops.offset(both,0,8).filter(ImageFilter.MaxFilter(19)).filter(ImageFilter.GaussianBlur(18))
    layer((10,4,1,210),shadow)
    layer('#321607',ImageChops.offset(both,0,4).filter(ImageFilter.MaxFilter(7)))
    layer('#ffedb4',mask.filter(ImageFilter.MaxFilter(3)))
    gold=Image.new('RGB',im.size)
    draw=ImageDraw.Draw(gold)
    rng=random.Random(25)
    for j in range(height):
        t=(j-y)/size
        value=max(0,min(1,(t+.10)*8))
        color=tuple(round(a*(1-value)+b*value) for a,b in zip((255,239,166),(212,126,41)))
        draw.line((0,j,width,j),fill=color)
    for i in range(width*height//14):
        draw.point((rng.randrange(width),rng.randrange(height)),fill=rng.choice(['#ab6023','#ffea9a']))
    im.paste(gold,(0,0),mask)
    layer('#fff6dc',mask2)
    pen=ImageDraw.Draw(im)
    for k in (-.145,.05):
        z=y+int(size*k)
        for side in (-1,1):
            pen.line((x+side*18,z,x+side*width*.29,z),'#dfac60',2)
        pen.polygon([(x-8,z),(x,z-6),(x+8,z),(x,z+6)],fill='#ffe1a1')
    im.save(path)
