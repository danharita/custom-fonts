import sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.basePen import BasePen
from shapely.geometry import Polygon,MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
import pathops
SRC='node_modules/@expo-google-fonts/ribeye/400Regular/Ribeye_400Regular.ttf'
f=TTFont(SRC);U=f['head'].unitsPerEm;n=f['name']
print(U,[n.getDebugName(i) for i in (0,7,13)],[t for t in f.keys()])
G=float(sys.argv[1])*U;D=float(sys.argv[2])*U;OUT=sys.argv[3]
class Flat(BasePen):
    def __init__(s,gs): super().__init__(gs);s.c=[]
    def _moveTo(s,p): s.c.append([p])
    def _lineTo(s,p): s.c[-1].append(p)
    def _curveToOne(s,a,b,c):
        p=s.c[-1][-1]
        for i in range(1,13):
            t=i/12;u=1-t;s.c[-1].append(tuple(u**3*p[k]+3*u*u*t*a[k]+3*u*t*t*b[k]+t**3*c[k] for k in(0,1)))
    def _closePath(s): pass
def geom(path,gs=None):
    fl=Flat(None);path.draw(fl)
    r=None
    for c in fl.c:
        if len(c)>2:
            q=Polygon(c).buffer(0); r=q if r is None else r.symmetric_difference(q)
    return r
gs=f.getGlyphSet();gl=f['glyf'];hm=f['hmtx'];new={};old={}
for g in f.getGlyphOrder():
    p=pathops.Path();gs[g].draw(p.getPen(glyphSet=gs));p.simplify(fix_winding=True,keep_starting_points=False);old[g]=p
for g,p in old.items():
    w,_=hm[g];pen=TTGlyphPen(None);A=geom(p) if len(list(p.segments)) else None
    if A is None or A.is_empty: new[g]=(pen.glyph(),w+(round(D+G*.3) if w else 0));continue
    q=Cu2QuPen(pen,1.0,reverse_direction=False);p.draw(q)
    # solid extrusion down-right, minus the letter grown by the gap
    st=[affinity.translate(A,D*i/14,-D*i/14) for i in range(1,15)]
    S=unary_union(st).difference(A.buffer(G,join_style=1))
    m=.012*U; S=S.buffer(-m).buffer(m).simplify(.6)     # drop slivers too thin to engrave
    for s in (S.geoms if hasattr(S,'geoms') else [S]):
        if s.is_empty or s.area<(.045*U)**2: continue
        for k,ring in enumerate([s.exterior]+list(s.interiors)):
            c=[(round(x),round(y)) for x,y in ring.coords[:-1]]
            ccw=ring.is_ccw
            if (k==0)==ccw: c=c[::-1]
            pen.moveTo(c[0]);[pen.lineTo(z) for z in c[1:]];pen.closePath()
    new[g]=(pen.glyph(),w+round(D+G*.3))
for g,(x,w) in new.items():
    gl[g]=x
for g,(x,w) in new.items():
    x.recalcBounds(gl) if hasattr(x,'recalcBounds') else None
    hm[g]=(w,getattr(x,'xMin',0) or 0)
for t in ('fpgm','prep','cvt ','gasp','hdmx','VDMX','LTSH','DSIG'):
    if t in f: del f[t]
N='Harita Saloon'
for r in list(n.names):
    if r.nameID in(1,16):r.string=N
    elif r.nameID in(2,17):r.string='Regular'
    elif r.nameID==4:r.string=N
    elif r.nameID==3:r.string='1.0;HARITA;HaritaSaloon-Regular'
    elif r.nameID==5:r.string='Version 1.000'
    elif r.nameID==6:r.string='HaritaSaloon-Regular'
    elif r.nameID==10:r.string='Shadow version for engraving, made for harita.co.il from an SIL OFL font by Astigmatic.'
    elif r.nameID in(7,18,25):n.names.remove(r)
hh=f['hhea'];hh.descent=min(hh.descent,round(hh.descent-D*.5));f['OS/2'].usWinDescent+=round(D)
f['head'].fontRevision=1.0
# Kerning: the source's, opened up wherever a shadow would come too close to the next letter.
import uharfbuzz as hb
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString as addfea
hf=hb.Font(hb.Face(hb.Blob.from_file_path(SRC)));cm=f.getBestCmap()
C='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789&!?.,-\'"'
def adv(t):
    b=hb.Buffer();b.add_str(t);b.guess_segment_properties();hb.shape(hf,b,{'liga':False});return [q.x_advance for q in b.glyph_positions]
def shp(x):
    r=None;co,e,_=x.getCoordinates(gl);from fontTools.pens.pointPen import SegmentToPointPen
    q=Flat(None);x.draw(q,gl)
    for c in q.c:
        z=Polygon(c).buffer(0);r=z if r is None else r.symmetric_difference(z)
    return r
G_={c:shp(new[cm[ord(c)]][0]) for c in C if ord(c) in cm};rules=[];opened=0
for a in G_:
    for b in G_:
        if a.islower() and b.isupper(): continue
        k=adv(a+b)[0]-adv(a)[0]; w=new[cm[ord(a)]][1]; k0=k
        for _ in range(60):
            if G_[a].distance(affinity.translate(G_[b],w+k,0))>=.024*U: break
            k+=8
        opened+=k!=k0
        if k: rules.append(f'pos {cm[ord(a)]} {cm[ord(b)]} {k};')
for t in ('GPOS','GSUB'):
    if t in f: del f[t]
addfea(f,'languagesystem DFLT dflt;languagesystem latn dflt;feature kern {'+chr(10).join(rules)+'} kern;');print('pairs',len(rules),'opened',opened)
f.save(OUT);print(OUT)
