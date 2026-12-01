import numpy as np, math, trimesh
from skimage.measure import marching_cubes
import fast_simplification as fs
OUT="/home/user/gadgetmesa.esp/modelo_3d_natal/"
S="/tmp/claude-0/-home-user-gadgetmesa-esp/89882775-f6c4-5c12-8bc8-ba3e42e4817d/scratchpad/"
BIG=1e3
def length(v): return np.sqrt((v*v).sum(-1))
def smin(a,b,k):
    h=np.clip(0.5+0.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def ellipsoid(p,c,r):
    q=(p-c)/r; k0=length(q); k1=length((p-c)/(np.array(r)**2)); return k0*(k0-1)/np.maximum(k1,1e-9)
def sphere(p,c,r): return length(p-c)-r
def rcone(p,a,b,ra,rb):
    a=np.array(a,float); b=np.array(b,float); ba=b-a; pa=p-a
    t=np.clip((pa@ba)/(ba@ba),0,1); return length(pa-t[:,None]*ba)-(ra+(rb-ra)*t)
def bezier(p0,p1,p2,n=8):
    t=np.linspace(0,1,n)[:,None]; return (1-t)**2*np.array(p0)+2*(1-t)*t*np.array(p1)+t**2*np.array(p2)
def strand(p,pts,r0,r1,k=0.6):
    rs=np.linspace(r0,r1,len(pts)); d=None
    for i in range(len(pts)-1):
        di=rcone(p,pts[i],pts[i+1],rs[i],rs[i+1]); d=di if d is None else smin(d,di,k)
    return d
def rbox(p,c,b,r):
    q=np.abs(p-c)-(np.array(b)-r); return length(np.maximum(q,0))+np.minimum(q.max(-1),0)-r
def torus_y(p,c,R,r):
    d=p-c; q=np.stack([np.sqrt(d[:,0]**2+d[:,2]**2)-R,d[:,1]],-1); return length(q)-r
def rotz(p,c,deg):
    a=math.radians(deg); d=p-c; x=d[:,0]*math.cos(a)+d[:,1]*math.sin(a); y=-d[:,0]*math.sin(a)+d[:,1]*math.cos(a)
    return np.stack([x,y,d[:,2]],-1)+c

YS=0.80  # achatamento frente/trás
# ---------- componentes (cada um devolve sdf) ----------
def body(p):   # domo em meia-esfera, base plana
    q=p.copy(); q[:,1]/=YS
    d=length(q-np.array([0,0,13]))-27
    d=smax(d,13-p[:,2],2.5)
    return d
def head(p): return ellipsoid(p,np.array([0,-0.5,55.]),np.array([22,18.5,19.5]))
def suit(p):
    d=body(p)
    for sx in (-1,1):  # bracinhos (os entalhes laterais do logo)
        a=rcone(p,(sx*20.5,-1,32),(sx*25,-1.5,23),4.6,4.0)
        d=smin(d,a,2.5)
    return d
def cuffs(p):  # punhos de pelúcia
    d=BIG
    for sx in (-1,1): d=np.minimum(d,ellipsoid(p,np.array([sx*25.4,-1.6,21.6]),np.array([4.8,5.0,2.2])))
    return d
def mitts(p):
    d=BIG
    for sx in (-1,1): d=np.minimum(d,sphere(p,np.array([sx*25.8,-2,18.4]),3.5))
    return d
def fur_hem(p):  # barra de pelúcia na base
    q=p.copy(); q[:,1]/=YS
    rho=np.sqrt(q[:,0]**2+q[:,1]**2)
    bump=0.35*np.sin(np.arctan2(q[:,1],q[:,0])*22)*np.sin(p[:,2]*2.2)
    d=length(np.stack([rho-25.6,p[:,2]-15.5],-1))*np.array(1.0)-2.6+bump
    d=np.maximum(d,13-p[:,2])
    return d
def fur_front(p):  # faixa de pelúcia vertical na frente
    q=p.copy(); q[:,1]/=YS
    shell=length(q-np.array([0,0,13]))-27.6
    d=np.maximum(np.abs(shell)-1.0,np.abs(p[:,0])-3.2)
    d=np.maximum(d,p[:,1]+5)
    d=np.maximum(d,np.maximum(p[:,2]-22,14-p[:,2]))
    return d+0.25*np.sin(p[:,2]*2.5)*np.sin(p[:,0]*2)
def belt_front_y(z): return -YS*math.sqrt(27**2-(z-13)**2)
def belt(p):
    q=p.copy(); q[:,1]/=YS
    shell=length(q-np.array([0,0,13]))-27
    d=np.maximum(np.abs(shell-0.6)-1.2,np.abs(p[:,2]-24.5)-2.6)
    return d
def buckle(p):
    yb=belt_front_y(24.5)-1.6
    c=np.array([0,yb,24.5])
    outer=rbox(p,c,[5.2,1.1,4.0],0.8); inner=rbox(p,c,[2.9,3,1.9],0.4)
    return np.maximum(outer,-inner)
def legs(p):
    d=BIG
    for sx in (-1,1):
        d=np.minimum(d,rcone(p,(sx*8.5,0,4),(sx*8.5,0,15),3.4,3.6))
        c=np.array([sx*11.5,-3.,2.7]); q=rotz(p,c,sx*-28)
        d=smin(d,rbox(q,c,[6.0,3.6,2.7],2.0),1.5)
    return d
def eyes(p):
    d=BIG
    for sx in (-1,1): d=np.minimum(d,sphere(p,np.array([sx*8.3,-13.2,55.]),8.0))
    return d
def rims(p):
    d=BIG
    for sx in (-1,1): d=np.minimum(d,torus_y(p,np.array([sx*8.3,-17.6,55.]),8.0,1.15))
    return d
def pupils(p):
    d=BIG
    for sx in (-1,1): d=np.minimum(d,sphere(p,np.array([sx*7.7,-17.6,54.3]),4.2))
    return d
def iris_ring(p):
    d=BIG
    for sx in (-1,1): d=np.minimum(d,torus_y(p,np.array([sx*8.3,-19.75,55.]),5.6,0.42))
    return d
def brows(p):
    d=BIG
    for sx in (-1,1):
        pts=[(sx*(2.5+15*t), -17.5+6*t**2, 64.5+3.2*math.sin(t*math.pi*0.9)-5*t**2) for t in np.linspace(0,1,9)]
        di=strand(p,pts,2.3,1.2,0.8)+0.25*np.sin(p[:,0]*3.1+p[:,2]*2.3)
        d=np.minimum(d,di)
    return d
def tri2d(px,py,a,b,c):
    P=np.stack([px,py],-1); A,B,C=[np.array(v,float) for v in (a,b,c)]
    e=[B-A,C-B,A-C]; v=[P-A,P-B,P-C]
    ds=[];ss=[]
    for ei,vi in zip(e,v):
        t=np.clip((vi@ei)/(ei@ei),0,1); pq=vi-t[:,None]*ei; ds.append((pq*pq).sum(-1))
        ss.append(np.sign(ei[0]*vi[:,1]-ei[1]*vi[:,0]))
    d=np.sqrt(np.minimum(np.minimum(ds[0],ds[1]),ds[2]))
    sgn=np.where((ss[0]==ss[1])&(ss[1]==ss[2]),-1,1)
    return d*sgn
def beak(p):
    c=np.array([0,-19.0,48.6]); d=p-c
    depth=np.clip(-d[:,1],0,5)/5     # 0 na base, 1 na ponta
    s=1-0.6*depth
    t=tri2d(d[:,0]/s,(d[:,2]+1.2*depth)/s,(-3.6,2.2),(3.6,2.2),(0,-4.4))*s
    return smax(smax(t-0.5,d[:,1]-2.0,0.6),-d[:,1]-4.6,0.8)
def hair(p):
    rng=np.random.default_rng(5); d=BIG; specs=[]
    specs+=[((0,0,70),(0.5,-1,82),(-1.5,-3,88),3.2),((-3,3,70),(-5,2,80),(-8,-1,84),2.8),((3,3,70),(5,2,80),(8,-1,84),2.8)]
    for sx in (-1,1):
        for i,(ang,y,h,L,r) in enumerate([(30,1,72,17,3.0),(52,-3,70,20,3.0),(72,3,66,20,2.9),(92,-1,60,17,2.7),(110,4,54,12,2.4)]):
            a=math.radians(ang); bx=sx*13*math.sin(a)
            p0=(bx,y,h); p1=(bx+sx*L*0.55*math.sin(a),y*1.2,h+L*0.45*math.cos(a)+5)
            p2=(bx+sx*L*math.sin(a)+sx*3,y*1.3,h+L*0.1*math.cos(a)-3+rng.uniform(-1,1))
            specs.append((p0,p1,p2,r))
    for az in np.linspace(-70,70,8):
        a=math.radians(az)
        p0=(10*math.sin(a),8*math.cos(a),66); p1=(17*math.sin(a),17*math.cos(a),70); p2=(22*math.sin(a),21*math.cos(a),61+rng.uniform(-2,2))
        specs.append((p0,p1,p2,3.2))
    for az in np.linspace(-60,60,6):
        a=math.radians(az)
        p0=(12*math.sin(a),12*math.cos(a),56); p1=(17*math.sin(a),18*math.cos(a),58); p2=(21*math.sin(a),21*math.cos(a),52+rng.uniform(-2,2))
        specs.append((p0,p1,p2,2.8))
    for p0,p1,p2,r in specs:
        st=strand(p,bezier(p0,p1,p2,8),r,0.7,0.8)+0.07*np.sin(p[:,0]*2.1+p[:,1]*1.7+p[:,2]*2.6)
        d=smin(d,st,1.6)
    # massa de cabelo cobrindo topo/nuca
    cap=ellipsoid(p,np.array([0,2.5,58.]),np.array([21,18.5,17]))+0.35*np.abs(np.sin(p[:,0]*1.3+p[:,2]*0.9))**0.6
    cap=smax(cap,-(p[:,1]-2+0.25*(p[:,2]-50)),2)
    return smin(d,cap,1.5)
def beard(p):
    c=np.array([0,-9.5,39.]); d=p-c
    s=np.clip((p[:,2]-22)/18,0.25,1)**0.7
    q=d.copy(); q[:,0]/=s
    e=ellipsoid(q,np.zeros(3),np.array([15.5,10,15.5]))*np.minimum(s,1)
    e=smax(e,p[:,1]+8,3)            # só a parte da frente
    e=smax(e,p[:,2]-46.5,2.5)        # termina abaixo do bico
    wav=d[:,0]+1.2*np.sin(d[:,2]*0.35)
    e=e+0.5*np.abs(np.sin(wav*0.95))**0.6+0.15*np.sin(wav*2.3)
    # costeletas subindo até as laterais da cabeça
    for sx in (-1,1):
        sb=rcone(p,(sx*14,-9,40),(sx*18.5,-4,51),5.0,2.8)+0.35*np.abs(np.sin((p[:,1]+p[:,2])*1.1))**0.6
        e=smin(e,sb,2.5)
    return e
def mustache(p):
    d=BIG
    for sx in (-1,1):
        pts=bezier((sx*0.6,-20.3,43.4),(sx*7,-20.6,41.2),(sx*14,-16.2,45.8),9)
        d=np.minimum(d,strand(p,pts,2.9,0.9,0.6)+0.3*np.abs(np.sin(p[:,0]*1.8+p[:,2]*0.8))**0.6)
    return d

COMP=[('pele',head),('roupa',suit),('punho',cuffs),('luva',mitts),('barra',fur_hem),('faixa',fur_front),
      ('cinto',belt),('fivela',buckle),('bota',legs),('olho',eyes),('pupila',pupils),('anel',iris_ring),('aro',rims),('sobrancelha',brows),
      ('bico',beak),('cabelo',hair),('barba',beard),('bigode',mustache)]
COL={'pele':(0.93,0.90,0.85),'roupa':(0.72,0.05,0.07),'punho':(0.97,0.97,0.96),'luva':(0.10,0.10,0.11),
     'barra':(0.97,0.97,0.96),'faixa':(0.97,0.97,0.96),'cinto':(0.07,0.07,0.07),'fivela':(0.88,0.66,0.18),
     'bota':(0.09,0.09,0.10),'olho':(0.98,0.98,0.98),'pupila':(0.03,0.03,0.04),'anel':(0.12,0.12,0.13),'aro':(0.10,0.10,0.11),'sobrancelha':(0.55,0.55,0.57),
     'bico':(0.15,0.15,0.17),'cabelo':(0.88,0.88,0.90),'barba':(0.98,0.98,0.97),'bigode':(0.98,0.98,0.97)}

def total(p, comps=False):
    ds=np.stack([f(p) for _,f in COMP],0)
    names=[n for n,_ in COMP]
    d=ds[names.index('pele')]
    d=smin(d,ds[names.index('roupa')],5.0)   # cabeça funde no corpo (sem pescoço, como no logo)
    for i,n in enumerate(names):
        if n in('pele','roupa'):continue
        k={'pupila':0.2,'anel':0.15,'cabelo':1.2,'bota':1.5,'barba':1.5,'olho':0.8,'sobrancelha':0.8}.get(n,0.5)
        d=smin(d,ds[i],k)
    d=np.maximum(d,-p[:,2])  # base plana em z=0
    return (d,ds) if comps else d

h=0.33
xs=np.arange(-38,38,h); ys=np.arange(-27,25,h); zs=np.arange(-1,93,h)
G=np.stack(np.meshgrid(xs,ys,zs,indexing='ij'),-1).reshape(-1,3)
vals=np.empty(len(G))
for i in range(0,len(G),400000): vals[i:i+400000]=total(G[i:i+400000])
vol=vals.reshape(len(xs),len(ys),len(zs)); np.save(S+'vol.npy',vol)
vol=np.pad(vol,1,constant_values=1.0)
v,f,n,_=marching_cubes(vol,0.0,spacing=(h,h,h))
v+=np.array([xs[0],ys[0],zs[0]])-h
m=trimesh.Trimesh(v,f,process=True)
if m.volume<0: m.invert()
trimesh.smoothing.filter_taubin(m,iterations=5)
from manifold3d import Manifold, Mesh
mf=Manifold(Mesh(vert_properties=m.vertices.astype(np.float32),tri_verts=m.faces.astype(np.uint32))).simplify(0.02)
print('status',mf.status(), m.is_watertight, m.is_winding_consistent); mm=mf.to_mesh(); m=trimesh.Trimesh(mm.vert_properties[:,:3],mm.tri_verts,process=True)
print('tris',len(m.faces),'watertight',m.is_watertight,'bounds',m.bounds.round(1))
m.export(OUT+'boneco_hi_natal.stl')
# cores por vértice
_,ds=total(m.triangles_center,True)
lab=np.argmin(ds,0); names=[n for n,_ in COMP]
cols=np.array([COL[names[l]] for l in lab])
m.visual.face_colors=(np.c_[cols,np.ones(len(cols))]*255).astype(np.uint8)
np.save(S+'facecol.npy',cols)
vn=m.vertex_normals[m.faces].reshape(-1,3); vp=m.vertices[m.faces].reshape(-1,3)
vc=(np.repeat(np.c_[cols,np.ones(len(cols))],3,0)*255).astype(np.uint8)
g=trimesh.Trimesh(vp,np.arange(len(vp)).reshape(-1,3),vertex_normals=vn,vertex_colors=vc,process=False)
g.export(OUT+'boneco_hi_natal_colorido.glb',include_normals=True)
print('ok')
