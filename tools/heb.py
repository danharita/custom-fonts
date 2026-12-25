"""Harita Shira - the Hebrew letters. Drawn from scratch as pen paths:
each letter is a list of strokes, each stroke a list of points the pen goes
through. The pen presses on the way down and lifts on the way up."""
import math
from shapely.geometry import Point,MultiPoint
from shapely.ops import unary_union
from shapely import affinity
THICK,THIN,SLANT=90,37,13
# letter: (strokes, left edge pad, right edge pad)
L={
'א':[[(140,604),(134,430),(110,210),(62,0)],[(416,418),(352,488),(250,424),(180,288),(196,120),(282,20),(404,60)]],
'ב':[[(26,384),(112,480),(238,502),(346,424),(346,286),(262,150),(160,58),(82,52),(72,120),(140,154),(238,92),(330,18),(436,16)]],
'ג':[[(150,590),(176,474),(262,428),(388,470)],[(262,428),(142,330),(74,168),(120,24),(262,14)]],
'ד':[[(30,400),(112,488),(228,496),(290,418),(236,318),(142,284),(252,280),(318,190),(296,70),(214,-22)]],
'ה':[[(24,392),(116,486),(250,496),(362,404),(376,232),(318,70),(262,0)],[(168,282),(160,170),(120,70),(44,0)]],
'ו':[[(60,452),(118,502),(136,420),(112,200),(66,0)]],
'ז':[[(262,606),(214,486),(104,398),(236,392),(326,300),(304,140),(186,26),(18,24)]],
'ח':[[(58,440),(122,500),(134,400),(104,190),(48,0)],[(116,322),(196,452),(306,492),(376,386),(358,180),(304,0)]],
'ט':[[(376,600),(224,574),(94,424),(52,224),(110,46),(226,0),(330,72),(380,206),(376,330)]],
'י':[[(50,470),(98,506),(108,430),(76,318)]],
'כ':[[(28,392),(116,484),(246,490),(342,388),(344,200),(246,46),(122,-4),(26,16),(-28,72)]],
'ך':[[(34,404),(124,488),(252,484),(330,372),(306,130),(226,-120),(120,-318)]],
'ל':[[(452,716),(396,786),(312,792),(232,690),(178,470),(142,240),(100,66),(42,2),(-10,40),(18,108),(104,108)]],
'מ':[[(16,0),(76,220),(134,452),(160,330),(196,120),(244,20),(306,190),(352,420),(392,600)]],
'ם':[[(50,440),(110,496),(118,400),(92,190),(44,0)],[(104,300),(176,444),(292,496),(390,404),(388,220),(292,102),(174,122),(112,222)]],
'נ':[[(222,440),(284,500),(304,408),(272,190),(184,4),(70,-70),(-40,-64),(-118,-4)]],
'ן':[[(106,452),(162,502),(172,390),(134,120),(78,-140),(16,-320)]],
'ס':[[(286,470),(196,500),(100,412),(54,250),(88,72),(196,0),(312,86),(360,270),(312,430),(214,506),(136,470)]],
'ע':[[(76,540),(160,500),(248,318),(276,130),(208,6),(110,56),(134,212),(256,360),(420,486)]],
'פ':[[(30,384),(116,482),(256,500),(376,392),(394,214),(306,48),(168,2),(70,92),(98,226),(200,262),(252,176),(196,120)]],
'ף':[[(20,540),(66,452),(176,486),(330,640),(414,800),(362,904),(268,816),(204,560),(150,260),(100,0)]],
'צ':[[(38,416),(122,500),(232,498),(278,404),(212,312),(124,284),(240,284),(330,196),(308,66),(202,-12),(80,-20),(-28,38)]],
'ץ':[[(24,772),(40,640),(140,580),(300,652),(414,796),(366,904),(270,818),(204,560),(150,260),(100,0)]],
'ק':[[(30,392),(122,486),(256,496),(358,398),(346,232),(258,118)],[(178,290),(160,120),(112,-110),(38,-318)]],
'ר':[[(28,396),(118,486),(244,494),(334,392),(334,208),(274,60),(212,0)]],
'ש':[[(-24,104),(108,160),(262,272),(334,410),(272,506),(152,436),(78,250),(106,66),(218,0),(338,56),(414,190),(424,330)]],
'ת':[[(114,396),(204,486),(320,490),(396,378),(382,180),(326,0)],[(212,474),(208,300),(170,114),(82,-20),(-30,-52),(-116,-6)]],
}
def cr(P,n=26):
    # centripetal Catmull-Rom through the points
    A=[(2*P[0][0]-P[1][0],2*P[0][1]-P[1][1])]+P+[(2*P[-1][0]-P[-2][0],2*P[-1][1]-P[-2][1])];o=[]
    for i in range(1,len(A)-2):
        p=A[i-1:i+3];t=[0]
        for k in range(3): t.append(t[-1]+max(1e-6,math.dist(p[k],p[k+1])**.5))
        for j in range(n+(i==len(A)-3)):
            u=t[1]+(t[2]-t[1])*j/n
            q=lambda a,b,ta,tb:tuple(((tb-u)*a[d]+(u-ta)*b[d])/(tb-ta) for d in(0,1))
            a1,a2,a3=q(p[0],p[1],t[0],t[1]),q(p[1],p[2],t[1],t[2]),q(p[2],p[3],t[2],t[3])
            b1,b2=q(a1,a2,t[0],t[2]),q(a2,a3,t[1],t[3]);o.append(q(b1,b2,t[1],t[2]))
    return o
def smooth(v,k):
    for _ in range(3): v=[sum(v[max(0,i-k):i+k+1])/len(v[max(0,i-k):i+k+1]) for i in range(len(v))]
    return v
def even(p,step=3.0):
    o=[p[0]];r=0
    for a,b in zip(p,p[1:]):
        d=math.dist(a,b)
        while r+d>=step:
            t=(step-r)/d;a=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t);o.append(a);d=math.dist(a,b);r=0
        r+=d
    if math.dist(o[-1],p[-1])>.5:o.append(p[-1])
    return o
def gauss(v,sg):
    # smoothing that keeps both ends where they are
    K=int(sg*3);k=[math.exp(-(i/sg)**2/2) for i in range(-K,K+1)];S=sum(k);n=len(v)
    g=lambda i:v[i] if 0<=i<n else (2*v[0]-v[min(n-1,-i)] if i<0 else 2*v[-1]-v[max(0,2*(n-1)-i)])
    return [sum(k[j+K]*g(i+j) for j in range(-K,K+1))/S for i in range(n)]
def ink(stroke,thick=THICK,thin=THIN):
    p=even(cr(stroke));x=gauss([q[0] for q in p],8);y=gauss([q[1] for q in p],8);p=even(list(zip(x,y)))
    N=len(p);w=[]
    for i in range(N):
        a,b=p[max(0,i-2)],p[min(N-1,i+2)];d=math.dist(a,b) or 1
        down=max(0,(a[1]-b[1])/d);w.append(thin+(thick-thin)*down**1.4)
    w=gauss(w,11);T=3.0*(N-1);ez=lambda t:min(1,t)**.75
    for i in range(N):       # the pen lands and leaves lightly
        e=min(ez(3*i/90),ez((T-3*i)/170)); w[i]=thin*.9+(max(w[i],thin)-thin*.9)*e
    w=gauss(w,6)
    c=[Point(q).buffer(r/2,quad_segs=12) for q,r in zip(p,w)]
    return unary_union([unary_union([c[i],c[i+1]]).convex_hull for i in range(N-1)])
def glyph(ch,thick=THICK,thin=THIN,slant=SLANT):
    g=unary_union([ink([tuple(map(float,q)) for q in s],thick,thin) for s in L[ch]])
    return affinity.affine_transform(g,[1,math.tan(math.radians(slant)),0,1,0,0])
def profile(g,side,step=20):
    # horizontal reach of a letter per height band, on one side
    x0,y0,x1,y1=g.bounds;o={}
    from shapely.geometry import box
    for y in range(-340,900,step):
        q=g.intersection(box(x0-1,y,x1+1,y+step))
        if not q.is_empty: o[y]=q.bounds[2] if side else q.bounds[0]
    return o
_pc={}
def prof(g,side):
    k=(id(g),side)
    if k not in _pc:_pc[k]=profile(g,side)
    return _pc[k]
def pair(R,Lf,target=108,tight=46):
    '''distance between origins, R right of Lf, for an even optical gap'''
    a,b=prof(R,0),prof(Lf,1);lo=min(a.values());hi=max(b.values())
    best=None
    for d in range(-300,900,4):
        # gap per band inside the letter zone, opened ones count only partly
        zone=[(a.get(y,None),b.get(y,None)) for y in range(0,500,20)]
        g=[]
        for p,q in zone:
            p=lo+150 if p is None else min(p,lo+150); q=hi-150 if q is None else max(q,hi-150)
            g.append(min(190,p+d-q))
        if sum(g)/len(g)>=target:
            if R.distance(affinity.translate(Lf,-d,0))>=tight: return d
    return 500
LEFT=[0]
if __name__=='__main__':
    from PIL import Image,ImageDraw
    G={k:glyph(k) for k in L}
    def path(g):
        o=''
        for q in (g.geoms if hasattr(g,'geoms') else [g]):
            for r in [q.exterior]+list(q.interiors): o+='M'+'L'.join(f'{x:.1f} {-y:.1f}' for x,y in r.coords)+'Z'
        return o
    import functools
    @functools.lru_cache(None)
    def kern(a,b):   # a is to the right of b: how far left b's origin goes from a's
        return pair(G[a],G[b])
    def text(t,x,y,s,gap=62):
        o='';ox=None;prev=None
        for c in t:
            if c==' ': ox=LEFT[0]-190;prev=None;continue
            b=G[c].bounds
            if ox is None: ox=x/s-b[2]
            elif prev: ox-=kern(prev,c)
            else: ox-=b[2]
            o+=f'<path transform="translate({ox*s:.1f} {y}) scale({s})" d="{path(G[c])}"/>';prev=c;last=b
            if True: nextleft=ox+b[0]
            if t: pass
            ox_=ox; ox=ox_
            LEFT[0]=nextleft
        return o
    def _old(t,x,y,s,gap=62):
        o=''
        for c in t:
            if c==' ': x-=230*s;continue
            b=G[c].bounds; w=b[2]-b[0]; x-=w*s
            o+=f'<path transform="translate({x-b[0]*s:.1f} {y}) scale({s})" d="{path(G[c])}"/>'; x-=gap*s
        return o
    rows=text('אבגדהוזחטיכלמ',1370,170,.2)+text('נסעפצקרשתךםןףץ',1370,350,.2)+text('משפחת כהן באהבה',1370,540,.2)+text('לאבא היקר מכל הלב',1370,730,.2)+text('שף דניאל ויעל לנצח',1370,900,.2)+text('בית חם ומלא אהבה',1370,1050,.2)
    open('p.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="1080"><rect width="1400" height="1080" fill="#fff"/>{rows}</svg>')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        g=p.chromium.launch().new_page(viewport={'width':1400,'height':1080});g.goto('file:///home/claude/fontcmp/shira/p.svg');g.screenshot(path='p.png')
