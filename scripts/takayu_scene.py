"""Independent, bounded SVG geometry for reviewed Takayu mechanism studies.

The geometry, glyph paths and normalized timelines below are Motion Lab's own
CC0 illustrations. No upstream renderers, artwork, fonts or recipes are used.
"""
import hashlib
import math
import xml.etree.ElementTree as ET

C='#52dce9'
W='#e5eff2'
D='#23434d'
B='#091216'
GLYPHS={
 'A':'M0 28L10 0L20 28M4 18H16','B':'M0 28V0H12Q25 0 17 13Q27 28 12 28Z',
 'C':'M20 2H5L0 7V22L5 28H20','D':'M0 0H10Q22 0 22 14T10 28H0Z',
 'E':'M20 0H0V28H20M0 14H15','F':'M0 28V0H20M0 13H16',
 'G':'M20 2H5L0 7V22L5 28H20V15H12','H':'M0 0V28M20 0V28M0 14H20',
 'I':'M2 0H18M10 0V28M2 28H18','J':'M2 0H20V22Q20 28 12 28H5L0 23',
 'K':'M0 0V28M20 0L0 15L20 28','L':'M0 0V28H20',
 'M':'M0 28V0L10 12L20 0V28','N':'M0 28V0L20 28V0',
 'O':'M5 0H15Q20 0 20 5V23Q20 28 15 28H5Q0 28 0 23V5Q0 0 5 0Z',
 'P':'M0 28V0H12Q27 0 18 14H0','Q':'M5 0H15Q20 0 20 5V23Q20 28 15 28H5Q0 28 0 23V5Q0 0 5 0ZM12 20L23 31',
 'R':'M0 28V0H12Q27 0 18 14H0M12 14L20 28','S':'M20 0H5Q0 0 0 7Q0 14 10 14Q20 14 20 21Q20 28 15 28H0',
 'T':'M0 0H20M10 0V28','U':'M0 0V20Q0 28 10 28Q20 28 20 20V0',
 'V':'M0 0L10 28L20 0','W':'M0 0L4 28L10 15L16 28L20 0',
 'X':'M0 0L20 28M20 0L0 28','Y':'M0 0L10 14L20 0M10 14V28','Z':'M0 0H20L0 28H20',
 '0':'M2 0H18V28H2ZM2 0L18 28','1':'M6 5L12 0V28M6 28H18',
 '2':'M2 0H18V14H2V28H18','3':'M2 0H18V28H2M2 14H18',
 '4':'M2 0V14H18M18 0V28','5':'M18 0H2V14H18V28H2',
 '6':'M18 0H2V28H18V14H2','7':'M2 0H18L8 28',
 '8':'M2 0H18V28H2ZM2 14H18','9':'M18 14H2V0H18V28H2',
 '%':'M0 28L20 0M2 0H8V8H2ZM12 20H18V28H12Z',
 '+':'M10 4V24M0 14H20','-':'M0 14H20','=':'M0 9H20M0 19H20',
 '.':'M9 26H11V28H9Z',':':'M9 7H11V9H9ZM9 21H11V23H9Z',
 '?':'M0 4Q10 -5 20 4V10L10 16V20M10 26V28','!':'M10 0V19M10 25V28',
 '/':'M0 28L20 0','_':'M0 28H20',' ':'',
}

def number(value):
    if isinstance(value,(int,float)):
        if not math.isfinite(value):
            raise ValueError('Non-finite illustration coordinate')
        return f'{value:.4f}'.rstrip('0').rstrip('.') if value != int(value) else str(int(value))
    return str(value)

class Scene:
    def __init__(self,title,duration=3.6):
        if not .2 <= duration <= 30:
            raise ValueError('Invalid normalized illustration duration')
        self.duration=duration
        self.root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':'0 0 320 200','width':'320','height':'200'})
        ET.SubElement(self.root,'title').text='Motion Lab independent mechanism: '+title
        self.defs=ET.SubElement(self.root,'defs')
        self.body=ET.SubElement(self.root,'g')
        self._ids=hashlib.sha256(title.encode()).hexdigest()[:10]
        self._counter=0
        self.rect(0,0,320,200,B,rx=0)

    def el(self,tag,parent=None,**attrs):
        return ET.SubElement(self.body if parent is None else parent,tag,{k.replace('_','-'):number(v) for k,v in attrs.items() if v is not None})

    def group(self,parent=None,**attrs):
        return self.el('g',parent,**attrs)

    def rect(self,x,y,width,height,fill=D,parent=None,**attrs):
        attrs.setdefault('rx',5)
        return self.el('rect',parent,x=x,y=y,width=width,height=height,fill=fill,**attrs)

    def circle(self,cx,cy,r=7,fill=C,parent=None,**attrs):
        return self.el('circle',parent,cx=cx,cy=cy,r=r,fill=fill,**attrs)

    def ellipse(self,cx,cy,rx,ry,fill=C,parent=None,**attrs):
        return self.el('ellipse',parent,cx=cx,cy=cy,rx=rx,ry=ry,fill=fill,**attrs)

    def path(self,d,stroke=C,width=3,parent=None,**attrs):
        attrs.setdefault('fill','none')
        attrs.setdefault('stroke_linecap','round')
        attrs.setdefault('stroke_linejoin','round')
        return self.el('path',parent,d=d,stroke=stroke,stroke_width=width,**attrs)

    def line(self,x1,y1,x2,y2,stroke=D,width=2,parent=None,**attrs):
        return self.el('line',parent,x1=x1,y1=y1,x2=x2,y2=y2,stroke=stroke,stroke_width=width,**attrs)

    def polygon(self,points,fill=C,parent=None,**attrs):
        return self.el('polygon',parent,points=points,fill=fill,**attrs)

    def word(self,value='MOTION',x=58,y=80,scale=1,spacing=31,parent=None,color=W,width=3):
        outer=self.group(parent,transform=f'translate({number(x)} {number(y)}) scale({number(scale)})')
        letters=[]
        for i,char in enumerate(str(value).upper()):
            g=self.group(outer,transform=f'translate({number(i*spacing)} 0)')
            inner=self.group(g)
            if char not in GLYPHS:
                raise ValueError('Unknown independent path glyph')
            if GLYPHS[char]:
                self.path(GLYPHS[char],color,width,inner)
            letters.append(inner)
        return outer,letters

    def anim(self,node,attribute,values,times=None,duration=None,begin=0,discrete=False,easing=None):
        if len(values)<2 or len(values)>181:
            raise ValueError('Invalid illustration keyframe count')
        attrs={'attributeName':attribute,'values':';'.join(number(v) for v in values),
               'dur':number(self.duration if duration is None else duration)+'s','repeatCount':'indefinite'}
        if times is not None:
            if len(times)!=len(values) or times[0]!=0 or times[-1]!=1 or any(a>b for a,b in zip(times,times[1:])):
                raise ValueError('Invalid normalized illustration timeline')
            attrs['keyTimes']=';'.join(number(t) for t in times)
        if begin:
            attrs['begin']=number(begin)+'s'
        if discrete:
            attrs['calcMode']='discrete'
        elif easing is not None:
            attrs['calcMode']='spline'
            attrs['keySplines']=';'.join(' '.join(number(v) for v in easing) for _ in range(len(values)-1))
        return self.el('animate',node,**attrs)

    def move(self,node,values,kind='translate',times=None,**kwargs):
        animation=self.anim(node,'transform',values,times,**kwargs)
        animation.tag='animateTransform'
        animation.set('type',kind)
        return animation

    def sample(self,node,attribute,function,count=49,**kwargs):
        return self.anim(node,attribute,[function(i/(count-1)) for i in range(count)],times=[i/(count-1) for i in range(count)],**kwargs)

    def clip(self,tag='rect',**attrs):
        self._counter+=1
        identifier=f'ml-{self._ids}-{self._counter}'
        clip=self.el('clipPath',self.defs,id=identifier)
        shape=self.el(tag,clip,**attrs)
        return identifier,shape

    def check(self,x=132,y=80,parent=None,color=C):
        return self.path(f'M{x} {y+18}L{x+17} {y+35}L{x+48} {y}',color,5,parent)

    def pointer(self,x=80,y=60,parent=None):
        return self.path(f'M{x} {y}L{x+6} {y+24}L{x+12} {y+15}L{x+24} {y+15}Z',W,2,parent,fill=B)

    def finish(self,mode):
        for i in range(3):
            self.circle(143+i*17,184,2,C if i==0 else D)
        return ET.tostring(self.root,encoding='unicode'),mode

def clamp(t):
    return max(0,min(1,t))

def progress(t,start=.1,end=.75):
    return clamp((t-start)/(end-start))

def ease_out(t):
    return 1-(1-clamp(t))**3

def ease_in_out(t):
    t=clamp(t)
    return t*t*(3-2*t)
