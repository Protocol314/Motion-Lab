"""Original CC0 mechanism diagrams for the first Takayu audit partition.

Every dispatch entry is an explicitly reviewed study or source identifier.
Timelines are explanatory, normalized illustrations, not upstream playback.
"""
import math
import re
from scripts.takayu_scene import Scene, C, W, D, B, clamp, progress, ease_out, ease_in_out

TAU = math.tau
PINK = '#dd94ac'


def interp(t, keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            return x + (y-x)*clamp((t-a)/(b-a))
    return keys[-1][1]


def pos(s, node, fn, count=73):
    # Replacing a word's outer translation must not erase its static glyph size.
    original=node.get('transform','')
    match=re.search(r'scale\(([^)]+)\)',original)
    if match:
        inner=s.group(node,transform='scale('+match.group(1)+')')
        for child in list(node):
            if child is not inner and child.tag not in ('animate','animateTransform'):node.remove(child);inner.append(child)
        node.set('transform',re.sub(r'\s*scale\([^)]+\)','',original))
    s.move(node, [f'{fn(t)[0]:.3f} {fn(t)[1]:.3f}' for t in [i/(count-1) for i in range(count)]],
           times=[i/(count-1) for i in range(count)])


def scale(s, node, fn, count=73):
    if node.get('transform'):
        # Preserve a fixed placement/size on the outer group and deform its child.
        inner=s.group(node)
        for child in list(node):
            if child is not inner and child.tag not in ('animate','animateTransform'):node.remove(child);inner.append(child)
        node=inner
    s.move(node, [f'{fn(t)[0]:.4f} {fn(t)[1]:.4f}' for t in [i/(count-1) for i in range(count)]],
           kind='scale', times=[i/(count-1) for i in range(count)])


def angle(s,node,function,pivot=None,kind='rotate',count=73):
    values=[str(round(function(i/(count-1)),4))+(f' {pivot[0]} {pivot[1]}' if pivot else '') for i in range(count)]
    return s.move(node,values,kind=kind,times=[i/(count-1) for i in range(count)])


def centered(s, x=160, y=100, parent=None):
    return s.group(parent, transform=f'translate({x} {y})')


def block(s, x=160, y=100, w=58, h=48, parent=None, color=C):
    fixed=centered(s,x,y,parent); moving=s.group(fixed)
    s.rect(-w/2,-h/2,w,h,color,moving)
    s.circle(w*.22,-h*.2,3,B,moving)
    return moving


def copy(s, text='MOTION', x=57, y=82, size=1, parent=None, color=W):
    return s.word(text,x,y,size,parent=parent,color=color)


def label(s,text,x=35,y=160,size=.32,parent=None,color=W):
    return s.word(text,x,y,size,spacing=27,parent=parent,color=color)[0]


def floor(s,y=148):
    s.line(30,y,290,y,D,2)


def draw(s,node,start=.12,end=.6,length=500):
    node.set('stroke-dasharray',str(length))
    s.sample(node,'stroke-dashoffset',lambda t:length*(1-ease_out(progress(t,start,end))))


def visible(s,node,start=.1,end=.88):
    s.anim(node,'opacity',[0,0,1,1,0,0],[0,max(0,start-.02),start,end,min(1,end+.03),1])


def card(s,x=66,y=45,w=188,h=106,parent=None):
    g=s.group(parent);s.rect(x,y,w,h,D,g,stroke=W,stroke_width=1)
    s.rect(x+14,y+17,w*.43,8,C,g)
    for i in range(3):s.rect(x+14,y+40+i*16,w*(.72-i*.1),5,W,g,opacity=.7)
    return g


def scene_art(s,parent=None):
    g=s.group(parent);s.rect(26,28,268,136,D,g)
    s.polygon('26 141 87 67 148 121 210 54 294 139',C,g,opacity=.45)
    s.circle(236,58,14,W,g);s.rect(128,97,20,54,W,g)
    return g


def ghost_word(s,text='MOTION',x=57,y=82,parent=None):
    main,letters=copy(s,text,x,y,parent=parent)
    return main,letters


def text_mask(s,parent=None):
    identifier,rect=s.clip(x=34,y=47,width=252,height=99)
    return s.group(parent,clip_path=f'url(#{identifier})'),rect


def number_states(s, values, starts=None,x=110,y=75,size=1.2,parent=None):
    if starts is None:starts=[i/len(values) for i in range(len(values))]
    for i,value in enumerate(values):
        g=label(s,str(value),x,y,size,parent)
        a=starts[i];b=starts[i+1] if i+1<len(starts) else 1
        s.anim(g,'opacity',[int(j==i) for j in range(len(values))]+[int(i==len(values)-1)],
               starts+[1],discrete=True)


def render(title,key,source_id,asset_type,effects,components):
    if key not in STUDY_KEYS or source_id not in MEMBERS[key]:
        raise ValueError('Unreviewed Takayu A diagram dispatch')
    s=Scene(title,4.0)
    mode='reviewed-a:'+key+':'+source_id

    if key=='accordion-open':
        if source_id=='list-expand':
            for i in range(4):
                fixed=centered(s,68,38+i*29);g=s.group(fixed)
                s.rect(0,0,184,23,C if i==0 else D,g)
                s.rect(12,8,117,5,W,g)
                s.move(g,['1 .05','1 .05','1 1.04','1 1','1 1'],kind='scale',
                       times=[0,.12+i*.045,.4+i*.045,.5+i*.045,1])
        else:
            s.rect(63,33,194,28,C);label(s,'DETAILS',77,41,.35,color=B)
            arrow=s.path('M234 43L240 49L246 43',B,2)
            s.move(arrow,['0 240 47','180 240 47','180 240 47','0 240 47'],kind='rotate')
            identifier,r=s.clip(x=63,y=65,width=194,height=0)
            panel=s.group(clip_path=f'url(#{identifier})');s.rect(63,65,194,70,D,panel)
            body=s.group(panel)
            for j in range(3):s.rect(77,78+j*17,142-j*20,5,W,body)
            s.anim(r,'height',[0,0,70,70,0],[0,.12,.36,.76,1])
            s.anim(body,'opacity',[0,0,1,1,0,0],[0,.21,.4,.7,.77,1])
            below=s.group();s.rect(63,69,194,25,D,below);label(s,'NEXT',77,76,.35,below)
            s.move(below,['0 0','0 0','0 70','0 70','0 0'],times=[0,.12,.36,.76,1])

    elif key=='accordion-text-panels':
        def panel_angle(t,j):
            return (-1 if j%2 else 1)*1.4*(1-ease_out(progress(t,.1+j*.035,.4+j*.035)))
        def panel_geometry(t,j):
            y,z=43,0
            for k in range(j):
                a=panel_angle(t,k);y+=24*math.cos(a);z+=24*math.sin(a)
            a=panel_angle(t,j);yb=y+24*math.cos(a);zb=z+24*math.sin(a)
            top=235/(235+z);bottom=235/(235+zb)
            return [(160-109*top,y),(160+109*top,y),(160+109*bottom,yb),(160-109*bottom,yb)]
        for j in range(4):
            p=s.polygon('0 0 1 0 1 1 0 1',D if j%2 else '#30545e',stroke=W,stroke_width=1)
            s.sample(p,'points',lambda t,j=j:' '.join(f'{x:.3f} {y:.3f}'for x,y in panel_geometry(t,j)),count=49)
            identifier,rect=s.clip(x=0,y=0,width=218,height=24)
            fixed=s.group();panel=s.group(fixed,clip_path=f'url(#{identifier})')
            copy(s,'MOTION',4,37-j*24,parent=panel)
            pos(s,fixed,lambda t,j=j:panel_geometry(t,j)[0],count=49)
            scale(s,panel,lambda t,j=j:((panel_geometry(t,j)[1][0]-panel_geometry(t,j)[0][0])/218,(panel_geometry(t,j)[3][1]-panel_geometry(t,j)[0][1])/24),count=49)
            shade=s.polygon('0 0 1 0 1 1 0 1',B,opacity=.1)
            s.sample(shade,'points',lambda t,j=j:' '.join(f'{x:.3f} {y:.3f}'for x,y in panel_geometry(t,j)),count=49)
            s.sample(shade,'opacity',lambda t,j=j:(.65 if j%2 else .25)*abs(math.sin(panel_angle(t,j))),count=49)

    elif key in {'after-shake','error-shake'}:
        view=s.group()
        if source_id=='cam-shake':scene_art(s,view)
        else:
            s.rect(88,70,150,49,D,view,stroke=W,stroke_width=2)
            label(s,'INPUT' if key=='error-shake' else 'HIT',102,83,.5,view)
        def shake(t):
            u=max(0,t-.3)
            return 15*math.exp(-7*u)*math.sin(u*61) if t>.3 else 0
        pos(s,view,lambda t:(shake(t),shake(t*.95)*.55 if source_id=='cam-shake' else 0))
        if key=='after-shake':
            p=s.circle(30,96,7,W);s.anim(p,'cx',[30,30,85,35,35],[0,.05,.3,.48,1]);visible(s,p,.05,.48)
            hit=s.path('M82 81L90 88M78 98H91M83 111L92 103',C,3);visible(s,hit,.3,.4)
        else:
            err=s.rect(88,70,150,49,'none',stroke=C,stroke_width=3);visible(s,err,.3,.94)
            msg=label(s,'CHECK INPUT',88,134,.38,color=C);visible(s,msg,.4,.94)

    elif key=='alternating-masked-lines':
        for row,text in enumerate(('MOTION','SYSTEM','LAB')):
            identifier,r=s.clip(x=38,y=40+row*38,width=246,height=33)
            g=s.group(clip_path=f'url(#{identifier})');_,letters=copy(s,text,59 if row<2 else 113,43+row*38,.85,g)
            for j,letter in enumerate(letters):
                start=.08+row*.06;land=.36+row*.06
                s.move(letter,[f'0 {39 if row%2==0 else -39}',f'0 {39 if row%2==0 else -39}',f'0 {(-1)**j*4}','0 0','0 0'],
                       times=[0,start,land,.65+j*.018,1])

    elif key=='anchored-tooltip-arrival':
        s.circle(160,134,15,C);label(s,'?',153,125,.6,color=B)
        anchor=centered(s,160,114);g=s.group(anchor)
        s.rect(-76,-65,152,43,W,g);s.polygon('-8 -23 8 -23 0 -4',W,g)
        label(s,'DETAIL',-60,-54,.55,g,B)
        s.move(g,['.86 .86','.86 .86','1 1','1 1','.86 .86'],kind='scale',times=[0,.15,.3,.86,1])
        s.anim(g,'opacity',[0,0,1,1,0],[0,.15,.3,.86,1])

    elif key=='anchored-wave-location':
        if source_id=='catalog-ui-material-chrome-ripple':
            s.rect(43,36,234,125,'#14272f',stroke=W,stroke_width=1)
            identifier,_=s.clip(x=44,y=37,width=232,height=123)
            surface=s.group(clip_path=f'url(#{identifier})')
            for j,(y,height,colour) in enumerate(((37,16,'#627a84'),(55,19,W),(80,12,'#304b58'),(102,20,'#b6cbd2'),(133,18,'#42606c'))):
                band=s.path('M44 37H276V53H44Z','none',0,surface,fill=colour)
                def reflective_band(t,y=y,height=height):
                    u=progress(t,.12,.78)
                    radius=7+194*u
                    def point(x,yy):
                        distance=math.hypot(x-154,yy-100)
                        offset=(12*(1-u)*math.sin((distance-radius)/12)*math.exp(-((distance-radius)/32)**2)
                                if .12<t<.78 else 0)
                        return f'{x:.2f} {yy+offset:.2f}'
                    top=[point(44+i*232/12,y)for i in range(13)]
                    bottom=[point(44+i*232/12,y+height)for i in range(12,-1,-1)]
                    return 'M'+'L'.join(top+bottom)+'Z'
                s.sample(band,'d',reflective_band,count=25)
            origin=s.circle(154,100,4,W)
            s.anim(origin,'opacity',[0,0,1,0,0],[0,.1,.14,.3,1])
            s.pointer(167,109)
            label(s,'CHROME',116,168,.28)
        elif source_id=='catalog-ui-spatial-spatial-audio-locator':
            s.rect(35,35,250,128,D,stroke=W,stroke_width=1)
            # The listener and emitter stay spatially distinct; waves originate
            # at the emitter, so direction is visible without playing audio.
            s.line(88,94,233,114,W,1,stroke_dasharray='4 5')
            s.polygon('217 106 232 114 215 119',C)
            s.circle(88,94,8,C)
            s.path('M73 85L64 91V99L73 105Z',W,2,fill=D)
            s.path('M219 113V105C219 84 249 84 249 105V113',W,3)
            s.rect(216,106,7,17,C);s.rect(245,106,7,17,C)
            s.circle(234,106,9,'none',stroke=W,stroke_width=1)
            identifier,_=s.clip(x=36,y=36,width=248,height=126)
            waves=s.group(clip_path=f'url(#{identifier})')
            for k in range(3):
                ring=s.circle(88,94,9,'none',waves,stroke=C,stroke_width=2)
                s.anim(ring,'r',[9,174,174],[0,.92,1],duration=2.3,begin=k*.52)
                s.anim(ring,'opacity',[.8,0,0],[0,.92,1],duration=2.3,begin=k*.52)
            label(s,'SOURCE',56,141,.27)
            label(s,'LISTENER',204,141,.27)
        elif source_id in {'catalog-data-story-signal-pulse-map','catalog-game-hud-minimap-ping'}:
            s.polygon('43 56 89 31 132 52 191 34 267 63 254 141 184 157 119 138 57 149',D,stroke=W,stroke_width=1)
            s.path('M72 90L142 65L216 123',W,2)
            points=[(91,77),(213,86),(157,127)] if source_id=='catalog-data-story-signal-pulse-map' else [(213,86)]
            for j,(x,y) in enumerate(points):
                s.circle(x,y,4,W)
                for k in range(2):
                    c=s.circle(x,y,6,'none',stroke=C if k%2==0 else W,stroke_width=2)
                    begin=(j*.45+k*.2)
                    s.anim(c,'r',[4,36,36],times=[0,.8,1],duration=1.8,begin=begin)
                    s.anim(c,'opacity',[1,0,0],times=[0,.8,1],duration=1.8,begin=begin)
            if source_id=='catalog-game-hud-minimap-ping':s.polygon('207 67 219 67 213 79',C)

    elif key in {'angled-mask-edge','feathered-text-wipe'}:
        if key=='angled-mask-edge':
            identifier,p=s.clip('polygon',points='30,49 30,49 30,132 30,132')
            g=s.group(clip_path=f'url(#{identifier})');copy(s,parent=g)
            def poly(t):
                x=interp(t,[(0,27),(.1,27),(.5,310),(.76,310),(1,27)])
                return f'30,49 {x+12},49 {x-12},132 30,132'
            s.sample(p,'points',poly)
            edge=s.line(40,49,16,132,C,3);pos(s,edge,lambda t:(interp(t,[(0,-13),(.1,-13),(.5,270),(.76,270),(1,-13)]),0))
        else:
            # Independently authored finite feather samples; each band keeps text stationary.
            for j in range(18):
                x=34+j*14;identifier,r=s.clip(x=x,y=47,width=14,height=98)
                g=s.group(clip_path=f'url(#{identifier})');copy(s,parent=g)
                s.sample(g,'opacity',lambda t,j=j:clamp((t*1.6-j/18)*6) if t<.65 else 1-clamp(((t-.65)*3-j/18)*6),count=49)

    elif key in {'angular-aperture-reveal','circular-aperture-reveal','circular-color-cover-and-release'}:
        old=scene_art(s);new=s.group();s.rect(26,28,268,136,'#154a57',new);s.circle(104,93,35,W,new);label(s,'NEXT',192,78,.7,new)
        if key=='circular-color-cover-and-release':
            cover=s.circle(60,143,0,C)
            s.anim(new,'opacity',[0,0,1,1],[0,.49,.5,1],discrete=True)
            s.anim(cover,'r',[0,0,330,330,0,0],[0,.1,.47,.53,.9,1])
        elif key=='angular-aperture-reveal':
            identifier,p=s.clip('path',d='M160 100Z');new.set('clip-path',f'url(#{identifier})')
            def sector(t):
                q=ease_in_out(progress(t,.1,.8));angle=q*TAU
                pts=[(160,100)]+[(160+240*math.cos(-math.pi/2+angle*i/24),100+240*math.sin(-math.pi/2+angle*i/24))for i in range(25)]
                return 'M'+'L'.join(f'{x:.2f} {y:.2f}'for x,y in pts)+'Z'
            s.sample(p,'d',sector,count=25)
        else:
            x,y=(88,128) if source_id=='view-transition-circle' else (160,100)
            identifier,r=s.clip('circle',cx=x,cy=y,r=0);new.set('clip-path',f'url(#{identifier})')
            s.anim(r,'r',[0,0,225,225],[0,.1,.65,1]);s.circle(x,y,3,C)

    elif key=='asymmetric-audio-picture-cut':
        for j,sound_cut in enumerate((136,192)):
            y=44+j*72
            label(s,'J' if j==0 else 'L',10,y,.42)
            for yy,cut in ((y,160),(y+24,sound_cut)):
                s.rect(33,yy,cut-33,15,D);s.rect(cut,yy,254-cut,15,C)
            s.line(160,y-5,160,y+45,W,2)
        head=s.line(33,30,33,170,W,1);pos(s,head,lambda t:(222*t,0))

    elif key in {'asymmetric-eye-blink','character-idle-weight-shift','character-surprise-pose'}:
        floor(s,156);figure=centered(s,160,155);body=s.group(figure)
        s.ellipse(0,-44,31,43,C,body);s.circle(0,-91,25,W,body)
        eyes=[s.ellipse(x,-93,3,5,B,body)for x in (-9,9)]
        s.line(-18,0,-13,-14,W,5,figure);s.line(18,0,13,-14,W,5,figure)
        if key=='asymmetric-eye-blink':
            for e in eyes:s.anim(e,'ry',[5,5,.3,5,5,.3,5,5,.3,5,5],[0,.14,.16,.19,.48,.5,.53,.58,.6,.63,1])
        elif key=='character-idle-weight-shift':
            scale(s,body,lambda t:(1-.02*math.sin(t*TAU*2),1+.02*math.sin(t*TAU*2)))
            pos(s,figure,lambda t:(160+3*math.sin(t*TAU),155))
        else:
            s.move(body,['1 1','1 1','1.15 .8','.85 1.22','1.02 .98','1 1','1 1'],kind='scale',times=[0,.18,.25,.34,.47,.58,1])
            for e in eyes:s.anim(e,'ry',[5,5,8,8,5],[0,.25,.34,.8,1])

    elif key in {'asynchronous-scale-breathe','font-weight-envelope','font-width-envelope','font-slant-wave','elastic-character-deformation','baseline-spacing-collapse'}:
        if key=='baseline-spacing-collapse':
            for i,value in enumerate(('MOTION','LAB','TYPE')):
                x=90 if i!=0 else 60
                g=label(s,value,x,0,.9)
                pos(s,g,lambda t,i=i,x=x:(x,92+(i-1)*interp(t,[(0,58),(.15,58),(.55,32),(.85,32),(1,58)])))
        else:
            _,letters=copy(s)
            for i,g in enumerate(letters):
                if key=='font-weight-envelope':
                    for path in list(g):
                        if source_id=='tx-thin-to-bold-in':
                            s.sample(path,'stroke-width',lambda t,i=i:1+5*ease_out(progress(t,.08+i*.025,.5+i*.025)))
                            s.sample(g,'opacity',lambda t,i=i:clamp((t-.08-i*.025)*14))
                        elif source_id=='tx-weight-wave':s.sample(path,'stroke-width',lambda t,i=i:1+5*(.5-.5*math.cos(TAU*(t*2-i*.07)))**4)
                        else:s.sample(path,'stroke-width',lambda t:1+5*(.5-.5*math.cos(TAU*t)))
                elif key=='font-slant-wave':
                    baseline=centered(s,0,28,g);shear=s.group(baseline);ink=s.group(shear,transform='translate(0 -28)')
                    for child in list(g):
                        if child is not baseline:g.remove(child);ink.append(child)
                    angle(s,shear,lambda t,i=i:-12*(.5-.5*math.cos(TAU*(t-i*.04))),kind='skewX')
                elif key=='font-width-envelope':
                    ink=s.group(g)
                    for child in list(g):
                        if child is not ink:g.remove(child);ink.append(child)
                    widths=lambda t:[20*(1-.23*math.cos(TAU*(t*3-j*.025)))for j in range(6)]
                    scale(s,ink,lambda t,i=i:(1-.23*math.cos(TAU*(t*3-i*.025)),1))
                    pos(s,g,lambda t,i=i:(160-(sum(widths(t))+55)/2+sum(widths(t)[:i])+i*11-(57+i*31),0))
                elif key=='elastic-character-deformation':
                    p=math.sin
                    pos(s,g,lambda t,i=i:((i-2.5)*11*math.sin(math.pi*progress(t,.1,.8)),0))
                    # Nested node keeps spacing and deformation transforms independent.
                    inner=s.group(g)
                    for ch in list(g):
                        if ch is not inner and ch.tag not in ('animate','animateTransform'):g.remove(ch);inner.append(ch)
                    scale(s,inner,lambda t:(1-.2*math.sin(math.pi*progress(t,.1,.8)),1+.2*math.sin(math.pi*progress(t,.1,.8))))
                else:
                    anchor=centered(s,10,14,g);inner=s.group(anchor)
                    for ch in list(g):
                        if ch is not anchor and ch.tag not in ('animate','animateTransform'):g.remove(ch);inner.append(ch)
                    inner.set('transform','translate(-10 -14)')
                    scale(s,anchor,lambda t,i=i:(1+.1*math.sin(TAU*((2+i%2)*t+i*.17)),)*2)

    else:
        return _render_remaining(s,key,source_id,mode)
    return s.finish(mode)


def numeric(s,function,x=114,y=76,size=1,digits=3,suffix='',parent=None):
    """Bounded path digits share exactly the diagram's sampled numeric function."""
    for slot in range(digits):
        for digit in range(10):
            g=label(s,str(digit),x+slot*27*size,y,size,parent)
            def alpha(t,slot=slot,digit=digit):
                raw=str(max(0,int(round(function(t))))).rjust(digits)
                return int(slot<len(raw) and raw[slot]==str(digit))
            s.sample(g,'opacity',alpha,count=97,discrete=True)
    if suffix:label(s,suffix,x+digits*27*size,y,size,parent)




def numeric(s,function,x=114,y=76,size=1,digits=3,suffix='',parent=None):
    """Bounded path digits share exactly the diagram's sampled numeric function."""
    for slot in range(digits):
        for digit in range(10):
            g=label(s,str(digit),x+slot*27*size,y,size,parent)
            def alpha(t,slot=slot,digit=digit):
                raw=str(max(0,int(round(function(t))))).rjust(digits)
                return int(slot<len(raw) and raw[slot]==str(digit))
            s.sample(g,'opacity',alpha,count=97,discrete=True)
    if suffix:label(s,suffix,x+digits*27*size,y,size,parent)


def _game(s,key,src):
    if key=='game-cinematic-countdown-go':
        starts=(.08,.28,.48,.68);vals=('3','2','1','GO!')
        for i,val in enumerate(vals):
            pivot=centered(s,160,94);g=s.group(pivot)
            label(s,val,-12 if i<3 else -40,-18,1.4 if i<3 else 1.15,g,C if i==3 else W)
            a=starts[i];b=starts[i+1] if i<3 else 1
            visible(s,g,a,min(.99,b-.008));scale(s,g,lambda t,a=a:(1+.5*(1-ease_out(progress(t,a,a+.075))),)*2)
            if i<3:
                r=s.circle(160,94,53,'none',stroke=C,stroke_width=4,stroke_dasharray='333 333',transform='rotate(-90 160 94)')
                s.sample(r,'stroke-dashoffset',lambda t,a=a,b=b:333*progress(t,a,b));visible(s,r,a,b-.008)
        return
    if key=='game-cinematic-lucky-roulette':
        fixed=centered(s,160,97);wheel=s.group(fixed);vals=('10','20','50','30','5','25')
        for i,v in enumerate(vals):
            a=i*TAU/6;b=(i+1)*TAU/6
            s.path(f'M0 0L{60*math.cos(a):.3f} {60*math.sin(a):.3f}A60 60 0 0 1 {60*math.cos(b):.3f} {60*math.sin(b):.3f}Z',W,1,wheel,fill=D if i%2 else C)
            mid=(a+b)/2;label(s,v,39*math.cos(mid)-6,39*math.sin(mid)-7,.4,wheel,B if i%2==0 else W)
        s.move(wheel,['-1380','-1380','-240','-240'],kind='rotate',times=[0,.08,.72,1],easing=(.1,.8,.2,1))
        s.polygon('151 20 169 20 160 40',W)
        value=label(s,'50 POINTS',86,167,.58,color=C);visible(s,value,.76,.99)
        return
    if key=='game-cinematic-raid-start':
        for i in range(4):
            g=s.group();x=35+i*72;s.rect(x,41,50,74,D,g,stroke=W,stroke_width=1);s.circle(x+25,66,10,W,g);s.rect(x+11,81,28,19,W,g);s.rect(x,106,50,9,C,g)
            start=.08+i*.06
            pos(s,g,lambda t,start=start,i=i:(0,(1 if i%2 else -1)*157*(1-ease_out(progress(t,start,start+.25)))))
        lab=label(s,'RAID START',54,141,.8,color=C);visible(s,lab,.58,.99);return
    if key=='game-hud-hp-ghost-bar':
        s.rect(45,69,230,19,D)
        ghost=s.rect(45,69,230,19,W,opacity=.65);real=s.rect(45,69,230,19,C)
        s.anim(real,'width',[230,230,133.4,133.4],[0,.21,.22,1],discrete=True)
        s.anim(ghost,'width',[230,230,133.4,133.4],[0,.36,.56,1],easing=(.4,0,.6,1))
        number_states(s,['100/100','58/100'],[0,.22],x=100,y=41,size=.59)
        label(s,'NOW',47,107,.4,color=C);label(s,'GHOST',180,107,.4)
        s.line(45,151,275,151,D,1)
        s.path('M45 129H96V144H275',C,2)
        s.path('M45 129H128Q170 129 174 144H275',W,2)
        return
    if key=='game-hud-ammo-reload':
        n_of=lambda t:3+min(9,max(0,int((t-.15)/.055)+1)) if t>=.15 else 3
        for i in range(12):
            x=52+i*18;s.rect(x,72,11,31,'none',stroke=D,stroke_width=1)
            n=s.rect(x+1,74,9,27,C)
            if i>=3:
                at=.15+(i-3)*.055;visible(s,n,at,.99)
                s.anim(n,'y',[40,40,74,74],[0,at,min(.98,at+.05),1])
        numeric(s,n_of,x=126,y=126,size=1,digits=2);label(s,'/12',182,140,.5)
        return
    if key=='game-hud-compass-lock':
        s.rect(44,50,232,50,D);ident,r=s.clip(x=46,y=52,width=228,height=46);track=s.group(clip_path=f'url(#{ident})')
        for i in range(15):
            x=48+i*20;s.line(x,82,x,94,W if i%3==0 else C,1,track)
        n=label(s,'N',229,60,.7,track,C)
        for val,x in (('W',106),('NW',167),('NE',289)):label(s,val,x,62,.5,track)
        pos(s,track,lambda t:(-79*ease_out(progress(t,.1,.68)),0))
        s.polygon('152 36 168 36 160 50',C)
        number_states(s,['250','290','330','356','000'],[0,.18,.32,.47,.7],x=111,y=119,size=1)
        lock=s.path('M135 50H128V98H135M185 50H192V98H185',C,2);visible(s,lock,.71,.99)
        label(s,'HEADING',112,157,.4);return
    if key=='game-hud-objective-marker':
        floor(s,150)
        s.ellipse(160,150,17,5,'none',stroke=C,stroke_width=2)
        p=lambda t:progress(t,.1,.54)
        yy=lambda t:98-121*math.exp(-7*p(t))*math.cos(8*p(t))
        g=s.group();s.polygon('0 -16 12 0 0 16 -12 0',C,g);s.polygon('0 -7 5 0 0 7 -5 0',W,g);pos(s,g,lambda t:(160,yy(t)))
        line=s.line(160,0,160,147,C,1,stroke_dasharray='3 3');s.sample(line,'y1',lambda t:yy(t)+17);visible(s,line,.29,.99)
        for at in (.27,.33):
            ring=s.ellipse(160,150,5,2,'none',stroke=C,stroke_width=2)
            s.sample(ring,'rx',lambda t,at=at:5+35*progress(t,at,at+.25));s.sample(ring,'ry',lambda t,at=at:2+11*progress(t,at,at+.25));s.sample(ring,'opacity',lambda t,at=at:0 if t<at else 1-progress(t,at,at+.25))
        return
    if key in {'game-combat-guard-break','game-combat-hit-confirm','game-combat-parry-window','game-combat-perfect-dodge','game-combat-status-ailment','game-combat-combo-counter','game-combat-critical-flash','game-combat-damage-numbers'}:
        floor(s,153)
        if key=='game-combat-guard-break':
            intact=s.path('M119 52H201V105L160 141L119 105Z',W,2,fill=C)
            s.anim(intact,'opacity',[1,1,0,0],[0,.4,.401,1],discrete=True)
            crack=s.path('M160 52L153 75L166 95L157 119L160 141',W,2);draw(s,crack,.18,.37,100);visible(s,crack,.18,.4)
            for sign in (-1,1):
                g=s.group();d='M119 52H160L153 75L166 95L157 119L160 141L119 105Z' if sign<0 else 'M201 52H160L153 75L166 95L157 119L160 141L201 105Z'
                s.path(d,W,2,g,fill=C);visible(s,g,.4,.99)
                pos(s,g,lambda t,sign=sign:(sign*56*ease_out(progress(t,.4,.8)),46*progress(t,.4,.8)**2))
            return
        if key=='game-combat-hit-confirm':
            s.circle(160,96,3,W)
            for sx,sy in ((-1,-1),(1,-1),(-1,1),(1,1)):
                c=s.path(f'M{160+sx*33} {96+sy*24}V{96+sy*33}H{160+sx*24}',W,2)
                pos(s,c,lambda t,sx=sx,sy=sy:(-sx*15*ease_out(progress(t,.24,.34)),-sy*15*ease_out(progress(t,.24,.34))))
                s.anim(c,'opacity',[1,1,0,0],[0,.3,.36,1])
                x=s.line(160+sx*15,96+sy*15,160+sx*8,96+sy*8,C,3);visible(s,x,.32,.76)
            return
        if key=='game-combat-parry-window':
            s.rect(91,94,15,56,C)
            ring=s.circle(111,122,52,'none',stroke=C,stroke_width=2);s.anim(ring,'r',[52,52,16,16],[0,.1,.4,1]);visible(s,ring,.1,.41)
            projectile=s.rect(295,119,15,6,W)
            s.anim(projectile,'x',[295,295,111,291,291],[0,.1,.4,.59,1]);s.anim(projectile,'y',[119,119,119,75,75],[0,.1,.4,.59,1])
            lab=label(s,'PARRY',173,52,.7,color=C);visible(s,lab,.41,.99);return
        if key=='game-combat-perfect-dodge':
            n=block(s,116,132,27,42)
            pos(s,n,lambda t:(0,-64*ease_out(progress(t,.2,.29))*(1-ease_in_out(progress(t,.64,.82)))))
            for j in range(3):
                ghost=s.rect(102-j*4,111-j*5,27,42,C,opacity=.3-j*.07);visible(s,ghost,.22,.69)
            bullet=s.rect(300,136,15,5,W);s.anim(bullet,'x',[300,300,28,28],[0,.1,.55,1])
            label(s,'DODGE',173,50,.6,color=C);return
        if key=='game-combat-status-ailment':
            n=block(s,157,114,47,57);s.anim(n,'opacity',[1,.75,1,.75,1,.75,1],[0,.28,.36,.44,.52,.6,1])
            icon=s.circle(43,43,10,C);s.anim(icon,'cx',[43,43,190,190],[0,.05,.23,1]);s.anim(icon,'cy',[43,43,79,79],[0,.05,.23,1])
            s.rect(122,153,72,6,D);hp=s.rect(122,153,72,6,C);s.anim(hp,'width',[72,72,63,54,45,36,36],[0,.3,.36,.48,.6,.72,1],discrete=True)
            for at in (.34,.46,.58,.7):
                lab=label(s,'-6',108,89,.4,color=C);visible(s,lab,at,min(.99,at+.11));pos(s,lab,lambda t,at=at:(108,89-18*progress(t,at,at+.11)))
            return
        if key=='game-combat-combo-counter':
            hit_times=(.11,.24,.37,.5)
            count=lambda t:sum(t>=at for at in hit_times)
            numeric(s,count,x=194,y=68,size=1.4,digits=1);label(s,'COMBO',183,115,.55)
            s.rect(180,139,95,7,D)
            gauge=s.rect(180,139,0,7,C)
            def grace(t):
                past=[at for at in hit_times if at<=t]
                return 0 if not past else max(0,1-(t-past[-1])/.25)
            s.sample(gauge,'width',lambda t:95*grace(t),count=97)
            target=block(s,86,117,50,61)
            for at in hit_times:
                spark=s.path('M103 93L119 89M106 104H125M103 115L119 121',C,2);visible(s,spark,at,at+.055)
            lab=label(s,'END',192,158,.45,color=C);visible(s,lab,.78,.99);return
        # Critical flash and damage numbers retain explicit impact causality.
        target=block(s,237,121,36,65)
        shot=s.rect(36,119,14,5,W);s.anim(shot,'x',[36,36,219,219],[0,.05,.3,1]);visible(s,shot,.05,.3)
        hit=s.path('M208 104L223 114M204 122H222M208 139L223 129',C,3);visible(s,hit,.3,.4)
        if key=='game-combat-critical-flash':
            flash=s.rect(26,28,268,136,W,opacity=0);s.anim(flash,'opacity',[0,0,.25,0,0],[0,.29,.3,.36,1])
            pivot=centered(s,182,61);g=s.group(pivot);label(s,'2480',-51,-16,1,g,C);scale(s,g,lambda t:(1+math.exp(-10*progress(t,.3,.7))*math.cos(12*progress(t,.3,.7)),)*2);visible(s,g,.3,.99)
            lab=label(s,'CRITICAL',136,33,.5,color=C);visible(s,lab,.3,.99)
        else:
            pivot=centered(s,225,75);g=s.group(pivot);label(s,'128',-29,-11,.8,g,C);visible(s,g,.3,.86)
            pos(s,pivot,lambda t:(225,75-26*ease_out(progress(t,.3,.8))));scale(s,g,lambda t:(interp(t,[(0,.3),(.3,.3),(.35,1.35),(.42,1),(1,1)]),)*2)
        return
    raise ValueError('Unimplemented reviewed game '+key)


def _field(s,key,src):
    if key=='brightness-sized-dot-field':
        for row in range(8):
            for col in range(15):
                x=27+col*19;y=24+row*19;n=s.circle(x,y,2,C)
                s.sample(n,'r',lambda t,x=x,y=y:max(.2,5*(1-math.hypot(x-160-53*math.sin(TAU*t),y-95)/120)),count=49)
        return
    if key=='direction-field-streamlines':
        for i in range(22):
            x=24+(i*53)%254;y=29+(i*31)%129;points=[(x,y)]
            for j in range(21):
                a=.8*math.sin(x*.018)+.7*math.cos(y*.021+i*.03)
                x+=4*math.cos(a);y+=4*math.sin(a);points.append((x,y))
            d='M'+'L'.join(f'{x:.2f} {y:.2f}'for x,y in points)
            p=s.path(d,D,1.5);ink=s.path(d,C if i%4==0 else W,1.2,stroke_dasharray='9 25')
            s.anim(ink,'stroke-dashoffset',[84,0]);
        return
    if key=='coherent-noise-particle-group':
        for i in range(27):
            p=s.circle(160,94,2+i%3*.4,C if i%5==0 else W)
            radius=23+(i*17)%49;rate=1+i%4*.17;angle=i*2.1
            s.sample(p,'cx',lambda t,radius=radius,rate=rate,angle=angle:160+32*math.sin(TAU*t)+radius*math.cos(TAU*t*rate+angle))
            s.sample(p,'cy',lambda t,radius=radius,rate=rate,angle=angle:94+14*math.cos(TAU*t)+radius*.56*math.sin(TAU*t*rate+angle))
        return
    if key=='depth-layered-falling-particles':
        for i in range(34):
            depth=.35+(i%5)*.16;x=28+(i*47)%265;y=(i*31)%145
            c=s.circle(x,y,1+depth*2,C if depth>.8 else W)
            s.sample(c,'cy',lambda t,y=y,depth=depth:23+(y+155*t*depth)%145)
            s.sample(c,'cx',lambda t,x=x,i=i,depth=depth:x+8*depth*math.sin(TAU*t+i))
        return
    if key in {'ballistic-burst-trails','ballistic-confetti'}:
        if key=='ballistic-burst-trails':
            launch=s.circle(160,157,3,W);s.anim(launch,'cy',[157,157,58,58],[0,.05,.28,1]);visible(s,launch,.05,.29)
            for i in range(18):
                a=i*TAU/18;v=48+(i%4)*7
                for j in range(3):
                    c=s.circle(160,58,2-j*.4,C if i%2 else W,opacity=.9-j*.25)
                    def u(t,j=j):return max(0,(t-.29-j*.012)*1.8)
                    s.sample(c,'cx',lambda t,a=a,v=v,u=u:160+v*math.cos(a)*(1-math.exp(-2*u(t))))
                    s.sample(c,'cy',lambda t,a=a,v=v,u=u:58+v*math.sin(a)*(1-math.exp(-2*u(t)))+56*u(t)**2)
                    visible(s,c,.29+j*.012,.96)
            return
        for i in range(23):
            pivot=s.group();g=s.group(pivot);s.rect(-4,-3,8,6,(C,W,PINK)[i%3],g,rx=0)
            vx=((i*37)%101-50)*2.5;vy=-155-(i*17)%75
            def u(t,i=i):return max(0,(t-.07-(i%3)*.01)*1.9)
            pos(s,pivot,lambda t,i=i,vx=vx,vy=vy,u=u:(160+vx*u(t)+7*math.sin(9*u(t)+i),163+vy*u(t)+116*u(t)**2))
            s.move(g,[str(i*27),str(i*27+420)],kind='rotate')
            visible(s,pivot,.08,.97)
        return
    if key=='displacement-wave':
        for row in range(12):
            y=74+row*4;ident,r=s.clip(x=39,y=y,width=246,height=4.3);strip=s.group(clip_path=f'url(#{ident})');copy(s,'WAVE',79,77,1.5,strip)
            pos(s,strip,lambda t,row=row:(15*math.sin(row*.46-TAU*t*2)*math.sin(math.pi*t)**2,0))
        s.line(39,61,39,145,D,1);s.line(285,61,285,145,D,1);return
    if key=='fragmented-exit':
        if src=='catalog-ui-material-sand-dissolve':
            s.rect(82,62,156,76,D);s.check(137,78)
            for row in range(7):
                for col in range(14):
                    x=84+col*11;y=64+row*10;grain=s.rect(x,y,10,9,C,rx=0)
                    at=.12+col*.025+(row%3)*.004
                    s.sample(grain,'y',lambda t,y=y,at=at:y+185*progress(t,at,.94)**2,count=25)
                    s.sample(grain,'opacity',lambda t,at=at:1-progress(t,at+.13,.96),count=17)
        else:
            # Six surface-bearing pieces start contiguous and acquire gravity after cracks.
            next_state=label(s,'PHASE 02',64,87,.83);visible(s,next_state,.7,.99)
            for row in range(2):
                for col in range(3):
                    x=82+col*52;y=55+row*46;anchor=centered(s,x+26,y+23);g=s.group(anchor);s.rect(-26,-23,52,46,C,g,rx=0)
                    s.path('M-15 0H15M0 -12V12',B,2,g)
                    sign=col-1;at=.29
                    pos(s,anchor,lambda t,x=x,y=y,sign=sign:(x+26+sign*120*progress(t,at,.82),y+23-35*progress(t,at,.82)+156*progress(t,at,.82)**2))
                    s.move(g,['0','0',str((col+row-1.5)*55)],kind='rotate',times=[0,at,1]);s.sample(g,'opacity',lambda t:1-progress(t,.6,.82))
            cracks=s.path('M134 55V147M186 55V147M82 101H238',W,2);draw(s,cracks,.17,.29,340);visible(s,cracks,.17,.3)
        return
    raise ValueError('Unimplemented reviewed field '+key)


def _data(s,key,src):
    if key in {'bar-chart-stagger','data-story-delta-split'}:
        floor(s,150)
        vals=(40,64) if key=='data-story-delta-split' else (32,57,44,75,52)
        for i,v in enumerate(vals):
            x=89+i*93 if len(vals)==2 else 48+i*48
            r=s.rect(x,150,34 if len(vals)>2 else 44,0,W if i==0 else C)
            p=lambda t,i=i:ease_out(progress(t,.1+i*.045,.4+i*.045))
            s.sample(r,'height',lambda t,v=v,p=p:v*1.45*p(t));s.sample(r,'y',lambda t,v=v,p=p:150-v*1.45*p(t))
            lab=label(s,str(v),x+3,133-v*1.45,.38);visible(s,lab,.43+i*.045,.99)
        if len(vals)==2:
            l=s.line(135,92,244,92,W,1,stroke_dasharray='3 3');visible(s,l,.63,.99)
            bracket=s.path('M237 57H245V92H237',C,2);visible(s,bracket,.67,.99)
            lab=label(s,'+24',251,66,.35,color=C);visible(s,lab,.72,.99)
        return
    if key in {'donut-segments','data-story-budget-bloom','circular-progress'}:
        r=49;length=TAU*r;s.circle(160,94,r,'none',stroke=D,stroke_width=17 if key!='circular-progress' else 8)
        if key=='circular-progress':
            ring=s.circle(160,94,r,'none',stroke=C,stroke_width=8,stroke_dasharray=f'0 {length}',transform='rotate(-90 160 94)')
            target=.75
            s.sample(ring,'stroke-dasharray',lambda t:f'{length*target*ease_in_out(progress(t,.1,.72)):.3f} {length:.3f}')
            numeric(s,lambda t:75*ease_in_out(progress(t,.1,.72)),x=123,y=83,size=.72,digits=2,suffix='%');return
        vals=(.5,.3,.2) if key=='data-story-budget-bloom' else (.45,.3,.25)
        offset=0
        for i,v in enumerate(vals):
            c=s.circle(160,94,r,'none',stroke=(C,W,PINK)[i],stroke_width=17,stroke_dasharray=f'0 {length}',stroke_dashoffset=-length*offset,transform='rotate(-90 160 94)')
            start=.1+i*.17 if key=='data-story-budget-bloom' else .1
            end=start+.21 if key=='data-story-budget-bloom' else .65
            s.sample(c,'stroke-dasharray',lambda t,v=v,start=start,end=end:f'{length*v*ease_in_out(progress(t,start,end)):.3f} {length-length*v*ease_in_out(progress(t,start,end)):.3f}')
            offset+=v
        total=100 if key=='data-story-budget-bloom' else 128
        number_states(s,[0,round(total*.25),round(total*.5),round(total*.75),total],[0,.22,.38,.55,.76],x=131,y=81,size=.7)
        return
    if key in {'chart-draw','data-point-plot-reveal','data-story-confidence-fog','data-story-goal-projection','data-story-timeline-trail'}:
        s.path('M37 34V152H287',W,1)
        if key=='data-point-plot-reveal':
            for i in range(20):
                x=49+(i*47%222);y=139-(x-49)*.37+((i*23)%33-16)
                d=s.circle(x,150,3,C);s.sample(d,'cy',lambda t,i=i,y=y:150+(y-150)*ease_out(progress(t,.08+i*.015,.3+i*.015)))
            l=s.line(49,139,49,139,W,2);s.anim(l,'x2',[49,49,274,274],[0,.65,.88,1]);s.anim(l,'y2',[139,139,56,56],[0,.65,.88,1]);return
        pts=((43,135),(86,118),(127,126),(169,82),(215,95),(276,51))
        if key in {'data-story-confidence-fog','data-story-goal-projection'}:
            hist=((43,135),(82,121),(118,127),(153,102),(172,95));d='M'+'L'.join(f'{x} {y}'for x,y in hist)
            p=s.path(d,W,3);draw(s,p,.07,.34,170)
            boundary=172;s.line(boundary,35,boundary,152,D,1,stroke_dasharray='3 3')
            forecast='M172 95Q218 86 278 49';p=s.path(forecast,C,3,stroke_dasharray='6 5')
            ident,r=s.clip(x=172,y=20,width=0,height=135);g=s.group(clip_path=f'url(#{ident})');s.body.remove(p);g.append(p)
            s.anim(r,'width',[0,0,117,117],[0,.39,.76,1])
            if key=='data-story-confidence-fog':
                band=s.polygon('172 95 278 18 278 83',C,g,opacity=.15)
                for i in (.3,.6):s.polygon(f'172 95 278 {49-34*i} 278 {49+34*i}',C,g,opacity=.1)
            else:
                s.line(39,49,270,49,W,1,stroke_dasharray='3 4');s.circle(278,49,7,B,stroke=W,stroke_width=2)
                label(s,'GOAL',233,26,.34)
            return
        def y_at(x):
            for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
                if x<=x1:return y0+(y1-y0)*clamp((x-x0)/(x1-x0))
            return pts[-1][1]
        d='M'+'L'.join(f'{x} {y}'for x,y in pts);s.path(d,D,2)
        head=lambda t:43+233*ease_in_out(progress(t,.1,.7))
        if key=='data-story-timeline-trail':head=lambda t:interp(t,[(0,43),(.12,43),(.38,136),(.46,136),(.74,276),(1,43)])
        ident,r=s.clip(x=37,y=20,width=0,height=140);g=s.group(clip_path=f'url(#{ident})');s.path(d,C,3,g)
        s.sample(r,'width',lambda t:head(t)-37)
        marker=s.circle(43,135,5,W);s.sample(marker,'cx',head);s.sample(marker,'cy',lambda t:y_at(head(t)))
        if key=='data-story-timeline-trail':
            s.line(43,168,276,168,D,3);thumb=s.circle(43,168,5,C);s.sample(thumb,'cx',head)
        return
    if key in {'data-story-calendar-density','data-story-heatmap-ripple'}:
        ncols=7 if key=='data-story-calendar-density' else 8;pitch=30;x0=160-ncols*pitch/2
        for row in range(5):
            for col in range(ncols):
                x=x0+col*pitch;y=37+row*26;val=.92 if key=='data-story-heatmap-ripple' and col==5 and row==2 else .15+((row*11+col*7)%9)/11
                fixed=centered(s,x+12,y+10);g=s.group(fixed);s.rect(-12,-10,24,20,C,g,opacity=val)
                if key=='data-story-calendar-density':
                    day=row*7+col-1
                    if 1<=day<=31:
                        label(s,str(day),-9,-7,.24,g,W);s.sample(g,'opacity',lambda t,row=row:ease_out(progress(t,.1+row*.12,.23+row*.12)))
                    else:g.set('opacity','0')
                else:
                    distance=max(abs(col-5),abs(row-2));a=.25+distance*.055
                    pulse=(lambda t:ease_out(progress(t,.25,.4))) if distance==0 else (lambda t,a=a:math.sin(math.pi*progress(t,a,a+.2)))
                    scale(s,g,lambda t,pulse=pulse:(1+.15*pulse(t),)*2)
                    outline=s.rect(-12,-10,24,20,'none',g,stroke=W,stroke_width=1.5)
                    s.sample(outline,'opacity',pulse)
        if key=='data-story-heatmap-ripple':
            readout=label(s,'0.92',181,65,.38,color=W);visible(s,readout,.4,.99)
        return
    if key=='data-story-cluster-merge':
        for i in range(16):
            left=i<9;j=i if left else i-9;x=61+j%3*17 if left else 233+(j%3-1)*17;y=71+j//3*18
            a=i*2.39996;rad=8*math.sqrt(i+.5);tx=160+rad*math.cos(a);ty=94+rad*math.sin(a)
            c=s.circle(x,y,5,C if left else W)
            s.sample(c,'cx',lambda t,x=x,tx=tx:x+(tx-x)*ease_in_out(progress(t,.15,.7)))
            s.sample(c,'cy',lambda t,y=y,ty=ty,left=left:y+(ty-y)*ease_in_out(progress(t,.15,.7))+(1 if left else -1)*15*math.sin(math.pi*ease_in_out(progress(t,.15,.7))))
        label(s,'9 + 7 = 16',71,153,.58);return
    if key in {'data-story-event-domino','causal-sequencing'}:
        if key=='causal-sequencing':
            floor(s,148)
            for i in range(8):
                anchor=centered(s,42+i*32,148);g=s.group(anchor);s.rect(-5,-65,10,65,C if i==0 else W,g)
                s.move(g,['0','0','65','65'],kind='rotate',times=[0,.12+i*.065,.26+i*.065,1])
        else:
            for i in range(4):
                x=35+i*73;fixed=centered(s,x+24,129);g=s.group(fixed);s.rect(-24,-59,48,59,D,g);label(s,str(i+1),-8,-43,.75,g)
                s.move(g,['1 .06','1 .06','1 1','1 1'],kind='scale',times=[0,.1+i*.18,.2+i*.18,1])
                check=s.check(x+9,108);check.set('stroke-width','2');draw(s,check,.24+i*.18,.27+i*.18,75)
                if i<3:
                    p=s.line(x+50,100,x+50,100,C,2);s.anim(p,'x2',[x+50,x+50,x+70,x+70],[0,.28+i*.18,.32+i*.18,1])
        return
    if key=='data-story-kpi-relay':
        for i,val in enumerate(('72','128','96')):
            x=44+i*84;s.rect(x,86,66,60,D);label(s,val,x+9,103,.63)
        light=s.group();s.polygon('0 32 -44 153 44 153',C,light,opacity=.16);s.rect(-9,25,18,9,W,light)
        pos(s,light,lambda t:(interp(t,[(0,77),(.3,77),(.42,161),(.63,161),(.75,245),(1,245)]),0));return
    if key=='data-story-queue-compress':
        for i in range(4):
            x=39+i*66;g=s.group();s.rect(x,73,48,48,C if i==0 else D,g);label(s,str(i+1),x+15,86,.7,g)
            if i==0:
                pos(s,g,lambda t:(0,-45*ease_out(progress(t,.4,.55))));s.anim(g,'opacity',[1,1,0,0],[0,.4,.55,1])
                bar=s.rect(x+6,110,0,4,W,g);s.anim(bar,'width',[0,0,36,36],[0,.1,.32,1])
            else:pos(s,g,lambda t,i=i:(-66*ease_out(progress(t,.58+(i-1)*.02,.78+(i-1)*.02)),0))
        number_states(s,['4','3'],[0,.55],x=143,y=151,size=.6);return
    if key=='data-story-sankey-flow':
        s.rect(42,48,10,100,W)
        ident,r=s.clip(x=51,y=20,width=0,height=145);g=s.group(clip_path=f'url(#{ident})')
        s.path('M52 78C126 78 185 64 265 64',C,60,g);s.path('M52 128C126 128 185 136 265 136',PINK,40,g)
        for d in ('M52 78C126 78 185 64 265 64','M52 128C126 128 185 136 265 136'):
            p=s.path(d,W,1,g,stroke_dasharray='2 10');s.anim(p,'stroke-dashoffset',[0,-100])
        s.anim(r,'width',[0,0,224,224],[0,.15,.72,1])
        for y,h,val in ((34,60,'60'),(116,40,'40')):
            n=s.rect(265,y,10,h,W);visible(s,n,.73,.99);lab=label(s,val,281,y+h/2-5,.31);visible(s,lab,.75,.99)
        label(s,'100 = 60 + 40',61,164,.43);return
    if key=='data-story-sentiment-spectrum':
        s.line(43,110,277,110,D,8)
        s.line(160,101,160,122,W,2);label(s,'-',32,104,.5);label(s,'+',279,104,.5)
        pointer=s.polygon('0 0 -7 -12 7 -12',C)
        def v(t):return -.3+.9*(1-math.exp(-6*progress(t,.1,.72))*math.cos(7*progress(t,.1,.72)))
        pos(s,pointer,lambda t:(160+117*v(t),107))
        number_states(s,['-0.30','-0.10','+0.20','+0.50','+0.60'],[0,.18,.28,.42,.65],x=91,y=52,size=.8);return
    if key=='data-story-stream-breathe':
        def boundary(t):return 96+12*math.sin(TAU*t)
        for upper in (True,False):
            p=s.path('M35 96H285',C if upper else W,1,fill=C if upper else W,opacity=.65)
            def d(t,upper=upper):
                xs=[35+i*25 for i in range(11)];middle=[(x,boundary(t)+8*math.sin(x*.023+t*TAU))for x in xs]
                outer=[(x,y+(-28-10*math.sin(t*TAU) if upper else 35+10*math.sin(t*TAU)))for x,y in middle]
                return 'M'+'L'.join(f'{x:.2f} {y:.2f}'for x,y in middle+list(reversed(outer)))+'Z'
            s.sample(p,'d',d,count=25)
        s.line(230,35,230,153,W,1,stroke_dasharray='3 4');return
    if key=='frequency-amplitude-bars':
        floor(s,150)
        for i in range(18):
            bar=s.rect(40+i*14,145,8,5,C if i<5 else W)
            def height(t,i=i):
                bass=(1-i/20)*math.exp(-((t*6)%1)*6)*72
                fine=(.5+.5*math.sin(TAU*t*(5+i*.5)+i))*12*(.3+i/18)
                return 8+bass+fine
            s.sample(bar,'height',height,count=97);s.sample(bar,'y',lambda t,height=height:150-height(t),count=97)
        return
    if key=='beat-grid-choreography':
        s.line(30,137,290,137,D,2)
        for i in range(9):s.line(30+i*32.5,131,30+i*32.5,149 if i%4==0 else 143,C if i%4==0 else W,2)
        play=s.line(30,120,30,155,W,2);pos(s,play,lambda t:(260*t,0))
        for j,at in enumerate((.125,.25,.5,.75)):
            r=s.circle(160,74,12,'none',stroke=C,stroke_width=3)
            s.sample(r,'r',lambda t,at=at:12+25*progress(t,at,at+.12));s.sample(r,'opacity',lambda t,at=at:0 if t<at else 1-progress(t,at,at+.12))
        return
    raise ValueError('Unimplemented reviewed data '+key)


def _camera(s,key,src):
    if key=='camera-depth-translation':
        # Explicit dispatch contract, handled by the source-specific layered view below.
        pass
    if key=='expanding-fading-ring':
        s.circle(160,96,17,C)
        count=2 if src=='ld-pulse' else 1
        for i in range(count):
            ring=s.circle(160,96,12,'none',stroke=C,stroke_width=3)
            s.anim(ring,'r',[12,58],duration=2 if count==2 else 4,begin=i)
            s.anim(ring,'opacity',[.8,0],duration=2 if count==2 else 4,begin=i)
        return
    if key=='delayed-motion-echo':
        if src=='catalog-game-impact-fx-afterimage-dash':
            for i in range(8):
                x=48+184*ease_out(i/7);old=s.rect(x,112,25,31,C,opacity=.15+i*.03)
                start=.13+i*.015;visible(s,old,start,.5+i*.04)
            live=block(s,48,128,25,31);pos(s,live,lambda t:(184*ease_out(progress(t,.13,.36)),0))
        else:
            for i in (3,2,1,0):
                g=label(s,'MOTION',0,83,1,color=W if i==0 else C)
                g.set('opacity',str(1 if i==0 else .5/i))
                pos(s,g,lambda t,i=i:(-190+248*ease_out(progress(t,.1+i*.02,.4+i*.02)),83))
                if i:s.anim(g,'opacity',[0,.5/i,.5/i,0,0],[0,.15,.43,.53+i*.02,1])
        return
    if key=='attention-staging':
        for i in range(5):
            n=block(s,39+i*61,101,43,67,color=C if i==2 else W)
            if i==2:scale(s,n,lambda t:(.9+.1*ease_out(progress(t,.1,.5)),)*2)
            else:s.sample(n,'opacity',lambda t:1-.65*ease_out(progress(t,.1,.5)))
        return
    if key=='aurora-glow':
        blur=soft_filter(s,12)
        for i in range(2):
            g=s.group(filter=blur)
            s.circle(160,95,43,C if i==0 else PINK,g,opacity=.56)
            pos(s,g,lambda t,i=i:((1 if i==0 else -1)*27*math.sin(TAU*t),(-1 if i==0 else 1)*17*math.cos(TAU*t)))
        s.rect(126,62,68,68,B,stroke=W,stroke_width=1);label(s,'A',149,81,.9);return
    if key=='breathing-edge-attenuation':
        scene_art(s)
        for i in range(5):
            n=s.rect(26+i*7,28+i*6,268-i*14,136-i*12,'none',stroke=B,stroke_width=15,opacity=.2)
            s.sample(n,'opacity',lambda t,i=i:(.12+.06*(4-i))*(.7+.3*math.sin(TAU*t)))
        return
    if key in {'blurred-scene-exchange','focus-plane-exchange','depth-scale-scene-exchange','chromatic-slice-cut','chromatic-split','color-pulse'}:
        if key=='color-pulse':
            n=s.rect(79,67,162,58,D,stroke=C,stroke_width=2)
            s.anim(n,'fill',[D,'#2f7375',D]);s.anim(n,'stroke',[C,W,C]);label(s,'STATUS',102,86,.66);return
        if key=='chromatic-split':
            for sign,col in ((-1,C),(1,PINK)):
                g=label(s,'RGB',91,77,1.5,color=col)
                pos(s,g,lambda t,sign=sign:(91+sign*(2+10*max(0,math.sin(TAU*t))),77))
            return
        if key=='chromatic-slice-cut':
            for i in range(6):
                ident,r=s.clip(x=26,y=28+i*23,width=268,height=24);g=s.group(clip_path=f'url(#{ident})');scene_art(s,g)
                s.move(g,['0 0','0 0',f'{(-1 if i%2 else 1)*(8+i*3)} 0',f'{(1 if i%2 else -1)*(11+i)} 0','0 0','0 0'],times=[0,.36,.41,.48,.57,1],discrete=True)
            for i in range(2):
                q=s.rect(26,28,268,136,C if i==0 else PINK,opacity=0)
                s.anim(q,'opacity',[0,0,.18,0,0],[0,.36,.43+i*.04,.56,1],discrete=True)
            return
        if key=='focus-plane-exchange':
            blur=soft_filter(s,5)
            for i,(x,y,size) in enumerate(((90,73,40),(215,114,69))):
                sharp=block(s,x,y,size,size);soft=block(s,x,y,size,size);soft.set('filter',blur)
                s.anim(sharp,'opacity',[i,1-i,1-i],[0,.58,1]);s.anim(soft,'opacity',[1-i,i,i],[0,.58,1])
            return
        for i in range(2):
            pivot=centered(s,160,96);g=s.group(pivot)
            s.rect(-134,-68,268,136,D if i==0 else '#165868',g)
            if i==0:s.circle(-43,-5,26,W,g)
            else:s.rect(24,-36,57,57,W,g)
            s.anim(g,'opacity',[1-i,1-i,i,i],[0,.2,.68,1])
            if key=='depth-scale-scene-exchange':
                if i==0:scale(s,g,lambda t:(1+.3*ease_in_out(progress(t,.2,.68)),)*2)
                else:scale(s,g,lambda t:(.8+.2*ease_in_out(progress(t,.2,.68)),)*2)
            else:
                soft=s.group(pivot,filter=soft_filter(s,6) if i==0 else 'url(#a-soft-'+s._ids+')')
                s.rect(-134,-68,268,136,D if i==0 else '#165868',soft)
                s.circle(-43 if i==0 else 43,-5,26,W,soft)
                s.anim(soft,'opacity',[0,0,.85,0,0],[0,.2,.43,.68,1])
        return
    if key=='depth-pullback':
        ident,r=s.clip(x=26,y=28,width=268,height=136);viewport=s.group(clip_path=f'url(#{ident})');pivot=centered(s,160,96,viewport);n=s.group(pivot)
        card(s,-82,-52,164,104,n);scale(s,n,lambda t:(2.2-1.2*ease_in_out(progress(t,.12,.62)),)*2)
        soft=s.group(pivot,filter=soft_filter(s,6));card(s,-82,-52,164,104,soft);scale(s,soft,lambda t:(2.2-1.2*ease_in_out(progress(t,.12,.62)),)*2);s.sample(soft,'opacity',lambda t:1-ease_in_out(progress(t,.12,.62)));return
    if key=='depth-approach' and src=='catalog-ui-spatial-z-notification':
        pivot=centered(s,160,94);n=s.group(pivot);card(s,-82,-42,164,84,n)
        scale(s,n,lambda t:(interp(t,[(0,.12),(.12,.12),(.44,1.08),(.6,1),(.86,1),(1,.15)]),)*2)
        s.anim(n,'opacity',[0,0,1,1,0],[0,.1,.3,.9,1]);return
    if key=='depth-approach' and src=='catalog-ui-spatial-cursor-depth-pull':
        s.rect(79,50,162,103,'none',stroke=D,stroke_width=2,stroke_dasharray='4 4')
        p=s.polygon('79 50 241 50 241 153 79 153',C,stroke=W,stroke_width=1)
        s.anim(p,'points',['79 50 241 50 241 153 79 153','69 47 239 35 255 138 72 147','69 47 239 35 255 138 72 147'],times=[0,.53,1])
        pointer=s.pointer(280,172);pos(s,pointer,lambda t:(-65*ease_in_out(progress(t,.1,.55)),-54*ease_in_out(progress(t,.1,.55))));return
    if key in {'beat-scale-punch','beat-triggered-motion-duck','game-cinematic-letterbox-focus'}:
        ident,r=s.clip(x=26,y=28,width=268,height=136);viewport=s.group(clip_path=f'url(#{ident})');pivot=centered(s,160,96,viewport);n=s.group(pivot);world=s.group(n,transform='translate(-160 -96)');scene_art(s,world)
        if key=='game-cinematic-letterbox-focus':
            p=lambda t:ease_in_out(progress(t,.1,.6));scale(s,n,lambda t:(1+.14*p(t),)*2)
            a=s.rect(26,28,268,0,B);b=s.rect(26,164,268,0,B)
            s.sample(a,'height',lambda t:27*p(t));s.sample(b,'height',lambda t:27*p(t));s.sample(b,'y',lambda t:164-27*p(t));return
        def pulse(t):return math.exp(-((t*5)%1)*12)
        scale(s,n,lambda t:(1+(.055 if key=='beat-scale-punch' else -.08)*pulse(t),)*2)
        for i in range(5):s.circle(106+i*27,169,3,C)
        if key=='beat-triggered-motion-duck':
            c=s.circle(160,96,18,C);s.sample(c,'r',lambda t:18+10*pulse(t))
        return
    # Depth camera cases use separate fixed layers and explicit axis policies.
    ident,r=s.clip(x=26,y=28,width=268,height=136);viewport=s.group(clip_path=f'url(#{ident})')
    if key=='dolly-zoom-compensation':
        for i in range(4):
            g=centered(s,160,95,viewport);n=s.group(g)
            s.rect(-115+i*17,-61+i*8,230-i*34,122-i*16,'none',n,stroke=D if i<3 else W,stroke_width=2)
            scale(s,n,lambda t,i=i:(1+(3-i)*.13*ease_in_out(progress(t,.1,.72)),)*2)
        s.rect(146,76,28,57,C);s.circle(160,65,13,W);return
    if key=='camera-through-depth-stack':
        for i in range(6):
            fixed=centered(s,160,95,viewport);g=s.group(fixed)
            x=(-1 if i%2 else 1)*42;y=(i%3-1)*18
            s.rect(x-30,y-21,60,42,C if i%3==0 else D,g,stroke=W,stroke_width=1)
            scale(s,g,lambda t,i=i:(.3+2.7*((t+i/6)%1)**2,)*2)
            s.sample(g,'opacity',lambda t,i=i:math.sin(math.pi*((t+i/6)%1)))
        return
    scene=s.group(viewport)
    for i in range(3):
        fixed=centered(s,160,96,scene);g=s.group(fixed)
        x=(-70,35,78)[i];y=(-15,10,25)[i];w=(130,80,49)[i];h=(80,58,39)[i]
        s.rect(x-w/2,y-h/2,w,h,D if i<2 else C,g,stroke=W,stroke_width=1)
        p=lambda t:ease_in_out(progress(t,.1,.72))
        if key=='camera-crane-path':pos(s,g,lambda t,i=i:(0,(12+9*i)*p(t)))
        elif key=='camera-direction-rotation':
            if src=='cam-pan':pos(s,g,lambda t:(-35+70*p(t),0))
            elif i==0:s.move(scene,['-4 160 96','4 160 96','0 160 96'],kind='rotate')
        elif key=='flat-scale-versus-depth':scale(s,g,lambda t:(1+.25*p(t),)*2)
        elif key=='depth-approach':
            if src=='catalog-ui-spatial-cursor-depth-pull':
                scale(s,g,lambda t,i=i:(1+.15*p(t),1+.1*p(t)));pos(s,fixed,lambda t,i=i:(160,96-9*p(t)))
            else:scale(s,g,lambda t,i=i:(1+(i+1)*.13*p(t),)*2)
        elif src=='cam-pedestal':pos(s,g,lambda t,i=i:(0,-25+(i+1)*20*p(t)))
        elif src in {'cam-pullout','cam-pushin'}:
            scale(s,g,lambda t,i=i:(1+(i+1)*.12*(1-p(t) if src=='cam-pullout' else p(t)),)*2)
        else:pos(s,g,lambda t,i=i:((-26+52*p(t))*(i+1)/3,0))
    return


def _control(s,key,src):
    if key in {'border-chase','drawn-path','checkbox-stroke'}:
        if key=='border-chase':
            card(s,65,43,190,112)
            p=s.rect(65,43,190,112,'none',stroke=C,stroke_width=3,stroke_dasharray='93 487')
            s.anim(p,'stroke-dashoffset',[580,0]);return
        if key=='drawn-path':
            if src=='catalog-ui-material-neon-tube-draw':
                p=s.path('M49 129V57H115V105H168V62H267',D,8)
                p=s.path('M49 129V57H115V105H168V62H267',C,5);draw(s,p,length=360)
            else:
                s.rect(87,73,146,47,D);p=s.rect(78,64,164,65,'none',stroke=C,stroke_width=3)
                draw(s,p,length=455);label(s,'FOCUS',108,88,.6)
            return
        if src=='success-check':
            p=s.circle(160,88,36,'none',stroke=C,stroke_width=4);draw(s,p,.08,.43,227)
            q=s.check(136,70);draw(s,q,.44,.64,75);label(s,'DONE',112,142,.7)
        else:
            n=centered(s,160,94);g=s.group(n);r=s.rect(-27,-27,54,54,D,g,stroke=W,stroke_width=2)
            s.anim(r,'fill',[D,D,C,C],[0,.2,.4,1]);s.move(g,['1 1','.9 .9','1 1','1 1'],kind='scale',times=[0,.25,.43,1])
            p=s.check(-25,-21,g,B);draw(s,p,.3,.58,75)
        return

    if key in {'button-completion','button-depression','button-feedback-motion','button-fill-feedback','button-fill-hover','button-light-accent','card-spotlight','click-ripple'}:
        s.rect(71,69,178,53,D,stroke=W,stroke_width=1)
        if key=='button-completion':
            if src=='catalog-ui-button-send-morph':
                face=s.rect(71,69,178,53,C);s.anim(face,'x',[71,71,134,134],[0,.1,.32,1]);s.anim(face,'width',[178,178,53,53],[0,.1,.32,1]);face.set('rx','26')
                plane=s.path('M141 95L174 81L163 111L157 97Z',B,2,fill=B)
                pos(s,plane,lambda t:(95*progress(t,.35,.58)**2,-50*progress(t,.35,.58)**2));s.anim(plane,'opacity',[1,1,0,0],[0,.35,.58,1])
                p=s.check(139,77,color=B);draw(s,p,.64,.78,75);visible(s,p,.62,.99)
            else:
                spin=s.circle(160,96,15,'none',stroke=C,stroke_width=3,stroke_dasharray='58 38')
                s.move(spin,['0 160 96','1080 160 96'],kind='rotate')
                s.anim(spin,'stroke-dasharray',['35 60','62 33','94 1','94 1'],times=[0,.3,.56,1]);s.anim(spin,'opacity',[1,1,0,0],[0,.57,.61,1])
                p=s.check(137,78);draw(s,p,.61,.8,75);visible(s,p,.6,.99)
            return
        if key=='button-depression':
            surface=s.rect(71,66,178,53,C)
            if src=='catalog-ui-button-push-3d':
                s.rect(71,81,178,47,C,opacity=.4)
                s.anim(surface,'y',[66,66,75,75,64,66,66],[0,.15,.25,.43,.54,.64,1])
            else:
                for i in range(6):
                    p=s.rect(73+i,69+i,174-2*i,49-i,'none',stroke=B,stroke_width=2,opacity=0)
                    s.anim(p,'opacity',[0,0,.36*(1-i/6),.36*(1-i/6),0,0],[0,.17,.27,.5,.68,1])
                s.anim(surface,'y',[66,66,67,67,66],[0,.15,.25,.5,1])
            label(s,'PRESS',106,83,.64,color=B);return
        if key=='button-feedback-motion':
            for c in list(s.body)[1:]:s.body.remove(c)
            if src=='catalog-ui-button-elastic-drag':
                origin=(101,111);n=block(s,*origin,100,43);p=lambda t:interp(t,[(0,0),(.12,0),(.4,1),(.5,1),(.62,-.12),(.73,.045),(.83,0),(1,0)])
                pos(s,n,lambda t:(115*p(t),-29*p(t)))
                line=s.line(*origin,*origin,C,3);s.sample(line,'x2',lambda t:origin[0]+115*p(t));s.sample(line,'y2',lambda t:origin[1]-29*p(t))
                ptr=s.pointer(117,122);visible(s,ptr,.1,.5)
            else:
                fixed=centered(s,160,121);g=s.group(fixed);s.rect(-72,-48,144,48,C,g);label(s,'BUTTON',-51,-35,.6,g,B)
                p=lambda t:math.exp(-8*max(0,t-.2))*math.sin(52*max(0,t-.2)) if t>.2 else 0
                if src=='catalog-ui-button-wobble-tilt':angle(s,g,lambda t:12*p(t))
                else:pos(s,g,lambda t:(11*p(t),0))
            return
        if key in {'button-fill-feedback','button-fill-hover','click-ripple'}:
            ident,r=s.clip(x=72,y=70,width=176,height=51,rx=5)
            filled=s.group(clip_path=f'url(#{ident})')
            if key=='click-ripple':
                c=s.circle(205,101,0,W,filled,opacity=.4)
                s.anim(c,'r',[0,0,133,133],[0,.2,.64,1]);s.anim(c,'opacity',[0,.6,0,0],[0,.2,.64,1]);s.pointer(204,99);label(s,'TAP',111,84,.7);return
            if key=='button-fill-hover':
                c=s.circle(120,109,0,C,filled);s.anim(c,'r',[0,0,195,195],[0,.16,.65,1]);s.pointer(119,110)
                label(s,'DETAIL',105,86,.63,color=C)
                label(s,'DETAIL',105,86,.63,filled,B)
                s.body.remove(filled);s.body.append(filled)
                return
            else:
                r=s.rect(72,70,0,51,C,filled)
                values=[0,0,176,176];times=[0,.15,.65,1]
                if src=='catalog-ui-button-hold-confirm':values=[0,0,74,0,0,176,176];times=[0,.05,.24,.32,.43,.83,1]
                s.anim(r,'width',values,times)
            a=label(s,'HOLD' if src=='catalog-ui-button-hold-confirm' else 'SELECT',95,86,.6)
            b=label(s,'DONE',111,86,.6,color=B);s.anim(a,'opacity',[1,1,0,0],[0,.8 if src=='catalog-ui-button-hold-confirm' else .62,.84 if src=='catalog-ui-button-hold-confirm' else .66,1]);s.anim(b,'opacity',[0,0,1,1],[0,.83 if src=='catalog-ui-button-hold-confirm' else .65,.85 if src=='catalog-ui-button-hold-confirm' else .67,1]);return
        if key=='card-spotlight':
            for c in list(s.body)[1:]:s.body.remove(c)
            card(s,69,32,182,129);ident,r=s.clip(x=69,y=32,width=182,height=129,rx=5);g=s.group(clip_path=f'url(#{ident})')
            light=s.group(g)
            for i in range(5):s.circle(0,0,14+i*15,C,light,opacity=.09)
            pos(s,light,lambda t:(160+66*math.sin(TAU*t),95+36*math.sin(TAU*t*1.5)))
            p=s.pointer(0,0);pos(s,p,lambda t:(160+66*math.sin(TAU*t+.1),95+36*math.sin(TAU*t*1.5+.1)));return
        # Fixed geometry for all light-only effects.
        ident,r=s.clip(x=71,y=69,width=178,height=53,rx=5);g=s.group(clip_path=f'url(#{ident})')
        if src=='catalog-ui-button-shine-sweep':
            band=s.polygon('-31 47 -15 47 -41 143 -57 143',W,g,opacity=.8)
            pos(s,band,lambda t:(330*ease_in_out(progress(t,.12,.58)),0));visible(s,band,.12,.59)
        else:
            light=s.group(g)
            for i in range(5):s.circle(0,0,18+i*17,C if i%2 else W,light,opacity=.1)
            pos(s,light,lambda t:(160+42*math.sin(TAU*t),94))
            if src=='catalog-ui-button-pulse-glow':
                halo=s.rect(65,63,190,65,'none',stroke=C,stroke_width=4)
                s.sample(halo,'opacity',lambda t:.15+.85*(.5-.5*math.cos(TAU*t)))
        label(s,'AVAILABLE',88,86,.54);return

    if key in {'command-palette-open','dialog-top-layer','dropdown-origin'}:
        if key=='dropdown-origin' and src=='popover-transition':
            s.circle(91,150,12,D,stroke=W,stroke_width=1);label(s,'...',81,140,.4)
            pivot=centered(s,104,135);g=s.group(pivot);card(s,0,-79,147,79,g)
            scale(s,g,lambda t:(.94+.06*ease_out(progress(t,.12,.43)),)*2)
            s.anim(g,'opacity',[0,0,1,1,0],[0,.12,.43,.86,1]);return
        scene_art(s)
        shade=s.rect(25,27,270,138,B,opacity=0)
        if key!='dropdown-origin':s.anim(shade,'opacity',[0,0,.65,.65],[0,.1,.35,1])
        surface=s.group()
        if key=='dropdown-origin':
            # Nearest control edge stays anchored; body and rows are clipped together.
            s.rect(71,34,137,28,C);label(s,'OPTIONS',80,41,.39,color=B)
            ident,r=s.clip(x=71,y=68,width=160,height=0);g=s.group(surface,clip_path=f'url(#{ident})')
            s.rect(71,68,160,91,D,g)
            for i,val in enumerate(('NEW','POPULAR','PRICE')):
                q=label(s,val,85,79+i*24,.49,g);visible(s,q,.27+i*.035,.99)
            s.anim(r,'height',[0,0,91,91],[0,.12,.42,1]);return
        if key=='dialog-top-layer':
            card(s,77,60,166,86,surface);label(s,'OK',195,128,.3,surface,C)
            pos(s,surface,lambda t:(0,18*(1-ease_out(progress(t,.12,.38)))))
            s.sample(surface,'opacity',lambda t:ease_out(progress(t,.12,.38)));return
        s.rect(61,40,198,117,D,surface,stroke=W,stroke_width=1)
        s.line(61,72,259,72,W,1);label(s,'MO',78,48,.5,surface,C)
        for i,val in enumerate(('MOTION','MODEL','MASK','MIRROR')):
            row=label(s,val,79,83+i*17,.37,surface)
            if i>=2:s.anim(row,'opacity',[1,1,0,0],[0,.38,.53,1])
        s.move(surface,['.94 .94','1 1','1 1'],kind='scale',times=[0,.25,1]);return

    if key in {'drag-inertia','drag-pickup','drag-snap','bottom-sheet-drag','flip-reorder','fanning-card-stack'}:
        if key=='bottom-sheet-drag':
            s.rect(99,16,122,152,D,stroke=W,stroke_width=2);s.rect(110,31,100,48,C,opacity=.4)
            ident,r=s.clip(x=101,y=18,width=118,height=148,rx=7);g=s.group(clip_path=f'url(#{ident})')
            top=lambda t:interp(t,[(0,143),(.1,143),(.3,99),(.48,78),(.68,78),(.8,112),(1,143)])
            shade=s.rect(101,18,118,148,B,g)
            s.sample(shade,'opacity',lambda t:.6*clamp((143-top(t))/65))
            sheet=s.group(g);s.rect(101,0,118,153,'#315560',sheet);s.rect(145,7,30,3,W,sheet)
            for i in range(4):s.rect(113,26+i*19,80-i*9,5,W,sheet)
            pos(s,sheet,lambda t:(0,top(t)))
            for y in (143,99,78):s.line(226,y,242,y,C,2)
            return
        if key=='flip-reorder':
            if src=='filter-reflow':
                for i in range(6):
                    x=54+(i%3)*73;y=55+(i//3)*57;g=s.group();s.rect(x,y,59,43,C if i%2 else D,g);label(s,str(i+1),x+21,y+9,.6,g)
                    if i in (1,4):s.anim(g,'opacity',[1,1,0,0],[0,.17,.35,1])
                    else:
                        j=(0,2,3,5).index(i);nx=54+(j%3)*73;ny=55+(j//3)*57
                        pos(s,g,lambda t,x=x,y=y,nx=nx,ny=ny:((nx-x)*ease_out(progress(t,.37,.65)),(ny-y)*ease_out(progress(t,.37,.65))))
            else:
                dest=(1,3,0,2)
                for i in range(4):
                    row=s.group();s.rect(78,35+i*32,164,25,(C,W,D,PINK)[i],row);label(s,str(i+1),88,40+i*32,.45,row,B if i<2 else W)
                    pos(s,row,lambda t,i=i:(0,(dest[i]-i)*32*ease_in_out(progress(t,.2,.68))))
            return
        if key=='fanning-card-stack':
            for i in (2,1,0):
                fixed=centered(s,160,105);g=s.group(fixed);s.rect(-38,-55,76,110,(C,W,D)[i],g,stroke=B,stroke_width=2)
                p=lambda t,i=i:ease_out(progress(t,.12+i*.03,.62+i*.03))
                pos(s,fixed,lambda t,i=i,p=p:(160+(i-1)*66*p(t),105))
                s.move(g,['0',str((i-1)*23),str((i-1)*20),str((i-1)*20)],kind='rotate',times=[0,.54,.7,1])
            return
        if key=='drag-pickup':
            for row in range(2):
                for col in range(3):s.rect(43+col*82,46+row*63,65,47,D)
            n=block(s,158,70,65,47);sh=s.ellipse(158,108,31,5,C,opacity=.18)
            pos(s,n,lambda t:(26*math.sin(math.pi*progress(t,.15,.75)),-12*math.sin(math.pi*progress(t,.15,.75))))
            inner=s.group(n)
            for child in list(n):
                if child is not inner and child.tag not in ('animate','animateTransform'):n.remove(child);inner.append(child)
            scale(s,inner,lambda t:(1+.045*math.sin(math.pi*progress(t,.15,.75)),)*2)
            s.sample(sh,'ry',lambda t:5+7*math.sin(math.pi*progress(t,.15,.75)))
            return
        s.line(31,137,289,137,D,2)
        if key=='drag-snap':
            s.rect(223,68,59,59,'none',stroke=W,stroke_width=2);n=block(s,63,100,44,44)
            pos(s,n,lambda t:(interp(t,[(0,0),(.12,0),(.45,157),(.51,194),(.58,185),(.69,190),(1,190)]),0))
        else:
            n=block(s,46,100,36,36)
            def xx(t):
                if t<.32:return 67*progress(t,.12,.32)**2
                return 67+139*(1-math.exp(-7*progress(t,.32,.92)))
            pos(s,n,lambda t:(xx(t),0))
            p=s.pointer(51,107);pos(s,p,lambda t:(67*progress(t,.12,.32)**2,0));visible(s,p,.08,.35)
        return

    if key in {'continuous-control-state-shape','count-up','counted-feedback','floating-label','directional-price-update','connected-node-reveal','energy-charge','duplicated-content-loop'}:
        if key=='continuous-control-state-shape':
            if src=='ui-morph':
                r=s.rect(95,75,130,44,C,rx=22)
                s.anim(r,'x',[95,95,138,132,58,58],[0,.15,.35,.53,.76,1]);s.anim(r,'y',[75,75,75,70,43,43],[0,.15,.35,.53,.76,1]);s.anim(r,'width',[130,130,44,56,204,204],[0,.15,.35,.53,.76,1]);s.anim(r,'height',[44,44,44,56,105,105],[0,.15,.35,.53,.76,1]);s.anim(r,'rx',[22,22,22,28,12,12],[0,.15,.35,.53,.76,1])
                for i,value in enumerate(('SEND','...','OK','DETAIL')):
                    g=label(s,value,130 if i<3 else 100,85,.47,color=B);visible(s,g,(.02,.33,.52,.78)[i],(.14,.49,.73,.98)[i])
            else:
                r=s.rect(95,72,130,56,D,rx=28);s.anim(r,'fill',[D,D,C,C],[0,.15,.53,1])
                d=s.circle(123,100,21,W);s.anim(d,'cx',[123,123,201,196,196],[0,.15,.44,.58,1]);old=label(s,'OFF',169,91,.4);new=label(s,'ON',112,91,.4,color=B);s.anim(old,'opacity',[1,1,0,0],[0,.15,.44,1]);s.anim(new,'opacity',[0,0,1,1],[0,.35,.53,1])
            return
        if key=='count-up':
            numeric(s,lambda t:1754*ease_out(progress(t,.1,.75)),x=91,y=74,size=1.1,digits=4);return
        if key=='directional-price-update':
            number_states(s,['182.40','183.60','181.90'],[0,.34,.67],x=57,y=82,size=.95)
            up=s.path('M272 115V78M264 88L272 78L280 88',C,3);down=s.path('M272 78V115M264 105L272 115L280 105',PINK,3)
            s.anim(up,'opacity',[1,1,0,0],[0,.66,.67,1],discrete=True);s.anim(down,'opacity',[0,0,1,1],[0,.66,.67,1],discrete=True);return
        if key=='floating-label':
            s.rect(49,71,222,61,D,stroke=W,stroke_width=1);g=label(s,'EMAIL',68,91,.65)
            pos(s,g,lambda t:(68,91-16*ease_out(progress(t,.1,.34))))
            value=label(s,'NAME.MAIL',68,108,.43);visible(s,value,.4,.99);return
        if key=='counted-feedback':
            if src=='catalog-ui-feedback-clap-counter':
                number_states(s,['24','25','26','27'],[0,.16,.4,.65],x=146,y=81,size=1)
                n=block(s,85,101,56,56);scale(s,n,lambda t:(1-.1*max(math.sin(math.pi*progress(t,.14,.23)),math.sin(math.pi*progress(t,.39,.48)),math.sin(math.pi*progress(t,.64,.73))),)*2)
            else:
                total=7 if src=='catalog-game-progress-login-streak' else 5;done=6 if total==7 else 2
                for i in range(total):
                    x=48+i*(224/(total-1));s.circle(x,132,9,C if i<done else D)
                    if i==done:
                        c=s.circle(x,132,9,C);visible(s,c,.4,.99)
                    label(s,str(i+1),x-4,151,.3)
                number_states(s,['6','7'] if total==7 else ['2/5','3/5'],[0,.4],x=130 if total==7 else 105,y=59,size=1.3)
            return
        if key=='connected-node-reveal':
            if src=='catalog-game-progress-skill-unlock':
                s.line(71,99,250,99,D,5)
                for i in range(3):s.circle(71+i*89,99,22,C if i==0 else D,stroke=W,stroke_width=1)
                p=s.circle(94,99,5,C);s.anim(p,'cx',[94,94,137,137],[0,.14,.5,1]);visible(s,p,.14,.5)
                ok=s.check(140,80);draw(s,ok,.52,.7,75);return
            hub=(89,97);nodes=((190,49),(247,102),(186,148));s.circle(*hub,19,C)
            for i,(x,y) in enumerate(nodes):
                p=s.line(*hub,*hub,W,2);s.anim(p,'x2',[hub[0],hub[0],x,x],[0,.1+i*.15,.27+i*.15,1]);s.anim(p,'y2',[hub[1],hub[1],y,y],[0,.1+i*.15,.27+i*.15,1])
                d=s.circle(x,y,13,D,stroke=C,stroke_width=2);visible(s,d,.28+i*.15,.99)
            return
        if key=='energy-charge':
            for i in range(3):
                c=s.circle(160,94,36+i*16,'none',stroke=C if i%2 else W,stroke_width=2,stroke_dasharray=f'{9+i*8} {8+i*4}')
                s.anim(c,'r',[59+i*11,59+i*11,23+i*5,23+i*5],[0,.1,.6,1]);s.move(c,[f'0 160 94',f'{540 if i%2 else -540} 160 94'],kind='rotate');s.anim(c,'opacity',[.3,.8,.8,0,0],[0,.3,.59,.65,1])
            c=s.circle(160,94,5,C);s.anim(c,'r',[5,5,15,0,0],[0,.1,.6,.75,1]);r=s.circle(160,94,12,'none',stroke=W,stroke_width=3);s.anim(r,'r',[12,12,85,85],[0,.6,.86,1]);s.anim(r,'opacity',[0,0,1,0,0],[0,.58,.6,.86,1]);return
        ident,r=s.clip(x=25,y=57,width=270,height=92);g=s.group(clip_path=f'url(#{ident})')
        for i in range(3):
            word=label(s,'MOTION LAB',24+i*244,81,.9,g)
            pos(s,word,lambda t,i=i:(24+i*244-244*t,81))
        return
    raise ValueError('Unimplemented reviewed control '+key)


def soft_filter(s,amount=5):
    identifier='a-soft-'+s._ids
    f=s.el('filter',s.defs,id=identifier,x='-35%',y='-60%',width='170%',height='220%')
    s.el('feGaussianBlur',f,stdDeviation=amount)
    return 'url(#'+identifier+')'


def _text(s,key,src):
    if key=='animated-glyph-colour-field':
        identifier='a-letters-'+s._ids;mask=s.el('mask',s.defs,id=identifier,maskUnits='userSpaceOnUse',x=0,y=0,width=320,height=200)
        s.rect(0,0,320,200,'black',mask,rx=0)
        glyphs,letters=copy(s,parent=mask,color='white')
        for letter in letters:
            for p in letter:p.set('stroke-width','7')
        field=s.group(mask=f'url(#{identifier})')
        if src=='tx-conic-spin':
            pivot=centered(s,160,96,field);wheel=s.group(pivot)
            for i in range(24):
                a=i*TAU/24;b=(i+1)*TAU/24
                s.polygon(f'0 0 {290*math.cos(a):.2f} {290*math.sin(a):.2f} {290*math.cos(b):.2f} {290*math.sin(b):.2f}',(C,W,PINK)[(i//3)%3],wheel)
            s.move(wheel,['0','360'],kind='rotate')
        elif src=='tx-hue-cycle':
            for i in range(6):
                strip=s.rect(48+i*32,45,33,101,C,field)
                s.anim(strip,'fill',[C,W,PINK,C],begin=i*.12)
        else:
            grad_id='a-colors-'+s._ids;gr=s.el('linearGradient',s.defs,id=grad_id,x1='0%',y1='0%',x2='100%',y2='0%')
            for off,col in ((0,C),(.25,PINK),(.5,W),(.75,C),(1,PINK)):s.el('stop',gr,offset=off,stop_color=col)
            n=s.rect(-210,31,740,133,'url(#'+grad_id+')',field)
            if src=='tx-gradient-flow':pos(s,n,lambda t:(-220*t,0))
            else:
                pivot=centered(s,160,96,field);n2=s.group(pivot)
                field.remove(n);n2.append(n);n.set('x','-380');n.set('y','-84')
                s.move(n2,['-5','5','-5'],kind='rotate')
                inner=s.group(n2);n2.remove(n);inner.append(n);scale(s,inner,lambda t:(1+.08*math.sin(TAU*t),)*2)
        return

    if key in {'animated-word-reflow','balanced-wrap-resplitting','expand-truncated-copy'}:
        if src=='tx-anagram-flip':
            a='MOTION';permutation=(3,1,5,0,2,4)
            for i,char in enumerate(a):
                outer,_=copy(s,char,52+i*36,83)
                x0=52+i*36;x1=52+permutation[i]*36
                pos(s,outer,lambda t,x0=x0,x1=x1:(x0+(x1-x0)*ease_in_out(progress(t,.1,.65)),83+(-1 if x1>x0 else 1)*25*math.sin(math.pi*ease_in_out(progress(t,.1,.65)))))
            return
        if key=='expand-truncated-copy':
            shell=s.rect(49,30,222,57,D)
            ident,r=s.clip(x=59,y=40,width=200,height=27)
            g=s.group(clip_path=f'url(#{ident})')
            for i,txt in enumerate(('MOTION LAB','SOURCE NOTES','READ MORE')):label(s,txt,65,43+i*29,.56,g)
            s.anim(r,'height',[27,27,92,92],[0,.22,.55,1]);s.anim(shell,'height',[57,57,122,122],[0,.22,.55,1])
            ell=label(s,'...',224,43,.5);s.anim(ell,'opacity',[1,1,0,0],[0,.22,.37,1])
            button=label(s,'MORE',65,78,.4,color=C);pos(s,button,lambda t:(65,78+65*ease_in_out(progress(t,.22,.55))))
            return
        if key=='balanced-wrap-resplitting':
            shell=s.rect(31,38,258,114,D,stroke=W,stroke_width=1)
            s.anim(shell,'x',[31,31,77,77],[0,.25,.55,1]);s.anim(shell,'width',[258,258,166,166],[0,.25,.55,1])
            for i,(txt,x0,y0,x1,y1) in enumerate((('MOTION',51,56,88,52),('LAB',171,56,88,92),('TYPE',51,100,158,92))):
                g=label(s,txt,x0,y0,.59)
                pos(s,g,lambda t,x0=x0,y0=y0,x1=x1,y1=y1:(x0+(x1-x0)*ease_in_out(progress(t,.3,.56)),y0+(y1-y0)*ease_in_out(progress(t,.3,.56))))
                s.anim(g,'opacity',[1,1,.35,.35,1,1],[0,.28,.33,.55,.66,1])
            return
        # A single inserted slot changes width; the following word and outer box reflow.
        shell=s.rect(30,65,252,62,D,stroke=W,stroke_width=1);s.anim(shell,'width',[252,252,289,289],[0,.18,.5,1])
        label(s,'WE',42,83,.72)
        slot=s.rect(99,74,72,42,'none',stroke=C,stroke_width=2);s.anim(slot,'width',[72,72,112,112],[0,.18,.5,1])
        a=label(s,'MAKE',108,86,.46);b=label(s,'DESIGN',108,86,.46)
        s.anim(a,'opacity',[1,1,0,0],[0,.18,.42,1]);s.anim(b,'opacity',[0,0,1,1],[0,.23,.5,1])
        after=label(s,'LAB',181,84,.64);pos(s,after,lambda t:(181+40*ease_in_out(progress(t,.18,.5)),84));return

    if key=='ascii-density-text':
        # The large original M is made of independent tiny density marks.
        for row in range(8):
            for col in range(20):
                # Three large, readable M/O/T silhouettes without font outlines.
                hit=(col in (0,1,6,7,9,14,17)) or (col<8 and row in (col,7-col) and row<5) or (9<=col<=14 and row in (0,7)) or (16<=col<=19 and row==0)
                if not hit:continue
                g=s.group();x=37+col*12;y=45+row*13
                p=s.path(f'M{x-2} {y}H{x+3}M{x} {y-3}V{y+3}',C,1.1,g)
                q=s.path(f'M{x-3} {y-3}L{x+3} {y+3}M{x-3} {y+3}L{x+3} {y-3}',W,1,g)
                s.anim(p,'opacity',[.25,1,.25],begin=(row+col%3)*.03)
                s.anim(q,'opacity',[.8,0,.8],begin=(row+col%3)*.03)
                pos(s,g,lambda t,row=row:(3*math.sin(TAU*t+row*.5),0),count=13)
        label(s,'.:+',125,161,.4,color=C);return

    if key in {'base-and-ruby-timing','centre-collapse','centre-out-assembly','character-symbol-resolution','colour-change-hop','distance-graded-word-arrival','damped-letter-arrival'}:
        if key=='base-and-ruby-timing':
            for i,char in enumerate('LAB'):
                outer=s.group();copy(s,char,110+i*32,91,parent=outer)
                ruby=label(s,char,112+i*32,70,.35,outer,C)
                pos(s,outer,lambda t,i=i:(0,20*(1-ease_out(progress(t,.1+i*.06,.5+i*.06)))))
                s.sample(outer,'opacity',lambda t,i=i:ease_out(progress(t,.1+i*.06,.5+i*.06)))
                s.sample(ruby,'opacity',lambda t,i=i:ease_out(progress(t,.13+i*.06,.53+i*.06)))
            return
        if key=='distance-graded-word-arrival':
            for i,(value,x) in enumerate((('MAKE',27),('MOTION',89),('FEEL',177),('REAL',238))):
                g=label(s,value,x,88,.42)
                d=(210,86,38,16)[i];pos(s,g,lambda t,i=i,x=x,d=d:(x+d*(1-ease_out(progress(t,.1+i*.06,.38+i*.06))),88))
            return
        if key=='character-symbol-resolution':
            chars='MOTION';center_order=(2,1,0,0,1,2)
            for i,char in enumerate(chars):
                values=['X','0','3','A',char]
                if src=='tx-char-code-cycle':values=[chr(ord(char)+offset)for offset in (4,3,2,1,0)]
                if src=='tx-number-scramble':values=['8','2','5','9',str((i+2)%10)]
                start=.1+(center_order[i] if src=='tx-decrypt-center' else i)*.045
                if src=='tx-proximity-scramble':
                    start=.14+i*.08
                    values=[char,'.',':','.',char]
                for j,val in enumerate(values):
                    g=label(s,val,58+i*34,83,.9,color=C if j<4 else W)
                    a=0 if j==0 else start+(j-1)*.035;b=start+j*.035 if j<4 else 1
                    ts=sorted(set([0,a,b,1]));s.anim(g,'opacity',[int(a<=t<b or (j==4 and t==1))for t in ts],ts,discrete=True)
            if src=='tx-proximity-scramble':
                p=s.pointer(39,124);pos(s,p,lambda t:(230*progress(t,.1,.7),0))
            return
        _,letters=copy(s)
        for i,g in enumerate(letters):
            if key=='centre-collapse':
                d=abs(i-2.5);p=lambda t,d=d:ease_out(progress(t,.15+(2.5-d)*.04,.65+(2.5-d)*.04))
                pos(s,g,lambda t,i=i,p=p:((2.5-i)*31*p(t),0))
                inner=s.group(g)
                for ch in list(g):
                    if ch is not inner and ch.tag not in ('animate','animateTransform'):g.remove(ch);inner.append(ch)
                scale(s,inner,lambda t,p=p:(max(0,1-p(t)),)*2)
            elif key=='centre-out-assembly':
                d=abs(i-2.5);s.sample(g,'opacity',lambda t,d=d:ease_out(progress(t,.1+d*.07,.35+d*.07)))
                if src=='tx-converge-from-spread':pos(s,g,lambda t,i=i,d=d:((i-2.5)*36*(1-ease_in_out(progress(t,.1+d*.07,.55+d*.07))),0))
            elif key=='colour-change-hop':
                pos(s,g,lambda t,i=i:(0,-5*math.sin(math.pi*progress(t,.1+i*.035,.42+i*.035))))
                for p in g:s.anim(p,'stroke',[C,W,PINK,C],begin=i*.14)
            else:
                begin=.08+i*.055;end=begin+.22
                pos(s,g,lambda t,i=i,begin=begin,end=end:(0,(-1 if i%2 else 1)*94*(1-ease_out(progress(t,begin,end)))))
                inner=s.group(g)
                for ch in list(g):
                    if ch is not inner and ch.tag not in ('animate','animateTransform'):g.remove(ch);inner.append(ch)
                angle(s,inner,lambda t,end=end:22*math.exp(-13*max(0,t-end))*math.sin(65*max(0,t-end)),pivot=(10,28))
        if key=='centre-collapse':
            c=s.circle(146,96,1,C);s.anim(c,'r',[1,1,6,7],[0,.1,.7,1])
        return

    if key in {'black-title-fade-cycle','block-line-rollup','continuous-caption-pill','beat-held-stepped-lyric','flashing-breaking-banner'}:
        if key=='black-title-fade-cycle':
            scene_art(s);blk=s.rect(26,28,268,136,B);ttl,_=copy(s,'TITLE',80,83)
            s.anim(blk,'opacity',[0,0,1,1,0],[0,.1,.25,.86,1]);s.anim(ttl,'opacity',[0,0,1,1,0,0],[0,.28,.39,.67,.79,1]);return
        if key=='block-line-rollup':
            s.rect(39,35,242,125,D);ident,r=s.clip(x=43,y=40,width=234,height=113);g=s.group(clip_path=f'url(#{ident})')
            for i,val in enumerate(('MOTION','SOURCE READY','NEXT FRAME','MOTION LAB')):
                row=label(s,val,56,136,.54,g,C if i==3 else W)
                start=.1+i*.18
                visible(s,row,start,.98)
                pos(s,row,lambda t,i=i:(56,136-28*sum(ease_out(progress(t,.1+j*.18,.16+j*.18))for j in range(i+1,4))))
                if src=='tx-terminal-typing':
                    for j,letter in enumerate(list(row)):
                        s.sample(letter,'opacity',lambda t,start=start,j=j:clamp((t-start-j*.01)*30))
            if src=='tx-terminal-typing':
                caret=s.rect(204,135,8,14,C);s.anim(caret,'opacity',[1,0,1],duration=.8,discrete=True)
            return
        if key=='continuous-caption-pill':
            copy(s,'MAKE LAB',45,83,.92)
            pill=s.rect(39,72,106,45,C,opacity=.28)
            s.anim(pill,'x',[39,39,176,176,39],[0,.16,.35,.68,1]);s.anim(pill,'width',[106,106,92,92,106],[0,.16,.35,.68,1]);return
        if key=='beat-held-stepped-lyric':
            for i,(val,x,y) in enumerate((('MAKE',35,58),('MOTION',125,90),('NOW',80,126))):
                arrival=s.group()
                g=label(s,val,x,y,.65,parent=arrival)
                a=.12+i*.18
                s.anim(g,'opacity',[0,0,1,1],[0,a,a+.02,1],discrete=True)
                s.move(arrival,[f'{(-1 if i%2 else 1)*95} {30 if i%2 else -30}',f'{(-1 if i%2 else 1)*95} {30 if i%2 else -30}','4 -2','0 0','0 0'],times=[0,a,a+.055,a+.085,1],discrete=True)
                s.circle(90+i*60,163,3,C)
            return
        band=s.rect(21,94,0,49,C,rx=0);s.anim(band,'width',[0,0,278,278],[0,.1,.22,1])
        s.anim(band,'fill',[C,C,W,C,W,C],[0,.22,.27,.32,.37,1],discrete=True)
        arrival=s.group()
        ttl=label(s,'BREAKING',40,107,.85,parent=arrival,color=B)
        s.move(arrival,['160 0','160 0','0 0','0 0'],times=[0,.28,.42,1]);s.anim(ttl,'opacity',[0,0,1,1],[0,.28,.3,1]);return

    if key in {'blended-character-overlap','blurred-evaporation','blurred-word-replacement','depth-rack-focus','extruded-long-shadow','dripping-glyph-surface'}:
        if key=='extruded-long-shadow':
            for j in range(9,0,-1):
                g=label(s,'MOTION',57,78,1,color=C)
                g.set('opacity',str(.08+.04*(9-j)))
                pos(s,g,lambda t,j=j:(57+j*4*ease_out(progress(t,.1,.55)),78+j*4*ease_out(progress(t,.1,.55))))
            copy(s,y=78);return
        if key=='blended-character-overlap':
            for i,ch in enumerate('MOTION'):
                g=label(s,ch,47+i*39,80,1.1,color=(C,PINK,W)[i%3])
                pos(s,g,lambda t,i=i:(47+i*39+(2.5-i)*16*ease_in_out(progress(t,.1,.55)),80))
            return
        if key=='dripping-glyph-surface':
            copy(s,y=65)
            for i in range(13):
                x=63+i*15;length=14+((i*7)%37)
                p=s.path(f'M{x} 91V91',W,3)
                s.sample(p,'d',lambda t,x=x,length=length:f'M{x} 91V{91+length*progress(t,.12,.7)**2:.2f}')
                drop=s.circle(x,103,3,C);s.sample(drop,'cy',lambda t,length=length:103+length+34*progress(t,.68,.95)**2);visible(s,drop,.69,.98)
            return
        blur=soft_filter(s,5)
        if key=='depth-rack-focus':
            for near,(val,x,y,sz) in enumerate((('THEN',68,48,.6),('NOW',157,102,1.2))):
                sharp=label(s,val,x,y,sz);soft=label(s,val,x,y,sz);soft.set('filter',blur)
                s.anim(sharp,'opacity',[1-near,near,near,1-near],[0,.45,.75,1]);s.anim(soft,'opacity',[near,1-near,1-near,near],[0,.45,.75,1])
            return
        if key=='blurred-evaporation':
            for i,(val,x) in enumerate((('MAKE',30),('MOTION',108),('FADE',235))):
                g=label(s,val,x,82,.58);soft=label(s,val,x,82,.58);soft.set('filter',blur)
                a=.2+(2-i)*.12
                for node in (g,soft):pos(s,node,lambda t,a=a,x=x:(x,82-24*ease_out(progress(t,a,a+.35))))
                s.anim(g,'opacity',[1,1,0,0],[0,a,a+.2,1]);s.anim(soft,'opacity',[0,0,.7,0,0],[0,a,a+.14,min(.99,a+.36),1])
            return
        for i,val in enumerate(('MOTION','SYSTEM')):
            sharp=label(s,val,58,82,1);soft=label(s,val,58,82,1);soft.set('filter',blur)
            s.anim(sharp,'opacity',[1-i,1-i,i,i],[0,.2,.65,1])
            s.anim(soft,'opacity',[0,0,.7,0,0],[0,.2,.43,.65,1])
            if src=='tx-flip-words-blur' and i==0:
                for node in (sharp,soft):pos(s,node,lambda t:(58+50*ease_out(progress(t,.2,.55)),82-40*ease_out(progress(t,.2,.55))))
        return

    if key in {'clipped-character-reels','clipped-glyph-reel','closed-contour-text','cylindrical-glyph-ring','flipping-character-replacement'}:
        if key in {'clipped-character-reels','clipped-glyph-reel'}:
            n=3 if src!='catalog-kinetic-type-glyph-slot-roll' else 5
            if src=='catalog-kinetic-type-chapter-index-scrub':n=1
            p=lambda t:ease_out(progress(t,.15,.68))
            for i in range(n):
                x=76+i*58 if n==3 else 142 if n==1 else 46+i*47
                s.rect(x-4,62,41,58,D)
                ident,r=s.clip(x=x-3,y=64,width=41,height=54);window=s.group(clip_path=f'url(#{ident})');strip=s.group(window)
                direction=-1 if src=='tx-slot-shuffle' and i%2 else 1
                count=4 if src=='catalog-kinetic-type-chapter-index-scrub' else 5
                for j in range(count):
                    if src=='catalog-kinetic-type-chapter-index-scrub':value=str(j+1)
                    elif src in {'tx-slot-shuffle','catalog-kinetic-type-glyph-slot-roll'}:value=('LAB'[i] if n==3 else 'MOTION'[i]) if j==count-1 else 'MOTION'[(j+i)%6]
                    else:value=str((i+j+2)%10)
                    label(s,value,x+5,73+j*56*direction,.95,strip)
                pos(s,strip,lambda t,i=i,direction=direction,count=count:(0,-direction*(count-1)*56*ease_out(progress(t,.12,.64+i*.035))))
            if src=='catalog-kinetic-type-chapter-index-scrub':
                s.line(42,155,278,155,D,4);thumb=s.circle(42,155,7,C);s.sample(thumb,'cx',lambda t:42+236*p(t))
            return
        if key=='flipping-character-replacement':
            for i,(a,b) in enumerate(zip('MOTION','SYSTEM')):
                anchor=centered(s,57+i*34,98);g=s.group(anchor)
                old=label(s,a,0,-14,.95,g);new=label(s,b,0,-14,.95,g)
                p=lambda t,i=i:ease_in_out(progress(t,.12+i*.045,.43+i*.045))
                scale(s,g,lambda t,p=p:(1,max(.02,abs(math.cos(math.pi*p(t))))))
                s.sample(old,'opacity',lambda t,p=p:int(p(t)<.5));s.sample(new,'opacity',lambda t,p=p:int(p(t)>=.5))
            return
        chars='MOTIONLABMOTIONLAB'
        if key=='cylindrical-glyph-ring':
            for i,ch in enumerate(chars):
                g=label(s,ch,0,0,.6)
                a=lambda t,i=i:TAU*(i/len(chars)-t)
                pos(s,g,lambda t,a=a:(150+96*math.sin(a(t)),89+24*math.cos(a(t))))
                inner=s.group(g)
                for c in list(g):
                    if c is not inner and c.tag not in ('animate','animateTransform'):g.remove(c);inner.append(c)
                scale(s,inner,lambda t,a=a:(math.cos(a(t))*(.73+.15*math.cos(a(t))),.73+.15*math.cos(a(t))))
                s.sample(g,'opacity',lambda t,a=a:.25+.75*(1+math.cos(a(t)))/2)
            return
        # Closed circle / smoothly lobed contour; each letter faces its tangent.
        for i,ch in enumerate(chars):
            g=label(s,ch,0,0,.52)
            def point(t,i=i):
                a=TAU*(i/len(chars)+t*.28)
                if src=='tx-shape-contour-text':return (160+77*math.cos(a)*(1+.18*math.cos(2*a)),96+58*math.sin(a))
                return (160+63*math.cos(a),96+63*math.sin(a))
            pos(s,g,point)
            inner=s.group(g)
            for c in list(g):
                if c is not inner and c.tag not in ('animate','animateTransform'):g.remove(c);inner.append(c)
            angle(s,inner,lambda t,point=point:math.degrees(math.atan2(point(t+.001)[1]-point(t-.001)[1],point(t+.001)[0]-point(t-.001)[0])))
        return

    if key in {'colliding-word-pile','collision-free-comment-lanes','distance-spaced-text-trail','domino-glyph-topple'}:
        if key=='collision-free-comment-lanes':
            ident,r=s.clip(x=29,y=32,width=262,height=130);lane=s.group(clip_path=f'url(#{ident})')
            for i,(v,sz) in enumerate((('WOW',.6),('MOTION LAB',.5),('GG',.65),('NICE WORK',.48),('YES',.6),('HELLO',.55))):
                y=37+i*21;g=label(s,v,299,y,sz,lane,C if i==2 else W)
                width=len(v)*27*sz
                pos(s,g,lambda t,y=y,width=width,i=i:(299-(262+width)*((t+i*.16)%1),y))
            return
        if key=='distance-spaced-text-trail':
            raw=[(i/240,45+230*i/240,103+38*math.sin(4.85*i/240))for i in range(241)]
            distances=[0]
            for a,b in zip(raw,raw[1:]):distances.append(distances[-1]+math.hypot(b[1]-a[1],b[2]-a[2]))
            us=[]
            for i in range(10):
                goal=distances[-1]*i/9
                for j in range(1,len(distances)):
                    if distances[j]>=goal:
                        us.append(raw[j-1][0]+(raw[j][0]-raw[j-1][0])*(goal-distances[j-1])/(distances[j]-distances[j-1]));break
            points=[(45+230*u,103+38*math.sin(4.85*u))for u in us]
            s.path('M'+'L'.join(f'{x} {y}'for x,y in points),D,1)
            for i,(x,y) in enumerate(points):
                g=label(s,'LAB',x,y,.36,color=C if i%3==0 else W)
                start=.08+us[i]*.58;visible(s,g,start,min(.98,start+.35))
                scale(s,g,lambda t,start=start:(1-.45*progress(t,start,start+.35),)*2)
                inner=s.group(g)
                for child in list(g):
                    if child is not inner and child.tag not in ('animate','animateTransform'):g.remove(child);inner.append(child)
                inner.set('transform',f'rotate({math.degrees(math.atan2(38*4.85*math.cos(us[i]*4.85),230)):.3f})')
            p=s.pointer(0,0);pos(s,p,lambda t:(45+232*progress(t,.08,.66),103+38*math.sin(9.7*progress(t,.08,.66))));return
        if key=='domino-glyph-topple':
            floor(s,128)
            for i,ch in enumerate('MOTION'):
                g=label(s,ch,53+i*36,99,.9)
                rotating=s.group(g)
                for child in list(g):
                    if child is not rotating:g.remove(child);rotating.append(child)
                s.move(rotating,['0 18 28','0 18 28','72 18 28','72 18 28'],kind='rotate',times=[0,.15+i*.065,.3+i*.065,1])
                s.circle(53+i*36+18,127,2,C)
            return
        floor(s,153)
        for i,(v,x,y) in enumerate((('MOTION',43,127),('LAB',175,127),('TYPE',98,93),('NOW',115,59))):
            g=label(s,v,x,y,.65)
            start=.08+i*.14
            pos(s,g,lambda t,start=start,x=x,y=y:(x,y-180*(1-min(1,progress(t,start,start+.23))**2)))
            visible(s,g,start,.99)
        return

    if key in {'camera-through-type-field','caption-collision-relocation','depth-flight-arrival'}:
        if key=='caption-collision-relocation':
            scene_art(s);bottom=label(s,'MOTION LAB',49,131,.65)
            obstacle=s.rect(70,120,185,36,C,opacity=.6);visible(s,obstacle,.32,.99)
            right=s.group()
            for i,ch in enumerate('MOTION'):label(s,ch,269,40+i*19,.5,right)
            s.anim(bottom,'opacity',[1,1,0,0],[0,.45,.451,1],discrete=True);s.anim(right,'opacity',[0,0,1,1],[0,.45,.451,1],discrete=True);return
        if key=='camera-through-type-field':
            ident,r=s.clip(x=25,y=28,width=270,height=140);screen=s.group(clip_path=f'url(#{ident})');world=s.group(screen)
            copy(s,'MOTION',40,50,parent=world);g=label(s,'LAB',220,50,.9,world);g.set('transform','translate(245 65) rotate(90)')
            label(s,'TYPE',150,170,1,world)
            s.move(world,['0 0','0 0','-90 -60','-90 -60','0 0'],times=[0,.12,.42,.72,1]);return
        _,letters=copy(s)
        if src=='tumble-in':
            # Existing base source is a rotating object, not a glyph field.
            for c in list(s.body)[1:]:s.body.remove(c)
            n=block(s,42,108,45,45);pos(s,n,lambda t:(221*ease_out(progress(t,.1,.55)),0))
            inner=s.group(n)
            for c in list(n):
                if c is not inner and c.tag not in ('animate','animateTransform'):n.remove(c);inner.append(c)
            s.move(inner,['-180','-24','0','0'],kind='rotate',times=[0,.55,.7,1]);return
        for i,g in enumerate(letters):
            p=lambda t,i=i:ease_out(progress(t,.1+i*.035,.5+i*.035))
            scale(s,g,lambda t,p=p:(.13+.87*p(t),max(.03,abs(math.cos((1-p(t))*TAU*1.2)))*(.13+.87*p(t)) if src=='tx-tumble-in' else .13+.87*p(t)))
            s.sample(g,'opacity',lambda t,p=p:clamp(p(t)*2))
        return
    raise ValueError('Unimplemented reviewed text '+key)


def _physics(s,key,src):
    if key in {'anticipation-move','controlled-overshoot','axis-stretch','duration-by-scale-and-distance','enter-exit-asymmetry','fade-slide'}:
        if key=='duration-by-scale-and-distance':
            if src=='t-distance':
                for i,(dist,end) in enumerate(((56,.3),(112,.4),(224,.55))):
                    y=51+i*46;s.line(34,y,34+dist,y,D,2)
                    p=s.circle(34,y,8,C);s.sample(p,'cx',lambda t,dist=dist,end=end:34+dist*ease_in_out(progress(t,.1,end)))
                    label(s,str(round((end-.1)*1000)),270,y-5,.23)
            else:
                for i,(size,end) in enumerate(((17,.24),(32,.4),(51,.65))):
                    n=block(s,64+i*94,94,size*1.7,size*1.5)
                    scale(s,n,lambda t,end=end:(ease_out(progress(t,.1,end)),)*2)
                    label(s,str(round((end-.1)*1000)),45+i*94,155,.3)
            return
        if key=='fade-slide':
            if src=='scroll-reveal':
                s.rect(82,25,156,139,'none',stroke=W,stroke_width=1)
                ident,r=s.clip(x=83,y=26,width=154,height=136);world=s.group(clip_path=f'url(#{ident})')
                for i in range(4):
                    c=card(s,98,40+i*58,123,43,world)
                    pos(s,c,lambda t:(0,-120*ease_in_out(progress(t,.1,.8))))
                    s.sample(c,'opacity',lambda t,i=i:clamp((t-.08-i*.13)*7))
                return
            n=block(s,160,100,138,69)
            if src=='snap-in':pos(s,n,lambda t:(-44*(1-ease_out(progress(t,.14,.34))),0))
            else:pos(s,n,lambda t:(0,25*(1-ease_out(progress(t,.12,.42)))))
            s.sample(n,'opacity',lambda t:ease_out(progress(t,.1,.4)));return
        if key=='enter-exit-asymmetry':
            n=block(s,160,94,102,64)
            pos(s,n,lambda t:(-230*(1-ease_out(progress(t,.1,.35)))+230*progress(t,.75,.91)**3,0))
            s.line(47,155,47+90,155,C,6);s.line(204,155,267,155,W,6)
            label(s,'IN',55,165,.3);label(s,'OUT',209,165,.3);return
        floor(s)
        if key=='axis-stretch':
            n=block(s,42,119,30,30)
            p=lambda t:ease_in_out(progress(t,.13,.75))
            pos(s,n,lambda t:(235*p(t),0))
            inner=s.group(n)
            for c in list(n):
                if c is not inner and c.tag not in ('animate','animateTransform'):n.remove(c);inner.append(c)
            scale(s,inner,lambda t:(1+.6*math.sin(math.pi*p(t)),1/(1+.6*math.sin(math.pi*p(t)))))
            return
        if src=='exaggeration':
            n=centered(s,160,95);r=s.group(n);s.circle(0,0,33,C,r);s.check(-25,-18,r,B)
            scale(s,r,lambda t:(max(0,1-math.exp(-8*progress(t,.1,.65))*math.cos(11*progress(t,.1,.65))),)*2);return
        if src=='s-budget':
            for i,amp in enumerate((0,.04,.1,.2)):
                x=49+i*74;s.line(x-20,55,x+20,55,D,1)
                n=block(s,x,138,30,24)
                pos(s,n,lambda t,amp=amp:(0,-80*(1-math.exp(-8*progress(t,.1,.65))*math.cos((4+amp*15)*progress(t,.1,.65)))))
                label(s,str(round(amp*100))+'%',x-17,162,.3)
            return
        start=47;target=254
        if src=='e-inback':
            # Reverse only at departure; Back In must not overshoot arrival.
            keys=[(0,0),(.12,0),(.28,-18),(.4,-13),(.55,39),(.72,207),(1,207)]
        elif key=='anticipation-move' or src=='e-inoutback':keys=[(0,0),(.12,0),(.24,-18),(.49,220),(.6,207),(1,207)]
        elif src=='e-outback':keys=[(0,0),(.1,0),(.48,229),(.64,207),(1,207)]
        else:keys=[(0,0),(.1,0),(.4,225),(.62,207),(1,207)]
        s.line(target,58,target,151,W,1,stroke_dasharray='4 4')
        n=block(s,start,120,32,32);pos(s,n,lambda t:(interp(t,keys),0))
        if src in {'e-inback','e-inoutback','e-outback'}:
            s.path('M31 53H289',D,1)
            pts=' '.join(f'{31+258*t:.2f},{50-interp(t,keys)/207*27:.2f}'for t in [i/80 for i in range(81)])
            s.el('polyline',points=pts,fill='none',stroke=C,stroke_width=2)
        return

    if key in {'arc-travel','ballistic-trajectories'}:
        if key=='ballistic-trajectories':
            floor(s,155)
            for i in range(5):
                n=s.circle(38,152,5,C if i==0 else W)
                s.sample(n,'cx',lambda t,i=i:38+min(1,progress(t,.1+i*.025,.74+i*.025))*150*(.4+i*.12))
                s.sample(n,'cy',lambda t,i=i:152-330*progress(t,.1+i*.025,.74+i*.025)+330*progress(t,.1+i*.025,.74+i*.025)**2)
            return
        path='M37 140Q157 12 281 133'
        if src=='svg-motion-path':path='M35 115C76 10 117 37 160 101S246 164 284 53'
        s.path(path,D,2)
        def curve(t):
            p=ease_in_out(progress(t,.12,.82))
            if src=='svg-motion-path':return (35+249*p,105+45*math.sin(p*TAU*1.3))
            return ((1-p)**2*37+2*(1-p)*p*157+p*p*281,(1-p)**2*140+2*(1-p)*p*12+p*p*133)
        # Draw the very curve used for the rider, including the non-parabolic member.
        guide='M'+'L'.join(f'{x:.3f} {y:.3f}'for x,y in (curve(i/96)for i in range(97)))
        for child in list(s.body):
            if child.tag=='path' and child.get('d')==path:child.set('d',guide)
        if src=='arcs':
            s.line(37,140,281,133,D,1,stroke_dasharray='4 4')
            rigid=s.circle(37,140,6,W)
            s.sample(rigid,'cx',lambda t:37+244*ease_in_out(progress(t,.12,.82)))
            s.sample(rigid,'cy',lambda t:140-7*ease_in_out(progress(t,.12,.82)))
        n=s.group();s.path('M12 0L-8 -7L-5 0L-8 7Z',C,2,n,fill=C) if src in {'follow-path','svg-motion-path','ui-cursorarc'} else s.rect(-9,-9,18,18,C,n)
        pos(s,n,curve)
        if src in {'follow-path','svg-motion-path'}:
            inner=s.group(n)
            for c in list(n):
                if c is not inner and c.tag not in ('animate','animateTransform'):n.remove(c);inner.append(c)
            angle(s,inner,lambda t:math.degrees(math.atan2(curve(min(1,t+.003))[1]-curve(max(0,t-.003))[1],curve(min(1,t+.003))[0]-curve(max(0,t-.003))[0])))
        if src=='ui-cursorarc':
            s.rect(252,119,41,30,'none',stroke=W,stroke_width=2)
            ping=s.circle(274,132,16,'none',stroke=C,stroke_width=2);visible(s,ping,.84,.95)
        return

    if key in {'attention-bounce','bounce-arrival-profiles','bounce-land','contact-deformation'}:
        floor(s,150)
        if key=='contact-deformation' and src=='heavy-stop':
            n=block(s,48,125,35,50);pos(s,n,lambda t:(210*ease_out(progress(t,.1,.48)),0))
            inner=s.group(n)
            for c in list(n):
                if c is not inner and c.tag not in ('animate','animateTransform'):n.remove(c);inner.append(c)
            scale(s,inner,lambda t:(1-.2*math.exp(-12*max(0,t-.48))*math.sin(progress(t,.43,.6)*math.pi),1+.2*math.exp(-12*max(0,t-.48))*math.sin(progress(t,.43,.6)*math.pi)));return
        if key=='attention-bounce':
            keys=[(0,0),(.14,0),(.3,-34),(.43,0),(.51,-14),(.6,0),(1,0)] if src=='tx-attention-bounce' else [(0,0),(.16,0),(.33,-30),(.48,0),(1,0)]
        elif src=='settle-drop':keys=[(0,-89),(.1,-89),(.38,0),(1,0)]
        else:keys=[(0,-83),(.1,-83),(.3,0),(.43,-42),(.55,0),(.64,-19),(.72,0),(.78,-6),(.84,0),(1,0)]
        if src=='squash':
            rigid=s.circle(91,120,15,'none',stroke=W,stroke_width=2)
            s.sample(rigid,'cy',lambda t:135-91*4*t*(1-t))
            x=222
        else:x=160
        pivot=centered(s,x,150);mover=s.group(pivot);obj=s.group(mover)
        if src=='tx-attention-bounce':label(s,'LAB',-35,-36,.9,obj)
        else:s.ellipse(0,-16,16,16,C,obj)
        if src=='squash':pos(s,mover,lambda t:(0,-91*4*t*(1-t)))
        else:pos(s,mover,lambda t:(0,interp(t,keys)))
        contacts=[.38] if src=='settle-drop' else [.3,.55,.72,.84]
        if key=='attention-bounce':contacts=[.43,.6] if src=='tx-attention-bounce' else [.48]
        def squash(t):return max((max(0,1-abs(t-c)/.035) for c in contacts),default=0)
        if src=='squash':scale(s,obj,lambda t:(1/(.76 if t<.035 or t>.965 else 1+.15*abs(1-2*t)),.76 if t<.035 or t>.965 else 1+.15*abs(1-2*t)))
        else:scale(s,obj,lambda t:(1+.3*squash(t),1-.25*squash(t)))
        return

    if key in {'breathing','elastic-scale','button-compression-feedback','button-elastic-press'}:
        pivot=centered(s,160,100);n=s.group(pivot);s.rect(-63,-25,126,50,C,n)
        if src in {'press-feedback','ui-press','catalog-ui-button-bounce-press'}:
            label(s,'PRESS',-40,-10,.58,n,B)
            keys=[(0,1),(.16,1),(.25,.93),(.42,.93),(.52,1.045),(.63,1),(1,1)]
            scale(s,n,lambda t:(interp(t,keys),)*2)
            ptr=s.pointer(196,130);visible(s,ptr,.12,.52)
        elif src=='catalog-ui-button-jelly-squash':
            scale(s,n,lambda t:(1+.23*math.exp(-5*max(0,t-.18))*math.sin(35*max(0,t-.18)),1/(1+.23*math.exp(-5*max(0,t-.18))*math.sin(35*max(0,t-.18)))))
        elif key=='breathing':scale(s,n,lambda t:(1+.035*math.sin(TAU*t),)*2)
        elif src=='elastic-scale':scale(s,n,lambda t:(max(.05,1-math.exp(-7*progress(t,.1,.65))*math.cos(15*progress(t,.1,.65))),)*2)
        else:
            p=lambda t:interp(t,[(0,0),(.15,0),(.38,1),(.48,1),(.58,-.24),(.66,.1),(.75,0),(1,0)])
            pos(s,pivot,lambda t:(160+70*p(t),100))
            scale(s,n,lambda t:(1+.5*p(t),1/(1+.5*p(t))))
            tether=s.line(44,100,98,100,W,2);s.sample(tether,'x2',lambda t:98+70*p(t))
        return

    if key in {'counter-rotate','coin-spin','flip-card','fold-in','collapse-away'}:
        if key=='counter-rotate':
            fixed=centered(s,160,96);outer=s.group(fixed);inner=s.group(fixed)
            for i in range(8):s.circle(57*math.cos(i*TAU/8),57*math.sin(i*TAU/8),7 if i==0 else 4,C,outer)
            s.rect(-21,-21,42,42,W,inner);s.polygon('0 -21 8 -9 -8 -9',B,inner)
            s.move(outer,['0','360','360'],kind='rotate',times=[0,.7,1]);s.move(inner,['0','-360','-360'],kind='rotate',times=[0,.7,1]);return
        if key=='collapse-away':
            pivot=centered(s,160,147);n=s.group(pivot);card(s,-80,-94,160,94,n)
            s.move(n,['1 1','1 1','1 .04','1 .04'],kind='scale',times=[0,.2,.7,1]);s.anim(n,'opacity',[1,1,0,0],[0,.2,.7,1]);return
        if key=='fold-in':
            # Explicit projected top hinge; top edge remains unchanged.
            p=s.polygon('61 44 259 44 238 52 82 52',D,stroke=C,stroke_width=2)
            s.anim(p,'points',['61 44 259 44 238 52 82 52','61 44 259 44 259 148 61 148','61 44 259 44 259 148 61 148'],times=[0,.55,1])
            s.line(48,44,272,44,W,2);return
        n=centered(s,160,96);face=s.group(n)
        if key=='coin-spin':
            s.circle(0,0,43,C,face);s.circle(0,0,33,'none',face,stroke=W,stroke_width=2);label(s,'1',-9,-15,.9,face,B)
            scale(s,face,lambda t:(max(.035,abs(math.cos(6*math.pi*ease_out(progress(t,.1,.7))))),1))
        else:
            s.rect(-72,-48,144,96,C,face);a=label(s,'A',-10,-16,1,face,B);b=label(s,'B',-10,-16,1,face,B)
            scale(s,face,lambda t:(max(.018,abs(math.cos(math.pi*ease_in_out(progress(t,.1,.65))))),1))
            s.sample(a,'opacity',lambda t:int(t<.375),count=73);s.sample(b,'opacity',lambda t:int(t>=.375),count=73)
        return

    if key in {'follow-through','contact-freeze','damped-oscillation-profiles'}:
        floor(s)
        if key=='damped-oscillation-profiles':
            if src=='e-wiggle':
                pivot=centered(s,160,55);n=s.group(pivot);s.path('M-25 62Q-24 12 0 10Q24 12 25 62Z',C,3,n,fill=C);s.circle(0,69,7,W,n)
                angle(s,n,lambda t:24*math.sin(progress(t,.1,.8)*TAU*6)*(1-progress(t,.1,.8)));return
            n=block(s,47,92,33,33);pos(s,n,lambda t:(210*(1-math.exp(-7*progress(t,.1,.8))*math.cos(17*progress(t,.1,.8))),0))
            s.line(257,42,257,151,W,1,stroke_dasharray='3 3');return
        if key=='contact-freeze':
            if src=='catalog-game-impact-fx-parry-time-slice':
                for sign in (-1,1):
                    fixed=centered(s,160,111);blade=s.group(fixed);s.rect(-5,-66,10,87,C if sign==1 else W,blade)
                    s.move(blade,[str(-sign*65),str(sign*38),str(sign*38),str(-sign*55),str(-sign*55)],kind='rotate',times=[0,.3,.43,.68,1])
            else:
                s.rect(247,70,22,70,W);n=s.circle(35,105,13,C)
                s.anim(n,'cx',[35,35,233,233,166,166],[0,.1,.4,.46,.7,1])
                mark=s.path('M239 82L250 92M239 126L250 114',C,3);visible(s,mark,.4,.49)
            return
        body=block(s,62,126,34,44);pos(s,body,lambda t:(199*ease_in_out(progress(t,.1,.5)),0))
        for j in range(5):
            c=s.circle(55,116+j*2,3,C)
            s.sample(c,'cx',lambda t,j=j:45-j*12+199*(1-math.exp(-7*progress(t,.14+j*.028,.76))*math.cos(6*progress(t,.14+j*.028,.76))))
            if j:
                l=s.line(45,116+(j-1)*2,33,116+j*2,C,3)
                s.sample(l,'x1',lambda t,j=j:45-(j-1)*12+199*(1-math.exp(-7*progress(t,.14+(j-1)*.028,.76))*math.cos(6*progress(t,.14+(j-1)*.028,.76))))
                s.sample(l,'x2',lambda t,j=j:45-j*12+199*(1-math.exp(-7*progress(t,.14+j*.028,.76))*math.cos(6*progress(t,.14+j*.028,.76))))
        return
    raise ValueError('Unimplemented reviewed physics '+key)


MEMBERS = {'accordion-open': ('accordion-open', 'auto-height-expand', 'list-expand'), 'accordion-text-panels': ('tx-paper-fold',), 'after-shake': ('after-shake', 'cam-shake'), 'alternating-masked-lines': ('tx-alternating-line-direction',), 'anchored-tooltip-arrival': ('ui-tooltip',), 'anchored-wave-location': ('catalog-data-story-signal-pulse-map', 'catalog-game-hud-minimap-ping', 'catalog-ui-material-chrome-ripple', 'catalog-ui-spatial-spatial-audio-locator'), 'angled-mask-edge': ('tx-diagonal-cut-reveal',), 'angular-aperture-reveal': ('tr-clock',), 'animated-glyph-colour-field': ('tx-aurora-text', 'tx-conic-spin', 'tx-gradient-flow', 'tx-hue-cycle'), 'animated-word-reflow': ('tx-anagram-flip', 'tx-layout-word-insert'), 'anticipation-move': ('anticipation', 'anticipation-move', 'e-inback'), 'arc-travel': ('arc-travel', 'arcs', 'follow-path', 'svg-motion-path', 'ui-cursorarc'), 'ascii-density-text': ('tx-ascii-render',), 'asymmetric-audio-picture-cut': ('tr-jcut',), 'asymmetric-eye-blink': ('ch-blink',), 'asynchronous-scale-breathe': ('tx-scale-breathe',), 'attention-bounce': ('attention-bounce', 'tx-attention-bounce'), 'attention-staging': ('staging',), 'aurora-glow': ('aurora-glow',), 'axis-stretch': ('axis-stretch',), 'balanced-wrap-resplitting': ('tx-balanced-reflow',), 'ballistic-burst-trails': ('pt-fireworks',), 'ballistic-confetti': ('pt-confetti',), 'ballistic-trajectories': ('s-projectile',), 'bar-chart-stagger': ('bar-chart-stagger',), 'base-and-ruby-timing': ('tx-ruby-sync',), 'baseline-spacing-collapse': ('tx-line-spacing-collapse',), 'beat-grid-choreography': ('sd-cues', 't-beat'), 'beat-held-stepped-lyric': ('tx-lyric-tame-tsume',), 'beat-scale-punch': ('cam-punch',), 'beat-triggered-motion-duck': ('sd-duck',), 'black-title-fade-cycle': ('tx-fade-through-black',), 'blended-character-overlap': ('tx-blend-overlap',), 'block-line-rollup': ('tx-roll-up-caption', 'tx-terminal-typing'), 'blurred-evaporation': ('tx-blur-evaporate-out',), 'blurred-scene-exchange': ('tr-blur',), 'blurred-word-replacement': ('tx-blur-crossfade', 'tx-flip-words-blur'), 'border-chase': ('border-chase',), 'bottom-sheet-drag': ('bottom-sheet-drag',), 'bounce-arrival-profiles': ('e-bounce',), 'bounce-land': ('bounce-land', 'double-bounce'), 'breathing': ('breathing',), 'breathing-edge-attenuation': ('lk-vignette',), 'brightness-sized-dot-field': ('lk-halftone',), 'button-completion': ('catalog-ui-button-loading-success', 'catalog-ui-button-send-morph'), 'button-compression-feedback': ('press-feedback', 'ui-press'), 'button-depression': ('catalog-ui-button-inner-press', 'catalog-ui-button-push-3d'), 'button-elastic-press': ('catalog-ui-button-bounce-press', 'catalog-ui-button-jelly-squash'), 'button-feedback-motion': ('catalog-ui-button-elastic-drag', 'catalog-ui-button-error-shake', 'catalog-ui-button-wobble-tilt'), 'button-fill-feedback': ('catalog-ui-button-fill-sweep', 'catalog-ui-button-hold-confirm'), 'button-fill-hover': ('button-fill-hover',), 'button-light-accent': ('catalog-ui-button-breathing-gradient', 'catalog-ui-button-pulse-glow', 'catalog-ui-button-shine-sweep'), 'camera-crane-path': ('cam-crane',), 'camera-depth-translation': ('cam-parallax', 'cam-pedestal', 'cam-pullout', 'cam-pushin', 'cam-truck'), 'camera-direction-rotation': ('cam-pan', 'cam-roll'), 'camera-through-depth-stack': ('3d-depth',), 'camera-through-type-field': ('tx-kinetic-camera',), 'caption-collision-relocation': ('tx-vertical-subtitle',), 'card-spotlight': ('card-spotlight',), 'causal-sequencing': ('cause',), 'centre-collapse': ('tx-collapse-to-center',), 'centre-out-assembly': ('tx-center-out-reveal', 'tx-converge-from-spread'), 'character-idle-weight-shift': ('ch-idle',), 'character-surprise-pose': ('ch-take',), 'character-symbol-resolution': ('tx-char-code-cycle', 'tx-char-flicker-in', 'tx-decrypt-center', 'tx-number-scramble', 'tx-proximity-scramble', 'tx-scramble-decode'), 'chart-draw': ('chart-draw',), 'checkbox-stroke': ('checkbox-stroke', 'success-check'), 'chromatic-slice-cut': ('tr-glitch',), 'chromatic-split': ('chromatic-split',), 'circular-aperture-reveal': ('iris-open', 'tr-iris', 'view-transition-circle'), 'circular-color-cover-and-release': ('tr-flood',), 'circular-progress': ('circular-progress',), 'click-ripple': ('click-ripple',), 'clipped-character-reels': ('tx-odometer-roll', 'tx-slot-shuffle'), 'clipped-glyph-reel': ('catalog-kinetic-type-chapter-index-scrub', 'catalog-kinetic-type-glyph-slot-roll'), 'closed-contour-text': ('tx-circular-text-spin', 'tx-shape-contour-text'), 'coherent-noise-particle-group': ('pt-swarm',), 'coin-spin': ('coin-spin',), 'collapse-away': ('collapse-away',), 'colliding-word-pile': ('tx-falling-pile',), 'collision-free-comment-lanes': ('tx-danmaku-comments',), 'color-pulse': ('color-pulse',), 'colour-change-hop': ('tx-random-color-pop',), 'command-palette-open': ('command-palette-open',), 'connected-node-reveal': ('catalog-data-story-topology-bloom', 'catalog-game-progress-skill-unlock'), 'contact-deformation': ('e-custombounce', 'heavy-stop', 'impact-squash', 'settle-drop', 'squash'), 'contact-freeze': ('catalog-game-impact-fx-hit-stop', 'catalog-game-impact-fx-parry-time-slice'), 'continuous-caption-pill': ('tx-highlight-pill',), 'continuous-control-state-shape': ('toggle-morph', 'ui-morph'), 'controlled-overshoot': ('e-inoutback', 'e-outback', 'exaggeration', 'magnetic-snap', 'overshoot', 's-budget'), 'count-up': ('count-up',), 'counted-feedback': ('catalog-game-progress-login-streak', 'catalog-game-progress-mission-step', 'catalog-ui-feedback-clap-counter'), 'counter-rotate': ('counter-rotate',), 'cylindrical-glyph-ring': ('tx-cylinder-text',), 'damped-letter-arrival': ('ty-inertia',), 'damped-oscillation-profiles': ('e-elastic', 'e-wiggle'), 'data-point-plot-reveal': ('dv-scatter',), 'data-story-budget-bloom': ('catalog-data-story-budget-bloom',), 'data-story-calendar-density': ('catalog-data-story-calendar-density',), 'data-story-cluster-merge': ('catalog-data-story-cluster-merge',), 'data-story-confidence-fog': ('catalog-data-story-confidence-fog',), 'data-story-delta-split': ('catalog-data-story-delta-split',), 'data-story-event-domino': ('catalog-data-story-event-domino',), 'data-story-goal-projection': ('catalog-data-story-goal-projection',), 'data-story-heatmap-ripple': ('catalog-data-story-heatmap-ripple',), 'data-story-kpi-relay': ('catalog-data-story-kpi-relay',), 'data-story-queue-compress': ('catalog-data-story-queue-compress',), 'data-story-sankey-flow': ('catalog-data-story-sankey-flow',), 'data-story-sentiment-spectrum': ('catalog-data-story-sentiment-spectrum',), 'data-story-stream-breathe': ('catalog-data-story-stream-breathe',), 'data-story-timeline-trail': ('catalog-data-story-timeline-trail',), 'delayed-motion-echo': ('catalog-game-impact-fx-afterimage-dash', 'catalog-kinetic-type-echo-caption'), 'depth-approach': ('catalog-ui-spatial-camera-dolly-ui', 'catalog-ui-spatial-cursor-depth-pull', 'catalog-ui-spatial-z-notification'), 'depth-flight-arrival': ('tumble-in', 'tx-tumble-in', 'tx-z-fly-in'), 'depth-layered-falling-particles': ('pt-snow',), 'depth-pullback': ('depth-pullback',), 'depth-rack-focus': ('tx-rack-focus',), 'depth-scale-scene-exchange': ('tr-zoomthrough',), 'dialog-top-layer': ('dialog-top-layer',), 'direction-field-streamlines': ('pt-flow',), 'directional-price-update': ('tx-ticker-flash',), 'displacement-wave': ('displacement-wave',), 'distance-graded-word-arrival': ('ty-ghost',), 'distance-spaced-text-trail': ('tx-cursor-text-trail',), 'dolly-zoom-compensation': ('cam-vertigo',), 'domino-glyph-topple': ('tx-domino-topple',), 'donut-segments': ('donut-segments',), 'drag-inertia': ('drag-inertia', 's-inertia'), 'drag-pickup': ('drag-pickup',), 'drag-snap': ('drag-snap',), 'drawn-path': ('catalog-ui-button-border-draw', 'catalog-ui-material-neon-tube-draw'), 'dripping-glyph-surface': ('tx-melt-drip',), 'dropdown-origin': ('dropdown-origin', 'popover-transition'), 'duplicated-content-loop': ('lp-marquee',), 'duration-by-scale-and-distance': ('t-distance', 't-size', 'timing-weight'), 'elastic-character-deformation': ('ty-elastic',), 'elastic-scale': ('drag-resistance', 'elastic-scale', 'rubber-band', 'snap-back'), 'energy-charge': ('energy-charge',), 'enter-exit-asymmetry': ('t-exit',), 'error-shake': ('error-shake',), 'expand-truncated-copy': ('tx-expand-truncated',), 'expanding-fading-ring': ('focus-halo', 'ld-pulse', 'pulse-focus'), 'extruded-long-shadow': ('tx-long-shadow-grow',), 'fade-slide': ('fade-slide', 'scroll-reveal', 'snap-in'), 'fanning-card-stack': ('ui-fan',), 'feathered-text-wipe': ('tx-soft-mask-wipe',), 'flashing-breaking-banner': ('tx-breaking-banner',), 'flat-scale-versus-depth': ('cam-zoomvsdolly',), 'flip-card': ('flip-card',), 'flip-reorder': ('filter-reflow', 'flip-reorder'), 'flipping-character-replacement': ('ty-flip',), 'floating-label': ('floating-label',), 'focus-plane-exchange': ('cam-rack',), 'fold-in': ('fold-in',), 'follow-through': ('follow-through',), 'font-slant-wave': ('tx-slant-swing',), 'font-weight-envelope': ('tx-thin-to-bold-in', 'tx-weight-breathe', 'tx-weight-wave'), 'font-width-envelope': ('tx-width-stretch',), 'fragmented-exit': ('catalog-game-impact-fx-phase-shatter', 'catalog-ui-material-sand-dissolve'), 'frequency-amplitude-bars': ('sd-bars',), 'game-cinematic-countdown-go': ('catalog-game-cinematic-countdown-go',), 'game-cinematic-letterbox-focus': ('catalog-game-cinematic-letterbox-focus',), 'game-cinematic-lucky-roulette': ('catalog-game-cinematic-lucky-roulette',), 'game-cinematic-raid-start': ('catalog-game-cinematic-raid-start',), 'game-combat-combo-counter': ('catalog-game-combat-combo-counter',), 'game-combat-critical-flash': ('catalog-game-combat-critical-flash',), 'game-combat-damage-numbers': ('catalog-game-combat-damage-numbers',), 'game-combat-guard-break': ('catalog-game-combat-guard-break',), 'game-combat-hit-confirm': ('catalog-game-combat-hit-confirm',), 'game-combat-parry-window': ('catalog-game-combat-parry-window',), 'game-combat-perfect-dodge': ('catalog-game-combat-perfect-dodge',), 'game-combat-status-ailment': ('catalog-game-combat-status-ailment',), 'game-hud-ammo-reload': ('catalog-game-hud-ammo-reload',), 'game-hud-compass-lock': ('catalog-game-hud-compass-lock',), 'game-hud-hp-ghost-bar': ('catalog-game-hud-hp-ghost-bar',), 'game-hud-objective-marker': ('catalog-game-hud-objective-marker',)}
STUDY_KEYS = frozenset(MEMBERS)
BINDINGS = MEMBERS


ROUTES = {'game-cinematic-countdown-go': '_game', 'game-cinematic-lucky-roulette': '_game', 'game-cinematic-raid-start': '_game', 'game-hud-hp-ghost-bar': '_game', 'game-hud-ammo-reload': '_game', 'game-hud-compass-lock': '_game', 'game-hud-objective-marker': '_game', 'game-combat-guard-break': '_game', 'game-combat-hit-confirm': '_game', 'game-combat-parry-window': '_game', 'game-combat-perfect-dodge': '_game', 'game-combat-status-ailment': '_game', 'game-combat-combo-counter': '_game', 'game-combat-critical-flash': '_game', 'game-combat-damage-numbers': '_game', 'brightness-sized-dot-field': '_field', 'direction-field-streamlines': '_field', 'coherent-noise-particle-group': '_field', 'depth-layered-falling-particles': '_field', 'ballistic-burst-trails': '_field', 'ballistic-confetti': '_field', 'displacement-wave': '_field', 'fragmented-exit': '_field', 'bar-chart-stagger': '_data', 'data-story-delta-split': '_data', 'donut-segments': '_data', 'data-story-budget-bloom': '_data', 'circular-progress': '_data', 'chart-draw': '_data', 'data-point-plot-reveal': '_data', 'data-story-confidence-fog': '_data', 'data-story-goal-projection': '_data', 'data-story-timeline-trail': '_data', 'data-story-calendar-density': '_data', 'data-story-heatmap-ripple': '_data', 'data-story-cluster-merge': '_data', 'data-story-event-domino': '_data', 'causal-sequencing': '_data', 'data-story-kpi-relay': '_data', 'data-story-queue-compress': '_data', 'data-story-sankey-flow': '_data', 'data-story-sentiment-spectrum': '_data', 'data-story-stream-breathe': '_data', 'frequency-amplitude-bars': '_data', 'beat-grid-choreography': '_data', 'attention-staging': '_camera', 'aurora-glow': '_camera', 'breathing-edge-attenuation': '_camera', 'blurred-scene-exchange': '_camera', 'focus-plane-exchange': '_camera', 'depth-scale-scene-exchange': '_camera', 'chromatic-slice-cut': '_camera', 'chromatic-split': '_camera', 'color-pulse': '_camera', 'depth-pullback': '_camera', 'beat-scale-punch': '_camera', 'beat-triggered-motion-duck': '_camera', 'game-cinematic-letterbox-focus': '_camera', 'dolly-zoom-compensation': '_camera', 'camera-through-depth-stack': '_camera', 'camera-crane-path': '_camera', 'camera-direction-rotation': '_camera', 'flat-scale-versus-depth': '_camera', 'depth-approach': '_camera', 'border-chase': '_control', 'drawn-path': '_control', 'checkbox-stroke': '_control', 'button-completion': '_control', 'button-depression': '_control', 'button-feedback-motion': '_control', 'button-fill-feedback': '_control', 'button-fill-hover': '_control', 'button-light-accent': '_control', 'card-spotlight': '_control', 'click-ripple': '_control', 'command-palette-open': '_control', 'dialog-top-layer': '_control', 'dropdown-origin': '_control', 'drag-inertia': '_control', 'drag-pickup': '_control', 'drag-snap': '_control', 'bottom-sheet-drag': '_control', 'flip-reorder': '_control', 'fanning-card-stack': '_control', 'continuous-control-state-shape': '_control', 'count-up': '_control', 'counted-feedback': '_control', 'floating-label': '_control', 'directional-price-update': '_control', 'connected-node-reveal': '_control', 'energy-charge': '_control', 'duplicated-content-loop': '_control', 'animated-glyph-colour-field': '_text', 'animated-word-reflow': '_text', 'balanced-wrap-resplitting': '_text', 'expand-truncated-copy': '_text', 'ascii-density-text': '_text', 'base-and-ruby-timing': '_text', 'centre-collapse': '_text', 'centre-out-assembly': '_text', 'character-symbol-resolution': '_text', 'colour-change-hop': '_text', 'distance-graded-word-arrival': '_text', 'damped-letter-arrival': '_text', 'black-title-fade-cycle': '_text', 'block-line-rollup': '_text', 'continuous-caption-pill': '_text', 'beat-held-stepped-lyric': '_text', 'flashing-breaking-banner': '_text', 'blended-character-overlap': '_text', 'blurred-evaporation': '_text', 'blurred-word-replacement': '_text', 'depth-rack-focus': '_text', 'extruded-long-shadow': '_text', 'dripping-glyph-surface': '_text', 'clipped-character-reels': '_text', 'clipped-glyph-reel': '_text', 'closed-contour-text': '_text', 'cylindrical-glyph-ring': '_text', 'flipping-character-replacement': '_text', 'colliding-word-pile': '_text', 'collision-free-comment-lanes': '_text', 'distance-spaced-text-trail': '_text', 'domino-glyph-topple': '_text', 'camera-through-type-field': '_text', 'caption-collision-relocation': '_text', 'depth-flight-arrival': '_text', 'anticipation-move': '_physics', 'controlled-overshoot': '_physics', 'axis-stretch': '_physics', 'duration-by-scale-and-distance': '_physics', 'enter-exit-asymmetry': '_physics', 'fade-slide': '_physics', 'arc-travel': '_physics', 'ballistic-trajectories': '_physics', 'attention-bounce': '_physics', 'bounce-arrival-profiles': '_physics', 'bounce-land': '_physics', 'contact-deformation': '_physics', 'breathing': '_physics', 'elastic-scale': '_physics', 'button-compression-feedback': '_physics', 'button-elastic-press': '_physics', 'counter-rotate': '_physics', 'coin-spin': '_physics', 'flip-card': '_physics', 'fold-in': '_physics', 'collapse-away': '_physics', 'follow-through': '_physics', 'contact-freeze': '_physics', 'damped-oscillation-profiles': '_physics'}

def _render_remaining(s,key,source_id,mode):
    function = ROUTES.get(key)
    if function is None:
        raise ValueError("Missing reviewed A mechanism: "+key)
    {"_physics":_physics,"_text":_text,"_camera":_camera,"_control":_control,"_field":_field,"_data":_data,"_game":_game}[function](s,key,source_id)
    return s.finish(mode)

ROUTES.update({'camera-depth-translation':'_camera','delayed-motion-echo':'_camera','expanding-fading-ring':'_camera'})
