from PIL import Image,ImageDraw,ImageFont
import numpy as np, cv2, subprocess, wave, tempfile,sys
from pathlib import Path
from functools import lru_cache
cv2.setNumThreads(3)
W,H=1080,1920
ink='#18171e'; purple='#633bfa'; white='#ffffff'; lime='#dcff75'
@lru_cache(None)
def font(n,b=True):
    for f in (('segoeuiz.ttf','arialbd.ttf','DejaVuSans-Bold.ttf') if b else ('arial.ttf','DejaVuSans.ttf')):
        try:return ImageFont.truetype(f,n)
        except OSError:pass
    raise RuntimeError('Install DejaVu Sans')
def label(d,x,y,s,n,c,b=True):
    d.text((x,y),s,font=font(n,b),anchor='mm',fill=c)
def ease(t,a,b):
    v=max(0,min(1,(t-a)/(b-a)))
    return v*v*(3-2*v)
def box(d,r,k,c):d.rounded_rectangle(r,k,fill=c)
# Tubular trefoil, sorted by camera depth
Y,X=np.mgrid[-75:76,-75:76]/75
Z=np.sqrt(np.maximum(0,1-X*X-Y*Y))
light=np.maximum(0,(-X-Y+Z)/1.732)
rim=(1-Z)**2
shade=np.clip(np.array([49,16,148])+light[:,:,None]*[86,70,120]+
              (light**19)[:,:,None]*[105,135,105]+rim[:,:,None]*[154,143,90]+
              np.exp(-((X+.15*Y-.68)/.085)**2)[:,:,None]*[42,46,22],0,255).astype('uint8')
mask=(Z>0)
def knot(t):
    a=np.linspace(0,2*np.pi,550)
    x,y,z=(np.sin(a)+2*np.sin(2*a))*89,(np.cos(a)-2*np.cos(2*a))*89,-np.sin(3*a)*118
    q=t*1.35+.3
    x,z=x*np.cos(q)+z*np.sin(q),z*np.cos(q)-x*np.sin(q)
    q=.32*t-.35
    x,y=x*np.cos(q)-y*np.sin(q),y*np.cos(q)+x*np.sin(q)
    im=np.full((840,840,3),[223,219,255],dtype=np.uint8)
    for i in np.argsort(z):
        u,v=int(345+x[i]),int(345+y[i])
        cv2.copyTo(shade,mask8,im[v:v+151,u:u+151])
    return Image.fromarray(im)
mask8=mask.astype('uint8')
def place(bg,im,pts):
    w,h=im.size
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),np.float32(pts))
    layer=cv2.warpPerspective(np.asarray(im),M,(W,H))
    bg.paste(Image.fromarray(layer),(0,0),Image.fromarray(layer[:,:,3]))
def frame(t,mode="both",art=None,overlay=False):
    bg=Image.new('RGB',(W,H),'#f5f4ef')
    d=ImageDraw.Draw(bg)
    box(d,(88,126,126,164),10,purple)
    d.polygon([(102,135),(102,155),(117,145)],white)
    label(d,276,144,'REELS EDITOR',31,ink)
    label(d,914,144,'01 / 03',30,ink,False)
    d.line((88,199,992,199),'#c4c2ca',2)
    label(d,539,301+36*(1-ease(t,0,.32)),'Этот ролик',148,ink)
    y=int(463+65*(1-ease(t,.12,.43)))
    label(d,410,y,'смонтировал',97,ink)
    box(d,(774,y-59,986,y+70),32,purple)
    label(d,880,y,'ИИ',96,white)
    if overlay:
        bg=Image.new("RGBA",(W,H))
    if art is None:
        art=knot(t)
    if mode in ("phone","both"):
        draw_phone(bg,t,art)
    if mode in ("timeline","both"):
        draw_timeline(bg,t,art)
    return bg

def draw_phone(bg,t,art):
    phone=Image.new('RGBA',(660,1200))
    p=ImageDraw.Draw(phone)
    box(p,(0,0,659,1199),98,'#090911')
    box(p,(6,6,653,1193),94,'#98979d')
    box(p,(10,10,649,1189),90,ink)
    box(p,(24,24,635,1175),78,'#101016')
    box(p,(229,42,431,89),24,'black')
    p.ellipse((392,55,409,72),fill='#272742')
    label(p,126,127,'●  REC',26,white)
    label(p,537,127,'9 : 16',25,white,False)
    phone.paste(art.resize((600,600)),(30,170))
    label(p,330,824,'00:0%d  /  00:10'%int(t),31,white,False)
    p.polygon([(67,803),(67,845),(101,824)],white)
    box(p,(87,879,573,885),3,'#635e73')
    box(p,(87,879,90+int(48*t),885),3,lime)
    box(p,(222,1133,438,1142),5,white)
    q=ease(t,0,1.12)
    cx=540+44*(1-q)
    cy=1245+50*(1-q)-6*t
    r=-.22+.29*q-.08*ease(t,1.6,3)
    def proj(x,y,z):
        x,z=x*np.cos(r*2)+z*np.sin(r*2),z*np.cos(r*2)-x*np.sin(r*2)
        s=(.93+.16*(1-q)+.026*t)*2400/(2400+z)
        return cx+s*(x*np.cos(r)-y*np.sin(r)),cy+s*(x*np.sin(r)+y*np.cos(r))
    def corners(z):return [proj(x,y,z) for x,y in [(-330,-600),(330,-600),(330,600),(-330,600)]]
    back=phone.copy()
    back.paste('#62616f',(0,0,660,1200),phone.getchannel('A'))
    for z in [36,24,12]:place(bg,back,corners(z))
    place(bg,phone,corners(0))
def draw_timeline(bg,t,art):
    d=ImageDraw.Draw(bg)
    u=ease(t,.58,1.1)
    if u:
        card=Image.new('RGBA',(928,304))
        c=ImageDraw.Draw(card)
        box(c,(0,0,927,303),41,'#292835')
        label(c,130,45,'МОНТАЖ',31,white)
        done=t>=1.8
        label(c,790,45,'ГОТОВО' if done else 'НАРЕЗКА',27,lime if done else white)
        for j in range(13):
            a=art.crop((90+j*8,90,600+j*8,770)).resize((64,98))
            card.paste(a,(42+j*65,84))
        gap=int(20*ease(t,1.76,1.92))
        for x in [309,628]:
            c.rectangle((x-gap//2,82,x+gap//2,185),fill='#292835')
        for j in range(141):
            h=int(5+32*abs(np.sin(j*.47)*np.cos(j*.123)))
            c.line((44+6*j,238-h,44+6*j,238+h),lime,4)
        x=int(58+794*ease(t,1,2.65))
        c.line((x,73,x,284),white,5)
        box(c,(x-10,70,x+10,85),4,white)
        bg.paste(card,(76,int(1360+(1-u)*620)),card)
    if t>1.18:
        k=ease(t,1.18,1.78)
        x,y=int(1120-416*k+64*ease(t,2,2.6)),int(1700-278*k+525*ease(t,2,2.6))
        if 1.8<t<2.1:
            rad=int(90*ease(t,1.8,2.1))
            d.ellipse((x-rad,y-rad,x+rad,y+rad),outline=lime,width=max(1,int(8*(2.1-t)/.3)))
        pts=[(x+i,y+j) for i,j in [(0,0),(20,119),(49,88),(80,140),(102,126),(72,76),(117,68),(0,0)]]
        d.polygon(pts,white)
        d.line(pts,ink,6,joint='curve')

def main():
    import argparse
    from PIL import ImageOps
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    parser.add_argument("--mode",choices=["both","phone","timeline"],default="both")
    parser.add_argument("--image",type=Path)
    parser.add_argument("--overlay",action="store_true",help="Transparent silent MOV")
    args=parser.parse_args()
    dst=args.output.absolute()
    if dst.suffix.lower()!=(".mov" if args.overlay else ".mp4"):
        parser.error("Use .mov for overlay, .mp4 for preview")
    art=None
    if args.image:
        with Image.open(args.image) as img:
            art=ImageOps.fit(ImageOps.exif_transpose(img).convert("RGB"),(840,840))

    if dst.exists():raise FileExistsError(dst)
    with tempfile.TemporaryDirectory() as tmp:
        wav=str(Path(tmp)/'fx.wav')
        t=np.arange(144000)/48000
        a=np.zeros_like(t)
        for start,f in [(.04,164),(.31,328),(.94,492),(1.8,740),(1.91,988)]:
            v=np.maximum(t-start,0)
            a+=.29*np.sin(6.283185*(f*v+1.6*(1-np.exp(-65*v))))*np.exp(-11*v)
        a+=.045*np.random.default_rng(7).normal(size=len(t))*np.exp(-((t-.86)/.126)**2)
        with wave.open(wav,'wb') as w:
            w.setparams((1,2,48000,0,'NONE','NONE'))
            w.writeframes((a*32767).astype('<i2').tobytes())
        cmd=['ffmpeg','-n','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-i',wav,'-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(dst)]
        if args.overlay:
            cmd=cmd[:cmd.index("-i")+2]+["-an","-c:v","qtrle","-pix_fmt","argb",str(dst)]
            cmd[cmd.index("rgb24")]="rgba"
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for i in range(90):proc.stdin.write(frame(i/30,args.mode,art,args.overlay).tobytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError('FFmpeg')
if __name__=='__main__':main()
