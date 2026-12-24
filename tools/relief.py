"""Local relief pass over the baked world height (no full world bake).
height0.bin (the original bake, never written) -> height.bin
 1. waterfalls: a headland under the river's last reach, stepped headwall, open amphitheatre instead of a slot
 2. needle peaks lowered   3. ledges, bays and buttresses on steep rock
Water, rivers, sites, camps and the spawn keep their exact ground. Then rerun tools/water_bake.py fields.
usage: relief.py [preview]"""
import numpy as np, json, sys, os, time
from scipy import ndimage as nd
A='assets/world/'; W=json.load(open(A+'world.json')); lo,hi=W['heightMin'],W['heightMax']; N=4096; T0=time.time()
if not os.path.exists(A+'height0.bin'): open(A+'height0.bin','wb').write(open(A+'height.bin','rb').read())
raw0=np.fromfile(A+'height0.bin','<u2').reshape(N,N); h0=(raw0*((hi-lo)/65535)+lo).astype('f4'); h=h0.copy()
SITES=[(-439,-179,40),(3068,1275,45),(1598,528,40),(1692,-939,60),(-1192,1451,40),(-798,3323,40),(-2839,-2705,45),(1495,2777,60),(1393,491,60),(1258,680,45),(-902,1891,70),(944,-894,70),(987,-882,40),(1850,-626,50),(465,-736,50),(1924,2317,40),(2526,2532,40),(812,1906,40),(-501,102,250),(485,595,40),(1080,900,40),(1859,-575,40),(1247,-218,40),(-448,-151,60),(3085,1265,45),(1578,532,40),(1639,-941,40),(-1215,1427,40),(-792,3343,40),(-2860,-2698,40),(2350,-1350,560)]
rng=np.random.default_rng(11)
def noise(shape,cell,seed,oct=3):
    r=np.random.default_rng(seed); o=np.zeros(shape,'f4'); a=1.
    for k in range(oct):
        c=max(cell/2**k,2); g=r.random((int(shape[0]/c)+4,int(shape[1]/c)+4)).astype('f4'); y=np.arange(shape[0],dtype='f4')/c+1; x=np.arange(shape[1],dtype='f4')/c+1
        iy=y.astype(int); ix=x.astype(int); fy=(y-iy); fx=(x-ix); fy=(fy*fy*(3-2*fy))[:,None]; fx=(fx*fx*(3-2*fx))[None]
        def G(a_,b_): return g[np.ix_(a_,b_)]
        o+=a*((G(iy,ix)*(1-fx)+G(iy,ix+1)*fx)*(1-fy)+(G(iy+1,ix)*(1-fx)+G(iy+1,ix+1)*fx)*fy-.5); a*=.5
    return o
sm=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
# distance (m) to anything that must not move
wat=np.fromfile(A+'water.bin','<u2').reshape(2048,2048)>0; wd=nd.distance_transform_edt(~np.repeat(np.repeat(wat,2,0),2,1)).astype('f4')*2
site=np.full((N,N),1e9,'f4'); ax=(np.arange(N,dtype='f4')+.5)*2-4096
for x,z,r in SITES:
    i0,i1=[int(np.clip((x+4096+s*(r+80))/2,0,N)) for s in(-1,1)]; j0,j1=[int(np.clip((z+4096+s*(r+80))/2,0,N)) for s in(-1,1)]
    site[j0:j1,i0:i1]=np.minimum(site[j0:j1,i0:i1],np.hypot(ax[i0:i1][None]-x,ax[j0:j1][:,None]-z)-r)
print('fields',round(time.time()-T0,1))
def polydist(X,Z,P):
    """distance to a polyline and the level interpolated along it"""
    D=np.full(X.shape,1e9,'f4'); L=np.zeros(X.shape,'f4')
    for a,b in zip(P[:-1],P[1:]):
        dx,dz=b[0]-a[0],b[1]-a[1]; l2=dx*dx+dz*dz+1e-6; t=np.clip(((X-a[0])*dx+(Z-a[1])*dz)/l2,0,1); d=np.hypot(X-a[0]-dx*t,Z-a[1]-dz*t); m=d<D; D[m]=d[m]; L[m]=(a[2]+(b[2]-a[2])*t)[m]
    return D,L
# 2. needles first (falls are rebuilt afterwards): what a 90 m wide opening removes is compressed
s=h[::4,::4]; op=nd.zoom(nd.gaussian_filter(nd.grey_opening(s,footprint=np.hypot(*np.mgrid[-6:7,-6:7])<6.3),1.5),4,order=1)[:N,:N]; ex=np.maximum(h-op-22,0); vol=np.hypot(ax[None]-2350,ax[:,None]+1350)
k=sm(8,40,wd)*sm(0,50,site)*sm(150,260,h)*sm(600,900,vol); h-=(ex-34*(1-np.exp(-ex/34)))*k; print('needles lowered by up to',float((h0-h).max()))
# 3. ledges on steep rock
hs=nd.gaussian_filter(h,4); gy,gx=np.gradient(hs,2.); sl=np.hypot(gx,gy); rock=sm(.62,1.15,sl)*sm(10,34,wd)*sm(0,45,site)*sm(400,620,vol)
mesa=np.zeros((N,N),'f4')
for x,z,r in W['mesas']: mesa=np.maximum(mesa,1-sm(r*1.1,r*1.5,np.hypot(ax[None]-x,ax[:,None]-z)))
n1=noise((N,N),110,1,3); n2=noise((N,N),30,2,3); n3=noise((N,N),260,3,2)
def terr(h,P,phase,flat,a):
    f=(h+phase)/P; b=np.floor(f); f=f-b; g=np.where(f<flat,f*.22,flat*.22+(1-flat*.22)*sm(0,1,(f-flat)/(1-flat))*.55+(1-flat*.22)*((f-flat)/(1-flat))*.45); return P*(g-f)*a
patch=.35+.65*sm(-.22,.18,n2)
h+=rock*(n1*26+n2*9)*sm(.8,1.6,sl)                                      # buttresses and bays
h+=rock*(terr(h,46*(1-mesa)+30*mesa,n1*70*(1-mesa*.75)+n3*60*(1-mesa),.42,.95*patch)); h+=rock*terr(h,15*(1-mesa)+9*mesa,n1*24*(1-mesa*.7),.36,.6*(1.1-patch*.6))
# talus: the foot of a cliff fans out
foot=nd.gaussian_filter(nd.maximum_filter(rock[::4,::4]*np.minimum(sl[::4,::4],2),7),2); foot=nd.zoom(foot,4,order=1)[:N,:N]*(1-rock)*sm(12,40,wd)*sm(0,45,site)*sm(.12,.4,sl); h+=foot*(4+n2*10)
print('ledges',round(time.time()-T0,1))
# 1. waterfalls
R=[np.array(r,float) for r in W['rivers']]
for w in W['waterfalls']:
    H=w['top']-w['bottom']
    if H<40: continue
    if min(np.hypot(w['x']-x,w['z']-z)-r for x,z,r in SITES)<30: print('skip (site)',w['x'],w['z']); continue
    best=min(((np.hypot(r[:,0]-w['x'],r[:,1]-w['z']).min(),k) for k,r in enumerate(R))); r=R[best[1]]; i=int(np.hypot(r[:,0]-w['x'],r[:,1]-w['z']).argmin())
    while i+1<len(r) and r[i,2]-r[i+1,2]<9: i+=1
    if i+1>=len(r): print('no lip',w); continue
    ext=int(min(H*.75+90,420)/2); ci,cj=int((w['x']+4096)/2),int((w['z']+4096)/2); I0,I1,J0,J1=max(0,ci-ext),min(N,ci+ext),max(0,cj-ext),min(N,cj+ext); X,Z=np.meshgrid(ax[I0:I1],ax[J0:J1]); c=h[J0:J1,I0:I1]; o=h0[J0:J1,I0:I1]
    # how far up the river stands on a causeway
    u=i
    while u>0 and i-u<40:
        t=r[min(u+1,len(r)-1),:2]-r[u-1,:2]; t/=np.hypot(*t)+1e-6; q=[r[u,:2]+np.array([-t[1],t[0]])*s for s in(-34,-24,24,34)]; g=np.mean([h0[int((p[1]+4096)/2)%N,int((p[0]+4096)/2)%N] for p in q])
        if g>r[u,2]-7 and i-u>3: break
        u-=1
    up=r[max(0,u-1):i+1].copy(); dn=r[i+1:min(len(r),i+1+int(max(H*.45,60)/8))].copy(); d=np.array(w['dir']); d/=np.hypot(*d); up=np.vstack([up,[*(up[-1,:2]+d*1.),*up[-1,2:]]]); 
    sd=int(abs(w['x']*7+w['z']))%9999; e1=noise(X.shape,34,sd,3); e2=noise(X.shape,11,sd+1,2); e3=noise(X.shape,90,sd+2,2); Du,Lu=polydist(X,Z,up[:,:3]); Dd,Ld=polydist(X,Z,dn[:,:3])
    al=(X-up[-1,0])*d[0]+(Z-up[-1,1])*d[1]; la=np.abs(-(X-up[-1,0])*d[1]+(Z-up[-1,1])*d[0]); hw=up[-1,3]/2+1.6; w0=np.clip(H*.07,9,30)*(1+e1*1.3); own=sm(hw,hw+3,Du)   # keep the bed itself
    # headland: banks, a rounded shoulder, then broken cliffs with ledges
    a_=np.maximum(Du-w0,0); drop=np.where(a_<14,a_*a_/28*1.5,10.5+(a_-14)*(2.15+e3*1.3)); drop=drop*(1+e1*.35); drop=np.maximum(drop+terr(drop,26+H*.05,e1*22,.45,.95),0); crown=Lu+1.4+np.clip(Du-hw,0,14)*.12+e2*2.2; head=crown-drop
    # keep other water where it is
    prot=sm(6,40,np.where((Du<26)|(Dd<40),1e9,wd[J0:J1,I0:I1]))*sm(0,40,site[J0:J1,I0:I1]); n=np.maximum(c,c+(head-c)*prot*own)
    # headwall: steps down from the lip over a few metres; the bowl opens in front of it
    A_=np.clip(H*.03,4,13)*(1+e1*1.1)+la*.10; front=al-(e1*7+e2*3)*sm(4,14,la); f=np.clip(front/np.maximum(A_,2.),0,1); st=np.floor(f*3+e2*.5)/3; f=np.clip(f*.45+np.clip(st+sm(.55,1,(f*3)%1)/3,0,1)*.55,0,1)
    r0=np.clip(H*.028,6,13)*(1+e1*.9); b_=np.maximum(Dd-r0,0); rise=b_*(.75+e3*.5)+np.maximum(b_-r0*1.6,0)*(1.5+e1*1.2); rise=np.maximum(rise+terr(rise,22+H*.03,e1*20,.42,.9),0); bowl=Ld+.9+e2*1.6*sm(0,8,b_)+rise
    wall=n+(np.minimum(n,bowl)-n)*f; m=np.where(al>0,wall,n); bed=sm(3.0,6.5,Dd-dn[:,3].mean()/2); m=np.where(al>1,np.where(Dd<r0,np.minimum(o,m)*(1-bed)+np.minimum(m,Ld+1.2+e2)*bed,m),m)
    m=np.where(Du<hw,o,m); edge=np.minimum(np.minimum(X-X.min(),X.max()-X),np.minimum(Z-Z.min(),Z.max()-Z)); kk=sm(0,60,edge)*sm(0,30,site[J0:J1,I0:I1]); h[J0:J1,I0:I1]=c+(m-c)*kk
    print('fall',w['x'],w['z'],'H',round(H),'causeway',round((i-u)*8),'m  max raise',round(float((m-o).max())),'cut',round(float((o-m).max())))
# restore protected ground exactly: every river bed and lake
keep=sm(1.,6.,wd); fz=np.zeros((N,N),bool)
for w in W['waterfalls']: fz|=(np.hypot(ax[None]-w['x'],ax[:,None]-w['z'])<max(60,(w['top']-w['bottom'])*.5))
keep=np.where(fz,1,keep); h=h0+(h-h0)*keep; h=np.clip(h,lo,hi)
def shade(c):
    gy,gx=np.gradient(c,2.); n=np.sqrt(gx*gx+gy*gy+1); a=np.clip((gx*.5+gy*.5+.7)/n,0,1)*.8+.1; t=(c-c.min())/(np.ptp(c)+1); return (np.stack([a*(.6+.4*t),a*.8,a*(1-.3*t)],2)*255).clip(0,255).astype('u1')
from PIL import Image
im=Image.new('RGB',(1600,1600))
for k,(x,z,r) in enumerate([(-268,-3563,500),(-600,-3000,2200),(2605,1123,500),(2900,1100,2200)]):
    i,j,n=int((x+4096)/2),int((z+4096)/2),r//2; im.paste(Image.fromarray(shade(h[max(0,j-n):j+n,max(0,i-n):i+n])).resize((800,800)),((k%2)*800,(k//2)*800))
im.save('shots/water/_hs1.jpg')
d=np.abs(h-h0); print('changed >1 m:',round(float((d>1).mean()*100),2),'% of the map; under water max',float(d[(wd<.5)&~fz].max()),'spawn max',float(d[int((78+4096)/2)-90:int((78+4096)/2)+90,int((-468+4096)/2)-90:int((-468+4096)/2)+90].max()))
if 'preview' not in sys.argv: np.rint((h-lo)/(hi-lo)*65535).astype('<u2').tofile(A+'height.bin')
print('done',round(time.time()-T0,1))
