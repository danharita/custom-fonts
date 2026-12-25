"""Builds the two fonts:
  Harita Bella - connected English script: capitals from Ephesis, small letters
                 from Carattere (both SIL OFL), brought to one weight for engraving
  Harita Shira - Hebrew handwriting drawn from scratch (heb.py), with Bella's
                 English, digits and punctuation"""
import glob,math,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import heb
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString as addfea
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity
R='/home/claude/fontcmp/node_modules/@expo-google-fonts/'
g1=lambda p:sorted(glob.glob(R+p+'/*/*.ttf'))[0]
LC,CP=g1('carattere'),g1('ephesis')
CAP,EC,EL=1.10,10.5,7.5      # capital scale; how much each outline grows (units of 1000, per side)
class Flat(BasePen):
    def __init__(s,gs): super().__init__(gs);s.c=[]
    def _moveTo(s,p): s.c.append([p])
    def _lineTo(s,p): s.c[-1].append(p)
    def _curveToOne(s,a,b,c):
        p=s.c[-1][-1]
        for i in range(1,15):
            t=i/14;u=1-t;s.c[-1].append(tuple(u**3*p[k]+3*u*u*t*a[k]+3*u*t*t*b[k]+t**3*c[k] for k in(0,1)))
    def _closePath(s): pass
def shape(f,ch):
    gs=f.getGlyphSet();fl=Flat(gs);gs[f.getBestCmap()[ord(ch)]].draw(fl)
    sol=[];hol=[]                       # nonzero: solids one way, holes the other
    for c in fl.c:
        if len(c)<3: continue
        a=sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(c,c[1:]+c[:1]))
        (sol if a<0 else hol).append(Polygon(c).buffer(0))
    if not sol: return None
    r=unary_union(sol); return r.difference(unary_union(hol)) if hol else r
grow=lambda g,e:g.buffer(e,quad_segs=10)
def draw(g):
    pen=TTGlyphPen(None)
    if g is not None and not g.is_empty:
        g=g.simplify(.55)
        for s in (g.geoms if hasattr(g,'geoms') else [g]):
            for k,r in enumerate([s.exterior]+list(s.interiors)):
                c=[(round(x),round(y)) for x,y in r.coords[:-1]]
                c=[q for i,q in enumerate(c) if q!=c[i-1]]
                if len(c)<3: continue
                if (k==0)==r.is_ccw: c=c[::-1]
                pen.moveTo(c[0]);[pen.lineTo(q) for q in c[1:]];pen.closePath()
    return pen.glyph()
low='abcdefghijklmnopqrstuvwxyz';up=low.upper()
f0=TTFont(LC);fc=TTFont(CP);cm0=f0.getBestCmap()
keep=[c for c in map(chr,sorted(cm0)) if (0x20<=ord(c)<0x7f or c in '‘’“”–—•·°©®₪€£½éèêëáàâäãåíìîïóòôöõúùûüñçßøæœÿ') and c not in up]
G={};W={}
for c in keep:
    s=shape(f0,c);G[c]=grow(s,EL) if s is not None else None;W[c]=f0['hmtx'][cm0[ord(c)]][0]
hf=hb.Font(hb.Face(hb.Blob.from_file_path(LC)))
def adv(t):
    b=hb.Buffer();b.add_str(t);b.guess_segment_properties();hb.shape(hf,b,{'liga':False,'calt':False});return b.glyph_positions[0].x_advance
KERN={}
for a in low+'0123456789':
    for b in low+'0123456789.,!?&':
        k=adv(a+b)-adv(a)
        if k: KERN[a,b]=k
for c in up:
    g=grow(affinity.scale(shape(fc,c),CAP,CAP,origin=(0,0)),EC);G[c]=g
    W[c]=round(fc['hmtx'][fc.getBestCmap()[ord(c)]][0]*CAP)
def prof(g,side,_c={}):
    k=(id(g),side)
    if k not in _c:_c[k]=heb.profile(g,side)
    return _c[k]
def fit(A,B,lo,hi,target,tight):
    """origin distance, A left of B, for an even gap between heights lo..hi"""
    a,b=prof(A,1),prof(B,0);ma=max(v for y,v in a.items() if lo-40<=y<hi+60);mb=min(v for y,v in b.items() if lo-40<=y<hi+60)
    for d in range(-200,2600,4):
        g=[min(160,min(b.get(y,mb+110),mb+110)+d-max(a.get(y,ma-110),ma-110)) for y in range(lo,hi,20)]
        if sum(g)/len(g)>=target and A.distance(affinity.translate(B,d,0))>=tight: return d
    return None
for a in up:
    for b in low: 
        d=fit(G[a],G[b],0,320,52,16); KERN[a,b]=d-W[a]
    for b in up:
        d=fit(G[a],G[b],0,560,60,26); KERN[a,b]=d-W[a]
    for b in ".,!?'-": KERN[a,b]=max(0,fit(G[a],G[b],-40,560,60,30)-W[a]) if G[b] is not None else 0
W['&']+=45
for a in up:                 # a capital's flourish must not eat the space before it
    x=G[a].bounds[0]
    if x<20: KERN[' ',a]=round(30-x*.85)
LEG=('Copyright 2020 The Carattere Project Authors (https://github.com/googlefonts/carattere); Copyright 2020 The Ephesis Project Authors (https://github.com/googlefonts/ephesis)%s')
def make(out,name,desc,G,W,feat,extra,asc,des):
    f=TTFont(LC);[f[t] for t in f.keys() if t!='GlyphOrder' and t in('head','hhea','maxp','OS/2','hmtx','cmap','loca','glyf','name','post')];f['hmtx'].metrics;gl=f['glyf'];names={}
    order=['.notdef'];
    for c in G:
        names[c]=cm0.get(ord(c)) if ord(c) in cm0 else (c if c in up else 'uni%04X'%ord(c));order.append(names[c])
    nd=TTGlyphPen(None);nd.moveTo((60,0));[nd.lineTo(p) for p in((60,600),(360,600),(360,0))];nd.closePath()
    new={'.notdef':nd.glyph()};h={'.notdef':(420,60)}
    for c in G:
        x=draw(G[c]);new[names[c]]=x
    f.setGlyphOrder(order);gl.glyphs=new;gl.glyphOrder=order
    for n in order:new[n].recalcBounds(gl)
    for c in G:h[names[c]]=(round(W[c]),getattr(new[names[c]],'xMin',0) or 0)
    f['hmtx'].metrics=h
    for t in list(f.keys()):
        if t not in('GlyphOrder','head','hhea','maxp','OS/2','hmtx','cmap','loca','glyf','name','post'): del f[t]
    f['post'].formatType=3.0;f['post'].extraNames=[];f['post'].mapping={}
    from fontTools.ttLib.tables._c_m_a_p import cmap_format_4
    t=[]
    for pid,eid in((0,3),(3,1)):
        s=cmap_format_4(4);s.platformID,s.platEncID,s.language=pid,eid,0
        s.cmap={ord(c):names[c] for c in G}|{k:names[v] for k,v in extra.items()};t.append(s)
    f['cmap'].tables=t
    o=f['OS/2'];hh=f['hhea'];hh.ascent=o.sTypoAscender=o.usWinAscent=asc;hh.descent=o.sTypoDescender=-des;o.usWinDescent=des;hh.lineGap=o.sTypoLineGap=0
    o.usFirstCharIndex=32;o.fsType=0
    if any(0x5d0<=ord(c)<=0x5ea for c in G): o.ulUnicodeRange1|=1<<11;o.ulCodePageRange1|=1<<5
    n=f['name'];n.names=[]
    for i,v in {0:LEG%(desc[1]),1:name,2:'Regular',3:'1.000;'+name.replace(' ',''),4:name,5:'Version 1.000',6:name.replace(' ','')+'-Regular',10:desc[0],13:'This Font Software is licensed under the SIL Open Font License, Version 1.1.',14:'https://openfontlicense.org'}.items():
        n.setName(v,i,3,1,0x409);n.setName(v,i,1,0,0) if v.isascii() else None
    addfea(f,feat(names));f['head'].fontRevision=1.0;f.save(out);print(out,len(order),'glyphs',os.path.getsize(out)//1024,'KB')
lat=lambda N,G:'\n'.join(f'pos {N[a]} {N[b]} {round(k)};' for (a,b),k in KERN.items() if k and a in N and b in N)
if __name__=='__main__':
    make('HaritaBella-Regular.ttf','Harita Bella',('Connected engraving script for harita.co.il: capitals after Ephesis, small letters after Carattere.',''),G,W,
      lambda N:'languagesystem DFLT dflt;languagesystem latn dflt;feature kern {\n'+lat(N,G)+'\n} kern;',{0x5f3:"'",0x5f4:'"'},900,330)
    # ---- Hebrew
    S=.97;H=dict(G);V=dict(W)
    GG={}
    for c in heb.L: GG[c]=heb.glyph(c)
    q=heb.ink([(60,640),(52,560),(20,470)]);GG['׳']=q;GG['״']=unary_union([q,affinity.translate(q,96,0)])
    GG['־']=heb.ink([(0,300),(70,318),(170,300),(230,312)],46,44)
    off={}
    for c,g in GG.items():
        b=g.bounds;g=affinity.translate(g,-b[0]+30,0);H[c]=g;V[c]=round(b[2]-b[0]+60)
    letters=[c for c in heb.L]+['׳','״','־'];K={}
    for r in letters:            # r stands to the right of l
        for l in letters:
            if r in '׳״־' or l in '׳״־':
                d=next(d for d in range(int(H[l].bounds[2]-H[r].bounds[0]-(60 if r=='־' or l=='־' else 45 if r in '׳״' else 105)),1500,4) if H[r].distance(affinity.translate(H[l],-d,0))>=46)
            else: d=heb.pair(H[r],H[l])
            K[r,l]=d-V[l]       # normal origin distance is the left letter's advance
    def feat(N):
        a='\n'.join(f'pos {N[r]} {N[l]} <{k} 0 {k} 0>;' for (r,l),k in K.items() if k)
        x='\n'.join(f'pos {N[r]} {N[l]} <{k} 0 {k} 0>;' for (r,l),k in K.items() if k)
        return 'languagesystem DFLT dflt;languagesystem latn dflt;languagesystem hebr dflt;\nlookup LAT {\n'+lat(N,G)+'\n} LAT;\nlookup HEB {\nlookupflag RightToLeft;\n'+a+'\n} HEB;\nfeature kern {\nlookup LAT;\nlookup HEB;\n} kern;'
    make('HaritaShira-Regular.ttf','Harita Shira',('Hebrew handwriting drawn for harita.co.il, for engraving.','; Hebrew letters copyright 2026 Dan Harita'),H,V,feat,{0x2010:'-'},960,390)
