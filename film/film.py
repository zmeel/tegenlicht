# Tegenlicht: cinematic stills. usage: film.py <shot 1|2|3> <scale %> <samples> <out.png>
import bpy, sys, math, random, numpy as np
from mathutils import Vector as V, Matrix, Euler
shot,scale,spp,out=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
random.seed(40+shot); rnd=random.uniform; TAU=math.tau
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; COLL=S.collection
# ---------- materials
def mat(name,col=(.1,.1,.1),metal=0,rough=.4,emit=None,k=0,coat=0,wear=0,trans=0,ior=1.45,scale=3,bump=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links
    b=next(n for n in N if n.type=='BSDF_PRINCIPLED'); I=b.inputs
    I['Base Color'].default_value=(*col,1); I['Metallic'].default_value=metal; I['Roughness'].default_value=rough; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.04; I['Transmission Weight'].default_value=trans; I['IOR'].default_value=ior
    if emit: I['Emission Color'].default_value=(*emit,1); I['Emission Strength'].default_value=k
    if wear:
        tc=N.new('ShaderNodeTexCoord'); n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=scale; n1.inputs['Detail'].default_value=9; n1.inputs['Roughness'].default_value=.68
        L.new(tc.outputs['Object'],n1.inputs['Vector'])
        r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=.3; r.inputs[2].default_value=.72; r.inputs[3].default_value=max(.06,rough-.2*wear); r.inputs[4].default_value=min(1,rough+.3*wear); L.new(n1.outputs[0],r.inputs[0]); L.new(r.outputs[0],I['Roughness'])
        cr=N.new('ShaderNodeValToRGB'); e=cr.color_ramp.elements; e[0].position=.34; e[0].color=(*[c*.35 for c in col],1); e[1].position=.62; e[1].color=(*[min(1,c*1.25) for c in col],1); L.new(n1.outputs[0],cr.inputs[0]); L.new(cr.outputs[0],I['Base Color'])
        if bump:
            n2=N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=scale*14; n2.inputs['Detail'].default_value=4; L.new(tc.outputs['Object'],n2.inputs['Vector']); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.02; L.new(n2.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],I['Normal'])
    return m
WARM,ICE,RED=(1,.62,.32),(.22,.66,1),(1,.05,.07)
M=dict(dark=mat('dark',(.045,.048,.052),.75,.42,wear=1,scale=.9,bump=.12), mid=mat('mid',(.13,.135,.14),.8,.38,wear=1,scale=1.3,bump=.1), pale=mat('pale',(.42,.40,.37),.1,.45,wear=1,scale=.8,bump=.06), steel=mat('steel',(.36,.36,.37),1,.28,wear=1,scale=2), rubber=mat('rubber',(.012,.012,.013),0,.55),
 warm=mat('warm',(0,0,0),emit=WARM,k=14), ice=mat('ice',(0,0,0),emit=ICE,k=14), red=mat('red',(0,0,0),emit=RED,k=16),
 hull=mat('hull',(.62,.61,.58),.05,.3,coat=.5,wear=.7,scale=1.6,bump=.02), hull2=mat('hull2',(.24,.25,.26),.6,.35,wear=.8,scale=4), lac=mat('lac',(.012,.009,.011),.4,.2,coat=1,wear=.6,scale=2.2), canopy=mat('canopy',(.01,.015,.02),.2,.05,coat=1), orange=mat('orange',(.8,.2,.03),.1,.35,wear=.8,scale=3),
 glass=mat('glass',(.85,.95,1),0,.02,trans=1,ior=1.3), hot=mat('hot',(0,0,0),emit=(.6,.85,1),k=20), hotred=mat('hotred',(0,0,0),emit=(1,.13,.08),k=26), core=mat('core',(0,0,0),emit=(1,.7,.42),k=16))
# ---------- mesh helpers
class B:
    def __init__(s): s.v=[];s.f=[];s.m=[];s.names=[]
    def mi(s,n):
        if n not in s.names: s.names.append(n)
        return s.names.index(n)
    def add(s,v,f,m): o=len(s.v); s.v+=v; s.f+=[tuple(i+o for i in q) for q in f]; s.m+=[s.mi(m)]*len(f)
    def slab(s,P,u0,u1,v0,v1,h0,h1,m,du=.13,dv=9,tap=0):
        nu=max(1,math.ceil((u1-u0)/du)); nv=max(1,math.ceil((v1-v0)/dv)); top=[P(u0+tap+(u1-u0-2*tap)*i/nu,v0+tap*4+(v1-v0-8*tap)*j/nv,h1) for j in range(nv+1) for i in range(nu+1)]; bot=[P(u0+(u1-u0)*i/nu,v0+(v1-v0)*j/nv,h0) for j in range(nv+1) for i in range(nu+1)]
        W=nu+1;K=len(top); f=[(j*W+i,j*W+i+1,(j+1)*W+i+1,(j+1)*W+i) for j in range(nv) for i in range(nu)]
        f+=[(i,K+i,K+i+1,i+1) for i in range(nu)]+[(nv*W+i+1,K+nv*W+i+1,K+nv*W+i,nv*W+i) for i in range(nu)]+[(j*W,(j+1)*W,K+(j+1)*W,K+j*W) for j in range(nv)]+[(j*W+nu,K+j*W+nu,K+(j+1)*W+nu,(j+1)*W+nu) for j in range(nv)]
        s.add(top+bot,f,m)
    def obj(s,name,bevel=0,seg=2,smooth=False,parent=None):
        me=bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in s.v],[],s.f); [me.materials.append(M[n]) for n in s.names]; me.polygons.foreach_set('material_index',s.m); me.update()
        o=bpy.data.objects.new(name,me); COLL.objects.link(o)
        if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
        if bevel: b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=.6; b.use_clamp_overlap=True
        if parent: o.parent=parent
        return o
def sweep(b,pts,r,m,n=10):
    P=[V(p) for p in pts]; vs=[];nrm=V((0,0,1))
    for i,p in enumerate(P):
        t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); 
        if abs(t.dot(nrm))>.95: nrm=V((1,0,0))
        x=(nrm-t*nrm.dot(t)).normalized(); nrm=x; y=t.cross(x); vs+=[p+x*math.cos(a*TAU/n)*r+y*math.sin(a*TAU/n)*r for a in range(n)]
    b.add(vs,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(P)-1) for j in range(n)],m)
def lathe(b,prof,m,n=48,sq=(1,1),T=Matrix(),a0=0,a1=TAU):   # profile (r,y) around the y axis
    c=abs(a1-a0-TAU)<1e-6; k=n if c else n+1; vs=[T@V((r*math.cos(a0+(a1-a0)*j/n)*sq[0],y,r*math.sin(a0+(a1-a0)*j/n)*sq[1])) for r,y in prof for j in range(k)]
    b.add(vs,[(i*k+j,(i+1)*k+j,(i+1)*k+(j+1)%k,i*k+(j+1)%k) for i in range(len(prof)-1) for j in range(n)],m)
def box(b,c,s,m,T=Matrix()):
    x,y,z=[q/2 for q in s]; b.add([T@(V(c)+V((i*x,j*y,k*z))) for i in(-1,1) for j in(-1,1) for k in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m)
# ---------- panelled skin over any surface P(u,v,h); lu, lv = metres per unit u, v
def skin(b,P,u0,u1,v0,v1,lu,lv,accent,big=5.5,keep=lambda u,v:True,lit=.05,small=.9):
    def rec(a0,a1,c0,c1,d):
        w,h=(a1-a0)*lu,(c1-c0)*lv
        if d and max(w,h)>small and (max(w,h)>big or rnd(0,1)<.8):
            q=random.choice((.33,.5,.5,.67))
            if w>h: m=a0+(a1-a0)*q; rec(a0,m,c0,c1,d-1); rec(m,a1,c0,c1,d-1)
            else: m=c0+(c1-c0)*q; rec(a0,a1,c0,m,d-1); rec(a0,a1,m,c1,d-1)
            return
        if not keep((a0+a1)/2,(c0+c1)/2): return
        gu,gv=.035/lu,.035/lv; a0+=gu;a1-=gu;c0+=gv;c1-=gv; z=rnd(.05,.2) if rnd(0,1)<.8 else rnd(.22,.42); m=random.choices(('dark','mid','pale'),(6,3.2,.9))[0]
        b.slab(P,a0,a1,c0,c1,-.05,z,m); t=rnd(0,1); w,h=(a1-a0)*lu,(c1-c0)*lv; su=lambda f:a0+(a1-a0)*f; sv=lambda f:c0+(c1-c0)*f
        if min(w,h)<.45: return
        if t<.2:
            n=max(3,int(h/.13)); [b.slab(P,su(.12),su(.88),sv(.1+.8*i/n),sv(.1+.8*(i+.5)/n),z-.01,z+.05,'steel' if m=='dark' else 'dark') for i in range(n)]
        elif t<.42:
            for _ in range(int(6+w*h*7)): p,q=rnd(.05,.85),rnd(.05,.85); b.slab(P,su(p),su(min(.96,p+rnd(.04,.22))),sv(q),sv(min(.96,q+rnd(.04,.2))),z-.01,z+rnd(.03,.16),random.choice(('mid','dark','steel','rubber')))
        elif t<.56: b.slab(P,su(.1),su(.9),sv(.1),sv(.9),z-.01,z+.06,'mid' if m=='dark' else 'dark'); b.slab(P,su(.2),su(.8),sv(.2),sv(.8),z+.04,z+.1,m)
        elif t<.56+lit: 
            if w>h: b.slab(P,su(.15),su(.85),sv(.46),sv(.54),z-.01,z+.03,accent)
            else: b.slab(P,su(.46),su(.54),sv(.15),sv(.85),z-.01,z+.03,accent)
        for p,q in((.07,.07),(.93,.07),(.07,.93),(.93,.93)): r=.03; b.slab(P,su(p)-r/lu,su(p)+r/lu,sv(q)-r/lv,sv(q)+r/lv,z-.01,z+.022,'steel')
    n=max(1,round((v1-v0)*lv/(big*1.6)))
    for i in range(n):
        k=max(2,round((u1-u0)*lu/(big*1.6)))
        for j in range(k): rec(u0+(u1-u0)*j/k,u0+(u1-u0)*(j+1)/k,v0+(v1-v0)*i/n,v0+(v1-v0)*(i+1)/n,8)
def tunnel(R,y0,y1,cen,accent,rail='warm',step=6,lamps=True):
    P=lambda u,v,h:cen(v)+V((math.cos(u)*(R-h),0,math.sin(u)*(R-h))); b=B(); skin(b,P,0,TAU,y0,y1,R,1,accent); b.obj('skin',.012,1)
    k=B(); n=80; vs=[P(j/n*TAU,y0+(y1-y0)*i/60,-.06) for i in range(61) for j in range(n)]; k.add(vs,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(60) for j in range(n)],'rubber'); k.obj('back')
    r=B(); l=B(); y=y0+2
    while y<y1:
        for i in range(24):
            a=i/24*TAU; e=TAU/24; r.slab(P,a+.004,a+e-.004,y,y+.7,0,.62 if i%3 else .85,'mid'); r.slab(P,a+.05,a+e-.05,y+.12,y+.58,.5,.98 if i%3==0 else .72,'dark')
            if lamps and i%6==1: l.slab(P,a+.03,a+e-.03,y+.24,y+.46,.6,.82,rail)
        y+=step
    r.obj('ribs',.03,2); l.obj('lamps')
    c=B()
    for a,rr,m,sag in((.5,.2,'steel',0),(.6,.09,'rubber',.28),(.66,.07,'rubber',.2),(2.3,.26,'mid',0),(2.42,.1,'steel',0),(3.7,.12,'rubber',.3),(3.78,.09,'orange',.22),(5.3,.22,'steel',0),(5.42,.1,'rubber',.25)):
        q=[P(a+(.03*math.sin(v*.7) if sag else 0),v,.95+rr+sag*abs(math.sin((v-y0-2)/step*math.pi))) for v in np.arange(y0,y1,.4)]; sweep(c,q,rr,m)
    c.obj('pipes',smooth=True); g=B()
    for a in(1.15,TAU/2-1.15+.0): sweep(g,[P(a,v,.62) for v in np.arange(y0,y1,.5)],.055,rail,8)
    g.obj('rails')
# ---------- ships (nose at +y)
def group(n): o=bpy.data.objects.new(n,None); COLL.objects.link(o); return o
def kiem():
    g=group('kiem'); b=B(); lathe(b,[(0.001,.36),(.35,.345),(.7,.27),(.92,.15),(1,.05),(1,-.05),(.92,-.13),(.6,-.24),(.001,-.3)],'hull',96,T=Matrix.Rotation(math.pi/2,4,'X')@Matrix.Diagonal((1,1,1.38,1))); b.obj('hull',smooth=True,parent=g)
    p=B(); H=lambda x,y:.36*math.sqrt(max(0,1-(x*x+(y/1.38)**2)))+.012
    def patch(x0,x1,y0,y1,m,h=.02):
        P=lambda u,v,k:V((u,v,H(u,v)-.02+k)); p.slab(P,x0,x1,y0,y1,-.01,h,m,.08,.08)
    for s in(-1,1):
        for a in((.1,.34,-1.02,-.62,'hull2'),(.38,.62,-.86,-.5,'hull'),(.1,.4,-.56,-.3,'hull'),(.46,.74,-.42,.02,'orange'),(.48,.72,.1,.4,'hull2')): x0,x1=sorted((s*a[0],s*a[1])); patch(x0,x1,*a[2:])
        for i in range(5): x0,x1=sorted((s*.13,s*.31)); patch(x0,x1,-.98+i*.07,-.95+i*.07,'rubber',.035)
    patch(-.05,.05,-1.15,-.3,'hull2'); p.obj('plates',.006,2,parent=g)
    c=B(); lathe(c,[(.001,.62),(.2,.56),(.36,.3),(.4,0),(.34,-.3),(.18,-.5),(.001,-.56)],'canopy',48,(1,.62),Matrix.Translation((0,.42,.17))); c.obj('canopy',smooth=True,parent=g); d=B(); 
    for t in(-.1,.32): sweep(d,[(math.cos(a)*.405*(1-.25*abs(t)),.42+t,.17+math.sin(a)*.255*(1-.25*abs(t))) for a in np.linspace(0,math.pi,20)],.018,'hull2')
    sweep(d,[(math.cos(a)*1.005,math.sin(a)*1.385,0) for a in np.linspace(0,TAU,90)],.035,'hull2'); sweep(d,[(math.cos(a)*1.03,math.sin(a)*1.41,0) for a in np.linspace(math.pi*1.12,math.pi*1.88,40)],.016,'ice'); d.obj('trim',smooth=True,parent=g)
    e=B(); h=B()
    for s in(-1,1):
        T=Matrix.Translation((s*1.55,-.2,-.1)); lathe(e,[(.02,.95),(.1,.8),(.2,.5),(.235,.48),(.25,.1),(.25,-.55),(.215,-.6),(.215,-.68),(.24,-.7),(.21,-.98),(.17,-.98),(.15,-.8)],'hull',40,T=T); lathe(e,[(.258,.32),(.262,.3),(.262,.2),(.258,.18)],'orange',40,T=T); lathe(h,[(.001,-.82),(.15,-.82)],'hot',32,T=T)
        for i in range(14): a=i/14*TAU; box(e,(0,-.64,.225),(.05,.12,.03),'steel',T@Matrix.Rotation(a,4,'Y'))
        box(e,(s*1.15,-.1,-.07),(.55,.62,.09),'hull2'); box(e,(s*1.15,.02,-.01),(.3,.3,.06),'steel'); box(e,(s*1.62,-.72,.3),(.035,.42,.5),'hull',Matrix()); box(e,(s*1.62,-.9,.56),(.045,.12,.05),'red'); sweep(e,[(s*1.1,.2,-.18),(s*1.1,1.15,-.18)],.045,'steel'); sweep(e,[(s*1.1,1.0,-.18),(s*1.1,1.3,-.18)],.07,'hull2'); sweep(e,[(s*.9,-.3,.05),(s*1.2,-.42,.06),(s*1.4,-.4,-.02)],.03,'rubber')
    e.obj('nacelles',.008,2,parent=g); h.obj('burn',parent=g)
    for q in g.children:
        if q.name.startswith('nac'): q.data.polygons.foreach_set('use_smooth',[len(p.vertices)==4 and p.area<.02 for p in q.data.polygons])
    return g
def dorn():
    g=group('dorn'); b=B(); r=B(); h=B(); sp=2.45
    for s in(-1,1):
        T=Matrix.Translation((s*.42,0,0))@Matrix.Rotation(s*-.3,4,'Z')
        def cr(off,th,m,a0,a1,n,w0=1,ri=0):
            for i in range(n):
                A=a0+(a1-a0)*i/n; E=a0+(a1-a0)*(i+1)/n-.012; pr=[]
                for a in(A,E):
                    w=.62*math.cos(a/sp*math.pi*.96)*w0+.07
                    for rr,y in((1.9+off,.16),(1.9+off,-.16),(1.9-w-off,-.05),(1.9-w-off,.05)): pr.append(T@V((s*(math.cos(a)*rr-.9),y*th,math.sin(a)*rr)))
                b.add(pr,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],m)
        cr(0,1,'lac',-sp/2,sp/2,22); cr(.02,.8,'hull2',-.5,.5,9,.8)
        sweep(r,[T@V((s*(math.cos(a)*1.95-.9),.0,math.sin(a)*1.95)) for a in np.linspace(-sp/2,sp/2,60)],.024,'red')
        for t in(-1,1):
            c=T@V((s*(math.cos(sp/2)*1.9-.9),0,t*math.sin(sp/2)*1.9)); X=Matrix.Translation(c); lathe(b,[(.004,1.5),(.035,.8),(.09,.3),(.13,.1),(.14,-.3),(.1,-.5),(.07,-.5)],'steel',24,T=X); lathe(h,[(.001,-.42),(.075,-.42)],'hotred',20,T=X)
    lathe(b,[(.001,1.02),(.16,.98),(.3,.8),(.42,.4),(.46,0),(.42,-.5),(.3,-.86),(.24,-.9),(.24,-1.08),(.19,-1.08),(.17,-.9)],'lac',56,(1,.86)); lathe(h,[(.001,-.95),(.17,-.95)],'hotred',28); lathe(b,[(.36,.72),(.39,.7),(.4,.62),(.37,.6)],'steel',48,(1,.86))
    lathe(r,[(.001,1.07),(.1,1.05),(.17,.985)],'red',32,(1.5,.42))
    for z in(-.2,.2): box(b,(0,.0,z),(1.7,.24,.05),'hull2'); box(b,(0,.0,z),(1.3,.34,.02),'steel')
    for s in(-1,1): sweep(b,[(s*.3,.2,-.25),(s*.3,1.35,-.25)],.04,'steel'); sweep(b,[(s*.3,1.1,-.25),(s*.3,1.45,-.25)],.062,'hull2'); [sweep(b,[(s*.35,-.3,z),(s*.7,-.36,z*1.6),(s*.95,-.2,z*2.2)],.025,'rubber') for z in(-.14,.0,.14)]
    b.obj('body',.012,2,parent=g); r.obj('red',smooth=True,parent=g); h.obj('burn',parent=g); return g
def flame(g,loc,L,r,col,k):   # additive looking cone via emission volume
    m=bpy.data.materials.new('fl'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); N=nt.nodes.new; o=N('ShaderNodeOutputMaterial'); em=N('ShaderNodeEmission'); em.inputs[0].default_value=(*col,1); tc=N('ShaderNodeTexCoord'); sx=N('ShaderNodeSeparateXYZ'); mr=N('ShaderNodeMapRange'); mr.inputs[1].default_value=-L; mr.inputs[2].default_value=0; pw=N('ShaderNodeMath'); pw.operation='POWER'; pw.inputs[1].default_value=2.4; mu=N('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=k
    l=nt.links.new; l(tc.outputs['Object'],sx.inputs[0]); l(sx.outputs[1],mr.inputs[0]); l(mr.outputs[0],pw.inputs[0]); l(pw.outputs[0],mu.inputs[0]); l(mu.outputs[0],em.inputs[1]); l(em.outputs[0],o.inputs['Volume']); M['fl%d'%len(M)]=m; b=B(); lathe(b,[(.001,0),(r,0),(r*1.05,-L*.12),(r*.7,-L*.5),(.004,-L)],'fl%d'%(len(M)-1),20); q=b.obj('flame',parent=g); q.location=loc
# ---------- camera, light, haze
def light(kind,loc,e,col=(1,1,1),size=1,to=None,spot=.8,parent=None):
    d=bpy.data.lights.new('l',kind); d.energy=e; d.color=col
    if kind=='AREA': d.size=size
    else: d.shadow_soft_size=size
    if kind=='SPOT': d.spot_size=spot; d.spot_blend=.5
    o=bpy.data.objects.new('l',d); COLL.objects.link(o); o.location=loc
    if to is not None: o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler()
    if parent: o.parent=parent
    o.visible_camera=False; return o
def camera(loc,to,lens,focus,fstop,roll=0):
    c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); COLL.objects.link(o); S.camera=o; o.location=loc; o.rotation_mode='QUATERNION'; o.rotation_quaternion=(V(to)-V(loc)).to_track_quat('-Z','Y')@Euler((0,0,roll)).to_quaternion(); c.lens=lens; c.dof.use_dof=True; c.dof.focus_distance=focus; c.dof.aperture_fstop=fstop; c.dof.aperture_ratio=1.7; c.clip_start=.02; c.clip_end=500; return o
def haze(size,loc,dens,an=.45):
    m=bpy.data.materials.new('haze'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); s=nt.nodes.new('ShaderNodeVolumeScatter'); s.inputs['Density'].default_value=dens; s.inputs['Anisotropy'].default_value=an; nt.links.new(s.outputs[0],o.inputs['Volume']); M['haze']=m; b=B(); box(b,loc,size,'haze'); b.obj('haze')
def sparks(c,d,n,sp,m,r=.008):
    b=B()
    for _ in range(n): u=(V(d)+V((rnd(-1,1),rnd(-1,1),rnd(-1,1)))*sp).normalized(); q=V(c)+u*rnd(.1,2.8)*rnd(.3,1); L=rnd(.05,.4); sweep(b,[q,q+u*L*.5+V((0,0,-.01)),q+u*L+V((0,0,-.03))],r*rnd(.5,1.4),m,5)
    b.obj('sparks')
def pose(g,loc,rot): g.location=loc; g.rotation_euler=rot
S.world=bpy.data.worlds.new('w'); S.world.use_nodes=True; bg=S.world.node_tree.nodes.get('Background'); bg.inputs[1].default_value=0
if shot==1:      # the chase, seen from just behind your craft
    cen=lambda y:V((.0024*max(0,y-6)**2,y,.0010*max(0,y-10)**2)); tunnel(6.2,-12,92,cen,'warm','warm')
    a=kiem(); pose(a,(-1.15,3.3,-.95),(.05,-.38,-.1)); d=dorn(); pose(d,(1.75,13.0,1.15),(.05,.5,-.35)); mv=[a,d]
    for s in(-1,1): flame(a,(s*1.55,-1.02,-.1),1.5,.13,(.25,.6,1),9)
    flame(d,(0,-.98,0),2.2,.16,(1,.12,.05),14)
    b=B(); 
    for p,q in(((.2,6.2,-.75),(.85,8.6,-.1)),((-1.7,7.6,-1.1),(-.7,9.8,-.5)),((3.3,15.5,1.9),(4.3,20.5,2.5))): sweep(b,[p,q],.035,'hot',8)
    b.obj('bolts'); sparks((3.9,14.2,2.2),(-.5,-.9,-.3),150,.75,'warm'); light('POINT',(3.7,14.0,2.1),260,(1,.55,.25),.2)
    light('POINT',(-1.15,1.2,-1.2),22,(.35,.65,1),.3); light('POINT',(1.7,11.2,1.1),90,(1,.1,.06),.3); light('AREA',(-2.6,1.2,4.2),330,(1,.82,.62),1.6,(-1.1,3.3,-1)); light('AREA',(3.6,8.5,3.4),260,(1,.75,.55),1.2,(1.7,13,1.1)); light('SPOT',(9,46,4),15000,(1,.72,.45),1.2,(0,8,0),.9)
    camera((.75,-3.5,.95),(.25,8,.1),25,7.6,2.2,.07); haze((40,130,40),(8,40,4),.0045); mv.append(S.camera); S.frame_set(1)
    for o in mv+[x for x in S.objects if x.name.startswith(('bolts',))]:
        p=o.location.copy(); 
        for f,k in((0,-1),(1,0),(2,1)): o.location=p+V((0,k*.4,0)); o.keyframe_insert('location',frame=f)
    S.render.use_motion_blur=True; S.render.motion_blur_shutter=.5
if shot==2:      # the great hall, one small craft against the core
    R=27; mouths=[V((0,1,.05)).normalized(),V((-.93,.32,.18)).normalized(),V((.86,.42,-.3)).normalized(),V((.3,.45,.84)).normalized(),V((-.35,.55,-.76)).normalized()]
    D=lambda u,v:V((math.cos(v)*math.cos(u),math.cos(v)*math.sin(u),math.sin(v))); P=lambda u,v,h:D(u,v)*(R-h*1.6)
    b=B()
    for i in range(12): v0,v1=-1.45+2.9*i/12,-1.45+2.9*(i+1)/12; skin(b,P,-.5,math.pi+.5,v0,v1,R*max(.12,math.cos((v0+v1)/2)),R,'ice',6.5,lambda u,v:all(D(u,v).angle(m)>.262 for m in mouths),.09,1.3)
    b.obj('hall',.02,1); k=B(); lathe(k,[(R*1.004*math.cos(t),R*1.004*math.sin(t)) for t in np.linspace(-1.5,1.5,40)],'rubber',80)
    for i,m in enumerate(mouths):
        q=m.to_track_quat('Y','Z').to_matrix().to_4x4(); T=Matrix.Translation(m*(R-1.6))@q; e=B(); lathe(e,[(7.4,3),(8.9,3),(8.9,.1),(8.5,-.5),(7.5,-.5),(6.6,.2),(6.6,24)],'mid',64,T=T); lathe(e,[(7.75,-.52),(7.95,-.52)],'ice' if i%2 else 'warm',90,T=T)
        for j in range(32): box(e,(0,.2,8.3),(.8,1.8,.9),random.choice(('dark','steel','mid')),T@Matrix.Rotation(j/32*TAU,4,'Y'))
        for z in range(4,24,4): lathe(e,[(6.6,z),(5.9,z),(5.9,z+.7),(6.6,z+.7)],'dark',48,T=T); lathe(e,[(5.88,z+.25),(5.88,z+.45)],'ice' if i%2 else 'warm',48,T=T)
        e.obj('mouth',.04,2); c=ICE if i%2 else WARM; light('SPOT',m*(R+20),[60000,46000,30000,60000,16000][i],c,2,(0,0,0),.62)
    e=B(); 
    for i,rr in enumerate((5.1,6.3,7.6)):
        T=Matrix.Rotation([.5,1.25,2.1][i],4,'Z')@Matrix.Rotation([.35,1.1,-.6][i],4,'X'); lathe(e,[(rr,-.28),(rr+.34,-.28),(rr+.34,.28),(rr,.28),(rr,-.28)],'steel',120,T=T); lathe(e,[(rr-.01,-.06),(rr-.01,.06)],'warm',120,T=T)
        for j in range(24): box(e,(rr+.35,0,0),(.25,.75,.5),random.choice(('dark','pale','mid')),T@Matrix.Rotation(j/24*TAU,4,'Y'))
    e.obj('rings',.02,2); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=3.7); gl=bpy.context.object; gl.data.materials.append(M['glass']); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=1.35); c=bpy.context.object; c.data.materials.append(M['core']); gl.visible_shadow=False; light('POINT',(0,0,0),5200,(1,.7,.42),1.3)
    a=kiem(); pose(a,(5.9,-14.2,-4.7),(.16,-.42,.62)); d=dorn(); pose(d,(-5.4,-6.5,1.9),(-.05,.45,-2.0))
    for s in(-1,1): flame(a,(s*1.55,-1.02,-.1),1.8,.14,(.25,.6,1),14)
    flame(d,(0,-.98,0),2.6,.17,(1,.12,.05),18); light('POINT',(6.8,-15.8,-4.9),50,(.35,.65,1),.3); light('AREA',(9,-18,1),520,(.75,.87,1),2.5,(5.9,-14.2,-4.7)); light('POINT',(-6.5,-8,1.9),130,(1,.1,.06),.4); light('AREA',(-9,-12,5),420,(.7,.84,1),2,(-5.4,-6.5,1.9))
    camera((6.6,-24,-6.2),(-.7,0,.3),24,10.2,2.8,-.05); haze((120,120,120),(0,0,0),.0026,.35)
if shot==3:      # face to face with the rival, a weapon floating between you
    cen=lambda y:V((-.0016*max(0,y-4)**2,y,0)); tunnel(5.8,-6,60,cen,'warm','red',5)
    d=dorn(); pose(d,(.95,5.7,.3),(-.1,-.2,math.pi+.34)); flame(d,(0,-.98,0),2.2,.17,(1,.12,.05),40)
    p=group('pick'); b=B(); r=B(); X=Matrix(); box(b,(0,-.1,0),(.05,1.7,.17),'pale'); box(b,(.13,-.1,0),(.05,1.7,.17),'pale'); box(r,(.065,-.05,0),(.05,1.6,.03),'ice')
    for i in range(6): box(b,(.065,-.72+i*.27,0),(.27,.07,.24),'dark')
    box(b,(.065,-.98,-.02),(.24,.5,.27),'hull2'); box(b,(.065,-1.0,-.24),(.09,.17,.26),'rubber'); box(b,(.065,-.9,.16),(.12,.34,.07),'orange'); sweep(b,[(.065,-1.15,.1),(.24,-1,.14),(.24,-.6,.12),(.17,-.45,.08)],.022,'rubber'); b.obj('gun',.012,3,parent=p)
    sweep(r,[(math.cos(a)*1.12+.065,-.1+math.sin(a)*1.12,0) for a in np.linspace(0,TAU,90)],.016,'ice'); r.obj('gl',parent=p); pose(p,(-1.72,1.5,-.72),(.38,.35,-1.12)); light('POINT',(-1.6,1.2,.1),9,ICE,.25)
    light('SPOT',(-1.5,34,1.0),9000,(1,.24,.14),1.4,(.6,3,.2),.75); light('SPOT',(4.0,17,4.4),7000,(1,.66,.42),.5,(.8,5.7,.4),.8); light('AREA',(-4.2,2.5,1.6),620,(.42,.7,1),1.5,(.9,5.7,.3)); light('AREA',(3.6,2.2,-3),240,(1,.6,.42),1.2,(.9,5.6,.3)); light('AREA',(-1.4,-2.2,2.4),34,(.8,.9,1),1.2,(-1,1.1,-.4))
    sparks((2.7,6.4,2.2),(.2,-.8,-.9),110,.8,'warm',.006); camera((-.25,-2.7,-.28),(.22,6,.18),32,7.5,1.5,.05); haze((40,90,40),(0,25,0),.0055,.5)
# ---------- render
r=S.render; r.engine='CYCLES'; cy=S.cycles; cy.device='CPU'; cy.samples=spp; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.03; cy.max_bounces=6; cy.diffuse_bounces=3; cy.glossy_bounces=4; cy.transmission_bounces=6; cy.volume_bounces=0; cy.sample_clamp_indirect=4; cy.caustics_reflective=cy.caustics_refractive=False
cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'
r.resolution_x,r.resolution_y,r.resolution_percentage=1920,804,scale; r.threads_mode='FIXED'; r.threads=int(sys.argv[5]) if len(sys.argv)>5 else 4
S.view_settings.view_transform='Raw'; im=r.image_settings; im.file_format='OPEN_EXR'; im.color_depth='16'; r.filepath=out.replace('.png','.exr'); print('faces',sum(len(o.data.polygons) for o in S.objects if o.type=='MESH'),flush=True); bpy.ops.render.render(write_still=True)
# ---------- grade: bloom, anamorphic streaks, filmic curve, grain
from scipy.ndimage import gaussian_filter as G, gaussian_filter1d as G1
from PIL import Image
i=bpy.data.images.load(r.filepath); i.colorspace_settings.name='Non-Color'; w,h=i.size; a=np.empty(w*h*4,np.float32); i.pixels.foreach_get(a); a=a.reshape(h,w,4)[::-1,:,:3].astype(np.float64); a=np.nan_to_num(np.clip(a,0,200)); np.save(out.replace('.png','.npy'),a.astype(np.float32))
