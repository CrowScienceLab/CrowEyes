"""Immutable annotations in source pixels. Only the affected patch is composited."""
from functools import lru_cache
import math
import os
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageOps, ImageFilter

SHAPES = ('화살표','양방향 화살표','직선','사각형','둥근 사각형','타원','삼각형',
          '오각형','육각형','마름모','별','말풍선','펜','꺾은선','지우개')
INK = ('펜','형광펜','지우개','꺾은선','모자이크 펜','흐림 펜')
LINES = ('직선','화살표','양방향 화살표')
FONTS = {'맑은 고딕':'malgun.ttf','굴림':'gulim.ttc','바탕':'batang.ttc',
         'Arial':'arial.ttf','Segoe UI':'segoeui.ttf','Consolas':'consola.ttf',
         'Times New Roman':'times.ttf'}
EFFECTS = ('굵게','기울임','밑줄','외곽선','그림자')


class Mark(NamedTuple):
    kind: str
    box: tuple
    color: str
    text: str = ''
    points: tuple = ()  # Fractions of the unrotated local box
    width: int = 4
    filled: bool = False
    font: str = '맑은 고딕'
    size: int = 36
    effects: tuple = ()
    angle: float = 0
    mirror: bool = False
    flip: bool = False
    opacity: int = 100
    basis: tuple = ()

    def scaled(self, target):
        if not self.basis or self.basis == target:
            return self
        sx, sy = (a/b for a,b in zip(target,self.basis))
        return self._replace(box=tuple(v*s for v,s in zip(self.box,(sx,sy,sx,sy))),
                             width=max(1,round(self.width*sx)),basis=target)


@lru_cache(maxsize=24)
def _font(name, size):
    root = Path(os.environ.get('WINDIR','C:/Windows')) / 'Fonts'
    for filename in (FONTS[name], 'malgun.ttf', 'arial.ttf'):
        try:
            return ImageFont.truetype(str(root / filename),size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def _bounded(w,h):
    if max(w,h)>32768 or w*h>40_000_000:
        raise ValueError('객체가 너무 큽니다. 크기나 글자 수를 줄여 주세요.')


def lettering(op):
    if not op.text.strip() or len(op.text)>512 or not 4<=op.size<=512:
        raise ValueError('글자는 1~512자, 글자 크기는 4~512px로 입력하세요.')
    font = _font(op.font,op.size)
    bold = max(1,op.size//35) if '굵게' in op.effects else 0
    border = max(1,op.size//22) if '외곽선' in op.effects else 0
    shift = max(1,op.size//14) if '그림자' in op.effects else 0
    pad = bold+border+2
    l,t,r,b = font.getbbox(op.text)
    w,h = r-l+pad*2+shift,b-t+pad*2+shift+max(2,op.size//10)
    skew = round(h*.23) if '기울임' in op.effects else 0
    _bounded(w+skew,h)
    layer = Image.new('RGBA',(w+skew,h))
    draw = ImageDraw.Draw(layer)
    pos = pad-l,pad-t
    if shift:
        draw.text((pos[0]+shift,pos[1]+shift),op.text,font=font,fill='#000000a0',stroke_width=bold+border)
    def linear(channel):
        c = channel/255
        return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    red,green,blue = map(linear,ImageColor.getrgb(op.color)[:3])
    edge = 'white' if .2126*red+.7152*green+.0722*blue<.179 else 'black'
    draw.text(pos,op.text,font=font,fill=op.color,stroke_width=bold+border,
              stroke_fill=edge if border else op.color)
    if bold and border:
        draw.text(pos,op.text,font=font,fill=op.color,stroke_width=bold)
    if '밑줄' in op.effects:
        y = b-t+pad+border+1
        draw.line((pad,y,w-pad,y),fill=op.color,width=max(1,op.size//18))
    if skew:
        layer = layer.transform(layer.size,Image.Transform.AFFINE,(1,skew/h,-skew,0,1,0),Image.Resampling.BICUBIC)
    return layer


def _polygon(kind,w,h):
    if kind=='말풍선':
        return [(0,0),(w,0),(w,h*.73),(w*.45,h*.73),(w*.22,h),(w*.26,h*.73),(0,h*.73)]
    n = {'삼각형':3,'마름모':4,'오각형':5,'육각형':6,'별':10}[kind]
    pts = []
    for i in range(n):
        a = math.tau*i/n
        radius = .44 if kind=='별' and i%2 else 1
        pts.append((math.sin(a)*radius,-math.cos(a)*radius))
    xs,ys = zip(*pts)
    return [((x-min(xs))*w/(max(xs)-min(xs)),(y-min(ys))*h/(max(ys)-min(ys))) for x,y in pts]


def patch(op):
    x,y,right,bottom = op.box
    w,h = max(1,round(right-x)),max(1,round(bottom-y))
    k,c,s = op.kind,op.color,op.width
    if not 1<=s<=2048:
        raise ValueError('선 굵기를 줄여 주세요.')
    pad = s//2+1 if k in INK+LINES else 0
    if k in LINES[1:]:
        pad = s*3
    size = w+2*pad,h+2*pad
    _bounded(*size)
    if op.angle%90:
        _bounded(math.ceil(math.hypot(*size))+2,math.ceil(math.hypot(*size))+2)
    if k=='텍스트':
        layer = lettering(op).resize(size,Image.Resampling.LANCZOS)
    else:
        layer = Image.new('RGBA',size)
        d = ImageDraw.Draw(layer)
        box = (0,0,w-1,h-1)
        fill = c if op.filled else None
        if k in INK+LINES:
            pts = [(pad+a*w,pad+b*h) for a,b in (op.points or ((0,0),(1,1)))]
            d.line(pts,fill=c,width=s,joint='curve')
            if k in INK:
                for p in (pts[0],pts[-1]):
                    d.circle(p,(s-1)/2,fill=c)
            if k in LINES[1:]:
                for (u,v),(a,b) in ([pts,pts[::-1]] if k=='양방향 화살표' else [pts]):
                    angle = math.atan2(b-v,a-u)
                    length = min(5*s,math.hypot(a-u,b-v)*.48)
                    d.polygon([(a,b)]+[(a-length*math.cos(angle+i),b-length*math.sin(angle+i))
                                      for i in (-.48,.48)],fill=c)
        elif k in ('타원','사각형','둥근 사각형'):
            stroke = min(s,max(1,min(w,h)//2))
            if k=='둥근 사각형':
                d.rounded_rectangle(box,radius=min(w,h)//5,fill=fill,outline=c,width=stroke)
            else:
                (d.ellipse if k=='타원' else d.rectangle)(box,fill=fill,outline=c,width=stroke)
        else:
            pts = _polygon(k,w-1,h-1)
            if fill:
                d.polygon(pts,fill=c)
            d.line(pts+[pts[0]],fill=c,width=s,joint='curve')
    if op.mirror:
        layer = ImageOps.mirror(layer)
    if op.flip:
        layer = ImageOps.flip(layer)
    if op.angle:
        layer = layer.rotate(-op.angle,expand=True,resample=Image.Resampling.BICUBIC)
    if op.opacity!=100:
        layer.putalpha(layer.getchannel('A').point(lambda a:a*op.opacity/100))
    return layer,(round((x+right-layer.width)/2),round((y+bottom-layer.height)/2))


def _filter(crop,kind,width):
    if kind.startswith('흐림'):
        return crop.filter(ImageFilter.GaussianBlur(width))
    step = max(2,width)
    return crop.resize((max(1,crop.width//step),max(1,crop.height//step)),
                       Image.Resampling.BILINEAR).resize(crop.size,Image.Resampling.NEAREST)


def render(image, operations):
    result = image.convert('RGBA')
    for item in operations:
        op = item.scaled(image.size) if isinstance(item,Mark) else Mark(*item)
        if op.kind in ('지우개','모자이크 펜','흐림 펜'):
            brush,(x,y) = patch(op._replace(opacity=100,color='#ffffff'))
            r,b = min(result.width,x+brush.width),min(result.height,y+brush.height)
            left,top = max(0,x),max(0,y)
            if r<=left or b<=top:
                continue
            mask = brush.getchannel('A').crop((left-x,top-y,r-x,b-y))
            box = (left,top,r,b)
            if op.kind=='지우개':
                pixels = image.crop(box).convert('RGBA')
            else:
                pixels = _filter(result.crop(box),op.kind,max(2,op.width//3))
            result.paste(pixels,(left,top),mask)
        elif op.kind in ('모자이크','흐림'):
            x,y,r,b = map(round,op.box)
            x,y,r,b = max(0,x),max(0,y),min(result.width,r),min(result.height,b)
            if r<=x or b<=y:
                continue
            crop = _filter(result.crop((x,y,r,b)),op.kind,op.width)
            result.paste(crop,(x,y))
        else:
            layer,origin = patch(op)
            result.alpha_composite(layer,origin)
    return result
