"""Four original Blender game art meshes. All contours are visual approximations.
Blender axes here: +Z up, -Y forward. Export with a 180° yaw into glTF.
"""
import os
from pathlib import Path
import sys
from math import cos, sin, tau, pi
import bpy
import numpy as np
from mathutils import Vector, Matrix
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import blender_kit as K
from airframe_finish import Batch, paint, tails, upholstery, oval, linear
from roundels import roundel, attach

OUT = ROOT / 'assets/models'
# Individual planforms in Blender units. Each wing row holds the spanwise
# position, two outline intersections, the midplane and crown height.
SHAPES = {
    'j20': dict(title='J-20', length=20.4, span=13, wheels=2.04, canopy=-5.76, intake=-4.62,
        engine=.879, radius=.706, exhaust=9.98, finbase=1.83, cant=.435,
        colours=('75828c','485763','9da8ad','59636a'),
        wing=[(1.43,-2.35,7.61,.12,.31),(2.18,-1.15,7.51,.13,.254),
              (4.24,1.74,7.37,.13,.154),(6.48,4.86,7.05,.087,.055)],
        plane=[(.89,-4.72,-1.19,.28,.11),(1.72,-4.07,-1.19,.293,.101),
               (3.65,-2.06,-1.235,.42,.043)],
        fin=[(0,4.81,8.88,0,.13),(1.1,5.92,8.95,0,.101),(2.74,7.58,9.01,0,.038)]),
    'j35': dict(title='J-35',length=17.3,span=11.5,wheels=2.01,canopy=-4.81,intake=-3.33,
        engine=.794,radius=.594,exhaust=8.38,finbase=1.72,cant=.31,
        colours=('8c979e','6e808b','b5bfc4','67737b'),
        wing=[(1,-2.86,4.62,.097,.296),(1.98,-1.79,4.56,.145,.235),
              (4.01,.47,3.75,.104,.146),(5.72,2.33,3.68,.05,.054)],
        plane=[(1.13,4.16,7.26,.03,.128),(2,4.65,8.5,.011,.104),
               (3.84,6.71,8.12,-.033,.043)],
        fin=[(0,3.53,7.18,0,.148),(1.53,5.17,7.24,0,.105),(2.91,6.63,7.58,0,.047)]),
    'f35': dict(title='F-35A',length=15.67,span=10.7,wheels=1.89,canopy=-4.41,intake=-3.37,
        engine=0,radius=.837,exhaust=7.75,finbase=1.57,cant=.47,
        colours=('606870','525d68','929ca3','737b82'),
        wing=[(.9,-2.73,4.12,.128,.332),(1.91,-1.76,3.98,.194,.249),
              (3.55,-.32,3.18,.178,.155),(5.29,1.222,2.55,.10,.049)],
        plane=[(.839,3.965,6.51,-.013,.16),(1.62,4.01,7.37,-.019,.128),
               (3.87,5.98,6.48,-.22,.041)],
        fin=[(0,2.77,6.21,0,.141),(1.51,4.11,6.9,0,.102),(2.66,5.13,6.31,0,.05)]),
    'f22': dict(title='F-22A',length=18.92,span=13.56,wheels=1.97,canopy=-5.38,intake=-4.15,
        engine=.925,radius=.704,exhaust=8.77,finbase=2.072,cant=.335,
        colours=('808892','525b69','b7bfc4','80848a'),
        wing=[(1.33,-3.361,5.82,.16,.326),(2.36,-2.34,5.95,.16,.237),
              (4.61,-.124,4.61,.16,.149),(6.78,2.02,3.19,.146,.051)],
        plane=[(1.13,5.93,8.13,-.042,.153),(2.38,5.67,9.46,-.092,.123),
               (4.25,7.51,8.17,-.21,.045)],
        fin=[(0,2.61,6.61,0,.175),(1.35,3.93,7.31,0,.13),(3.41,5.956,7.17,0,.04)]),
}


def shell(rows, x=0):
    # Rounded crown, wide hard chine, shallow chamfered belly.
    outline = [(1,0),(.88,-.29),(.73,-.68),(.54,-.92),(.27,-.99),(0,-1),
               (-.27,-.99),(-.54,-.92),(-.73,-.68),(-.88,-.29),(-1,0),(-.98,.048),
               (-.77,.31),(-.59,.53),(-.48,.69),(-.384,.811),(-.282,.911),
               (-.178,.971),(0,1),(.178,.971),(.282,.911),(.384,.811),(.48,.69),
               (.59,.53),(.77,.31),(.98,.048)]
    v, f, colors = [], [], []
    for y,w,base,high,low,colour in rows:
        # Rounder lower contour on the two compact single-seat designs.
        if model in ('f35','j35') and y < p['intake']:
            low -= w*.113
            base += w*.034
        v.extend((x+u*w,y,base+t*(high-base if t>0 else base-low)) for u,t in outline)
        if len(v)>len(outline):
            n = len(outline)
            for i in range(n):
                a,b = len(v)-2*n+i, len(v)-2*n+(i+1)%n
                f.append((a,b,b+n,a+n))
                colors.append(colour if i not in (10,25) else edge)
    faces = [tuple(reversed(range(len(outline)))),tuple(range(len(v)-len(outline),len(v)))]
    skin.add((v,f+faces),body)
    skin.colours[-len(colors)-2:-2] = [linear(c) for c in colors]


def fuselage():
    nose = -p['length']/2
    c, inlet = p['canopy'],p['intake']
    w = {'j20':.947,'j35':.92,'f35':1.02,'f22':.958}[model]
    a = (nose+c-1.45)/2
    shell([(nose,.022,-.154,-.13,-.18,radome),(nose+.32,.203,-.104,.031,-.24,radome),
           (a,.442,-.058,.247,-.415,radome),(c-1.81,.707,.013,.548,-.638,radome),
           (c-1.783,.714,.014,.553,-.639,'434b50'),(c-1.73,.721,.015,.56,-.641,edge),
           (c-1.19,.803,.029,.719,-.68,body),(c-.53,w,.045,.809,-.743,body),
           (c+.18,w+.063,.087,.868,-.784,body),(inlet+.42,1.203,.123,.994,-.849,body),
           (inlet+1.47,1.578,.132,1.057,-.922,body),(-.51,1.878,.153,1.015,-.901,body),
           (1.872,1.965,.142,.877,-.827,body),
           (ex*.61,1.701,.099,.702,-.708,body),(ex*.79,1.31,.031,.515,-.598,body),
           (ex*.876,.799,-.035,.237,-.312,body),(ex-(.83 if model=="f35" else .31),.404,-.073,.089,-.163,trim)])
    for s in (-1,1):
        intake(s)
    if model=='f22':
        rectangles()
    else:
        round_tails()


def flipped(part):
    return part[0],[tuple(reversed(f)) for f in part[1]]


def intake(side):
    # Local shoulder section. Each opening has a bevel and a dark, inset cap.
    shoulder = {'j20':2.025, 'j35':1.837, 'f35':1.78, 'f22':2.117}[model]
    y = p['intake']
    contour = [(.84,.43), (1.21,.584),(shoulder-.13,.418),(shoulder,.274),
               (shoulder-.26,-.644),(shoulder-.51,-.821),(1.006,-.83),(.763,-.608)]
    if model=='f22':
        contour = [(.904,.548),(1.421,.443),(2.087,.269),(2.12,.244),
                   (1.737,-.785),(1.698,-.819),(1.056,-.829),(.877,-.452)]
    if model=='j20':
        contour = [(.814,.52),(1.31,.66),(1.947,.396),(2.017,.272),
                   (1.751,-.648),(1.612,-.81),(.953,-.816),(.802,-.49)]
    def ring(at, factor=1, tilt=0, shift=0, lift=0):
        return [(side*(1.341+(u-1.341)*factor+shift),at-tilt*v,lift-.081+(v+.081)*factor) for u,v in contour]
    def bridge(dest,rows,colour,invert=False,cap=False):
        part = K.loft_outlines(rows,False,cap)
        dest.add(flipped(part) if (side<0)!=invert else part,colour)
    lip = .69 if model=='f22' else .483
    outer = ring(y,1,lip)
    inside = ring(y+.018,.904,lip)
    bridge(skin,[outer,ring(y+.092,1.016,lip)],edge)
    bridge(detail,[outer,inside],'697582',True)
    bridge(detail,[inside,ring(y+.221,.846,lip*.94),ring(y+.443,.77,lip*.75)],'151b25',True,True)
    bridge(skin,[ring(y+.092,1.016,lip),ring(y+.553,1.055,lip*.48),
                 ring(y+2.14,1.083,0,.039,.091),ring(2.81,1.06,0,.005,.093),
                 ring(ex*.637,.87,0,-.15,.073),ring(ex*.805,.613,0,-.27,-.03)],body,cap=True)
    # Chined fairings carry the wing root back into each canted tail.
    x0 = p['finbase']
    shell([(y+.446,.043,.304,.317,.268,body),(-1.083,.364,.093,.429,-.392,body),
           (2.02,.62,.061,.521,-.372,body),(ex*.562,.571,.039,.476,-.34,body),
           (ex*.766,.38,.012,.317,-.193,body),(ex*.938,.131,-.044,.042,-.168,trim),
           (ex*.972,.092,-.061,-.001,-.108,edge)], x0*side)


def round_tails():
    r = p['radius']
    for s in ((-1,1) if p['engine'] else (1,)):
        x = p['engine']*s
        for profile,col in [([(-ex*.86,1.11),(-ex*.53,1.24),(-ex*.33,1.182),(-1.38,1.16)],body),
                            ([(-1.38,1.16),(-1.21,1.143)],trim),
                            ([(-1.21,1.143),(-1.12,1.116)],edge),
                            ([(-1.12,1.116),(-.91,1.095),(-.73,1.072)],'494950'),
                            ([(-.73,1.072),(-.33,1.021),(-.14,.994)],'635e5c')]:
            part = K.lathe([(d,f*r) for d,f in profile],36,(x,ex,-.131),False)
            (skin if col==body else metal).add(flipped(part),col)
    tails(coll,p['engine'],ex,-.131,r,root)


def rectangles():
    for s in (-1,1):
        def row(y,w,h):
            return [(s*p['engine']+x*w,y,z*h-.131) for x,z in
                    [(-.86,1),(.86,1),(1,.8),(1,-.8),(.86,-1),(-.86,-1),(-1,-.8),(-1,.8)]]
        skin.add(K.loft_outlines([row(1,.613,.343),row(2.33,.814,.628),row(4.22,.927,.821),
                                  row(6.37,.902,.717),row(7.348,.817,.549)]),body)
        metal.add(K.loft_outlines([row(7.30,.819,.55),row(8.4,.748,.356),
                                   row(ex,.718,.277)],False,False),'4d4e51')
        metal.add(flipped(K.loft_outlines([row(ex,.718,.277),row(ex-.023,.667,.219),
                                          row(ex-.488,.641,.261)],False,True)),'161820')
        for sign in (-1,1):
            for j in range(9):
                v = [(s*p['engine']+(-1+(j+u)/4.5)*w, y-.136*abs(1-(j+u)/4.5),
                      sign*z-.131)
                     for y,w,z in [(7.31,.768,.568),(7.72,.764,.549),(8.69,.712,.335),
                                   (8.962,.68,.306)] for u in (0,.965)]
                faces = [(i,i+1,i+3,i+2) for i in [0,2,4]]
                metal.add((v,faces) if sign>0 else flipped((v,faces)),('73716e','625e5d','767473')[j%3])


def section(plan,u):
    for a,b in zip(plan,plan[1:]):
        if u<=b[0]:
            break
    return tuple(x+(u-a[0])/(b[0]-a[0])*(y-x) for x,y in zip(a,b))


def surface(side, kind):
    plan = p[kind]
    upright = kind=='fin'
    def point(row,t,top):
        u,start,end,z,thickness = row
        depth = (.048+.952*(max(0,4*t*(1-t)))**.68*(1.19-.5*t))*thickness
        height = z + (depth if top else -.8*depth)
        y = start+t*(end-start)
        if upright:
            return (side*(p['finbase']+p['cant']*u-height),y,.153+u)
        return (side*u,y,height)
    tvals = (0,.04,.126,.132,.362,.365,.61,.705,.759,.767,.938,.98,1)
    rows = [section(plan,a[0]+(b[0]-a[0])*t) for a,b in zip(plan,plan[1:])
            for t in (0,.38,.77)] + [plan[-1]]
    verts,faces,colors = [],[],[]
    for top in (True,False):
        start=len(verts)
        for row in rows:
            verts.extend(point(row,t,top) for t in tvals)
        for j in range(len(rows)-1):
            for i in range(len(tvals)-1):
                a = start+j*len(tvals)+i
                face = (a,a+len(tvals),a+len(tvals)+1,a+1)
                faces.append(face if top==(side>0) else face[::-1])
                col = body
                if i in (0,11):
                    col = edge
                elif i in (2,8) or (i==4 and j in (0,1,5,6)):
                    col = '424d56'
                elif i in (9,10):
                    col = trim if j in (0,1,2,6,7,8) else body
                if upright and j==len(rows)-2:
                    col = trim
                if model=='j35' and kind=='wing' and j==6:
                    col = trim
                colors.append(linear(col))
    n=len(verts)//2
    perimeter = list(range(len(tvals)))+list(range(len(tvals)*2-1,n,len(tvals)))+list(range(n-2,n-len(tvals)-1,-1))+list(range(n-len(tvals)*2,0,-len(tvals)))
    for a,b in zip(perimeter,perimeter[1:]+perimeter[:1]):
        face=(a,b,b+n,a+n)
        faces.append(face if side>0 else face[::-1])
        colors.append(linear(edge))
    skin.add((verts,faces),body)
    skin.colours[-len(colors):]=colors
    if kind=='plane':
        return
    if kind=='wing':
        tip = plan[-1]
        detail.add(oval((side*tip[0],tip[1]+.18,tip[3]),(.035,.164,.033),10,5),'ba4c3c' if side>0 else '46a798')
        if model in ('j35','f35'):
            detail.add(K.box(side*tip[0],(tip[1]+tip[2])/2,tip[3],.092,tip[2]-tip[1]+.22,.097),edge)
        if american and side<0:
            return
        def stamp(x,y,d):
            u = plan[-1][0]*.729-x
            row = section(plan,u)
            c = section(plan,plan[-1][0]*.729)
            dist = .51*c[1]+.49*c[2]-y
            pt=point(row,(dist-row[1])/(row[2]-row[1]),True)
            return (pt[0],pt[1],pt[2]+.017+d)
        roundel(marks,stamp,1.15 if american else 1.32,american)
    else:
        level = plan[-1][0]*.548
        c=section(plan,level)
        def fin(x,y,d):
            row=section(plan, level+y)
            t=(c[1]*.559+c[2]*.441+side*x-row[1])/(row[2]-row[1])
            a,b,h=point(row,t,False)
            return (a+side*(.012+d),b,h)
        if not american:
            roundel(marks,fin,1.08)
        # Fictional tail numbers drawn in straight strokes on the fin.
        digits={'0':'abcdef','1':'bc','2':'abdeg','3':'abcdg','5':'acdfg','7':'abc','8':'abcdefg'}
        label={'j20':'2051','j35':'3501','f35':'507','f22':'202'}[model]
        for i,digit in enumerate(label):
            u=(i-(len(label)-1)*.5)*.147-.389*side
            v=-.47 if not american else -.115
            for seg in digits[digit]:
                x,z,w,h={'a':(0,.105,.106,.024),'b':(.045,.054,.022,.105),'c':(.045,-.054,.022,.105),
                         'd':(0,-.105,.106,.024),'e':(-.045,-.054,.022,.105),'f':(-.045,.054,.022,.105),
                         'g':(0,0,.106,.025)}[seg]
                quad=[fin(u+x+a*w,v+z+b*h,0) for a,b in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
                marks.add((quad,[(0,1,2,3)]),'39404a' if model!='f35' else 'a5abb0')
        if american:
            for k in range(2):
                quad = [fin(side*(x+.91*z),z+.535,.001*k) for x,z in
                        [(-.541,-.107+k*.14),(.56,-.107+k*.14),(.56,-.021+k*.14),(-.541,-.021+k*.14)]]
                marks.add((quad,[(0,1,2,3) if side>0 else (3,2,1,0)]), '3e4855' if not k else edge)


def cockpit():
    c = p['canopy']
    length = {'j20':1.138,'j35':1.05,'f35':.993,'f22':1.104}[model]
    frame=Batch()
    sections=[(-1.51,.148,.567,.065),(-1.34,.308,.614,.208),(-1.09,.43,.756,.338),
              (-.72,.514,.804,.502),(-.37,.54,.838,.601),(.016,.541,.862,.622),
              (.34,.532,.87,.603),(.65,.517,.898,.527),(1.064,.48,.94,.376),
              (1.43,.383,.976,.248),(1.692,.261,1.014,.12),(1.91,.091,1.033,.029)]
    def arch(row):
        dy,w,z,h=row
        return [(w*cos(pi*j/24),c+dy*length,z+h*sin(pi*j/24)) for j in range(25)]
    bows=[arch(row) for row in sections]
    faces = [(i,i+25,i+26,i+1) for k in range(len(bows)-1) for i in range(k*25,k*25+24)]
    glass=K.material('Canopy • warm film',(.26,.173,.075) if american else (.084,.142,.16),
                     rough=.076,metal=.4,alpha=.49,spec=.87)
    hood=K.mesh_object('Bubble canopy',sum(bows,[]),faces,coll,glass,smooth=True,recalc=False)
    hood.parent = root
    for j in (0,24):
        frame.add(K.sweep([a[j] for a in bows],.044,8),trim)
        frame.add(K.sweep([(a[j][0],a[j][1],a[j][2]+.029) for a in bows],.018,6),'282e34')
    for i in [0,10,11]+([3] if model=='j35' else []):
        frame.add(K.sweep(bows[i],.052 if i==10 else .021,6),body)
    for i, (a,b) in enumerate(zip(bows,bows[1:])):
        detail.add(([a[0],a[-1],b[-1],b[0]],[(0,3,2,1)]),'161c24')
        for j in (0,-1):
            pts=[a[j],b[j],(b[j][0]*.62,b[j][1],b[j][2]-.25),(a[j][0]*.62,a[j][1],a[j][2]-.25)]
            frame.add((pts,[(0,3,2,1) if j==0 else (0,1,2,3)]),body)
    frame.mesh('Canopy coaming and seals',coll,paint('Canopy frame'),root)
    detail.add(K.box(0,c-.54,.933,.616,.297,.213),'20242a')
    detail.add(K.box(0,c+.438,.976,.542,.24,.439),'20242a')
    detail.add(K.box(0,c-.511,1.078,.238,.041,.144),'355059')
    for s in (-1,1):
        detail.add(K.sweep([(s*.118,c-.533,1.012),(s*.118,c-.475,1.155)],.012,6),'0d131c')
        detail.add(K.sweep([(s*.408,c-.39,.808),(s*.386,c+.516,.94)],.061,8),'24272a')
    pilot,visor = Batch(),Batch()
    upholstery(detail,pilot,visor,c+.048,1.247,True)
    pilot.mesh('Aircrew • flight suit and helmet',coll,paint('Flight suit',.69,.08),root,True)
    visor.mesh('Aircrew • visor',coll,paint('Visor',.119,.585),root,True)


def landing_gear():
    gear=Batch()
    def wheel(x,y,r,w):
        def lathe(profile,colour):
            shape=flipped(K.lathe(profile,24,cap=False))
            transform=Matrix.Translation((x,y,r-ground)) @ Matrix.Rotation(-pi/2,4,'Z')
            gear.add(K.transform(shape,transform),colour)
        lathe([(-w*.91,r*.518),(-w,r*.76),(-w*.786,r*.934),(-w*.471,r),
               (w*.471,r),(w*.786,r*.934),(w,r*.76),(w*.91,r*.518),
               (-w*.91,r*.518)],'202227')
        lathe([(-w*.82,0),(-w*.94,.521*r),(-w,.598*r),(w,.598*r),(w*.94,.521*r),(w*.82,0)],'aeb2b5')
        lathe([(-w*1.04,0),(-w*1.04,.261*r),(w*1.04,.261*r),(w*1.04,0)],'5c6267')
        for s in (-1,1):
            for i in range(8):
                gear.add(oval((x+s*w*.936,y+r*.39*cos(i*pi/4),r-ground+r*.39*sin(i*pi/4)),(.012,.026,.026),6,4),'39434d')
    for s in (-1,1):
        x = p['finbase']*.772
        y = {'j20':2.18,'j35':1.76,'f35':1.39,'f22':1.82}[model]
        wheel(s*x,y,.403,.139)
        contact=(s*(x-.165),y,.403-ground)
        joint=(s*(x-.22),y-.071,1.04-ground)
        for a,b,r,tint in [(contact,joint,.074,'858e94'),(joint,(s*.882,y-.18,-.257),.096,'babcb8'),
                           (joint,(s*1.09,y-1.027,-.482),.041,'8d989c'),
                           (joint,(s*.76,y+.78,-.413),.036,'959ca1')]:
            gear.add(K.sweep([a,b],r,10),tint)
        gear.add(K.sweep([contact,(s*x,y,.403-ground)],.075,10),'b0b4ad')
        door=K.box(s*(x+.241),y-.176,-.773,.063,1.276,.942)
        gear.add(door,body)
    y = p['canopy']+.462
    twin=model in ('j35','j20')
    for x in ([-.109,.109] if twin else [0]):
        wheel(x,y,.299,.084 if twin else .113)
    for s in (-1,1):
        gear.add(K.sweep([(s*.145,y,.299-ground),(s*.115,y-.111,.68-ground),(0,y-.18,.757-ground)],.036,8),'c1c4bf')
        gear.add(K.box(s*.298,y+.22,-.851,.035,1.434,.472),body)
    gear.add(K.sweep([(0,y-.18,.726-ground),(0,y-.12,-.35)],.068,12),'b5bdc4')
    gear.add(K.sweep([(0,y-.162,.896-ground),(0,y+.88,-.535)],.04,10),'747b82')
    gear.add(K.box(0,y-.267,.93-ground,.152,.112,.144),'dae4e2')
    gear.mesh('Undercarriage • wheels and doors',coll,paint('Undercarriage',.6,.13),root)['role']='gear'


def finish_skin(ob):
    # Project a tile of baked lapped panels. Vertex colours retain model-specific
    # leading edges and trim, the texture adds small surface detail in glTF.
    n = 1024
    v,u = np.indices((n,n))
    rng=np.random.default_rng(sum(map(ord,model)))
    cloud = (np.sin(u*tau/n*2+np.sin(v*tau/n*2))+.76*np.cos(v*tau/n*3+u*tau/n)
             +.2*np.sin(v*tau/n*9+np.cos(u*tau/n*6)))
    contrast={'j20':.189,'j35':.046,'f35':.036,'f22':.204}[model]
    tone=.972+np.clip(cloud*2.31-1.08,-1,1)*contrast + rng.normal(0,.012,u.shape)
    # Broken access seams and chamfered, clipped maintenance panels.
    for k in (59,272,691,841):
        d=abs(v-k-np.clip(16-abs(u%256-128)*.62,0,16))
        tone-= .225*(d<1.4)+.048*np.exp(-d/5)
        tone+=.059*(abs(d-3)<.92)
        tone[(abs(d-5)<.85)&(u%13<2)]-=.265
    for k in (66,185,476,773):
        d=abs(u-k)
        mask = (v>272)&(v<690) if k in (185,773) else 1
        tone-= (.213*(d<=1)+.039*np.exp(-d/6))*mask
    for x,y,w,h in [(127,441,31,61),(314,166,73,52),(572,593,42,71),
                     (861,463,31,65),(691,81,26,16),(312,752,54,19),(731,918,127,27)]:
        a,b = abs(u-x)-w,abs(v-y)-h
        d = np.maximum(np.maximum(a,b), (a+b+11)*.707)
        tone -= (abs(d)<1.36)*.234+(d<0)*.031
        tone += (abs(d-4)<1.71)*.067
        tone[(a>-6)&(a<-3)&(b<-12)&(v%14<2)]-=.24
    tone[(u>875)&(u<927)&(v>141)&(v<181)&(v%6<3)]-=.404
    rgba = np.ones((n,n,4),dtype=np.float32)
    rgba[:,:,:3]=np.clip(tone,0,1)[:,:,None]
    img=bpy.data.images.new(p['title']+' • panel finish',width=n,height=n,alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    img.pack()
    tree=ob.data.materials[0].node_tree
    tex=tree.nodes.new('ShaderNodeTexImage')
    tex.image=img
    tex.location=(-600,270)
    mix=tree.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.location=(-218,220)
    mix.inputs[0].default_value=1
    tree.links.new(tex.outputs[0],mix.inputs[1])
    tree.links.new(tree.nodes['Patina'].outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])
    uv=ob.data.uv_layers.new(name='Panel projection')
    for poly in ob.data.polygons:
        drop=max(range(3),key=lambda k:abs(poly.normal[k]))
        for loop in poly.loop_indices:
            point=ob.data.vertices[ob.data.loops[loop].vertex_index].co
            uv.data[loop].uv = tuple(.51+point[k]/6.64 for k in range(3) if k!=drop)



def panelwork(mesh):
    from airframe_finish import upper_skin
    tree=upper_skin([mesh])
    plates=Batch()
    def top(x,y,delta=0):
        point=tree.ray_cast(Vector((x,y,2)),Vector((0,0,-1)))[0]
        if point is None:
            raise ValueError((model,'joint outside the upper shell',x,y))
        return (x,y,point.z+.007+delta)
    def line(path,tint,thickness=.014,lift=0):
        pairs=[]
        for a,b in zip(path,path[1:]):
            d=Vector(b)-Vector(a)
            n=Vector((-d.y,d.x)).normalized()*(thickness/2)
            count=max(1,int(d.length/.074))
            for i in range(count+1):
                c=Vector(a)+d*(i/count)
                pairs.append((top(*(c-n),lift), top(*(c+n),lift)))
            verts=[p for pair in pairs for p in pair]
            plates.add((verts,[(i,i+2,i+3,i+1) for i in range(0,len(verts)-2,2)]),tint)
            pairs.clear()
    def outline(x,y,w,h,b,tint):
        corners=[(x-w+b,y-h),(x+w-b,y-h),(x+w,y-h+b),(x+w,y+h-b),
                 (x+w-b,y+h),(x-w+b,y+h),(x-w,y+h-b),(x-w,y-h+b)]
        line(corners+[corners[0]],tint,.014)
    c=p['canopy']
    ink='46515d' if model!='f35' else '39414a'
    outline(0,c+2.97,.293,.52,.124,trim)
    outline(0,1.67,.32,.47,.163,ink)
    outline(0,1.68,.28,.43,.143,edge)
    line([(-.13,1.313),(-.13,1.19),(.13,1.19),(.13,1.313)],edge,.038,.001)
    for side in (-1,1):
        line([(side*x,y) for x,y in [(.33,c+1.52),(.58,c+2.14),(.58,-.93),(.462,-.638),
                                    (.462,.69),(.597,.905),(.597,3.18),(.283,3.59)]],trim,.016)
        line([(side*x,y) for x,y in [(.391,3.67),(.821,3.34),(1.16,3.61),(1.36,3.44),
                                    (1.46,3.61)]],ink,.021)
        x=side*1.38
        outline(x,-.294,.205,.387,.071,trim)
        for k in range(9):
            y=-.542+.063*k
            line([(x-.13,y),(x+.13,y)],ink,.031)
        for j in range(2):
            y=.619+1.217*j
            outline(side*1.287,y,.211,.36,.085,trim)
        for pos in (.521,.807):
            w=pos*p['wing'][-1][0]
            a,b=section(p['wing'],w)[1:3]
            line([(side*w,a+.169),(side*w,b-.21)],trim,.013)
        if model=='j35':
            line([(side*4.01,.515),(side*4.01,3.642)],'434f58',.028,.004)
        # Small, flat contrasting stencils on the sill and upper wing.
        x=side*.723
        y=c-.02
        line([(x-.044,y-.088),(x+.063,y),(x-.044,y+.088),(x-.044,y-.088)],'9e5143',.027)
        for k in range(3):
            line([(x-.055,y+.164+k*.046),(x+.059,y+.164+k*.046)],edge,.024)
        line([(side*2.21,.24),(side*2.21,2.29),(side*2.459,2.553)],edge,.019)
        for k in range(4):
            line([(side*2.343,.732+k*.046),(side*2.466,.732+k*.046)],trim,.024)
    plates.mesh('Upper skin • latches, grilles and markings',coll,paint('Flush panels',.59,.13),root)


def build(key):
    global model,p,root,coll,skin,detail,metal,marks,body,trim,edge,radome,american,ex,ground
    model,p=key,SHAPES[key]
    sc=K.reset_scene()
    coll=K.collection(p['title']+' • exterior')
    root=bpy.data.objects.new(p['title'],None)
    coll.objects.link(root)
    root['modelId']=key
    body,trim,edge,radome=p['colours']
    skin,detail,metal,marks=Batch(),Batch(),Batch(),Batch()
    american=key.startswith('f')
    ex,ground=p['exhaust'],p['wheels']
    fuselage()
    for side in (-1,1):
        for kind in ('wing','plane','fin'):
            surface(side,kind)
        if key=='j20':
            skin.add(K.prism([(6.1,-.112),(7.84,-.141),(8.181,-.934),(7.295,-.949)],
                             side*1.81-.036,side*1.81+.036,'YZ'),trim)
    cockpit()
    landing_gear()
    attach(marks,coll,root,american)
    mesh=skin.mesh(p['title']+' • fuselage and lifting surfaces',coll,paint('Exterior finish',.555,.173),root)
    finish_skin(mesh)
    panelwork(mesh)
    detail.mesh('Cockpit • intake shadows and lights',coll,paint('Cabin',.625,.079),root)
    metal.mesh('Tail • alloy shrouds',coll,paint('Metal panels',.41,.632),root)
    tip,front,back,z,_=p['wing'][-1]
    root['span']=p['span']
    root['length']=p['length']
    root['parkedGroundOffset']=ground
    root['wingtips']=[[s*tip,z,(front+back)/2] for s in (-1,1)]
    root['nozzles']=[[x,-.131,ex] for x in ([-p['engine'],p['engine']] if p['engine'] else [0])]
    sc.world=bpy.data.worlds.new('Daylight')
    sc.world.color=(.55,.637,.756)
    sc.render.engine='CYCLES'
    sun=bpy.data.objects.new('Key light',bpy.data.lights.new('Key light','SUN'))
    sc.collection.objects.link(sun)
    sun.data.energy=3.2
    sun.rotation_euler=(.49,-.51,.594)
    cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
    sc.collection.objects.link(cam)
    sc.camera=cam
    cam.location=(18,-26,12)
    cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.preferences.filepaths.save_version=0
    folder=OUT/(key+'-source')
    folder.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(p['title']+'.blend')),compress=True)
    root.rotation_euler.z=pi
    bpy.ops.export_scene.gltf(filepath=str(OUT/(key+'.glb')),export_format='GLB',export_yup=True,
                              export_apply=True,export_vertex_color='ACTIVE',export_extras=True,
                              export_cameras=False,export_lights=False)


for key in os.getenv('MODELS',','.join(SHAPES)).split(','):
    build(key)
