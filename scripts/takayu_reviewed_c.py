"""Original CC0 diagrams for explicitly audited source members, partition C.

These normalized geometric models communicate mechanisms. They do not reproduce
upstream drawings, typography, programs, recipes, media, or exact frame timings.
"""
import math
import copy
import re
from .takayu_scene import Scene,C,W,D,B,GLYPHS,clamp,progress,ease_out,ease_in_out


def show(s,node,start=.12,end=.28,leave=None):
    ts=[0,start,end,.86,1];vs=[0,0,1,1,0]
    if leave is not None:ts=[0,start,end,leave,1]
    s.anim(node,'opacity',vs,ts)


def caption(s,value='MOTION',x=58,y=82,scale=1,parent=None,color=W):
    return s.word(value,x,y,scale,parent=parent,color=color)


def card(s,x=80,y=49,w=160,h=104,parent=None,color=D):
    g=s.group(parent);s.rect(x,y,w,h,color,g,stroke=C,stroke_width=1)
    s.rect(x+12,y+14,w*.46,8,W,g)
    for i in range(3):s.rect(x+12,y+37+i*14,w*(.78-i*.1),5,C if i==2 else W,g,opacity=.45)
    return g


def curve(s,node,attr,fn,count=61):
    s.sample(node,attr,fn,count=count)


def blur(s,group,amount):
    ident='c-blur-'+str(len(s.defs))
    f=s.el('filter',s.defs,id=ident,x='-35%',y='-60%',width='170%',height='220%')
    b=s.el('feGaussianBlur',f,stdDeviation=amount)
    group.set('filter',f'url(#{ident})')
    return b


def ring(s,x=160,y=94,r=49,width=5,parent=None,color=C):
    return s.circle(x,y,r,'none',parent,stroke=color,stroke_width=width)


def phase(t,a=.12,b=.72):return ease_out(progress(t,a,b))


def scale_about(s,node,values,times,x=160,y=100):
    """Apply scale to local geometry around an explicit geometric pivot."""
    anchor=s.group(node,transform=f'translate({x} {y})');moving=s.group(anchor)
    offset=s.group(moving,transform=f'translate({-x} {-y})')
    for n in list(node):
        if n is not anchor and n.tag not in {'animate','animateTransform'}:
            node.remove(n);offset.append(n)
    s.move(moving,values,kind='scale',times=times)


def counter(s,function,x=115,y=79,scale=1):
    """Three seven-segment digits derived from the same progress as the graphic."""
    segments=[(2,0,16,3),(18,2,3,11),(18,15,3,11),(2,26,16,3),(0,15,3,11),(0,2,3,11),(2,13,16,3)]
    digits=[{0,1,2,3,4,5},{1,2},{0,1,6,4,3},{0,1,2,3,6},{1,2,5,6},{0,2,3,5,6},{0,2,3,4,5,6},{0,1,2},{0,1,2,3,4,5,6},{0,1,2,3,5,6}]
    times=[i/100 for i in range(101)]
    values=[max(0,min(999,int(function(t)))) for t in times]
    for place in range(3):
        g=s.group(transform=f'translate({x+place*25*scale} {y}) scale({scale})')
        for seg,(xx,yy,w,h) in enumerate(segments):
            p=s.rect(xx,yy,w,h,W,g,rx=.6)
            selected=[]
            for value in values:
                text=str(value).rjust(3);digit=text[place]
                selected.append(1 if digit!=' ' and seg in digits[int(digit)] else .06)
            s.anim(p,'opacity',selected,times,discrete=True)


def spring(t,decay=7,frequency=13):
    if t<=0:return 0
    return 1-math.exp(-decay*t)*(math.cos(frequency*t)+decay/frequency*math.sin(frequency*t))


def _letters(s):return caption(s)[1]


def _text_stroke_polylines(value,step):
    """Sample only our monoline glyph geometry, keeping disconnected strokes apart."""
    strokes=[]
    for letter,char in enumerate(value):
        tokens=re.findall(r'[A-Z]|-?\d+(?:\.\d+)?',GLYPHS[char])
        index=0;point=(0.,0.);start=point;points=None
        while index<len(tokens):
            command=tokens[index];index+=1
            count={'M':2,'L':2,'H':1,'V':1,'Q':4,'Z':0}[command]
            coords=[float(n) for n in tokens[index:index+count]];index+=count
            if command=='M':
                point=tuple(coords);start=point;points=[(point[0]+letter*31,point[1])]
                strokes.append(points);continue
            if command=='H':end=(coords[0],point[1])
            elif command=='V':end=(point[0],coords[0])
            elif command=='Z':end=start
            elif command=='Q':end=tuple(coords[2:])
            else:end=tuple(coords)
            distance=math.dist(point,end)
            if command=='Q':distance=math.dist(point,coords[:2])+math.dist(coords[:2],end)
            samples=max(1,math.ceil(distance/step))
            for n in range(1,samples+1):
                t=n/samples
                if command=='Q':
                    x=(1-t)**2*point[0]+2*(1-t)*t*coords[0]+t*t*end[0]
                    y=(1-t)**2*point[1]+2*(1-t)*t*coords[1]+t*t*end[1]
                else:x=point[0]+(end[0]-point[0])*t;y=point[1]+(end[1]-point[1])*t
                points.append((x+letter*31,y))
            point=end
    return strokes


def _text_pixel_occupancy(value):
    """Half-pixel coverage of the same independent three-pixel glyph strokes."""
    covered=set()
    offsets=[(x,y) for x in range(-3,4) for y in range(-3,4) if x*x+y*y<=9]
    for stroke in _text_stroke_polylines(value,.4):
        for x,y in stroke:
            px=round((x+2)*2);py=round((y+2)*2)
            covered.update((px+dx,py+dy) for dx,dy in offsets)
    return covered


def _wobble_contours(char,letter):
    """Continuous periodic local warp; every frame has identical path topology."""
    strokes=_text_stroke_polylines(char,7)
    shapes=[]
    for frame in range(49):
        t=frame/48;parts=[]
        for stroke in strokes:
            for index,(x,y) in enumerate(stroke):
                dx=1.95*(.65*math.sin(2*math.pi*(7*t+x/37+y/29+letter*.11))+.35*math.sin(2*math.pi*(11*t+y/23-x/41)))
                dy=1.95*(.65*math.sin(2*math.pi*(9*t+x/29-y/37+letter*.17))+.35*math.cos(2*math.pi*(5*t+y/19+x/31)))
                parts.append(f'{"M" if index==0 else "L"}{x+dx:.3f} {y+dy:.3f}')
        shapes.append(''.join(parts))
    shapes[-1]=shapes[0]
    return shapes


def render(title,key,source_id,asset_type,effects,components):
    if key not in BINDINGS or source_id not in BINDINGS[key]:
        raise ValueError('Source does not belong to explicit Takayu C study')
    s=Scene(title,4.8)
    mode=key+':'+source_id
    # Each branch is an explicit reviewed study. No substring-driven dispatch.
    if key=='scaling-countdown':
        ring(s,color=D,width=2)
        for i,value in enumerate('321'):
            p=s.group(transform='translate(160 95)');g,_=caption(s,value,-12,-18,1.4,parent=p);st=.07+i*.26
            s.anim(g,'opacity',[0,0,1,0,0],[0,st,st+.035,st+.24,1]);s.move(g,['.6 .6','.6 .6','1 1','2.2 2.2','2.2 2.2'],kind='scale',times=[0,st,st+.04,st+.24,1]);r=ring(s,color=C,width=2);r.set('pathLength','1');r.set('stroke-dasharray','1');s.anim(r,'stroke-dashoffset',[1,1,0,0],[0,st,st+.24,1]);s.anim(r,'opacity',[0,0,1,1,0,0],[0,st,st+.001,st+.24,st+.245,1])
    elif key=='scatter-and-reassemble':
        _,letters=caption(s)
        out=source_id=='tx-explode-scatter-out'
        for i,g in enumerate(letters):
            dx=[-62,26,-41,58,-23,53][i];dy=[-39,42,36,-45,-29,31][i];v=[f'{dx} {dy}','0 0','0 0'] if not out else ['0 0','0 0',f'{dx} {dy}',f'{dx} {dy}'];ts=[0,.62,1] if not out else [0,.28,.75,1];s.move(g,v,times=ts)
            if out:
                s.anim(g,'opacity',[1,1,0,0],ts);q=s.group(g);p=list(g)[0];g.remove(p);q.append(p);s.move(q,['0','0',str((-1 if i%2 else 1)*120),str((-1 if i%2 else 1)*120)],kind='rotate',times=ts)
            else:show(s,g,.04+(i*7%5)*.045,.25+(i*7%5)*.045)
    elif key=='spotlight-focus':
        for i in range(3):card(s,39+i*85,66,73,72)
        shade=s.rect(30,35,260,133,B,opacity=0);s.anim(shade,'opacity',[0,.84,.84],[0,.55,1]);s.circle(160,100,45,B);card(s,128,69,64,65,color='#14616d');p=ring(s,r=48,width=2);show(s,p,.1,.55)
    elif key=='spring-scale-pop' and source_id=='tx-telop-pop-outline':
        anchor=s.group(transform='translate(160 96)');chunk=s.group(anchor)
        for color,width in [(C,9),(B,6),(W,2.4)]:
            s.word('MOTION',-87.5,-14,1,parent=chunk,color=color,width=width)
        s.move(chunk,['.02 .02','.02 .02','1.18 1.18','.96 .96','1.02 1.02','1 1','1 1'],kind='scale',
               times=[0,.1,.25,.34,.43,.51,1])
        show(s,chunk,.1,.13)
    elif key=='spring-scale-pop' and source_id=='tx-caption-spring-pop':
        for i,(value,x) in enumerate([('MAKE',80),('IT',153),('MOVE',226)]):
            anchor=s.group(transform=f'translate({x} 100)');chunk=s.group(anchor)
            width=((len(value)-1)*31+20)*.65
            caption(s,value,-width/2,-10,.65,parent=chunk,color=C if i==2 else W)
            start=.08+i*.16
            s.move(chunk,['.02 .02','.02 .02','1.2 1.2','.94 .94','1.02 1.02','1 1','1 1'],kind='scale',
                   times=[0,start,start+.12,start+.2,start+.27,start+.34,1])
            show(s,chunk,start,start+.04)
    elif key=='spring-scale-pop' and source_id=='tx-emoji-grapheme-pop':
        # Multi-shape pictographs pop atomically, like one combined grapheme.
        for i,x in enumerate([58,90,122,185,252]):
            anchor=s.group(transform=f'translate({x} 99)');atom=s.group(anchor)
            if i<3:caption(s,'YAY'[i],-7,-12,.8,parent=atom)
            elif i==3:
                s.polygon('-13,18 -3,-9 15,9',C,atom)
                s.path('M2 -14L7 -25M12 -9L26 -12M17 0L29 7',W,2,atom)
                s.circle(-8,-19,3,C,atom);s.circle(21,-22,2,W,atom)
            else:
                s.rect(-20,-15,40,28,W,atom,rx=1);s.circle(0,-1,8,C,atom)
                s.line(-20,-15,-20,23,C,2,atom)
            start=.07+i*.11
            s.move(atom,['.02 .02','.02 .02','1.16 1.16','.97 .97','1 1','1 1'],kind='scale',
                   times=[0,start,start+.15,start+.23,start+.32,1])
            show(s,atom,start,start+.05)
    elif key=='staggered-fade-slide' and source_id=='tx-fade-up-words':
        # The original moves complete words, with one delay per word.
        for i,(value,x) in enumerate([('WORDS',43),('MOVE',174)]):
            moving=s.group()
            caption(s,value,x,85,.7,parent=moving)
            start=.11+i*.18;end=start+.24
            s.move(moving,['0 30','0 30','0 0','0 0'],times=[0,start,end,1])
            show(s,moving,start,end)
    elif key=='staggered-fade-slide' and source_id=='tx-view-timeline-words':
        # A stationary viewport contains staggered whole-word entrances. Keep
        # each word's placement below its motion group, never animate glyphs.
        s.rect(43,40,234,118,'none',stroke=D,stroke_width=1,rx=0)
        cid,_=s.clip(x=43,y=40,width=234,height=118)
        viewport=s.group(clip_path=f'url(#{cid})')
        for i,(value,x,y,size) in enumerate((('ENTER',77.55,63,.65),
                                            ('THE',189.15,63,.65),
                                            ('VIEW',106.325,111,.95))):
            moving=s.group(viewport)
            caption(s,value,x,y,size,parent=moving,color=C if i==2 else W)
            start=.1+i*.14;end=start+.22
            s.move(moving,['0 42','0 42','0 0','0 0'],times=[0,start,end,1])
            show(s,moving,start,end)
    elif key=='staggered-focus-arrival' and source_id in {'tx-blur-in-3step','tx-scale-blur-zoom','tx-text-generate'}:
        words=[('FOCUS',82,1)] if source_id=='tx-scale-blur-zoom' else [('MAKE',55,.7),('TYPE',183,.7)]
        for i,(value,x,size) in enumerate(words):
            moving=s.group();caption(s,value,x,82,size,parent=moving)
            b=blur(s,moving,8);delay=i*.16
            if source_id=='tx-blur-in-3step':
                s.anim(b,'stdDeviation',[8,8,4,0,0],[0,.12+delay,.32+delay,.54+delay,1])
                s.move(moving,['0 -44','0 -44','0 5','0 0','0 0'],times=[0,.12+delay,.38+delay,.54+delay,1])
            else:
                s.anim(b,'stdDeviation',[8,8,0,0],[0,.12+delay,.6+delay,1])
                if source_id=='tx-scale-blur-zoom':scale_about(s,moving,['1.8 1.8','1.8 1.8','1 1','1 1'],[0,.12,.6,1])
            show(s,moving,.12+delay,.32+delay)
    elif key in {'random-tilt-scale','rubber-band-deformation','top-edge-unfold','spring-scale-pop','stretch-smear-arrival','staggered-fade-slide','reversed-fade-slide','staggered-focus-arrival','shuffled-opacity-reveal','soft-range-selector'}:
        letters=_letters(s)
        order=[2,5,0,4,1,3]
        for i,g in enumerate(letters):
            start=.11+i*.055;end=start+.24
            if key=='random-tilt-scale':
                p=s.group(g,transform='translate(10 14)');q=s.group(p)
                # Reparent independently drawn glyph under a centre pivot.
                glyph=list(g)[0];g.remove(glyph);q.append(glyph);glyph.set('transform','translate(-10 -14)')
                s.move(q,[str((i*17%39)-19),'0','0','0'],kind='rotate',times=[0,end,.9,1])
                s.move(p,['.6 .6','1 1','1 1','.6 .6'],kind='scale',times=[0,end,.9,1]);show(s,g,start,end)
            elif key=='rubber-band-deformation':
                p=s.group(g,transform='translate(0 28)');q=s.group(p)
                glyph=list(g)[0];g.remove(glyph);q.append(glyph);glyph.set('transform','translate(0 -28)')
                s.move(q,['1 1','1.25 .75','.87 1.13','1.1 .9','.96 1.04','1 1','1 1'],kind='scale',times=[0,start,start+.10,start+.19,start+.27,start+.36,1])
            elif key=='top-edge-unfold':
                s.move(g,['1 .02','1 .02','1 1.12','1 .98','1 1','1 1'],kind='scale',times=[0,start,start+.22,start+.29,start+.36,1])
            elif key=='spring-scale-pop':
                p=s.group(g,transform='translate(10 20)');q=s.group(p)
                glyph=list(g)[0];g.remove(glyph);q.append(glyph);glyph.set('transform','translate(-10 -20)')
                s.move(q,['.02 .02','.02 .02','1.16 1.16','.97 .97','1 1','1 1'],kind='scale',times=[0,start,start+.15,start+.23,start+.32,1]);show(s,g,start,start+.05)
            elif key=='stretch-smear-arrival':
                smear=source_id=='tx-smear-stretch-in';delay=(5-i)*.04 if smear else i*.04
                s.move(g,(['-92 -7','-92 -7','0 0','0 0'] if smear else ['0 46','0 46','0 -3','0 0','0 0']),times=([0,.1+delay,.44+delay,1] if smear else [0,.1+delay,.4+delay,.5+delay,1]))
                q=s.group(g);glyph=list(g)[0];g.remove(glyph);q.append(glyph)
                s.move(q,['5 .7','5 .7','1 1','1 1'] if smear else ['.7 2.3','.7 2.3','1.04 .92','1 1','1 1'],kind='scale',times=([0,.1+delay,.44+delay,1] if smear else [0,.1+delay,.4+delay,.5+delay,1]));show(s,g,.08+delay,.18+delay)
                if smear:
                    rot=s.group(q);shape=list(q)[0];q.remove(shape);rot.append(shape);s.move(rot,['30','30','0','0'],kind='rotate',times=[0,.1+delay,.44+delay,1])
            elif key=='reversed-fade-slide':
                up=source_id=='tx-char-exit-up';reverse=source_id=='tx-reverse-erase';ix=5-i if not up else i
                st=.32+ix*.045
                s.move(g,['0 0','0 0',('0 -42' if up else '0 30'),('0 -42' if up else '0 30'),'0 0'],times=[0,st,st+.2,.94,1]);s.anim(g,'opacity',[1,1,0,0,1],[0,st,st+.2,.94,1])
                if reverse:
                    s.move(g,['0 25','0 0','0 0','0 25','0 25'],times=[0,.1+i*.035,st,st+.2,1]);s.anim(g,'opacity',[0,1,1,0,0],[0,.1+i*.035,st,st+.2,1])
            elif key=='staggered-focus-arrival':
                stationary=source_id=='tx-text-generate';random=source_id=='tx-blur-random-in';j=order[i] if random else i
                st=.08+j*.055;b=blur(s,g,5);s.anim(b,'stdDeviation',[5,5,0,0,5],[0,st,st+.32,.94,1]);show(s,g,st,st+.32)
                if not stationary:
                    s.move(g,['0 -30','0 -30','0 4','0 0','0 0'],times=[0,st,st+.2,st+.32,1])
                    if source_id in {'tx-blur-in-chars','tx-scale-blur-zoom'}:s.move(list(g)[0],['1.3 1.3','1.3 1.3','1 1','1 1'],kind='scale',times=[0,st,st+.32,1])
            elif key=='shuffled-opacity-reveal':show(s,g,.1+order[i]*.075,.22+order[i]*.075)
            elif key=='soft-range-selector':
                s.sample(g,'opacity',lambda t,i=i:clamp((t*1.7-.1-i*.1)/.35))
                s.sample(g,'transform',lambda t,i=i:f'0 {24*(1-clamp((t*1.7-.1-i*.1)/.35))}',count=61)
                list(g)[-1].tag='animateTransform';list(g)[-1].set('type','translate')
            else:
                down=source_id=='tx-slide-down-chars';dy=-34 if down else 30
                s.move(g,[f'0 {dy}',f'0 {dy}','0 0','0 0'],times=[0,start,end,1]);show(s,g,start,end)
        if source_id=='tx-char-exit-up':
            cid,_=s.clip(x=36,y=72,width=250,height=47);s.body.set('clip-path',f'url(#{cid})')
    elif key in {'reading-hold','recognition-point-word-flash','source-synchronised-caption-fade','speaker-keyed-summary-caption','spoken-line-reveal','spoken-word-emphasis','word-locked-text-emphasis'}:
        if key=='recognition-point-word-flash':
            s.line(160,47,160,62,C);s.line(160,128,160,143,C)
            for j,(v,x) in enumerate([('LAB',119),('MOTION',88),('TYPE',119)]):
                g,ls=caption(s,v,x,82);s.anim(g,'opacity',[1 if j==0 else 0,1 if j==1 else 0,1 if j==2 else 0,1 if j==0 else 0],[0,.28,.6,1],discrete=True)
                # Recognition letter remains on the common x=160 mark.
                list(ls[1 if v!='MOTION' else 2])[0].set('stroke',C)
        elif key=='source-synchronised-caption-fade':
            s.rect(82,39,156,48,D);a,_=caption(s,'SIGN',116,50,.8);b,_=caption(s,'TRANSLATE',61,118,.7)
            s.anim(a,'opacity',[0,0,1,1,0,0],[0,.08,.36,.68,.91,1]);s.anim(b,'opacity',[0,0,1,1,0,0],[0,.22,.4,.68,.85,1])
        elif key=='speaker-keyed-summary-caption':
            for j,x in enumerate([82,238]):
                n=s.circle(x,49,15,C if j==0 else W);s.anim(n,'opacity',[1,.2,1] if j==0 else [.2,1,.2],[0,.5,1],discrete=True)
            r=s.rect(43,98,234,56,'none',stroke=C,stroke_width=3);s.anim(r,'stroke',[C,W,C],[0,.5,1],discrete=True)
            for j,(value,color) in enumerate([('GOOD',C),('AGREE',W)]):
                width=((len(value)-1)*31+20)*.9
                g,_=caption(s,value,160-width/2,111,.9,color=color)
                s.anim(g,'opacity',[1,0,1] if j==0 else [0,1,0],[0,.5,1],discrete=True)
        elif key=='reading-hold':
            for j,v in enumerate(['READ','THE','LINE']):
                g,_=caption(s,v,95 if len(v)>3 else 112,82);a=j/3;b=(j+1)/3
                s.anim(g,'opacity',[0,0,1,1,0,0],[0,a,min(a+.04,b),max(a+.04,b-.04),b,1])
            s.line(63,143,257,143,D,4);r=s.rect(63,141,0,4,C,rx=1);s.anim(r,'width',[0,194,0],[0,.96,1])
        elif key=='spoken-line-reveal':
            for j,v in enumerate(['MOTION','DESIGN','SYSTEM']):
                g,_=caption(s,v,74,43+j*43,.82);s.move(g,['0 25','0 25','0 0','0 0'],times=[0,.1+j*.2,.22+j*.2,1]);show(s,g,.1+j*.2,.22+j*.2)
        else:
            for j,v in enumerate(['MAKE','IT','MOVE']):
                x=[43,159,206][j];sc=[.77,.77,.77][j];g,_=caption(s,v,x,87,sc)
                if key=='word-locked-text-emphasis':
                    show(s,g,.08+j*.22,.15+j*.22)
                    scale_about(s,g,['.02 .02','1.12 1.12','1 1','1 1'],[0,.15+j*.22,.24+j*.22,1],0,14)
                else:
                    p=s.rect(x-3,80,len(v)*24,37,'none',stroke=C,stroke_width=2);s.anim(p,'opacity',[0,0,1,1,0,0],[0,.08+j*.22,.1+j*.22,.27+j*.22,.29+j*.22,1]);q=s.group(g);shapes=list(g)[:-1]
                    for a in shapes:g.remove(a);q.append(a)
                    s.move(q,['1 1','1.1 1.1','1 1'],kind='scale',times=[0,.17+j*.22,1])
    elif key=='sequential-typing' and source_id=='tx-yakumono-pause':
        _,letters=caption(s,'YES. GO!',53,82,.9)
        starts=[.08,.12,.16,.2,.2,.52,.56,.6]
        for i,g in enumerate(letters):
            start=starts[i]
            s.anim(g,'opacity',[0,0,1,1,0],[0,start,start+.001,.94,1],discrete=True)
        caret=s.line(53,78,53,113,C,2)
        s.move(caret,[f'{27.9*n:.3f} 0' for n in [0,1,2,3,4,6,7,8,8,0]],
               times=[0,.08,.12,.16,.2,.52,.56,.6,.94,1],discrete=True)
    elif key in {'sequential-typing','substring-diff-retype','seven-segment-value-change'}:
        if key=='seven-segment-value-change':
            segments=[(0,0,20,3),(19,1,3,13),(19,15,3,13),(0,27,20,3),(-2,15,3,13),(-2,1,3,13),(0,13,20,3)]
            bits=[{0,1,2,3,4,5},{1,2},{0,1,6,4,3},{0,1,2,3,6},{1,2,5,6},{0,2,3,5,6}]
            for digit in range(3):
                g=s.group(transform=f'translate({81+56*digit} 64) scale(1.8)')
                for i,(x,y,w,h) in enumerate(segments):
                    r=s.rect(x,y,w,h,C,g,rx=.5);s.anim(r,'opacity',[1 if i in bits[(n+digit)%len(bits)] else .08 for n in range(6)]+[1 if i in bits[digit] else .08],[0,.16,.32,.48,.64,.8,1],discrete=True)
            p=s.circle(245,87,3,C);s.anim(p,'opacity',[1,0,1],[0,.5,1],duration=1,discrete=True)
        else:
            value='V1.2' if key=='substring-diff-retype' else 'MOTION';x=91 if key=='substring-diff-retype' else 58
            _,ls=caption(s,value,x,82)
            for i,g in enumerate(ls):
                if key=='substring-diff-retype' and i<3:continue
                irregular=source_id in {'tx-human-typewriter','tx-yakumono-pause'}
                st=.12+i*.065+(.12 if irregular and i>=3 else 0)
                if key=='substring-diff-retype':
                    s.anim(g,'opacity',[1,1,0,0,1,1],[0,.3,.31,.44,.45,1],discrete=True)
                    new,_=caption(s,'3',x+3*31,82);s.anim(new,'opacity',[0,0,1,1,0,0],[0,.44,.45,.83,.84,1],discrete=True);s.line(x+90,116,x+114,116,C,2)
                else:
                    s.anim(g,'opacity',[0,0,1,1,0,0],[0,st,st+.002,.78-i*.025,.79-i*.025,1],discrete=True)
                    if source_id=='tx-placeholder-replace':
                        r=s.rect(x+i*31,82,20,28,C);s.anim(r,'opacity',[1,1,0,0],[0,st,st+.002,1],discrete=True)
            if source_id in {'tx-caret-typewriter','tx-typewriter-loop','tx-human-typewriter','tx-typewriter'}:
                c=s.path(f'M{x} 77V116',C,2);s.move(c,[f'{31*n} 0' for n in [0,0,1,2,3,4,5,6,6,5,3,0]],times=[0,.1,.17,.24,.31,.38,.45,.52,.75,.81,.88,1]);s.anim(c,'opacity',[1,1,0,1,0,1],[0,.55,.61,.67,.73,1],discrete=True)
    elif key in {'scroll-linked-text-clip','scroll-reading-highlight','text-scroll-scrub','scroll-paragraph-focus','scroll-parallax-baselines','scroll-speed-type-deform','scroll-text-echo-fan','tape-tracking-text','vertical-japanese-reveal','staggered-blind-slats','sliced-signal-glitch'}:
        if key=='vertical-japanese-reveal':
            for j,x in enumerate([201,153,105]):
                for i,v in enumerate('LAB'):
                    g,_=caption(s,v,x,41+i*36,.8);show(s,g,.05+(j*3+i)*.06,.1+(j*3+i)*.06);s.move(g,['0 -18','0 0','0 0'],times=[0,.1+(j*3+i)*.06,1])
        elif key=='scroll-text-echo-fan':
            for j in reversed(range(6)):
                g,_=caption(s,'ECHO',98,78,1,color=W if j==0 else C);g.set('opacity',str(1-j*.13));p=s.group(transform='translate(160 160)');s.body.remove(g);p.append(g);g.set('transform','translate(-62 -82)');q=s.group(p);p.remove(g);q.append(g);s.move(q,['0',str(j*8),'0'],kind='rotate',times=[0,.48,1])
        elif key=='scroll-parallax-baselines':
            for i,(v,speed) in enumerate([('FAST',1.4),('NORM',1),('SLOW',.6)]):
                y=45+i*43;s.line(43,y+27,270,y+27,D,1,stroke_dasharray='3 4');g,_=caption(s,v,99,y,.8);s.move(g,['0 0',f'0 {-24*speed}',f'0 {24*speed}','0 0'],times=[0,.3,.72,1])
        elif key=='scroll-speed-type-deform':
            g,_=caption(s,'MOTION');s.move(g,['0','-14','2','0','14','-2','0'],kind='skewY',times=[0,.21,.36,.45,.66,.8,1]);s.rect(42,144,236,4,D);r=s.rect(42,144,0,4,C);s.anim(r,'width',[0,212,0,0,180,0,0],[0,.21,.36,.45,.66,.8,1])
            if source_id=='tx-width-slant-scroll':
                q=s.group(g);objs=list(g)[:-1]
                for a in objs:g.remove(a);q.append(a)
                s.move(q,['.8 1','1.2 1','.78 1','.8 1','1.2 1','.8 1'],kind='scale',times=[0,.21,.36,.45,.66,1])
        elif key in {'sliced-signal-glitch','tape-tracking-text','staggered-blind-slats'}:
            base,_=caption(s,'MOTION');base.set('opacity','.15' if key!='tape-tracking-text' else '1')
            for i in range(8):
                y=77+i*4.4;cid,_=s.clip(x=39,y=y,width=242,height=4.5);win=s.group(clip_path=f'url(#{cid})');g,_=caption(s,'MOTION',parent=win,color=C if i%2==0 else W)
                if key=='staggered-blind-slats':
                    s.move(g,[f'0 {-5-i}',f'0 {-5-i}','0 0','0 0'],times=[0,.05+i*.045,.35+i*.045,1]);show(s,g,.05+i*.045,.35+i*.045)
                else:
                    shift=(-1 if i%2 else 1)*(8+i);s.move(g,['0 0',f'{shift} 0',f'{-shift} 0','0 0','0 0'],times=[0,.22+i*.008,.26+i*.008,.30+i*.008,1],discrete=True)
            if key=='tape-tracking-text':
                for i in range(35):s.line(38,31+i*4,282,31+i*4,D,1,opacity=.5)
                band=s.rect(37,31,246,9,W,opacity=.12);s.anim(band,'y',[31,170],[0,1])
        else:
            paragraph=s.group()
            for row,v in enumerate(['MOTION','LAB','SYSTEM']):
                g,ls=caption(s,v,61,44+row*39,.85,parent=paragraph)
                if key in {'scroll-reading-highlight','text-scroll-scrub'}:
                    for i,p in enumerate(ls):s.anim(p,'opacity',[.15,.15,1,1,.15],[0,.06+(row*6+i)*.028,.18+(row*6+i)*.028,.88,1])
                elif key=='scroll-paragraph-focus':
                    b=blur(s,g,3);s.anim(b,'stdDeviation',[3,3,0,0,3],[0,.1+row*.12,.4+row*.12,.92,1]);s.anim(g,'opacity',[.1,.1,1,1,.1],[0,.1+row*.12,.4+row*.12,.92,1])
            if key=='scroll-linked-text-clip':
                cid,rect=s.clip(x=45,y=32,width=0,height=130);paragraph.set('clip-path',f'url(#{cid})');s.anim(rect,'width',[0,0,240,240,0],[0,.18,.63,.8,1]);p=s.line(45,28,45,164,C,2);s.move(p,['0 0','0 0','240 0','240 0','0 0'],times=[0,.18,.63,.8,1])
            elif key=='scroll-paragraph-focus':s.move(paragraph,['3 40 100','0 40 100','0 40 100','3 40 100'],kind='rotate',times=[0,.7,.9,1])
        s.line(53,169,267,169,D,2);marker=s.circle(53,169,4,C);s.anim(marker,'cx',[53,267,267,53],[0,.7,.85,1])
    elif key in {'seamless-linear-text-track','scroll-marquee','stepped-dot-matrix-marquee','velocity-driven-marquee'}:
        cid,_=s.clip(x=25,y=53,width=270,height=83);win=s.group(clip_path=f'url(#{cid})');track=s.group(win)
        if key=='stepped-dot-matrix-marquee':
            for row in range(7):
                for col in range(28):s.circle(28+col*10,64+row*10,2.3,D)
            # Independently drawn dot glyph masks, shifted one dot column per key.
            for copy in range(2):
                for col in range(18):
                    for row in range(5):
                        if (col%6 in {0,4} or row in {0,4}) and col%6<5:s.circle(37+col*10+copy*190,75+row*10,2.4,C,track)
            s.move(track,[f'{-10*i} 0' for i in range(20)],times=[i/19 for i in range(20)],discrete=True)
        else:
            for j in range(3):caption(s,'MOTION',24+j*200,79,.95,parent=track)
            if key=='velocity-driven-marquee':s.move(track,['0 0','-35 0','-170 0','-100 0','-140 0','-200 0'],times=[0,.22,.45,.63,.8,1])
            else:s.move(track,['0 0','-200 0'],times=[0,1])
        if key in {'scroll-marquee','velocity-driven-marquee'}:
            s.rect(139,145,42,20,'none',stroke=D,stroke_width=2);p=s.circle(160,151,3,C);s.anim(p,'cy',[151,159,151],[0,.5,1])
    elif key in {'text-on-changing-curve','top-hung-pendulum','weightless-letter-drift','travelling-character-wave','spring-connected-letters','tracking-build','width-fitted-headline','travelling-extrusion-falloff','turbulent-glyph-outline','stepped-film-text-jitter','text-sparkle-lifetimes','specular-text-sweep','threshold-liquid-text','word-cube-turn','vertical-word-roll','velocity-skew-swap','score-cell-flip','split-flap-cells','zoom-through-glyph-window','underline-growth','strike-and-correct','stepped-mosaic-resolution','rule-led-credit-grid','staggered-lower-third-plates'}:
        _text_special(s,key,source_id)
    else:
        _motion_special(s,key,source_id)
    _fixed_blur_layers(s)
    _preserve_static_transforms(s)
    return s.finish(mode)


def _fixed_blur_layers(s):
    """Crossfade fixed blur/clear layers within the production SVG subset.

    A browser-independent geometric focus model; stdDeviation is never animated.
    Preserve the subject's own opacity/transform timelines on both layers.
    """
    filters={f.get('id'):f for f in s.defs if f.tag=='filter'}
    targets=[g for g in s.body.iter() if g.get('filter','').startswith('url(#c-blur-')]
    for g in targets:
        fid=g.get('filter')[5:-1];f=filters[fid];b=list(f)[0]
        changes=[a for a in b if a.get('attributeName')=='stdDeviation']
        if not changes:continue
        a=changes[0];vals=[float(x) for x in a.get('values').split(';')];maximum=max(vals)
        if maximum<=0:maximum=6
        b.set('stdDeviation',str(maximum))
        for n in list(b):b.remove(n)
        parents={c:p for p in s.body.iter() for c in p}
        parent=parents[g];index=list(parent).index(g);clear=copy.deepcopy(g);clear.attrib.pop('filter',None)
        parent.remove(g);outer=s.el('g',parent);parent.remove(outer);parent.insert(index,outer)
        dim=s.group(outer);dim.append(g);sharp=s.group(outer);sharp.append(clear)
        fade=copy.deepcopy(a);fade.set('attributeName','opacity');fade.set('values',';'.join(str(clamp(v/maximum)) for v in vals));dim.append(fade)
        inv=copy.deepcopy(fade);inv.set('values',';'.join(str(1-clamp(v/maximum)) for v in vals));sharp.append(inv)


def _preserve_static_transforms(s):
    """SMIL replaces transform: retain authored placement in a separate parent."""
    targets=[n for n in s.body.iter() if n.get('transform') and any(c.tag=='animateTransform' for c in n)]
    for n in targets:
        parents={c:p for p in s.body.iter() for c in p};parent=parents[n];idx=list(parent).index(n)
        wrapper=s.el('g',parent,transform=n.attrib.pop('transform'));parent.remove(wrapper);parent.remove(n);parent.insert(idx,wrapper);wrapper.append(n)
    # Different non-additive transform animations on one target replace each
    # other. Keep the final position animation outside earlier local effects.
    targets=[n for n in s.body.iter() if sum(c.tag=='animateTransform' for c in n)>1]
    for n in targets:
        transforms=[c for c in n if c.tag=='animateTransform']
        target=n
        for animation in reversed(transforms[:-1]):
            n.remove(animation)
            inner=s.group(target)
            for shape in list(target):
                if shape is not inner and shape.tag not in {'animate','animateTransform'}:
                    target.remove(shape);inner.append(shape)
            inner.append(animation)
            target=inner


def _path_text(s,source_id):
    """Place independent glyphs by arc length, keeping their spacing legible."""
    inertia=source_id=='tx-path-inertia'
    stream=source_id=='tx-curved-loop-marquee'
    points=[]
    for i in range(241):
        u=i/240;x=26+268*u
        y=111-29*math.sin(math.pi*u) if inertia else 99+24*math.sin(2*math.pi*u)
        points.append((x,y))
    lengths=[0.0]
    for a,b in zip(points,points[1:]):lengths.append(lengths[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
    total=lengths[-1]
    s.path('M'+'L'.join(f'{x:.2f} {y:.2f}' for x,y in points[::4]),D,1)
    if inertia:s.line(294,64,294,133,C,2)
    def at(distance):
        distance=clamp(distance/total)*total
        lo=0;hi=len(lengths)-1
        while hi-lo>1:
            mid=(lo+hi)//2
            if lengths[mid]<=distance:lo=mid
            else:hi=mid
        a,b=points[lo],points[hi];p=(distance-lengths[lo])/max(.0001,lengths[hi]-lengths[lo])
        return a[0]+(b[0]-a[0])*p,a[1]+(b[1]-a[1])*p,math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
    text='MOTION LAB MOTION LAB ' if stream else 'MOTION'
    for i,char in enumerate(text):
        if char==' ':continue
        def distance(t,i=i):
            if stream:
                period=len(text)*22
                return (i*22-t*period)%period-70
            if inertia:
                lead=(total-13)*ease_out(progress(t,.06,.5));u=progress(t,.5,.94)
                spacing=26*(1-.43*math.exp(-5*u)*math.sin(13*u))
                return lead-(len(text)-1-i)*spacing
            return -165+(total+190)*progress(t,.07,.86)+i*26
        moving=s.group();turn=s.group(moving)
        s.path(GLYPHS[char],W,3,turn,transform='translate(-7 -10) scale(.7)')
        s.sample(moving,'opacity',lambda t: 1 if 0<distance(t)<total and (not inertia or t<.94) else 0,count=73,discrete=True)
        s.move(moving,[f'{at(distance(j/72))[0]:.3f} {at(distance(j/72))[1]:.3f}' for j in range(73)],times=[j/72 for j in range(73)])
        s.move(turn,[f'{at(distance(j/72))[2]:.3f}' for j in range(73)],kind='rotate',times=[j/72 for j in range(73)])


def _text_special(s,key,source_id):
    if key=='text-on-changing-curve' and source_id!='tx-morphing-path-ride':
        _path_text(s,source_id)
        return
    if key in {'underline-growth','strike-and-correct'}:
        g,_=caption(s,'MOTION',58,72);line=s.line(57,111 if key=='underline-growth' else 87,255,111 if key=='underline-growth' else 87,C,3);s.anim(line,'x2',[57,57,255,255,255],[0,.1,.36,.75,1]);s.anim(line,'x1',[57,57,57,57,255],[0,.1,.36,.75,1])
        if key=='strike-and-correct':
            s.anim(g,'opacity',[1,1,.35,.35,1],[0,.36,.4,.93,1])
            correction=s.group();caption(s,'LAB',112,35,parent=correction)
            show(s,correction,.43,.54);s.move(correction,['0 10','0 -2','0 0','0 0'],times=[0,.54,.65,1])
    elif key=='width-fitted-headline':
        s.line(48,49,48,149,C,2);edge=s.line(272,49,272,149,C,2);s.move(edge,['0 0','-80 0','0 0'],times=[0,.55,1]);g,_=caption(s,'MOTION',50,82);s.move(g,['1 1','.64 .64','1 1'],kind='scale',times=[0,.55,1])
    elif key=='tracking-build':
        _,ls=caption(s,'MOTION',58,82)
        for i,g in enumerate(ls):
            if source_id in {'tx-tracking-in-contract','tx-tracking-blur-build'}:vs=[f'{(i-2.5)*18} 0','0 0','0 0']
            elif source_id=='tx-tracking-in-expand':vs=[f'{(2.5-i)*24} 0','0 0','0 0']
            else:vs=['0 0',f'{(i-2.5)*16} 0',f'{(i-2.5)*16} 0']
            s.move(g,vs,times=[0,.75,1]);show(s,g,.02,.22)
            if source_id=='tx-tracking-blur-build':b=blur(s,g,5);s.anim(b,'stdDeviation',[5,0,0],[0,.55+i*.04,1])
    elif key=='top-hung-pendulum':
        whole=source_id=='tx-hanging-sway'
        if whole:
            pivot=s.group(transform='translate(160 46)');q=s.group(pivot);caption(s,'MOTION',-102,39,parent=q);s.circle(160,46,4,C);s.line(160,46,160,82,D,1);s.move(q,['-4','4','-4'],kind='rotate',times=[0,.5,1])
        else:
            _,ls=caption(s,'MOTION',58,82)
            for i,g in enumerate(ls):s.move(g,['74','-20','9','-3','0','0'],kind='rotate',times=[0,.22+i*.035,.37+i*.035,.52+i*.035,.67+i*.035,1]);s.circle(58+i*31,82,2,C)
    elif key in {'text-on-changing-curve','spring-connected-letters','weightless-letter-drift','travelling-character-wave','travelling-extrusion-falloff'}:
        if key=='text-on-changing-curve':
            track=s.path('M32 130C85 22 225 22 285 126',D,2)
            if source_id=='tx-morphing-path-ride':s.anim(track,'d',['M32 130C85 22 225 22 285 126','M32 90C85 145 225 22 285 90','M32 130C85 22 225 22 285 126'],[0,.5,1])
        _,ls=caption(s,'MOTION',58,82)
        for i,g in enumerate(ls):
            if key=='weightless-letter-drift':
                s.move(g,['0 0',f'{(i%3-1)*10} {(-1 if i%2 else 1)*13}',f'{(1-i%3)*8} {(-1 if i%2 else 1)*-10}','0 0'],times=[0,.28+i*.025,.65+i*.02,1]);q=s.group(g);p=list(g)[0];g.remove(p);q.append(p);s.move(q,['0',str((i%3-1)*13),'0'],kind='rotate',times=[0,.4+i*.04,1])
            elif key=='spring-connected-letters':
                st=i*.055;s.move(g,['0 0','0 0','22 -31','-10 9','0 -2','0 0'],times=[0,st+.04,st+.2,st+.38,st+.54,1]);q=s.group(g);p=list(g)[0];g.remove(p);q.append(p);s.move(q,['0','-13','8','0'],kind='rotate',times=[0,.2+st,.4+st,1]);
                if i<5:s.line(78+i*31,97,89+i*31,97,D,1)
            elif key=='text-on-changing-curve':
                if source_id=='tx-morphing-path-ride':
                    s.move(g,[f'0 {-35*math.sin((i+.5)*math.pi/6):.2f}',f'0 {24*math.sin((i+.5)*math.pi/3):.2f}',f'0 {-35*math.sin((i+.5)*math.pi/6):.2f}'],times=[0,.5,1])
                else:
                    def pos(t,i=i):
                        p=(t*.7+i*.052)%1;theta=-2.15+p*1.35
                        return f'{160+116*math.cos(theta)-(58+i*31):.3f} {140+75*math.sin(theta)-82:.3f}'
                    s.sample(g,'transform',pos);a=list(g)[-1];a.tag='animateTransform';a.set('type','translate');q=s.group(g);p=list(g)[0];g.remove(p);q.append(p);s.move(q,[str(-25+i*10),str(30+i*7),str(-25+i*10)],kind='rotate',times=[0,.6,1])
            elif key=='travelling-extrusion-falloff':
                for j in range(1,4):s.path('M0 28V0H20',D,2,g,transform=f'translate({j*2} {j*2})')
                st=.1+i*.07;s.move(g,['0 0','0 0','0 -15','0 4','0 0','0 0'],times=[0,st,st+.14,st+.25,st+.34,1]);q=s.group(g);p=list(g)[0];g.remove(p);q.append(p);s.move(q,['0','0','18','-3','0','0'],kind='rotate',times=[0,st,st+.14,st+.25,st+.34,1])
            else:
                st=i*.065;s.move(g,['0 0','0 0','0 -22','0 0','0 0'],times=[0,st+.05,st+.17,st+.3,1])
                if source_id=='tx-bump-wave':s.move(list(g)[0],['1 1','1.5 1.5','1 1'],kind='scale',times=[0,st+.17,1])
                if source_id=='tx-jump-sequence':s.move(list(g)[0],['1 1','1.12 .85','1 1','1 1'],kind='scale',times=[0,st+.3,min(.99,st+.4),1])
    elif key in {'specular-text-sweep','text-sparkle-lifetimes','turbulent-glyph-outline','stepped-film-text-jitter'}:
        g,_=caption(s)
        if key=='specular-text-sweep' or source_id=='tx-telop-kirakira':
            cid,clip=s.clip(x=20,y=62,width=16,height=64);shine,_=caption(s,parent=s.group(clip_path=f'url(#{cid})'),color=C);s.anim(clip,'x',[-30,-30,290,290],[0,.25,.68,1])
        if key=='text-sparkle-lifetimes':
            for i,(x,y) in enumerate([(54,58),(117,134),(253,58),(277,127),(185,40)]):
                p=s.group(transform=f'translate({x} {y})');q=s.group(p);s.path('M-6 0H6M0 -6V6',C,2,q);st=.04+i*.12;s.move(q,['.01 .01','.01 .01','1.2 1.2','.01 .01','.01 .01'],kind='scale',times=[0,st,st+.09,st+.23,1]);r=s.group(q);a=list(q)[0];q.remove(a);r.append(a);s.move(r,['0','75','150'],kind='rotate',times=[0,.5,1])
            if source_id=='tx-telop-kirakira':show(s,g,.05,.15)
        if key=='turbulent-glyph-outline':
            s.body.remove(g)
            # Local contour samples move continuously at 100ms keyframe intervals.
            for i,char in enumerate('MOTION'):
                x=57+i*33;y=76
                shapes=_wobble_contours(char,i)
                p=s.path(shapes[0],W,2,transform=f'translate({x} {y})')
                s.anim(p,'d',shapes,[n/48 for n in range(49)])
        if key=='stepped-film-text-jitter':
            echo,_=caption(s,x=61,y=84,color=C);echo.set('opacity','.22');s.move(g,['0 0','-2 1','2 -1','-1 0','0 0'],times=[0,.23,.27,.3,1],discrete=True);s.anim(g,'opacity',[1,.85,1,.92,1],[0,.23,.27,.3,1],discrete=True);s.line(133,75,136,114,D,1)
    elif key in {'threshold-liquid-text','stepped-mosaic-resolution'}:
        if key=='threshold-liquid-text':
            f=s.el('filter',s.defs,id='c-goo',x='-30%',y='-80%',width='160%',height='260%');s.el('feGaussianBlur',f,stdDeviation=5);s.el('feColorMatrix',f,type='matrix',values='1 0 0 0 0 0 1 0 0 0 0 0 1 0 0 0 0 0 18 -6');root=s.group(filter='url(#c-goo)');a,_=caption(s,'MOTION',58,82,parent=root);c,_=caption(s,'DESIGN',58,82,parent=root);s.anim(a,'opacity',[1,1,0,0],[0,.3,.65,1]);s.anim(c,'opacity',[0,0,1,1],[0,.3,.65,1]);s.anim(root,'opacity',[0,0,1,1,0,0],[0,.18,.33,.61,.82,1]);old,_=caption(s,'MOTION');new,_=caption(s,'DESIGN');s.anim(old,'opacity',[1,1,0,0],[0,.18,.36,1]);s.anim(new,'opacity',[0,0,1,1],[0,.61,.82,1])
        else:
            g,_=caption(s);g.set('opacity','0');s.anim(g,'opacity',[0,0,1,1],[0,.65,.66,1],discrete=True)
            covered=_text_pixel_occupancy('MOTION')
            for j,size in enumerate([14,7,3.5]):
                p=s.group();cells={}
                for x,y in covered:
                    cell=(int(x//(size*2)),int(y//(size*2)))
                    cells[cell]=cells.get(cell,0)+1
                for (col,row),count in sorted(cells.items()):
                    coverage=count/(size*2)**2
                    s.rect(56+col*size,80+row*size,size-.4,size-.4,C,p,rx=0,opacity=clamp(.15+coverage*1.4))
                s.anim(p,'opacity',[1 if j==0 else 0,1 if j==1 else 0,1 if j==2 else 0,0,0],[0,.24,.46,.66,1],discrete=True)
    elif key in {'word-cube-turn','vertical-word-roll','velocity-skew-swap','score-cell-flip','split-flap-cells'}:
        if key=='score-cell-flip':
            caption(s,'HOME',43,39,.55);caption(s,'AWAY',207,39,.55);a,_=caption(s,'2',98,83,1.5);b,_=caption(s,'3',98,83,1.5);caption(s,'1',208,83,1.5);s.rect(80,69,59,66,'none',stroke=C,stroke_width=2);s.anim(a,'opacity',[1,1,0,0],[0,.3,.45,1]);s.anim(b,'opacity',[0,0,1,1],[0,.3,.45,1]);s.move(a,['1 1','1 .02','1 .02'],kind='scale',times=[0,.43,1]);s.move(b,['1 .02','1 .02','1 1','1 1'],kind='scale',times=[0,.43,.6,1]);r=s.rect(80,69,59,66,C,opacity=0);s.anim(r,'opacity',[0,.3,0,.3,0,0],[0,.63,.68,.73,.78,1],discrete=True)
        else:
            clip_y,clip_height=(76,40) if source_id=='tx-clone-roll-hover' else (60,70)
            cid,_=s.clip(x=36,y=clip_y,width=250,height=clip_height);win=s.group(clip_path=f'url(#{cid})')
            a,ls=caption(s,'MOTION',58,82,parent=win);b,ns=caption(s,'MOTION' if source_id=='tx-clone-roll-hover' else 'DESIGN',58,82,parent=win,color=C)
            down=source_id=='tx-letter-cascade-swap';cube=key in {'word-cube-turn','split-flap-cells'};wait=source_id=='tx-rotating-letters-spring'
            for i,(old,new) in enumerate(zip(ls,ns)):
                st=.18+i*.035;ed=st+.18
                if cube:
                    s.move(old,['1 1','1 1','1 .01','1 .01'],kind='scale',times=[0,st,ed,1]);s.move(new,['1 .01','1 .01','1 1','1 1'],kind='scale',times=[0,ed,ed+.18,1]);s.anim(old,'opacity',[1,1,0,0],[0,st,ed,1]);show(s,new,ed,ed+.18)
                    if key=='split-flap-cells':s.line(58+i*31,97,81+i*31,97,D,2)
                else:
                    dy=48 if down else -48;newstart=st+.24 if wait else st
                    s.move(old,['0 0','0 0',f'0 {dy}',f'0 {dy}'],times=[0,st,ed,1]);s.move(new,[f'0 {-dy}',f'0 {-dy}','0 -3' if wait else '0 0','0 0','0 0'],times=[0,newstart,newstart+.18,newstart+.25,1]);show(s,new,newstart,newstart+.05)
            if key=='velocity-skew-swap':
                s.move(a,['0','18','0'],kind='skewX',times=[0,.35,1]);s.move(b,['-18','-18','0','0'],kind='skewX',times=[0,.4,.65,1]);s.move(a,['0 0','-300 0','-300 0'],times=[0,.5,1]);s.move(b,['300 0','300 0','0 0','0 0'],times=[0,.3,.65,1])
    elif key=='zoom-through-glyph-window':
        cid,window=s.clip(tag='path',d='M-11 -45H79V45H-11ZM12 -22V22H56V-22Z',fill_rule='evenodd',clip_rule='evenodd')
        next(node for node in s.defs if node.get('id')==cid).set('transform','translate(126 97)')
        s.move(window,['1 1','1 1','18 18'],kind='scale',times=[0,.1,1])
        g=s.group(clip_path=f'url(#{cid})');s.rect(29,28,265,142,D,g);s.polygon('29,170 145,30 294,170',C,g);s.rect(28,131,266,38,W,g,opacity=.3)
    elif key in {'rule-led-credit-grid','staggered-lower-third-plates'}:
        if key=='rule-led-credit-grid':
            for i in range(8):s.line(36+i*34,30,20+i*34,162,D,1)
            for i in range(5):s.line(28,42+i*27,294,20+i*27,D,1)
        for i,(v,y) in enumerate([('MOTION',67),('DESIGN',115)]):
            bar=s.rect(45,y-7,0,4,C);s.anim(bar,'width',[0,0,225,225,0],[0,.05+i*.13,.17+i*.13,.8,1]);g,_=caption(s,v,61,y)
            s.move(g,[f'{-280 if i else 280} 0',f'{-280 if i else 280} 0','0 0','0 0',f'{280 if i else -280} 0'],times=[0,.12+i*.13,.28+i*.13,.82,1]);show(s,g,.12+i*.13,.2+i*.13)
    else:raise ValueError('Unimplemented explicit text scene '+key)


def _motion_special(s,key,source_id):
    # Cases below intentionally use distinct topology/state diagrams.
    if key in {'rating-reveal','resource-collection','resource-threshold','retained-selection','result-stamp'}:
        _state_event(s,key,source_id)
    elif key in {'recoil','simple-turn','spin-stop','tilt-reaction','wobble','waypoint-hop','zigzag-travel','seeded-variation','speed-ramp-profiles','sampled-drawing-cadence','sampled-line-redrawing','snap-and-settle','subframe-motion-integration','trail-exit','stagger-follow','sequence-overlap','spatial-stagger-order','staggered-geographic-markers'}:
        _trajectory(s,key,source_id)
    elif key in {'retargetable-spring-continuity','split-edge-indicator-springs','spring-damping-profiles','spring-follow','spring-follow-with-lookahead','spring-versus-tween'}:
        _springs(s,key,source_id)
    elif key in {'rim-glow','scan-line','scanline-and-rolling-band','rotating-conic-border','rising-cooling-particles','translucent-pigment-wash','temporal-grain-overlay','resting-ambient-loops','soft-rise','soft-shrink','still-image-pan-and-zoom','scroll-depth-zoom','velocity-skew','width-reveal','rotating-conic-border','ui-loading-gradient-arc','spinner-arc','ui-loading-orbit-trail','ui-loading-bouncing-dots','ui-loading-typing-indicator','ui-loading-equalizer-bars','skeleton-shimmer','ui-loading-skeleton-shimmer','skeleton-resolve'}:
        _surfaces(s,key,source_id)
    elif key in {'rectangular-aperture-reveal','shaped-aperture-reveal','ripple-reveal','split-reveal','slatted-reveal','slice-reveal','tiled-cover-sequence','scene-opacity-crossfade','semantic-shape-bridge','whip-hidden-cut','whip-camera-accent','rotate-reveal','swapping-square-loader','stepped-paper-layer-arrival'}:
        _scene_change(s,key,source_id)
    else:_interfaces(s,key,source_id)


def _state_event(s,key,source_id):
    if key=='rating-reveal':
        n=5 if source_id=='catalog-ui-feedback-star-rating' else 3
        for i in range(n):
            x=54+i*48 if n==5 else 86+i*65;p=s.path(f'M{x} 69L{x+7} 85L{x+24} 86L{x+11} 98L{x+15} 115L{x} 106L{x-15} 115L{x-11} 98L{x-24} 86L{x-7} 85Z',D,2,fill=D)
            if i<4:s.anim(p,'fill',[D,D,C,C],[0,.12+i*.12,.22+i*.12,1]);s.anim(p,'stroke',[D,D,W,W],[0,.12+i*.12,.22+i*.12,1])
        caption(s,'4/5' if n==5 else '3/3',127,142,.6)
    elif key=='retained-selection':
        if source_id=='catalog-ui-control-check-draw':
            r=s.rect(122,55,76,76,D,stroke=C,stroke_width=3);p=s.check(131,65);p.set('pathLength','1');p.set('stroke-dasharray','1');s.anim(p,'stroke-dashoffset',[1,1,0,0],[0,.2,.6,1]);s.anim(r,'fill',[D,D,'#12616c','#12616c'],[0,.2,.6,1])
        else:
            for i in range(3):
                s.rect(48+i*78,64,65,75,D);caption(s,str(i+1),71+i*78,83,.65)
            a=s.rect(203,66,61,71,'none',stroke=C,stroke_width=3);s.anim(a,'opacity',[0,0,1,1],[0,.3,.48,1]);s.check(209,89)
    elif key=='result-stamp':
        record=source_id=='catalog-game-reward-new-record'
        if not record:
            p=s.group(transform='translate(160 100)');q=s.group(p);s.rect(-84,-31,168,62,'none',q,stroke=C,stroke_width=4);caption(s,'PASS',-56,-15,.9,parent=q);s.move(q,['1.8 1.8','1.8 1.8','.94 .94','1 1','1 1'],kind='scale',times=[0,.14,.3,.4,1]);show(s,q,.14,.27);s.move(p,['-8','0','0'],kind='rotate',times=[0,.4,1])
            return
        if record:counter(s,lambda t:870+round(45*ease_out(progress(t,.05,.52))),119,43,1)
        p=s.group(transform=f'translate(160 {119 if record else 100})');q=s.group(p)
        s.rect(-84,-31,168,62,'none',q,stroke=C,stroke_width=4)
        caption(s,'RECORD' if record else 'PASS',-63 if record else -56,-12 if record else -15,.7 if record else .9,parent=q)
        start=.58 if record else .14;hit=start+.16;settled=hit+.1
        s.move(q,['1.8 1.8','1.8 1.8','.94 .94','1 1','1 1'],kind='scale',times=[0,start,hit,settled,1])
        show(s,q,start,hit);s.move(p,['-8','-8','0','0'],kind='rotate',times=[0,start,settled,1])
    elif key=='resource-collection':
        rain=source_id=='catalog-game-reward-currency-rain';wallet=s.rect(239,45,49,42,D,stroke=C,stroke_width=2);caption(s,'25',239,112,.7)
        for i in range(5):
            p=s.circle(47+i*34,36 if rain else 132,7,C);st=.1+i*.08
            s.anim(p,'cx',[47+i*34,47+i*34,144+i*10,262,262],[0,st,st+.12,st+.28,1]);s.anim(p,'cy',[36 if rain else 132,36 if rain else 132,128 if rain else 38,66,66],[0,st,st+.12,st+.28,1]);s.anim(p,'opacity',[1,1,1,0,0],[0,st,st+.25,st+.28,1])
            g,_=caption(s,str(i*5),239,112,.7);s.anim(g,'opacity',[0,0,1,1,0,0],[0,st+.27,st+.28,st+.35,st+.36,1],discrete=True)
    else:
        if source_id=='catalog-data-story-threshold-wave':
            s.path('M43 37V153H283',D,2);s.line(44,84,280,84,W,1,stroke_dasharray='5 5');p=s.path('M45 140L96 126L145 102L191 65L272 40',C,3,pathLength=1,stroke_dasharray=1);s.anim(p,'stroke-dashoffset',[1,1,0,0],[0,.1,.7,1]);r=ring(s,170,84,6,2);s.anim(r,'r',[6,6,27,27],[0,.43,.62,1]);s.anim(r,'opacity',[0,0,1,0,0],[0,.42,.44,.63,1])
        else:
            s.rect(48,91,224,24,D);fill=s.rect(48,91,196,24,C);low=source_id=='catalog-game-hud-stamina-pulse';s.anim(fill,'width',[196,196,49 if low else 224,49 if low else 224],[0,.17,.45,1]);s.anim(fill,'opacity',[1,1,.4,1,.4,1],[0,.45,.55,.65,.75,1])
            label,_=caption(s,'LOW' if low else 'MAX',116,132,.8)
            if low:show(s,label,.45,.48)


def _trajectory(s,key,source_id):
    if key in {'simple-turn','spin-stop','tilt-reaction','wobble'}:
        pivot_y=45 if key=='wobble' else 98;s.circle(160,pivot_y,3,W);p=s.group(transform=f'translate(160 {pivot_y})');q=s.group(p);s.path('M-35 40H27V22L52 50L27 78V60H-35Z' if key=='wobble' else 'M-35 -10H12V-29L42 0L12 29V10H-35Z',C,2,q,fill=C)
        angles=[0,180,180,360,360] if key=='simple-turn' else [0,560,700,720,720] if key=='spin-stop' else [-24,16,-9,4,0] if key=='wobble' else [0,15,-3,0,0]
        s.move(q,[str(a) for a in angles],kind='rotate',times=[0,.35,.55,.75,1])
    elif key in {'sampled-drawing-cadence','sampled-line-redrawing'}:
        if key=='sampled-line-redrawing':
            p=s.path('M88 131Q110 44 160 72Q204 22 235 128Z',C,3);s.anim(p,'d',['M88 131Q110 44 160 72Q204 22 235 128Z','M90 132Q108 45 162 70Q202 24 233 130Z','M87 130Q112 43 159 74Q206 20 237 127Z','M88 131Q110 44 160 72Q204 22 235 128Z'],[0,.33,.66,1],duration=.4,discrete=True)
        else:
            for row,n in enumerate([6,12,24]):
                y=54+row*44;s.line(45,y,279,y,D,1);p=s.circle(45,y,9,C if row else W);s.anim(p,'cx',[45+224*j/n for j in range(n+1)],[j/n for j in range(n+1)],discrete=True)
    elif key in {'spatial-stagger-order','sequence-overlap','staggered-geographic-markers','seeded-variation'}:
        rows=3 if key=='sequence-overlap' else 4 if key=='spatial-stagger-order' else 2 if key=='seeded-variation' else 1
        cols=6
        for row in range(rows):
            for col in range(cols):
                x=55+col*42;y=48+row*34
                if key=='staggered-geographic-markers':y=77+[25,5,39,12,28,0][col];s.path('M40 129Q95 48 145 106T285 61',D,2)
                p=s.circle(x,y,8,C if row else W)
                ix=col
                if source_id=='t-stagger-center':ix=abs(col-2.5)+row*.2
                elif source_id=='t-stagger-edges':ix=2.5-abs(col-2.5)+row*.2
                elif source_id=='t-stagger-grid':ix=col+row
                elif source_id=='t-stagger-random':ix=(col*7+row*11)%13/2
                st=.06+ix*(.09 if key!='sequence-overlap' else [.12,.09,.06][row])
                s.anim(p,'opacity',[0,0,1,1],[0,st,st+.1,1]);s.anim(p,'cy',[y+20,y+20,y-3,y,y],[0,st,st+.12,st+.18,1])
                if key=='seeded-variation' and row==1:s.anim(p,'r',[8,9.1 if col%2 else 7.3,8],[0,.3+col*.03,1])
    elif key=='snap-and-settle':
        for i in range(4):
            p=s.group(transform=f'translate({57+i*69} 93)');q=s.group(p);s.rect(-15,-15,30,30,C,q);st=.1+i*.14;s.move(q,['.02 .02','.02 .02','1.25 1.25','1 1','1 1'],kind='scale',times=[0,st,st+.01,st+.1,1]);show(s,q,st,st+.01)
    else:
        if key=='recoil':coords=[(45,101),(265,101),(216,101),(237,101),(237,101)];times=[0,.3,.44,.62,1]
        elif key=='zigzag-travel':coords=[(42,123),(101,64),(160,122),(218,65),(279,122)];times=[0,.24,.52,.76,1]
        elif key=='waypoint-hop':
            coords=[(44,126),(76,70),(109,126),(141,70),(174,126),(207,70),(240,126),(274,126)];times=[0,.12,.24,.36,.48,.60,.72,1]
        elif key=='speed-ramp-profiles':coords=[(40,101),(117,101),(153,101),(165,101),(270,101)];times=[0,.16,.65,.72,1]
        else:coords=[(42,101),(42,101),(275,101),(275,101)];times=[0,.13,.72,1]
        s.line(33,144,286,144,D,2)
        if key in {'trail-exit','subframe-motion-integration'}:
            for j in range(8):
                p=s.rect(35-j*5,87,26,26,C,opacity=(8-j)/24);s.move(p,['0 0','0 0','275 0','320 0'],times=[0,.13+j*.016,.72+j*.016,1]);
                if key=='trail-exit':s.anim(p,'opacity',[.28,.28,0,0],[0,.63+j*.016,.8+j*.016,1])
        p=s.rect(coords[0][0]-12,coords[0][1]-12,24,24,W);s.anim(p,'x',[x-12 for x,y in coords],times);s.anim(p,'y',[y-12 for x,y in coords],times)
        if key=='waypoint-hop':s.anim(p,'height',[24,24,19,24,19,24,19,24],times)
        if key=='trail-exit':s.anim(p,'opacity',[1,1,0,0],[0,.6,.8,1])
        if key=='subframe-motion-integration':
            q=s.rect(32,39,24,24,C);s.anim(q,'x',[32,32,263,263],[0,.13,.72,1]);s.line(33,66,286,66,D,1)
        if key=='stagger-follow':
            for i in range(1,4):
                q=s.rect(30,30+i*34,34,15,C,opacity=1-i*.18);s.move(q,['0 0','0 0','227 0','227 0'],times=[0,.1+i*.055,.65+i*.055,1])


def _springs(s,key,source_id):
    if key=='spring-follow-with-lookahead':
        for i in range(8):
            p=s.rect(30+i*45,60,22,83,D);s.move(p,['0 0','-60 0','45 0','0 0'],times=[0,.3,.7,1])
        p=s.circle(151,119,15,C);s.anim(p,'cx',[151,124,182,151],[0,.3,.7,1]);s.line(160,33,160,154,W,1,stroke_dasharray='3 5');s.path('M116 89H161M153 82L161 89L153 96',C,2)
    elif key=='split-edge-indicator-springs':
        for i in range(4):caption(s,str(i+1),58+i*63,60,.6)
        r=s.rect(49,112,35,8,C);s.anim(r,'x',[49,49,49,184,175,175],[0,.1,.3,.53,.68,1]);s.anim(r,'width',[35,35,164,46,35,35],[0,.1,.3,.53,.68,1])
    else:
        lanes=2 if key=='spring-versus-tween' else 4 if key=='spring-follow' else 1
        for lane in range(lanes):
            y=59+lane*29 if lanes>1 else 100;s.line(39,y,281,y,D,1);s.line(254,y-13,254,y+13,C,1,stroke_dasharray='3 4');p=s.circle(45,y,8,W if lane==0 else C)
            if key=='retargetable-spring-continuity' or key=='spring-follow':
                def x(t,l=lane):
                    u=t-l*.018;return 45+sum(delta*spring(max(0,(u-a)*4),6,11) for a,delta in [(.08,205),(.3,-135),(.55,115),(.8,-190)])
                curve(s,p,'cx',x)
                if key=='retargetable-spring-continuity':
                    for x0 in [250,115,230,40]:s.circle(x0,143,3,C)
            elif key=='spring-versus-tween' and lane==0:curve(s,p,'cx',lambda t:45+205*ease_out(progress(t,.1,.5)))
            else:
                critical=source_id in {'s-critical','s-smooth','s-rsdefault','s-molasses'}
                heavy=source_id in {'s-heavy','s-molasses'}
                def response(t):
                    u=progress(t,.1,.85)*(1.2 if heavy else 2)
                    return (1-math.exp(-7*u)*(1+7*u)) if critical else spring(u,4 if source_id in {'s-bounce','s-wobbly'} else 6,12)
                curve(s,p,'cx',lambda t:45+205*response(t))


def _surfaces(s,key,source_id):
    if key in {'spinner-arc','ui-loading-gradient-arc','rotating-conic-border','ui-loading-orbit-trail'}:
        ring(s,color=D,width=5)
        if key=='ui-loading-orbit-trail':
            for i in range(5):
                p=s.group();theta=-i*.22;s.circle(160+49*math.cos(theta),94+49*math.sin(theta),6,C,p,opacity=1-i*.17);s.move(p,['0 160 94','360 160 94'],kind='rotate',times=[0,1])
        else:
            for i in range(1 if key=='spinner-arc' else 8):
                p=s.circle(160,94,49,'none',stroke=C,stroke_width=5,stroke_dasharray='120 188' if key=='spinner-arc' else '24 284',stroke_dashoffset=-i*20,opacity=1 if key=='spinner-arc' else 1-i*.11);s.move(p,['0 160 94','360 160 94'],kind='rotate',times=[0,1])
    elif key in {'ui-loading-bouncing-dots','ui-loading-typing-indicator','ui-loading-equalizer-bars'}:
        if key=='ui-loading-typing-indicator':s.rect(70,58,180,78,D,rx=20);s.polygon('88,130 87,148 112,132',D)
        for i in range(5 if key=='ui-loading-equalizer-bars' else 3):
            if key=='ui-loading-equalizer-bars':
                h=25+(i*23)%57;r=s.rect(94+i*29,142-h,17,h,C);s.anim(r,'height',[h,h*.4,h*.85,h],[0,.3,.6,1]);s.anim(r,'y',[142-h,142-h*.4,142-h*.85,142-h],[0,.3,.6,1])
            else:
                p=s.circle(113+i*47,96,8,C);st=.08+i*.15
                if key=='ui-loading-bouncing-dots':s.anim(p,'cy',[96,96,72,96,96],[0,st,st+.12,st+.24,1])
                else:s.anim(p,'opacity',[.25,.25,1,.25,.25],[0,st,st+.12,st+.24,1]);s.anim(p,'r',[6,6,9,6,6],[0,st,st+.12,st+.24,1])
    elif key in {'skeleton-shimmer','ui-loading-skeleton-shimmer','skeleton-resolve'}:
        g=s.group();s.rect(64,47,191,112,D,g)
        for x,y,w,h in [(78,60,30,30),(122,63,108,8),(122,80,82,6),(78,104,153,34)]:s.rect(x,y,w,h,C,g,opacity=.32)
        cid,_=s.clip(x=64,y=47,width=191,height=112);a=s.group(clip_path=f'url(#{cid})');r=s.rect(37,47,29,112,W,a,opacity=.23);s.anim(r,'x',[20,290],[0,1])
        if key=='skeleton-resolve':
            data=card(s,64,47,191,112);s.anim(g,'opacity',[1,1,0,0],[0,.32,.66,1]);s.anim(a,'opacity',[1,1,0,0],[0,.32,.66,1]);show(s,data,.32,.66);s.move(data,['0 6','0 0','0 0'],times=[0,.66,1])
    elif key=='rising-cooling-particles':
        for i in range(18):
            x=39+(i*41)%243;p=s.circle(x,163,2+i%3,C);st=i%6*.08;s.anim(p,'cy',[163,163,34,22],[0,st,.83+st*.2,1]);s.anim(p,'cx',[x,x,x+(-1 if i%2 else 1)*11,x],[0,st,.6,1]);s.anim(p,'r',[4,4,1,0],[0,st,.75,1]);s.anim(p,'opacity',[0,1,.2,0],[0,st+.01,.8,1])
    elif key in {'scan-line','scanline-and-rolling-band','rim-glow','soft-rise','soft-shrink','scroll-depth-zoom','still-image-pan-and-zoom','width-reveal'}:
        g=card(s)
        if key in {'scan-line','scanline-and-rolling-band'}:
            cid,_=s.clip(x=80,y=49,width=160,height=104);win=s.group(clip_path=f'url(#{cid})')
            if key=='scanline-and-rolling-band':
                for i in range(26):s.line(80,49+i*4,240,49+i*4,B,1,win,opacity=.6)
            r=s.rect(80,33,160,15,C,win,opacity=.25);s.anim(r,'y',[33,161],[0,1]);line=s.line(80,48,240,48,C,2,win);s.move(line,['0 -15','0 113'],times=[0,1])
        elif key=='rim-glow':
            # Dark interior and the edge alone respond.
            s.body.remove(g);s.circle(160,96,48,B);r=ring(s,r=48,width=2);s.anim(r,'stroke-width',[2,4,2],[0,.5,1]);h=ring(s,r=51,width=9);h.set('opacity','.1');s.anim(h,'opacity',[.05,.35,.05],[0,.5,1])
        elif key=='soft-shrink':
            s.anim(g,'opacity',[1,1,0,0],[0,.25,.65,1]);scale_about(s,g,['1 1','1 1','.8 .8','.8 .8'],[0,.25,.65,1])
        elif key=='soft-rise':
            b=blur(s,g,5);s.anim(b,'stdDeviation',[5,0,0],[0,.65,1]);show(s,g,.04,.65)
            if source_id=='soft-rise':s.move(g,['0 25','0 0','0 0'],times=[0,.65,1])
            else:scale_about(s,g,['.7 .7','1 1','1 1'],[0,.65,1])
        elif key=='width-reveal':
            p=s.group(transform='translate(80 0)');s.body.remove(g);p.append(g);g.set('transform','translate(-80 0)');q=s.group(p);p.remove(g);q.append(g);s.move(q,['.02 1','1.08 1','1 1','1 1'],kind='scale',times=[0,.6,.75,1]);show(s,g,.05,.6)
        else:
            cid,_=s.clip(x=48,y=33,width=224,height=130);s.body.remove(g);win=s.group(clip_path=f'url(#{cid})');win.append(g)
            scale_about(s,g,['1 1','1.12 1.12'] if key=='still-image-pan-and-zoom' else ['.78 .78','1 1','1 1'],[0,1] if key=='still-image-pan-and-zoom' else [0,.75,1])
            if key=='still-image-pan-and-zoom':s.move(g,['0 0','-12 -3'],times=[0,1])
            else:s.anim(g,'opacity',[.45,1,1],[0,.75,1])
    elif key=='velocity-skew':
        for i in range(3):g,_=caption(s,'MOTION',58,41+i*43,.8);s.move(g,['0','-9','7','0'],kind='skewY',times=[0,.35,.65,1])
    elif key=='temporal-grain-overlay':
        card(s)
        for i in range(120):
            p=s.circle(42+(i*67)%239,31+(i*43)%130,.7,W,opacity=.12);s.anim(p,'cx',[42+((i*67+n*23)%239) for n in range(5)],[0,.25,.5,.75,1],discrete=True);s.anim(p,'cy',[31+((i*43+n*31)%130) for n in range(5)],[0,.25,.5,.75,1],discrete=True)
    elif key=='translucent-pigment-wash':
        for i in range(4):
            g=s.group(transform=f'translate({115+i*28} {79+i%2*31})');q=s.group(g);p=s.path('M-48 -18Q-35 -56 3 -30Q46 -55 49 -5Q68 36 17 35Q-36 52 -48 -18Z',C,2,q,fill=C,opacity=.16);s.move(q,['.2 .2','1 1','1 1'],kind='scale',times=[0,.58+i*.09,1])
    elif key=='resting-ambient-loops':
        caption(s,'HOLD',101,82)
        for i in range(12):p=s.circle(35+(i*47)%250,32+(i*43)%128,2,C,opacity=.25);s.anim(p,'cy',[32+(i*43)%128,18+(i*43)%128],[0,1])
    else:raise ValueError('Unknown explicit surface '+key)


def _scene_change(s,key,source_id):
    if key in {'semantic-shape-bridge','rotate-reveal','swapping-square-loader','stepped-paper-layer-arrival'}:
        if key=='semantic-shape-bridge':
            # One object bridges two scenes: a circle travels into a rounded square.
            a=s.group();s.rect(35,36,250,128,B,a,stroke=D,stroke_width=1)
            caption(s,'A',239,54,.65,parent=a)
            b=s.group();s.rect(35,36,250,128,'#123f48',b,stroke=C,stroke_width=1)
            caption(s,'B',68,123,.65,parent=b)
            cut=[0,.59,.6,.94,.941,1]
            s.anim(a,'opacity',[1,1,0,0,1,1],cut,discrete=True)
            s.anim(b,'opacity',[0,0,1,1,0,0],cut,discrete=True)
            radius=32;delta=math.pi/4;k=4/3*math.tan(delta/4)*radius
            angle=-5*math.pi/8
            circle=f'M{radius*math.cos(angle):.3f} {radius*math.sin(angle):.3f}'
            for index in range(8):
                start=angle+index*delta;end=start+delta
                circle+=f'C{radius*math.cos(start)-k*math.sin(start):.3f} {radius*math.sin(start)+k*math.cos(start):.3f} {radius*math.cos(end)+k*math.sin(end):.3f} {radius*math.sin(end)-k*math.cos(end):.3f} {radius*math.cos(end):.3f} {radius*math.sin(end):.3f}'
            circle+='Z'
            square='M-20 -32C-6.667 -32 6.667 -32 20 -32C26.627 -32 32 -26.627 32 -20C32 -6.667 32 6.667 32 20C32 26.627 26.627 32 20 32C6.667 32 -6.667 32 -20 32C-26.627 32 -32 26.627 -32 20C-32 6.667 -32 -6.667 -32 -20C-32 -26.627 -26.627 -32 -20 -32Z'
            bridge=s.group();p=s.path(circle,C,2,bridge,fill=B)
            times=[0,.16,.62,.94,.941,1]
            s.anim(p,'d',[circle,circle,square,square,circle,circle],times)
            s.move(bridge,['96 100','96 100','224 100','224 100','96 100','96 100'],times=times)
            s.anim(p,'fill',[B,B,C,C,B,B],cut,discrete=True)
            s.anim(p,'stroke',[C,C,W,W,C,C],cut,discrete=True)
        elif key=='rotate-reveal':
            s.line(85,43,85,156,W,1,stroke_dasharray='3 4');p=s.path('M85 57L87 47V153L85 143Z',C,2,fill=D);s.anim(p,'d',['M85 57L87 47V153L85 143Z','M85 47L238 47V153L85 153Z','M85 47L238 47V153L85 153Z'],[0,.65,1]);show(s,p,.05,.65)
        elif key=='swapping-square-loader':
            points=[(122,59),(175,59),(175,111),(122,111)]
            for i,(x,y) in enumerate(points):
                p=s.rect(x,y,32,32,C if i==0 else W);n=points[(i+1)%4];s.anim(p,'x',[x,x,n[0],n[0]],[0,.1+i*.18,.26+i*.18,1]);s.anim(p,'y',[y,y,n[1],n[1]],[0,.1+i*.18,.26+i*.18,1])
        else:
            for i in range(4):
                g=s.group(transform=f'translate({143+i*9} {81+i*12})');q=s.group(g);s.rect(-58,-31,116,62,B,q,opacity=.3);s.rect(-62,-36,116,62,C if i%2 else W,q);st=i*.13;s.move(q,['.02 .02','.02 .02','1.12 1.12','1 1','1 1'],kind='scale',times=[0,st,st+.18,st+.27,1],discrete=True)
        return
    a=s.group();s.rect(34,34,252,132,D,a);s.circle(100,98,31,W,a);b=s.group();s.rect(34,34,252,132,C,b);s.rect(190,73,49,49,B,b)
    if key=='scene-opacity-crossfade':s.anim(a,'opacity',[1,0,0,1],[0,.4,.65,1]);s.anim(b,'opacity',[0,1,1,0],[0,.4,.65,1])
    elif key in {'whip-hidden-cut','whip-camera-accent'}:
        if key=='whip-hidden-cut':s.anim(a,'opacity',[1,1,0,0],[0,.42,.43,1],discrete=True);s.anim(b,'opacity',[0,0,1,1],[0,.42,.43,1],discrete=True)
        else:s.body.remove(b)
        for g in ([a,b] if key=='whip-hidden-cut' else [a]):
            s.move(g,['0 0','0 0','-275 0','0 0','0 0'],times=[0,.3,.44,.58,1]);f=blur(s,g,0);s.anim(f,'stdDeviation',[0,0,6,0,0],[0,.3,.44,.58,1])
    elif key=='ripple-reveal':
        s.body.remove(a);cid,r=s.clip(tag='circle',cx=160,cy=100,r=0);b.set('clip-path',f'url(#{cid})');s.anim(r,'r',[0,0,160,160],[0,.14,.65,1]);
        for i in range(2):p=ring(s,r=4,width=2);s.anim(p,'r',[4,4,110,110],[0,.12+i*.05,.65+i*.05,1]);s.anim(p,'opacity',[0,1,0,0],[0,.12+i*.05,.65+i*.05,1])
    elif key in {'rectangular-aperture-reveal','shaped-aperture-reveal'}:
        if key=='rectangular-aperture-reveal':
            cid,r=s.clip(x=160,y=100,width=0,height=0);s.anim(r,'x',[160,34],[0,1]);s.anim(r,'y',[100,34],[0,1]);s.anim(r,'width',[0,252],[0,1]);s.anim(r,'height',[0,132],[0,1])
        else:
            cid,r=s.clip(tag='path',d='M0 28C-69 -12 -23 -57 0 -23C24 -57 70 -12 0 28Z')
            next(node for node in s.defs if node.get('id')==cid).set('transform','translate(160 100)')
            s.move(r,['.01 .01','5 5'],kind='scale',times=[0,1])
        b.set('clip-path',f'url(#{cid})')
    elif key in {'split-reveal','slatted-reveal','slice-reveal','tiled-cover-sequence'}:
        s.body.remove(b)
        if key=='split-reveal':
            # The foreground cover leaves from the centre seam in opposite directions.
            s.body.remove(a);s.body.append(b)
            for i in range(2):p=s.rect(34+126*i,34,126,132,D);s.move(p,['0 0',f'{-130 if i==0 else 130} 0',f'{-130 if i==0 else 130} 0'],times=[0,.65,1])
        elif key=='tiled-cover-sequence':
            s.anim(a,'opacity',[1,1,0,0],[0,.48,.49,1],discrete=True);s.body.append(b);s.anim(b,'opacity',[0,0,1,1],[0,.48,.49,1],discrete=True)
            for row in range(3):
                for col in range(6):p=s.rect(34+col*42,34+row*44,43,45,W);st=(row+col)*.035;s.anim(p,'opacity',[0,0,1,1,0,0],[0,.04+st,.1+st,.56+st,.64+st,1])
        else:
            for i in range(7 if key=='slatted-reveal' else 4):
                n=7 if key=='slatted-reveal' else 4
                cid,cl=s.clip(x=34+i*252/n if key=='slatted-reveal' else 34,y=34 if key=='slatted-reveal' else 34+i*132/n,width=252/n if key=='slatted-reveal' else 252,height=132 if key=='slatted-reveal' else 132/n)
                g=s.group(clip_path=f'url(#{cid})');content=s.group(g);s.rect(34,34,252,132,C,content);s.rect(190,73,49,49,B,content);st=.06+i*.045
                if key=='slatted-reveal':s.anim(cl,'width',[0,0,252/n,252/n],[0,st,st+.22,1])
                else:s.move(content,[f'{(-1 if i%2 else 1)*42} 0',f'{(-1 if i%2 else 1)*42} 0','0 0','0 0'],times=[0,st,.64,1]);show(s,g,st,st+.08)


def _interfaces(s,key,source_id):
    if key in {'rounded-status-island','shared-element','ui-navigation-hero-expand','ui-navigation-card-flip','ui-navigation-spring-sheet','ui-navigation-parallax-push','ui-navigation-staggered-reveal','route-slide','sidebar-reveal','section-snap','reorder-drag','stacked-notice-lifecycle','swipe-actions','swipe-dismiss','submit-success','sticky-pin','scroll-progress','synchronised-ring-counter','synchronized-statistic-reveal','tab-indicator','tab-selection-transfer'}:
        _layout(s,key,source_id);return
    if key in {'stateful-toggle-transition','toggle-thumb-transfer','switch-state-spring'}:
        if source_id=='catalog-ui-control-day-night':
            track=s.rect(69,58,182,80,D,rx=40);s.anim(track,'fill',[D,D,'#146b78','#146b78'],[0,.15,.65,1])
            stars=s.group()
            for x,y in [(171,77),(207,101),(189,121)]:s.path(f'M{x-3} {y}H{x+3}M{x} {y-3}V{y+3}',W,1.5,stars)
            s.anim(stars,'opacity',[1,1,0,0],[0,.15,.55,1])
            cloud=s.group();s.circle(108,105,13,W,cloud);s.circle(122,98,16,W,cloud);s.circle(139,106,11,W,cloud)
            s.anim(cloud,'opacity',[0,0,.65,.65],[0,.32,.65,1])
            thumb=s.group();s.move(thumb,['103 98','103 98','216 98','216 98'],times=[0,.15,.65,1])
            moon=s.group(thumb);s.circle(0,0,24,W,moon);s.circle(10,-8,21,D,moon)
            s.anim(moon,'opacity',[1,1,0,0],[0,.15,.6,1])
            sun=s.group(thumb);s.circle(0,0,17,C,sun)
            for i in range(8):
                a=i*math.pi/4;s.line(22*math.cos(a),22*math.sin(a),27*math.cos(a),27*math.sin(a),C,2,sun)
            s.anim(sun,'opacity',[0,0,1,1],[0,.35,.65,1])
            return
        s.rect(93,68,134,54,D,rx=27);p=s.ellipse(119,95,21,21,W);s.anim(p,'cx',[119,119,203,196,201,201],[0,.1,.5,.6,.7,1]);r=s.rect(93,68,134,54,C,rx=27,opacity=0);s.anim(r,'opacity',[0,0,.5,.5],[0,.14,.6,1]);s.body.remove(p);s.body.append(p)
        if source_id!='catalog-ui-control-day-night':s.anim(p,'rx',[21,17,30,20,21,21],[0,.1,.4,.6,.7,1]);s.anim(p,'ry',[21,24,16,22,21,21],[0,.1,.4,.6,.7,1])
        caption(s,'ON',137,145,.7);return
    if key in {'ui-button-heartbeat','ui-button-tap-ripple','ui-feedback-emoji-bar'}:
        if key=='ui-feedback-emoji-bar':
            for i in range(5):p=s.circle(61+i*50,103,15,C if i==2 else W);s.anim(p,'cy',[103,103,83 if i==2 else 103,83 if i==2 else 103],[0,.2,.5,1]);s.anim(p,'r',[15,15,21 if i==2 else 12,21 if i==2 else 12],[0,.2,.5,1]);s.anim(p,'opacity',[1,1,1 if i==2 else .4,1 if i==2 else .4],[0,.2,.5,1])
        else:
            s.rect(78,64,164,65,D,rx=15);caption(s,'TAP',119,83,.85)
            if key=='ui-button-heartbeat':
                g=s.group(transform='translate(160 96)');q=s.group(g);s.path('M-22 -9Q-12 -30 0 -12Q15 -30 23 -9Q30 6 0 29Q-30 6 -22 -9Z',C,2,q,fill=C);s.move(q,['1 1','1.18 1.18','1 1','1.12 1.12','1 1','1 1'],kind='scale',times=[0,.12,.2,.29,.38,1])
            else:
                cid,_=s.clip(x=78,y=64,width=164,height=65,rx=15);win=s.group(clip_path=f'url(#{cid})');p=s.circle(142,94,0,C,win,opacity=.5);s.anim(p,'r',[0,0,118,118],[0,.12,.55,1]);s.anim(p,'opacity',[0,.6,0,0],[0,.12,.55,1])
        return
    if key in {'svg-gooey-merge','soft-merge','svg-gradient-flow','svg-path-morph','svg-trim-path','ui-material-gel-button-split','ui-material-clay-icon-morph','ui-material-membrane-press','ui-material-glass-crack-recover','ui-material-magnetic-fluid','ui-material-cloth-wave','ui-material-frost-melt','ui-material-chromatic-glass-edge','ui-material-metallic-foil','ui-material-oil-slick'}:
        _materials(s,key,source_id);return
    if key in {'ui-spatial-cursor-raycast','ui-spatial-infinite-canvas-jump','ui-spatial-magnetic-constellation','ui-spatial-perspective-dock','ui-spatial-spatial-search','ui-spatial-tooltip-orbit'}:
        _spatial(s,key,source_id);return
    raise ValueError('Missing explicit C interface '+key)


def _layout(s,key,source_id):
    if key=='rounded-status-island':
        r=s.rect(139,66,42,42,D,rx=21);s.anim(r,'x',[139,139,65,65,139],[0,.1,.36,.74,1]);s.anim(r,'width',[42,42,190,190,42],[0,.1,.36,.74,1]);g,_=caption(s,'STATUS',97,79,.65);s.anim(g,'opacity',[0,0,1,1,0,0],[0,.36,.42,.68,.74,1])
    elif key in {'shared-element','ui-navigation-hero-expand'}:
        for i in range(3):s.rect(39+i*82,88,65,43,D)
        r=s.rect(39,88,65,43,C);s.anim(r,'x',[39,39,58,58],[0,.15,.65,1]);s.anim(r,'y',[88,88,35,35],[0,.15,.65,1]);s.anim(r,'width',[65,65,204,204],[0,.15,.65,1]);s.anim(r,'height',[43,43,126,126],[0,.15,.65,1]);g,_=caption(s,'DETAIL',80,107,.8);show(s,g,.6,.75)
    elif key in {'route-slide','ui-navigation-parallax-push','section-snap'}:
        cid,_=s.clip(x=49,y=32,width=222,height=133);win=s.group(clip_path=f'url(#{cid})');g=s.group(win)
        vertical=key=='section-snap'
        for i in range(2):s.rect(49 if vertical else 49+i*222,32+i*133 if vertical else 32,222,133,D if i==0 else C,g);caption(s,str(i+1),140 if vertical else 140+i*222,78+i*133 if vertical else 78,parent=g,color=W if i==0 else B)
        if vertical:s.move(g,['0 0','0 -45','0 0','0 -85','0 -133','0 -133'],times=[0,.15,.32,.55,.75,1]);s.line(39,98,276,98,W,1,stroke_dasharray='3 5')
        else:s.move(g,['0 0','-222 0','-222 0','0 0'],times=[0,.4,.65,1])
    elif key=='ui-navigation-card-flip':
        a=card(s);b=card(s,color='#135861');s.move(a,['1 1','1 .99','.01 1','.01 1'],kind='scale',times=[0,.1,.45,1]);s.anim(a,'opacity',[1,1,0,0],[0,.44,.45,1]);s.move(b,['.01 1','.01 1','1 1','1 1'],kind='scale',times=[0,.45,.78,1]);show(s,b,.45,.5);caption(s,'BACK',104,136,.7)
    elif key in {'sidebar-reveal','ui-navigation-spring-sheet'}:
        card(s,48,32,224,133);shade=s.rect(48,32,224,133,B,opacity=0);s.anim(shade,'opacity',[0,0,.68,.68],[0,.18,.55,1]);p=s.rect(48,32,95,133,D) if key=='sidebar-reveal' else s.rect(48,82,224,83,D)
        s.move(p,['-100 0','-100 0','0 0','0 0'],times=[0,.12,.55,1]) if key=='sidebar-reveal' else s.move(p,['0 100','0 100','0 -4','0 0','0 0'],times=[0,.12,.5,.6,1])
    elif key in {'ui-navigation-staggered-reveal','reorder-drag','stacked-notice-lifecycle','swipe-actions','swipe-dismiss'}:
        for i in range(4):
            g=s.group();s.rect(63,33+i*32,198,25,D,g);caption(s,str(i+1),77,36+i*32,.55,parent=g)
            if key=='reorder-drag':s.move(g,['0 0','0 0',f'0 {64 if i==1 else -32 if i>1 else 0}',f'0 {64 if i==1 else -32 if i>1 else 0}'],times=[0,.14,.65,1])
            elif key=='stacked-notice-lifecycle':s.move(g,[f'0 {96-i*32}',f'0 {96-i*32}','0 0','0 0'],times=[0,.08+i*.14,.45+i*.14,1]);show(s,g,.08+i*.14,.15+i*.14)
            elif key=='ui-navigation-staggered-reveal':show(s,g,.07+i*.14,.17+i*.14);s.move(g,['0 20','0 0','0 0'],times=[0,.17+i*.14,1])
            elif i==1:
                s.rect(192,65,69,25,C);s.body.remove(g);s.body.append(g);s.move(g,['0 0',('-78 0' if key=='swipe-actions' else '260 0'),('-78 0' if key=='swipe-actions' else '260 0')],times=[0,.6,1]);
                if key=='swipe-dismiss':s.anim(g,'opacity',[1,1,0,0],[0,.3,.65,1])
            elif key=='swipe-dismiss' and i>1:s.move(g,['0 0','0 0','0 -32','0 -32'],times=[0,.6,.85,1])
    elif key=='sticky-pin':
        s.rect(172,38,104,123,D);s.circle(224,99,21,C)
        for i in range(4):g,_=caption(s,str(i+1),66,35+i*40,.7);s.move(g,['0 0','0 -80','0 -80'],times=[0,.75,1])
    elif key in {'scroll-progress','synchronised-ring-counter','synchronized-statistic-reveal'}:
        circular=key=='synchronised-ring-counter';n=87 if circular else 100
        if circular:
            ring(s,color=D);p=ring(s);p.set('pathLength','100');p.set('stroke-dasharray','100 100');p.set('transform','rotate(-90 160 94)');s.anim(p,'stroke-dashoffset',[100,100,100-n,100-n],[0,.1,.75,1])
        else:s.rect(43,124,234,12,D);p=s.rect(43,124,0,12,C);s.anim(p,'width',[0,0,234,234],[0,.1,.75,1])
        counter(s,lambda t:round(n*progress(t,.1,.75)),112,81,.95)
        caption(s,'%',188,87,.65)
    elif key=='submit-success':
        s.rect(73,66,176,62,D);a,_=caption(s,'SEND',102,83,.85);b,_=caption(s,'WAIT',102,83,.85);c=s.check(126,76);s.anim(a,'opacity',[1,1,0,0],[0,.18,.2,1]);s.anim(b,'opacity',[0,0,1,1,0,0],[0,.19,.21,.59,.61,1]);show(s,c,.62,.73)
        if source_id=='upload-progress-state':s.rect(62,140,196,7,D);p=s.rect(62,140,0,7,C);s.anim(p,'width',[0,0,196,196],[0,.1,.59,1])
    elif key in {'tab-indicator','tab-selection-transfer'}:
        for i,v in enumerate(['ONE','TWO','THREE']):caption(s,v,45+i*85,58,.65)
        if source_id=='catalog-ui-control-tint-shift':
            p=s.rect(126,48,75,39,C,opacity=0);s.anim(p,'opacity',[0,0,.25,.25],[0,.2,.6,1])
        elif source_id=='catalog-ui-control-pill-indicator':
            p=s.rect(40,48,75,39,C,rx=19,opacity=.35)
            s.body.remove(p);s.body.insert(1,p)
            s.anim(p,'x',[40,40,125,125],[0,.15,.65,1])
        elif source_id=='catalog-ui-control-liquid-blob':
            p=s.group(opacity=.45);s.body.remove(p);s.body.insert(1,p)
            a=s.circle(77,67,19,C,p);b=s.circle(77,67,4,C,p)
            transfer=lambda t:ease_in_out(progress(t,.15,.65))
            s.sample(a,'r',lambda t:19*(1-transfer(t)))
            s.sample(b,'r',lambda t:4+15*transfer(t));s.sample(b,'cx',lambda t:77+85*transfer(t))
            neck=s.path('M77 48L77 86Z',C,0,p,fill=C)
            def liquid(t):
                f=transfer(t);x=77+85*f;m=(77+x)/2;w=max(1,8*(1-f))
                return f'M77 48Q{m:.3f} {67-w:.3f} {x:.3f} 48L{x:.3f} 86Q{m:.3f} {67+w:.3f} 77 86Z'
            s.sample(neck,'d',liquid);s.anim(neck,'opacity',[0,0,1,1,0,0],[0,.15,.18,.5,.6,1])
        elif source_id=='catalog-ui-control-jumping-dot':
            p=s.circle(77,105,5,C);s.anim(p,'cx',[77,77,116,162,162],[0,.2,.4,.6,1]);s.anim(p,'cy',[105,105,77,105,105],[0,.2,.4,.6,1])
        elif source_id=='catalog-ui-material-liquid-tab-bridge':
            transfer=lambda t:ease_in_out(progress(t,.14,.69))
            old=s.circle(77,105,11,C);new=s.circle(77,105,3,C)
            s.sample(old,'r',lambda t:max(0,11*(1-transfer(t))))
            s.sample(new,'r',lambda t:3+8*transfer(t))
            s.sample(new,'cx',lambda t:77+85*transfer(t))
            neck=s.path('M77 94C77 94 77 101 77 101C77 101 77 94 77 94L77 116C77 116 77 109 77 109C77 109 77 116 77 116Z',C,0,fill=C)
            def bridge(t):
                p=transfer(t);d=85*p;x=77+d;m=77+d*.5;w=max(.5,5*(1-p))
                return (f'M77 94C{77+d*.3:.3f} 94 {77+d*.35:.3f} {105-w:.3f} {m:.3f} {105-w:.3f}'
                        f'C{77+d*.65:.3f} {105-w:.3f} {77+d*.7:.3f} 94 {x:.3f} 94L{x:.3f} 116'
                        f'C{77+d*.7:.3f} 116 {77+d*.65:.3f} {105+w:.3f} {m:.3f} {105+w:.3f}'
                        f'C{77+d*.35:.3f} {105+w:.3f} {77+d*.3:.3f} 116 77 116Z')
            s.sample(neck,'d',bridge)
            s.anim(neck,'opacity',[0,0,1,1,0,0],[0,.14,.17,.54,.6,1])
        else:
            p=s.rect(51,104,56,5,C);s.anim(p,'x',[51,51,51,137,137],[0,.15,.35,.65,1]);s.anim(p,'width',[56,56,142,56,56],[0,.15,.35,.65,1])
    else:raise ValueError('Missing layout '+key)


def _materials(s,key,source_id):
    if key in {'svg-gooey-merge','soft-merge','ui-material-gel-button-split'}:
        split=key=='ui-material-gel-button-split';ink=source_id=='catalog-ui-material-ink-adhesion'
        if ink:
            s.rect(91,41,138,15,W,rx=2)
            pool=s.ellipse(160,139,52,9,C);s.anim(pool,'rx',[52,52,86,86],[0,.58,.77,1])
            neck=s.path('M142 55C149 66 151 62 151 74Q160 84 169 74C169 62 171 66 178 55Z',C,0,fill=C)
            def adhesive(t):
                p=progress(t,.12,.45);y=76+24*p;w=9-8*p
                return (f'M142 55C{158-w:.3f} 66 {160-w:.3f} {y-14:.3f} {160-w:.3f} {y-2:.3f}'
                        f'Q160 {y+8:.3f} {160+w:.3f} {y-2:.3f}'
                        f'C{160+w:.3f} {y-14:.3f} {162+w:.3f} 66 178 55Z')
            s.sample(neck,'d',adhesive);s.anim(neck,'opacity',[1,1,0,0],[0,.43,.46,1])
            drop=s.ellipse(160,76,8,11,C)
            s.sample(drop,'cy',lambda t:76+24*progress(t,.12,.45)+37*progress(t,.45,.68)**2)
            s.anim(drop,'opacity',[1,1,0,0],[0,.66,.7,1])
        else:
            g=s.group();a=s.circle(103,97,29,C,g);b=s.circle(217,97,29,C,g);neck=s.path('M133 86Q160 105 187 86V108Q160 90 133 108Z',C,0,g,fill=C)
            if split:
                s.anim(a,'cx',[147,147,103,103],[0,.1,.6,1]);s.anim(b,'cx',[173,173,217,217],[0,.1,.6,1]);s.anim(neck,'opacity',[1,1,0,0],[0,.3,.6,1])
            else:
                s.anim(a,'cx',[103,103,139,139,103],[0,.12,.45,.72,1]);s.anim(b,'cx',[217,217,181,181,217],[0,.12,.45,.72,1]);s.anim(neck,'opacity',[0,0,1,1,0],[0,.25,.4,.72,1])
                if key=='soft-merge':caption(s,'A+B',117,143,.7)
    elif key in {'svg-gradient-flow','svg-trim-path'}:
        d='M40 130C88 22 130 153 184 70S247 28 280 100';s.path(d,D,5)
        if source_id=='sh-march':p=s.path(d,C,3,stroke_dasharray='8 7');s.anim(p,'stroke-dashoffset',[0,-30],[0,1])
        else:
            for j in range(8 if key=='svg-gradient-flow' else 1):p=s.path(d,W if j==0 else C,5 if key=='svg-gradient-flow' else 4,pathLength=1,stroke_dasharray='.045 .955' if key=='svg-gradient-flow' else '.22 .78',opacity=1-j*.1);s.anim(p,'stroke-dashoffset',[.08+j*.025,-1+j*.025],[0,1])
    elif key=='svg-path-morph':
        p=s.path('M160 45C229 45 229 147 160 147C91 147 91 45 160 45Z',C,3,fill=D);s.anim(p,'d',['M160 45C229 45 229 147 160 147C91 147 91 45 160 45Z','M160 37C195 68 229 95 160 159C111 115 91 80 160 37Z','M160 45C229 45 229 147 160 147C91 147 91 45 160 45Z'],[0,.55,1])
    elif key=='ui-material-membrane-press':
        p=s.path('M45 98Q160 98 275 98',C,4);s.anim(p,'d',['M45 98Q160 98 275 98','M45 98Q160 98 275 98','M45 98Q160 166 275 98','M45 98Q160 76 275 98','M45 98Q160 104 275 98','M45 98Q160 98 275 98'],[0,.12,.4,.57,.7,1]);finger=s.circle(160,45,9,W);s.anim(finger,'cy',[45,45,118,45,45],[0,.12,.4,.6,1]);s.circle(45,98,5,W);s.circle(275,98,5,W)
    elif key=='ui-material-glass-crack-recover':
        s.rect(70,41,180,117,D);p=s.path('M160 96L122 49M160 96L198 55M160 96L225 122M160 96L149 151M160 96L88 122M122 49L104 65',W,2,pathLength=1,stroke_dasharray=1);s.anim(p,'stroke-dashoffset',[1,1,0,0,1,1],[0,.15,.33,.6,.85,1])
    elif key=='ui-material-clay-icon-morph':
        r=s.rect(107,46,106,106,C,rx=14);s.anim(r,'rx',[14,14,53,53],[0,.18,.6,1]);s.anim(r,'height',[106,119,96,106,106],[0,.2,.42,.62,1]);s.move(r,['0 160 99','90 160 99','90 160 99'],kind='rotate',times=[0,.6,1])
    elif key=='ui-material-magnetic-fluid':
        s.circle(160,98,30,C);s.circle(252,77,10,W)
        for i in range(12):
            a=i*math.tau/12;g=s.group(transform=f'translate(160 98) rotate({i*30})');p=s.path('M25 -6L45 0L25 6Z',C,0,g,fill=C);amp=max(0,math.cos(a))*1.3;s.move(p,['.4 1',f'{.4+amp} 1','.4 1'],kind='scale',times=[0,.5,1])
    elif key=='ui-material-cloth-wave':
        for i in range(12):p=s.rect(51+i*18,64,18,72,C if i%2 else D,rx=0);st=i*.035;s.move(p,['0 0','0 0','0 -17','0 14','0 0','0 0'],times=[0,st,st+.17,st+.31,st+.47,1])
    elif key=='ui-material-frost-melt':
        card(s,color='#145b65');cover=s.rect(80,49,160,104,W,opacity=.6);cid,p=s.clip(tag='circle',cx=160,cy=100,r=100);cover.set('clip-path',f'url(#{cid})');s.anim(p,'r',[100,100,0,0],[0,.17,.72,1])
    elif key=='ui-material-chromatic-glass-edge':
        s.rect(77,43,166,118,D,opacity=.55)
        for i,color in enumerate([C,'#e5a2b4']):p=s.rect(77,43,166,118,'none',stroke=color,stroke_width=3);s.move(p,['0 0',f'{-7 if i else 7} 0',f'{7 if i else -7} 0','0 0'],times=[0,.3,.6,1])
    elif key=='ui-material-oil-slick':
        for i in range(3):s.rect(39+i*83,67,76,60,D,rx=14)
        def contour(t):
            pts=[]
            for j in range(25):
                a=j*math.tau/24;r=1+.09*math.sin(3*a+math.tau*t)+.06*math.cos(5*a-math.tau*t)
                pts.append(f'{160+43*r*math.cos(a):.3f} {97+33*r*math.sin(a):.3f}')
            return 'M'+'L'.join(pts)+'Z'
        p=s.path(contour(0),C,2,fill='#125765');s.sample(p,'d',contour,count=25)
        cid,mask=s.clip(tag='path',d=contour(0));s.sample(mask,'d',contour,count=25)
        win=s.group(clip_path=f'url(#{cid})')
        for i,color in enumerate([W,C,'#ad9fe9']):
            band=s.path('M110 95Q160 55 210 95',color,4,win,opacity=.6)
            s.sample(band,'d',lambda t,i=i:f'M110 {83+i*15:.3f}Q160 {53+i*15+18*math.sin(math.tau*t+i):.3f} 210 {96+i*12:.3f}',count=37)
        for i,value in enumerate(['ONE','TWO','END']):caption(s,value,52+i*83,86,.6)
    else:
        p=card(s);cid,_=s.clip(x=80,y=49,width=160,height=104);win=s.group(clip_path=f'url(#{cid})')
        for i in range(6):r=s.rect(20+i*38,39,17,124,[D,C,W][i%3],win,opacity=.25+i*.1);s.anim(r,'x',[20+i*38,120+i*38,70+i*38],[0,.55,1])
        if key=='ui-material-metallic-foil':s.move(p,['-9 160 100','9 160 100','0 160 100'],kind='rotate',times=[0,.5,1])


def _spatial(s,key,source_id):
    if key=='ui-spatial-cursor-raycast':
        s.circle(53,145,7,W);r=s.rect(200,46,75,68,D,stroke=D,stroke_width=2);p=s.path('M53 145L216 86',C,3,pathLength=1,stroke_dasharray=1);s.anim(p,'stroke-dashoffset',[1,1,0,0],[0,.1,.4,1]);s.anim(r,'stroke',[D,D,C,C],[0,.4,.43,1])
    elif key=='ui-spatial-infinite-canvas-jump':
        cid,_=s.clip(x=35,y=30,width=250,height=134);win=s.group(clip_path=f'url(#{cid})');g=s.group(win)
        for i,x in enumerate([45,230,405]):s.rect(x,57+i%2*33,77,65,C if i==1 else D,g);caption(s,str(i+1),x+27,75+i%2*33,.8,parent=g)
        s.move(g,['0 0','-60 -9','-180 -28','-180 -28'],times=[0,.35,.65,1]);q=s.group(g);objs=list(g)[:-1]
        for a in objs:g.remove(a);q.append(a)
        s.move(q,['1 1','.7 .7','1 1','1 1'],kind='scale',times=[0,.35,.65,1])
    elif key=='ui-spatial-magnetic-constellation':
        pts=[(61,125),(102,47),(219,56),(266,133),(167,153)];g=s.group(transform='translate(160 100)');q=s.group(g)
        for i,(x,y) in enumerate(pts):s.circle(x-160,y-100,7,C,q);xx,yy=pts[(i+1)%len(pts)];s.line(x-160,y-100,xx-160,yy-100,D,2,q)
        s.move(q,['1 1','.62 .62','.62 .62','1 1'],kind='scale',times=[0,.38,.66,1]);s.circle(160,100,8,W)
    elif key=='ui-spatial-perspective-dock':
        s.rect(38,109,245,20,D)
        for i in range(5):p=s.circle(63+i*49,94,13,C if i==2 else W);amp=1.6-abs(i-2)*.22;s.anim(p,'r',[13,13*amp,13*amp,13],[0,.35,.65,1]);s.anim(p,'cy',[94,78+abs(i-2)*4,78+abs(i-2)*4,94],[0,.35,.65,1])
    elif key=='ui-spatial-spatial-search':
        s.rect(68,37,184,31,D);caption(s,'SEARCH',102,43,.6)
        for i in range(3):p=s.rect(45+i*83,97,68,58,C if i==1 else D);s.anim(p,'y',[50,50,97,97],[0,.12+i*.12,.36+i*.12,1]);show(s,p,.12+i*.12,.36+i*.12)
    else:
        s.circle(160,99,12,W);g=s.group();s.rect(0,0,75,34,D,g,stroke=C,stroke_width=2);caption(s,'INFO',7,7,.55,parent=g);s.move(g,['56 34','192 34','200 115','50 118','56 34'],times=[0,.25,.5,.75,1])


BINDINGS={'random-tilt-scale': ['tx-random-tilt-scale-in'],
 'rating-reveal': ['catalog-game-reward-three-star', 'catalog-ui-feedback-star-rating'],
 'reading-hold': ['t-read'],
 'recognition-point-word-flash': ['tx-rsvp-flash'],
 'recoil': ['recoil'],
 'rectangular-aperture-reveal': ['tr-inset'],
 'reorder-drag': ['reorder-drag'],
 'resource-collection': ['catalog-game-hud-coin-collect', 'catalog-game-reward-currency-rain'],
 'resource-threshold': ['catalog-data-story-threshold-wave',
                        'catalog-game-hud-resource-cap',
                        'catalog-game-hud-stamina-pulse'],
 'resting-ambient-loops': ['ambient-hold', 'lp-holdcycle'],
 'result-stamp': ['catalog-game-impact-fx-mission-stamp', 'catalog-game-reward-new-record'],
 'retained-selection': ['catalog-game-hud-party-status', 'catalog-ui-control-check-draw'],
 'retargetable-spring-continuity': ['s-track'],
 'reversed-fade-slide': ['tx-char-exit-up', 'tx-fade-down-out', 'tx-reverse-erase'],
 'rim-glow': ['rim-glow'],
 'ripple-reveal': ['ripple-reveal'],
 'rising-cooling-particles': ['pt-embers'],
 'rotate-reveal': ['rotate-reveal'],
 'rotating-conic-border': ['lp-conic'],
 'rounded-status-island': ['ui-island'],
 'route-slide': ['route-slide'],
 'rubber-band-deformation': ['tx-jelly-rubber-band'],
 'rule-led-credit-grid': ['tx-racing-credits'],
 'sampled-drawing-cadence': ['e-steps', 't-twos'],
 'sampled-line-redrawing': ['lp-boil'],
 'scaling-countdown': ['tx-countdown-zoom'],
 'scan-line': ['scan-line'],
 'scanline-and-rolling-band': ['lk-crt'],
 'scatter-and-reassemble': ['tx-explode-scatter-out', 'tx-scatter-assemble'],
 'scene-opacity-crossfade': ['tr-dissolve', 'view-crossfade'],
 'score-cell-flip': ['tx-score-update'],
 'scroll-depth-zoom': ['scroll-depth-zoom'],
 'scroll-linked-text-clip': ['tx-scroll-clip-write'],
 'scroll-marquee': ['scroll-marquee'],
 'scroll-paragraph-focus': ['tx-scroll-blur-tilt'],
 'scroll-parallax-baselines': ['tx-parallax-lines'],
 'scroll-progress': ['progress-fill', 'scroll-progress'],
 'scroll-reading-highlight': ['tx-scroll-word-highlight'],
 'scroll-speed-type-deform': ['tx-scroll-skew', 'tx-width-slant-scroll'],
 'scroll-text-echo-fan': ['tx-repetition-echo'],
 'seamless-linear-text-track': ['tx-infinite-marquee', 'tx-news-ticker'],
 'section-snap': ['section-snap'],
 'seeded-variation': ['e-rough', 'jitter'],
 'semantic-shape-bridge': ['tr-morph'],
 'sequence-overlap': ['t-overlap'],
 'sequential-typing': ['tx-caret-typewriter',
                       'tx-human-typewriter',
                       'tx-paint-on-caption',
                       'tx-placeholder-replace',
                       'tx-typewriter',
                       'tx-typewriter-loop',
                       'tx-yakumono-pause'],
 'seven-segment-value-change': ['tx-seven-segment'],
 'shaped-aperture-reveal': ['tr-shapeiris'],
 'shared-element': ['detail-expand', 'modal-morph', 'shared-element'],
 'shuffled-opacity-reveal': ['tx-random-order-fade'],
 'sidebar-reveal': ['sidebar-reveal'],
 'simple-turn': ['simple-turn'],
 'skeleton-resolve': ['skeleton-resolve'],
 'skeleton-shimmer': ['skeleton-shimmer'],
 'slatted-reveal': ['tr-blinds'],
 'slice-reveal': ['slice-reveal'],
 'sliced-signal-glitch': ['tx-rgb-split-glitch', 'tx-slice-glitch'],
 'snap-and-settle': ['t-snaphold'],
 'soft-merge': ['catalog-ui-material-bubble-merge', 'catalog-ui-material-ink-adhesion'],
 'soft-range-selector': ['tx-range-soft-wave-reveal'],
 'soft-rise': ['bloom-reveal', 'blur-zoom', 'depth-zoom', 'soft-rise'],
 'soft-shrink': ['discrete-exit', 'shrink-fade-exit', 'soft-shrink'],
 'source-synchronised-caption-fade': ['tx-forced-narrative-fade'],
 'spatial-stagger-order': ['t-stagger-center',
                           't-stagger-edges',
                           't-stagger-grid',
                           't-stagger-random',
                           't-stagger-seq'],
 'speaker-keyed-summary-caption': ['tx-telop-comment-follow'],
 'specular-text-sweep': ['tx-shiny-sweep'],
 'speed-ramp-profiles': ['e-slowmo', 't-ramp'],
 'spin-stop': ['spin-stop'],
 'spinner-arc': ['spinner-arc'],
 'split-edge-indicator-springs': ['s-split'],
 'split-flap-cells': ['tx-split-flap'],
 'split-reveal': ['split-reveal'],
 'spoken-line-reveal': ['ty-kinetic'],
 'spoken-word-emphasis': ['tx-word-highlight-caption'],
 'spotlight-focus': ['spotlight-focus'],
 'spring-connected-letters': ['tx-spring-chain'],
 'spring-damping-profiles': ['s-bounce',
                             's-critical',
                             's-framerbouncy',
                             's-heavy',
                             's-modal',
                             's-molasses',
                             's-rsdefault',
                             's-smooth',
                             's-snap',
                             's-wobbly'],
 'spring-follow': ['spring-follow'],
 'spring-follow-with-lookahead': ['cam-follow'],
 'spring-scale-pop': ['tx-caption-spring-pop',
                      'tx-emoji-grapheme-pop',
                      'tx-scale-pop-in',
                      'tx-telop-pop-outline'],
 'spring-versus-tween': ['s-vs'],
 'stacked-notice-lifecycle': ['toast-stack', 'ui-toast'],
 'stagger-follow': ['stagger-follow'],
 'staggered-blind-slats': ['tx-blinds-reveal'],
 'staggered-fade-slide': ['tx-fade-up-chars',
                          'tx-fade-up-words',
                          'tx-slide-down-chars',
                          'tx-view-timeline-words'],
 'staggered-focus-arrival': ['tx-blur-in-3step',
                             'tx-blur-in-chars',
                             'tx-blur-random-in',
                             'tx-scale-blur-zoom',
                             'tx-text-generate'],
 'staggered-geographic-markers': ['dv-pins'],
 'staggered-lower-third-plates': ['tx-lower-third'],
 'stateful-toggle-transition': ['appeal'],
 'stepped-dot-matrix-marquee': ['tx-led-dot-matrix'],
 'stepped-film-text-jitter': ['tx-film-scratch-jitter'],
 'stepped-mosaic-resolution': ['tx-pixel-mosaic'],
 'stepped-paper-layer-arrival': ['lk-papercut'],
 'sticky-pin': ['pinned-story-steps', 'sticky-pin'],
 'still-image-pan-and-zoom': ['cam-kenburns'],
 'stretch-smear-arrival': ['tx-smear-stretch-in', 'tx-stretch-rise'],
 'strike-and-correct': ['tx-strike-correct'],
 'subframe-motion-integration': ['lk-mblur'],
 'submit-success': ['submit-success', 'upload-progress-state'],
 'substring-diff-retype': ['tx-diff-retype'],
 'svg-gooey-merge': ['svg-gooey-merge'],
 'svg-gradient-flow': ['svg-gradient-flow'],
 'svg-path-morph': ['svg-path-morph'],
 'svg-trim-path': ['sh-march', 'svg-trim-path'],
 'swapping-square-loader': ['ld-squares'],
 'swipe-actions': ['swipe-actions'],
 'swipe-dismiss': ['swipe-dismiss'],
 'switch-state-spring': ['switch-state-spring'],
 'synchronised-ring-counter': ['tx-progress-percent'],
 'synchronized-statistic-reveal': ['dv-stat'],
 'tab-indicator': ['tab-indicator'],
 'tab-selection-transfer': ['catalog-ui-control-jumping-dot',
                            'catalog-ui-control-liquid-blob',
                            'catalog-ui-control-pill-indicator',
                            'catalog-ui-control-sliding-underline',
                            'catalog-ui-control-tint-shift',
                            'catalog-ui-material-liquid-tab-bridge'],
 'tape-tracking-text': ['tx-vhs-scanline'],
 'temporal-grain-overlay': ['lk-grain'],
 'text-on-changing-curve': ['tx-curved-loop-marquee',
                            'tx-morphing-path-ride',
                            'tx-path-inertia',
                            'tx-text-along-path'],
 'text-scroll-scrub': ['text-scroll-scrub'],
 'text-sparkle-lifetimes': ['tx-sparkles-text', 'tx-telop-kirakira'],
 'threshold-liquid-text': ['tx-gooey-morph'],
 'tiled-cover-sequence': ['tr-blocks'],
 'tilt-reaction': ['icon-nod', 'tilt-reaction'],
 'toggle-thumb-transfer': ['catalog-ui-control-day-night',
                           'catalog-ui-control-liquid-stretch',
                           'catalog-ui-control-spring-switch',
                           'catalog-ui-material-soft-body-toggle'],
 'top-edge-unfold': ['tx-scale-y-unfold'],
 'top-hung-pendulum': ['tx-hanging-sway', 'tx-pendulum-swing'],
 'tracking-build': ['tx-slow-tracking-expand',
                    'tx-tracking-blur-build',
                    'tx-tracking-in-contract',
                    'tx-tracking-in-expand'],
 'trail-exit': ['trail-exit'],
 'translucent-pigment-wash': ['lk-watercolor'],
 'travelling-character-wave': ['tx-bump-wave', 'tx-jump-sequence', 'tx-wave-loop'],
 'travelling-extrusion-falloff': ['tx-motext-falloff'],
 'turbulent-glyph-outline': ['tx-turbulence-wobble'],
 'ui-button-heartbeat': ['catalog-ui-button-heartbeat'],
 'ui-button-tap-ripple': ['catalog-ui-button-tap-ripple'],
 'ui-feedback-emoji-bar': ['catalog-ui-feedback-emoji-bar'],
 'ui-loading-bouncing-dots': ['catalog-ui-loading-bouncing-dots'],
 'ui-loading-equalizer-bars': ['catalog-ui-loading-equalizer-bars'],
 'ui-loading-gradient-arc': ['catalog-ui-loading-gradient-arc'],
 'ui-loading-orbit-trail': ['catalog-ui-loading-orbit-trail'],
 'ui-loading-skeleton-shimmer': ['catalog-ui-loading-skeleton-shimmer'],
 'ui-loading-typing-indicator': ['catalog-ui-loading-typing-indicator'],
 'ui-material-chromatic-glass-edge': ['catalog-ui-material-chromatic-glass-edge'],
 'ui-material-clay-icon-morph': ['catalog-ui-material-clay-icon-morph'],
 'ui-material-cloth-wave': ['catalog-ui-material-cloth-wave'],
 'ui-material-frost-melt': ['catalog-ui-material-frost-melt'],
 'ui-material-gel-button-split': ['catalog-ui-material-gel-button-split'],
 'ui-material-glass-crack-recover': ['catalog-ui-material-glass-crack-recover'],
 'ui-material-magnetic-fluid': ['catalog-ui-material-magnetic-fluid'],
 'ui-material-membrane-press': ['catalog-ui-material-membrane-press'],
 'ui-material-metallic-foil': ['catalog-ui-material-metallic-foil'],
 'ui-material-oil-slick': ['catalog-ui-material-oil-slick'],
 'ui-navigation-card-flip': ['catalog-ui-navigation-card-flip'],
 'ui-navigation-hero-expand': ['catalog-ui-navigation-hero-expand'],
 'ui-navigation-parallax-push': ['catalog-ui-navigation-parallax-push'],
 'ui-navigation-spring-sheet': ['catalog-ui-navigation-spring-sheet'],
 'ui-navigation-staggered-reveal': ['catalog-ui-navigation-staggered-reveal'],
 'ui-spatial-cursor-raycast': ['catalog-ui-spatial-cursor-raycast'],
 'ui-spatial-infinite-canvas-jump': ['catalog-ui-spatial-infinite-canvas-jump'],
 'ui-spatial-magnetic-constellation': ['catalog-ui-spatial-magnetic-constellation'],
 'ui-spatial-perspective-dock': ['catalog-ui-spatial-perspective-dock'],
 'ui-spatial-spatial-search': ['catalog-ui-spatial-spatial-search'],
 'ui-spatial-tooltip-orbit': ['catalog-ui-spatial-tooltip-orbit'],
 'underline-growth': ['tx-underline-draw'],
 'velocity-driven-marquee': ['tx-scroll-velocity-marquee'],
 'velocity-skew': ['velocity-skew'],
 'velocity-skew-swap': ['tx-skew-swipe'],
 'vertical-japanese-reveal': ['tx-tategaki-reveal'],
 'vertical-word-roll': ['tx-clone-roll-hover',
                        'tx-letter-cascade-swap',
                        'tx-rotating-letters-spring',
                        'tx-vertical-word-roll'],
 'waypoint-hop': ['waypoint-hop'],
 'weightless-letter-drift': ['tx-zero-gravity-drift'],
 'whip-camera-accent': ['cam-whip'],
 'whip-hidden-cut': ['tr-whip'],
 'width-fitted-headline': ['tx-fit-text-title'],
 'width-reveal': ['width-reveal'],
 'wobble': ['wobble'],
 'word-cube-turn': ['tx-cube-rotate-swap', 'tx-roll-flip-hover'],
 'word-locked-text-emphasis': ['sd-lyric'],
 'zigzag-travel': ['zigzag-travel'],
 'zoom-through-glyph-window': ['tx-text-window-zoom']}
STUDY_KEYS=frozenset(BINDINGS)
