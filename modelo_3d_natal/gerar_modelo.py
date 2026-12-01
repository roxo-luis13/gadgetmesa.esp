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

import numpy as np, math, trimesh, sys
from skimage.measure import marching_cubes
H=float(sys.argv[1]) if len(sys.argv)>1 else 0.5
def rotx(p,c,deg):
    a=math.radians(deg); d=p-c; y=d[:,1]*math.cos(a)-d[:,2]*math.sin(a); z=d[:,1]*math.sin(a)+d[:,2]*math.cos(a)
    return np.stack([d[:,0],y,z],-1)+c
def chain(p,pts,rs,k=0.8):
    d=None
    for i in range(len(pts)-1):
        di=rcone(p,pts[i],pts[i+1],rs[i],rs[i+1]); d=di if d is None else smin(d,di,k)
    return d
# ---------------- base ----------------
def base(p):
    q=np.sqrt(p[:,0]**2+p[:,1]**2)
    d2=np.stack([q-23.5,np.abs(p[:,2]-3.2)-2.2],-1)
    return length(np.maximum(d2,0))+np.minimum(d2.max(-1),0)-1.0
# ---------------- corpo ----------------
def torso_core(p):
    d=ellipsoid(p,np.array([0,0.5,41.]),np.array([13.5,10,13]))
    d=smin(d,ellipsoid(p,np.array([0,-1.8,35.5]),np.array([14.2,11.8,9.5])),4)   # barriga do Noel
    d=smin(d,ellipsoid(p,np.array([0,0.8,49.5]),np.array([15.5,9.5,5.5])),4)     # ombros
    return smax(d,27.5-p[:,2],1.5)
def coat(p): return torso_core(p)
def pants(p):
    d=BIG
    for sx in (-1,1): d=np.minimum(d,rcone(p,(sx*6,0.5,29),(sx*6.6,-0.5,15),5.6,4.4))
    return d
def boots(p):
    d=BIG
    for sx in (-1,1):
        leg=rcone(p,(sx*6.6,-0.5,17),(sx*6.6,-0.8,9),4.9,4.7)
        foot=rbox(p,np.array([sx*6.8,-4.2,8.4]),[4.6,7.2,2.9],2.6)
        d=np.minimum(d,smin(leg,foot,2))
    return smax(d,6.2-p[:,2],0.5)
def boot_fur(p):
    d=BIG
    for sx in (-1,1): d=np.minimum(d,torus_y(rotx(p,np.array([sx*6.6,-0.6,17.]),90),np.array([sx*6.6,-0.6,17.]),5.0,1.7))
    return d+0.25*np.sin(p[:,0]*3+p[:,1]*3)
def hem(p):
    sh=torso_core(p)
    d=np.maximum(np.abs(sh+0.2)-1.7, np.abs(p[:,2]-29.6)-2.3)
    rho=np.sqrt(p[:,0]**2+p[:,1]**2); d=smax(d,9-rho,1)
    return d+0.25*np.sin(p[:,0]*1.9)*np.sin(p[:,1]*1.9)*np.sin(p[:,2]*2.4)
def front_fur(p):
    sh=torso_core(p)
    d=np.maximum(np.abs(sh+0.2)-1.4, np.abs(p[:,0])-2.6)
    d=np.maximum(d,p[:,1]+2); d=np.maximum(d,np.maximum(p[:,2]-50,29-p[:,2]))
    return d+0.22*np.sin(p[:,2]*2.6)*np.sin(p[:,0]*2.2)
def belt(p):
    sh=torso_core(p); return np.maximum(np.abs(sh-0.4)-1.1, np.abs(p[:,2]-37)-2.4)
BY=None
def buckle(p):
    c=np.array([0,BY-1.3,37.]); o=rbox(p,c,[4.6,1.0,3.4],0.7); i=rbox(p,c,[2.5,3,1.6],0.35)
    return np.maximum(o,-i)
# braços: esquerdo (do observador) caído; direito levantado segurando bengala
ARM_L=[(-14,0.5,48),(-19.5,-1.5,39),(-21.5,-5,31.5)]
ARM_R=[(14,0.5,48),(23,-1,45),(25.5,-4.5,54)]
def sleeves(p):
    return smin(chain(p,ARM_L,[4.6,4.0,3.6]),chain(p,ARM_R,[4.6,4.0,3.6]),1)
def cuffs(p):
    a=ellipsoid(p,np.array([-21.7,-5.4,30.6]),np.array([4.3,4.3,2.0]))
    b=ellipsoid(rotx(p,np.array([25.6,-4.8,55.3]),-15),np.array([25.6,-4.8,55.3]),np.array([4.3,4.3,2.0]))
    return np.minimum(a,b)+0.2*np.sin(p[:,0]*3.3+p[:,2]*2.9)
def hands(p):
    a=ellipsoid(p,np.array([-22.6,-6.6,27.]),np.array([2.9,3.0,3.8]))
    a=smin(a,rcone(p,(-21.2,-7.8,28.5),(-20,-9.5,27),1.2,1.0),0.8)   # polegar
    b=ellipsoid(p,np.array([25.8,-5.6,59.]),np.array([3.2,3.3,3.6]))   # punho fechado
    b=smin(b,rcone(p,(23.4,-6.8,59.5),(23.2,-8.6,60.5),1.25,1.05),0.6)
    return np.minimum(a,b)
CANE=[(25.8,-6.2,55),(25.8,-6.2,71)]
def cane(p):
    d=rcone(p,CANE[0],CANE[1],1.4,1.4)
    pts=[(25.8-3.2+3.2*math.cos(t),-6.2,71+3.2*math.sin(t)) for t in np.linspace(0,math.pi,9)]
    pts+= [(22.6,-6.2,68.2)]
    return smin(d,chain(p,pts,[1.4]*len(pts),0.3),0.3)
# ---------------- cabeça ----------------
HC=np.array([0,0,76.])
def head(p):
    d=ellipsoid(p,HC,np.array([16.5,16,19]))
    d=smin(d,ellipsoid(p,np.array([0,-3.5,66.5]),np.array([13.5,12.5,9.5])),4)       # mandíbula
    d=smin(d,ellipsoid(p,np.array([0,-12.8,81.]),np.array([12.5,4,3.2])),2.5)        # arco das sobrancelhas
    for sx in (-1,1):
        d=smin(d,ellipsoid(p,np.array([sx*8.2,-12.8,70.5]),np.array([5,4.2,4])),3)  # bochechas
        d=smin(d,ellipsoid(p,np.array([sx*16.6,0.5,74.]),np.array([2.4,4.2,5.6])),1.5) # orelhas
    # nariz grande e redondo
    d=smin(d,rcone(p,(0,-15.5,79),(0,-18.6,72.8),2.0,3.0),1.5)
    d=smin(d,ellipsoid(p,np.array([0,-18.6,71.6]),np.array([3.7,3.4,3.3])),1.5)
    for sx in (-1,1): d=smin(d,sphere(p,np.array([sx*2.9,-17.0,70.6]),1.9),1.0)
    # órbitas
    for sx in (-1,1): d=smax(d,-sphere(p,np.array([sx*6.4,-14.4,76.4]),3.9),1.2)
    return d
EYE=[np.array([sx*6.4,-13.3,76.4]) for sx in (-1,1)]
def eyes(p): return np.minimum(sphere(p,EYE[0],3.3),sphere(p,EYE[1],3.3))
def lids(p):
    d=BIG
    for c in EYE:
        up=smax(sphere(p,c,3.75),-(p[:,2]-(c[2]+1.0)+0.25*(p[:,1]-c[1])),0.4)
        lo=smax(sphere(p,c,3.6),(p[:,2]-(c[2]-2.3)),0.4)
        d=np.minimum(d,np.minimum(up,lo))
    return d
def brows(p):
    d=BIG
    for sx in (-1,1):
        pts=[(sx*(1.8+11*t),-16.2+5*t*t,82.2+1.3*math.sin(t*math.pi)-3.2*t*t) for t in np.linspace(0,1,8)]
        d=np.minimum(d,chain(p,pts,list(np.linspace(2.4,1.3,8)),0.8)+0.4*np.abs(np.sin(p[:,0]*2.6+p[:,2]*1.4))**0.6)
    return d
def hair(p):
    c=np.array([0,3.5,78.])
    q=p-c; th=np.arctan2(q[:,1],q[:,0])
    d=ellipsoid(p,c,np.array([25.5,21,19.5]))
    d=d-3.6*np.clip((86-p[:,2])/14,0,1)*np.clip(np.abs(q[:,0])/18,0,1)   # abre para os lados embaixo
    d=d+1.9*np.sin(th*7+q[:,2]*0.25)*np.clip((70-p[:,2])/10+1,0,1.3)*0.6   # mechas grossas
    d=d+1.0*np.abs(np.sin(th*16+q[:,2]*0.45+1.5*np.sin(th*3)))**0.6+0.4*np.sin(th*41+q[:,2]*0.9)                          # fios
    front=p[:,1]+8.5-0.55*np.maximum(np.abs(p[:,0])-11,0)*1.6
    d=smax(d,-front,1.5)        # rosto livre
    d=smax(d,63-p[:,2]-0.25*np.maximum(p[:,1],0)+2.5*np.sin(th*9),1.5)   # termina na nuca
    d=smax(d,-(ellipsoid(p,HC,np.array([15.5,15,18]))),1)
    return smax(d,p[:,2]-93,1)
def beard(p):
    c=np.array([0,-8.5,63.]); q=p-c
    s=np.clip((p[:,2]-43)/16,0.2,1)**0.65
    qq=q.copy(); qq[:,0]/=s
    e=ellipsoid(qq,np.zeros(3),np.array([17,12.5,15.5]))*np.minimum(s,1)
    top=67.5+0.04*p[:,0]**2-3.0      # linha das bochechas, sobe para as costeletas
    e=smax(e,p[:,2]-top-0.08*np.abs(p[:,0])**1.4,2.0)
    e=smax(e,p[:,1]-3,3)
    for sx in (-1,1):
        e=smin(e,rcone(p,(sx*13.5,-6,64),(sx*16,-1,74),4.8,3.2),2.5)
    wav=q[:,0]+1.4*np.sin(q[:,2]*0.33)
    return e+0.6*np.abs(np.sin(wav*0.9))**0.6+0.18*np.sin(wav*2.4+q[:,2]*0.4)
def mustache(p):
    d=BIG
    for sx in (-1,1):
        pts=bezier((sx*0.5,-19.8,67.4),(sx*6,-20.5,66.0),(sx*12.5,-16,62.5),9)
        d=np.minimum(d,strand(p,pts,3.2,1.2,0.7)+0.3*np.abs(np.sin(p[:,0]*2+p[:,2]*1.5))**0.6)
    return d
MOUTH=np.array([0,-19.5,62.6])
def tongue(p):
    return smin(ellipsoid(p,np.array([0,-20.5,61.]),np.array([3.0,3.8,1.4])),rcone(p,(0,-19,62),(0,-22.8,60.4),2.4,2.2),1.0)
# ---------------- gorro ----------------
HAT_C=np.array([0,1.5,88.5])
def hat(p):
    q=rotx(p,HAT_C,-14)
    pts=[(0,1.5,88.5),(0,3,97),(0,7.5,104),(0,14,108),(0,21,106.5)]
    d=chain(q,pts,[16.6,12.5,8.0,4.6,2.8],2.0)
    return smax(d,HAT_C[2]+0.5-q[:,2],0.8)
def hat_brim(p):
    q=rotx(p,HAT_C,-14)
    return torus_y(rotx(q,HAT_C,90),HAT_C,16.8,3.6)+0.3*np.sin(np.arctan2(q[:,1]-1.5,q[:,0])*28)*np.sin(q[:,2]*3)
def pompom(p):
    q=rotx(p,HAT_C,-14); return sphere(q,np.array([0,23.5,104.]),4.6)+0.25*np.sin(q[:,0]*3)*np.sin(q[:,1]*3)*np.sin(q[:,2]*3)

COMP=[('base',base,0.5),('casaco',coat,0),('calca',pants,2.5),('bota',boots,1.0),('pelucia_bota',boot_fur,0.5),
 ('barra',hem,0.5),('faixa',front_fur,0.5),('cinto',belt,0.4),('fivela',buckle,0.3),('manga',sleeves,2.5),
 ('punho',cuffs,0.6),('mao',hands,1.2),('bengala',cane,0.3),('pele',head,3.0),('olho',eyes,0.3),('palpebra',lids,0.5),
 ('sobrancelha',brows,0.8),('cabelo',hair,1.5),('barba',beard,2.0),('bigode',mustache,1.0),('lingua',tongue,0.6),
 ('gorro',hat,1.0),('aba',hat_brim,1.0),('pompom',pompom,0.8)]
COL={'base':(0.16,0.16,0.17),'casaco':(0.74,0.05,0.07),'calca':(0.70,0.05,0.07),'bota':(0.08,0.08,0.09),
 'pelucia_bota':(0.97,0.97,0.96),'barra':(0.97,0.97,0.96),'faixa':(0.97,0.97,0.96),'cinto':(0.07,0.07,0.07),
 'fivela':(0.90,0.68,0.18),'manga':(0.74,0.05,0.07),'punho':(0.97,0.97,0.96),'mao':(0.91,0.64,0.50),
 'bengala':(0.97,0.97,0.96),'pele':(0.91,0.64,0.50),'olho':(0.97,0.96,0.94),'palpebra':(0.89,0.61,0.47),
 'sobrancelha':(0.72,0.72,0.73),'cabelo':(0.66,0.66,0.68),'barba':(0.98,0.98,0.97),'bigode':(0.97,0.97,0.96),
 'lingua':(0.86,0.36,0.40),'gorro':(0.74,0.05,0.07),'aba':(0.97,0.97,0.96),'pompom':(0.97,0.97,0.96),'boca':(0.30,0.06,0.07)}
names=[c[0] for c in COMP]
def mouth_cut(p): return ellipsoid(p,MOUTH,np.array([4.6,4.5,2.6]))
def total(p,comps=False):
    ds=np.stack([f(p) for _,f,_ in COMP],0)
    d=ds[1]
    for i,(n,_,k) in enumerate(COMP):
        if i==1: continue
        if n=='lingua': continue
        d=smin(d,ds[i],k) if k>0 else np.minimum(d,ds[i])
    d=smax(d,-mouth_cut(p),0.8)
    d=smin(d,ds[names.index('lingua')],0.5)
    d=np.maximum(d,-p[:,2])
    return (d,ds) if comps else d

# frente do cinto (para a fivela)
yy=np.linspace(-20,0,2001); P=np.stack([np.zeros_like(yy),yy,np.full_like(yy,37.)],-1)
BY=yy[np.argmax(torso_core(P)<0)]

h=H
xs=np.arange(-30,33,h); ys=np.arange(-27,32,h); zs=np.arange(-1,122,h)
vals=np.empty((len(xs),len(ys),len(zs)))
YZ=np.stack(np.meshgrid(ys,zs,indexing='ij'),-1).reshape(-1,2)
for i,x in enumerate(xs):
    P=np.c_[np.full(len(YZ),x),YZ]; vals[i]=total(P).reshape(len(ys),len(zs))
from scipy.ndimage import gaussian_filter
vals=gaussian_filter(vals,0.7)
vol=np.pad(vals,1,constant_values=1.0)
v,f,_,_=marching_cubes(vol,0.0,spacing=(h,h,h)); v+=np.array([xs[0],ys[0],zs[0]])-h
m=trimesh.Trimesh(v,f,process=True)
if m.volume<0: m.invert()
from manifold3d import Manifold, Mesh
mf=Manifold(Mesh(vert_properties=m.vertices.astype(np.float32),tri_verts=m.faces.astype(np.uint32)))
mm=mf.to_mesh(); m=trimesh.Trimesh(mm.vert_properties[:,:3],mm.tri_verts,process=True)
print('maxedge',m.edges_unique_length.max(),'tris',len(m.faces),'watertight',m.is_watertight,'bounds',m.bounds.round(1))
OUT=sys.argv[2] if len(sys.argv)>2 else '/tmp/claude-0/-home-user-gadgetmesa-esp/89882775-f6c4-5c12-8bc8-ba3e42e4817d/scratchpad/e_'
m.export(OUT+'boneco.stl')
C=m.triangles_center
_,ds=total(C,True); lab=np.argmin(ds,0)
cols=np.array([COL[names[l]] for l in lab])
# boca (interior)
inm=(mouth_cut(C)<0.3)&(lab!=names.index('lingua'))
cols[inm]=COL['boca']
# íris castanha e pupila
for c in EYE:
    dv=C-c; r=length(dv); dirn=dv/np.maximum(r,1e-6)[:,None]
    look=np.array([-0.08*np.sign(c[0]),-1,-0.08]); look/=np.linalg.norm(look)
    cosang=dirn@look; on=(lab==names.index('olho'))
    cols[on&(cosang>math.cos(math.radians(40)))]=(0.42,0.22,0.09)
    cols[on&(cosang>math.cos(math.radians(19)))]=(0.04,0.03,0.03)
    hl=np.array([0.35,-1,0.45]); hl/=np.linalg.norm(hl)
    cols[on&(dirn@hl>math.cos(math.radians(9)))]=(1,1,1)
# listras da bengala
cn=lab==names.index('bengala')
stripe=np.sin((C[:,2]+C[:,0]*0.9)*1.1)>0.15
cols[cn&stripe]=(0.80,0.06,0.08)
vn=m.vertex_normals[m.faces].reshape(-1,3); vp=m.vertices[m.faces].reshape(-1,3)
vc=(np.repeat(np.c_[cols,np.ones(len(cols))],3,0)*255).astype(np.uint8)
trimesh.Trimesh(vp,np.arange(len(vp)).reshape(-1,3),vertex_normals=vn,vertex_colors=vc,process=False).export(OUT+'colorido.glb',include_normals=True)
print('ok')
