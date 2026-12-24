#!/usr/bin/env python3
"""Soundtrack for the gameplay video: original score (synthesised here) + the game's own sounds, timed from shots/film/ev_*.json. -> video/mix.wav"""
import json, os, subprocess, numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
R=48000; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT); rng=np.random.default_rng(7)
SHOTS=[('x_canopy',4.4),('x_lake',4.4),('x_tall',3.8),('creep',3),('giants',5.2),('horn',2.8),('x_falls',3.6),('dive',2.8),('arch',3.6),('x_storm',3.8),('stalk',3.4),('roar',2.8),('chase',4.6),('end',4.4)]
T={}; t=0
for n,d in SHOTS: T[n]=(t,t+d); t+=d
END=t; N=int((END+.05)*R); lp=lambda x,f,o=2: sosfilt(butter(o,f,'low',fs=R,output='sos'),x,axis=0); hp=lambda x,f,o=2: sosfilt(butter(o,f,'high',fs=R,output='sos'),x,axis=0)
f0=lambda m:440*2**((m-69)/12)
def env(n,a,r,s=1.): e=np.ones(n)*s; a=max(1,min(int(a*R),n)); r=max(1,min(int(r*R),n)); e[:a]*=np.sin(np.linspace(0,np.pi/2,a))**2; e[-r:]*=np.cos(np.linspace(0,np.pi/2,r))**2; return e
def add(buf,x,at,g=1.,pan=0.):
    i=int(at*R); x=np.asarray(x)
    if x.ndim==1: x=np.stack([x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)],1)*1.414
    if i<0: x=x[-i:]; i=0
    m=min(len(x),len(buf)-i)
    if m>0: buf[i:i+m]+=x[:m]*g
def strings(m,d,a=.5,r=.8,bright=9,vib=.004):
    n=int((d+r)*R); tt=np.arange(n)/R; out=np.zeros((n,2))
    for v in range(5):
        det=2**((v-2)*6.5/1200); ph=2*np.pi*np.cumsum(f0(m)*det*(1+vib*np.sin(2*np.pi*(4.7+v*.23)*tt+v)*np.clip(tt/.7,0,1)))/R+rng.random()*6; x=np.zeros(n)
        for h in range(1,26):
            if f0(m)*h>9000: break
            x+=np.sin(ph*h+h*v)*np.exp(-h/bright)/h**.55
        p=(v-2)/2.6; out[:,0]+=x*np.cos((p+1)*np.pi/4); out[:,1]+=x*np.sin((p+1)*np.pi/4)
    return out*env(n,a,r)[:,None]*.075
def brass(m,d,a=.12,r=.5):
    n=int((d+r)*R); tt=np.arange(n)/R; e=env(n,a,r); out=np.zeros(n)
    for v in (-4,3): 
        ph=2*np.pi*np.cumsum(f0(m)*2**(v/1200)*(1+.003*np.sin(2*np.pi*5*tt)*np.clip(tt-.4,0,1)))/R
        for h in range(1,18): out+=np.sin(ph*h)*np.exp(-h/(2.2+5.5*e))/h**.3*(e**(1+h*.09))
    return out*.10
def pluck(m,g=1.):   # short bowed ostinato note
    x=strings(m,.10,.012,.13,7,0); return x*1.6*g
def taiko(g=1.,lo=52,dur=1.3):
    n=int(dur*R); tt=np.arange(n)/R; f=lo*(1+1.5*np.exp(-tt*34)); x=np.sin(2*np.pi*np.cumsum(f)/R)*np.exp(-tt*4.6)+.35*np.sin(2*np.pi*np.cumsum(f*1.59)/R)*np.exp(-tt*9)
    k=lp(rng.standard_normal(n),1800)*np.exp(-tt*46)*1.3; return np.tanh((x+k)*1.3)*g*.62
mus=np.zeros((N,2)); A=lambda n:T[n][0]
def chord(ms,at,d,g=1.,**k):
    for m in ms: add(mus,strings(m,d,**k),at,g)
def sub(d=2.6,hi=74,lo=27,g=1.):   # deep falling impact
    n=int(d*R); tt=np.arange(n)/R; f=lo+(hi-lo)*np.exp(-tt*3.2); x=np.sin(2*np.pi*np.cumsum(f)/R)*np.exp(-tt*1.35); return np.tanh(x*1.8+.25*lp(rng.standard_normal(n),900)*np.exp(-tt*18))*g*.8
def growl(m,d,g=1.):   # low brass and basses leaning in together
    n=int((d+.9)*R); tt=np.arange(n)/R; e=np.clip(tt/(d*.8),0,1)**1.6*np.where(tt>d,np.exp(-(tt-d)*4.2),1); out=np.zeros((n,2))
    for v in range(6):
        ph=2*np.pi*np.cumsum(f0(m)*2**(((v-2.5)*7)/1200)*(1+.002*np.sin(2*np.pi*(3+v*.4)*tt)))/R+v; x=np.zeros(n)
        for h in range(1,30): x+=np.sin(ph*h)*np.exp(-h/(1.6+11*e))/h**.25
        p=(v-2.5)/3; out[:,0]+=x*np.cos((p+1)*np.pi/4); out[:,1]+=x*np.sin((p+1)*np.pi/4)
    return np.tanh(out*(e[:,None])*.34)*.42*g
def rise(d,g=1.):   # breath of air climbing into a cut
    n=int(d*R); tt=np.arange(n)/R; w=rng.standard_normal((n,2)); k=(tt/d)[:,None]; return (lp(w,700)*(1-k)+hp(lp(w,5200),900)*k)*k**2.6*g*.5
# opening: a world waking under you. three beats of weight, then the volcano opens the harmony
O=A('x_canopy'); add(mus,sub(3.2,82,26),O+.02,1.15); add(mus,growl(26,2.05),O,1.15); add(mus,growl(38,2.05),O,.7); chord([38,45,50],O,2.2,.8,a=.5,bright=5)
for i,(b,g) in enumerate([(.02,1.25),(.75,.55),(.95,.7),(1.15,.8),(1.35,.9),(1.55,1.),(1.7,1.),(1.85,1.1),(2.0,1.2)]): add(mus,taiko(g,46 if i==0 else 56,1.6 if i==0 else .8),O+b,.85,(-.3,.3)[i%2])
for i in range(17): add(mus,pluck([50,57,62,57][i%4]+(12 if i>8 else 0),.45+.045*i),O+.35+i*.105,.8,(-.4,.4)[i%2])
add(mus,rise(2.0),O+.15,.8)
H=O+2.15; add(mus,sub(3.4,96,29,1.1),H,1.2); add(mus,taiko(1.5,40,2.6),H,1.); add(mus,taiko(1.2,63,1.4),H+.01,.7,.3)
chord([34,46,53,58,62,65,70,74],H,2.6,1.15,a=.05,r=1.2,bright=12); add(mus,growl(34,1.5),H-.2,.85)
for m,b,d in [(65,0,.75),(70,.7,.75),(74,1.4,1.3)]: add(mus,brass(m-12,d,.05),H+b,1.0,-.15); add(mus,brass(m-24,d,.05),H+b,.75,.15); add(mus,strings(m+12,d,.06,.5,7),H+b,.42,.2)
# lake: the same theme, held and quiet, over giants
L=A('x_lake'); chord([29,41,48,53,57,60,67],L,2.5,.95,a=.35,bright=7); chord([31,43,50,58,62,65],L+2.4,2.2,.9,a=.5,bright=7); add(mus,sub(2.6,60,29,.6),L,.8)
for m,b,d in [(72,.3,1.1),(69,1.35,.9),(70,2.4,1.9)]: add(mus,brass(m-12,d,.22,.8),L+b,.5,.2); add(mus,strings(m+12,d,.35,.9,4,.006),L+b,.36,-.2)
# gorge: climbs with the camera, then lets go into the ferns
Y=A('x_tall'); chord([34,46,53,58,65],Y,1.9,.85,a=.2,bright=8); chord([36,48,55,60,64,67,72],Y+1.85,1.85,1.0,a=.2,r=.35,bright=11)
for i in range(18): add(mus,pluck([58,65,70,65][i%4]+(2 if i>8 else 0)+(12 if i>12 else 0),.5+.03*i),Y+.1+i*.2,.85,(-.4,.4)[i%2])
for i,b in enumerate((0,1.2,1.85,2.45,2.85,3.05,3.25,3.45)): add(mus,taiko([.8,.5,1.1,.6,.7,.8,.9,1.][i],48,1.),Y+b,.75)
for m,b,d in [(70,0,1.7),(72,1.85,.9),(76,2.75,.85)]: add(mus,brass(m-12,d,.1,.4),Y+b,.72)
chord([31,43,58,62,69],A('creep'),2.9,.6,a=.5,bright=5); add(mus,sub(2.2,58,29,.5),A('creep'),.6)
# giants: wide and warm, the theme
G=A('giants'); chord([34,46,53,58,65,70],G,2.6,.92,a=.25,bright=10); chord([29,41,53,60,65,69],G+2.6,2.6,.95,a=.25,bright=11)
for m,b,d in [(65,0,.8),(70,.85,1.05),(72,1.95,.6),(74,2.6,1.3),(72,3.95,1.1)]: add(mus,brass(m-12,d),G+b,.62,-.15); add(mus,strings(m+12,d,.12,.5,6),G+b,.34,.2)
add(mus,taiko(1.,44,2.2),G,.75); add(mus,taiko(.8,46,1.8),G+2.6,.6)
chord([36,48,55,60,64],A('horn'),2.8,.72,a=.35,bright=7); add(mus,taiko(.6,50),A('horn'),.5)
# water: softer, then submerged
W=A('x_falls'); chord([34,46,53,58,62,65],W,1.8,1.35,a=.15,bright=9); chord([29,41,53,57,60,69],W+1.75,1.9,1.5,a=.2,r=.25,bright=10); add(mus,taiko(1.1,46,1.8),W,1.); add(mus,taiko(1.,46,1.6),W+1.75,.95); add(mus,rise(1.5),W+2.15,.7)
for m,b,d in [(74,0,1.6),(77,1.75,1.7)]: add(mus,brass(m-12,d,.12,.4),W+b,1.05,-.1); add(mus,strings(m+12,d,.2,.4,6),W+b,.6,.2)
u=np.zeros((N,2)); 
for m in [31,43,55,62,65,72]: add(u,strings(m,2.7,.3,.5,5),A('dive'),.72)
mus+=lp(u,520,2)*1.5
# arch: full motion
B=.30; Q=A('arch')
chord([34,46,58,62,65],Q,1.8,.8,a=.08,bright=9); chord([36,48,60,64,67],Q+1.8,1.75,.9,a=.08,bright=11)
for i in range(12): r=[46,58,53,58][i%4]+(2 if i>=6 else 0); add(mus,pluck(r,1. if i%3==0 else .7),Q+i*B,.95,(-.3,.3)[i%2])
for i in (0,3,5,6,9,10,11): add(mus,taiko(.8 if i%3==0 else .5,54,.8),Q+i*B,.62)
for m,b,d in [(74,0,.85),(77,.9,.85),(79,1.8,.85),(82,2.7,.8)]: add(mus,brass(m-12,d),Q+b,.55,-.1)
# storm: the floor drops out
K=A('x_storm'); add(mus,sub(3.6,90,25,1.2),K+.02,1.2); add(mus,growl(26,.75),K,.9); add(mus,growl(27,1.7),K+.95,1.0); add(mus,growl(38,1.7),K+.95,.6); chord([26,38,45],K,3.6,.8,a=.3,bright=4); chord([62,63],K+.3,3.2,.26,a=1.2,bright=3)
for i,(b,g) in enumerate([(.02,1.4),(.95,1.5),(1.75,1.1),(2.7,1.2),(3.2,.6),(3.4,.7),(3.6,.8)]): add(mus,taiko(g,42,1.8),K+b,.9)
# stalk: almost nothing. roar: a hole, then the low hit
S=A('stalk'); chord([26,38],S,5.4,.85,a=.9,r=1.2,bright=3.2); add(mus,strings(63,3.1,1.6,.4,3,.01),S,.22,.4); add(mus,strings(62,3.1,1.6,.4,3,.01),S,.22,-.4)
for i in range(6): add(mus,taiko(.34+.05*i,42,1.),S+.25+i*.56,.55)
# chase: driving
C=A('chase'); b8=.2
chord([38,50,57,62],C,2.35,.75,a=.05,bright=10); chord([34,46,58,62,65],C+2.4,1.2,.85,a=.05,bright=11); chord([36,48,60,64,67],C+3.6,.95,.9,a=.05,r=.5,bright=12)
for i in range(23):
    k=i*b8; r=(38 if k<2.4 else 34 if k<3.6 else 36)+[12,12,24,12,19,12,24,19][i%8]; add(mus,pluck(r,1. if i%4==0 else .72),C+k,1.05,(-.35,.35)[i%2])
    if i%8 in (0,3,6): add(mus,taiko(1.,50,.9),C+k,.8)
    elif i%2==0: add(mus,taiko(.45,72,.4),C+k,.55,.3)
for m,b,d in [(62,0,1.1),(65,1.2,1.1),(70,2.4,1.1),(72,3.6,.9)]: add(mus,brass(m-12,d),C+b,.72); add(mus,brass(m-24,d),C+b,.55)
# last light: resolves
E=A('end'); chord([29,41,53,60,64,69],E,4.0,.85,a=.18,r=.5,bright=7); add(mus,taiko(1.,42,2.4),E,.7)
for m,b,d in [(69,.3,.9),(72,1.25,.9),(76,2.2,1.6)]: add(mus,strings(m+12 if m<76 else m,d,.2,.8,4,.006),E+b,.42,.15)
ir=rng.standard_normal((int(2.8*R),2))*np.exp(-np.arange(int(2.8*R))/R*2.3)[:,None]; ir=lp(hp(ir,180),5200); ir/=np.sqrt((ir**2).sum(0))
wet=np.stack([fftconvolve(mus[:,c],ir[:,c])[:N] for c in (0,1)],1); mus=mus+wet*.42; mus=hp(mus,28)
# ---- the game's sounds
bank=json.load(open('assets/audio/audio.json'))['banks']; cache={}
def snd(b,c=None):
    if b not in cache: cache[b]=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'assets/audio/{b}.m4a','-f','f32le','-ac','2','-ar',str(R),'-'],capture_output=True).stdout,np.float32).reshape(-1,2).astype(float)
    x=cache[b]
    if c is None: v=bank[b].get('cues',{}).get('loop',[.2,len(x)/R-.3]); return x[int(v[0]*R):int((v[0]+v[1])*R)]
    v=bank[b]['cues'][c]; y=x[int(v[0]*R):int((v[0]+v[1])*R)].copy(); k=min(240,len(y)//4); y[-k:]*=np.linspace(1,0,k)[:,None]; return y
fx=np.zeros((N,2)); amb=np.zeros((N,2))
def bed(b,shot,g,skip=0.,x=.12):
    a,e=T[shot]; y=snd(b); i=int(skip*R)%len(y); n=int((e-a+2*x)*R); y=np.tile(y,(2,1))[i:i+n]*env(n,2*x,2*x)[:,None]; add(amb,y,a-x if a>0 else 0,g/ (np.sqrt((y**2).mean())+1e-6)*.03)
for s,bs in {'x_canopy':[('b_wind_canopy',1.5),('b_dawn',.8)],'x_lake':[('b_lake',1.4),('b_dawn',.9)],'x_tall':[('b_fall_far',1.7),('b_wind_rock',.7)],'creep':[('b_forest_day',1.2),('b_swamp',.3)],'giants':[('b_open_day',.9),('b_wind_grass',.8)],'horn':[('b_open_day',.8),('b_wind_grass',.6)],'x_falls':[('b_fall_near',3.2),('b_river',1.2)],'dive':[('b_underwater',2.2)],'arch':[('b_wind_grass',1.1),('b_open_day',.5)],'x_storm':[('b_rain_ground',1.6),('b_wind_grass',1.1)],'stalk':[('b_rain_leaves',1.5),('b_wind_canopy',.4)],'roar':[('b_rain_leaves',1.5),('b_wind_canopy',.6)],'chase':[('b_wind_grass',1.0)],'end':[('b_open_night',.6),('b_wind_grass',.7),('b_lake',.4)]}.items():
    for i,(b,g) in enumerate(bs): bed(b,s,g,3.1*i+1)
def ev(s):
    p=f'shots/film/ev_{s}.json'; return json.load(open(p)) if os.path.exists(p) else []
surf={'dawn':'s_water','splash':'s_water','walk':'mud','creep':'leaves','giants':'grass','arch':'grass','chase':'grass','end':'grass','stalk':'mud','roar':'mud'}
hvy={'tyrant':('heavy',1.5),'longneck':('heavy',1.6),'threehorn':('mid',1.2),'duckbill':('mid',.7)}; cnt=0
for s,_ in SHOTS:
    a,e=T[s]
    for x in ev(s):
        tt,n,cr,sf,d,p=x[:6]; cnt+=1; at=a+tt
        if at>e-.03: continue
        if n=='player:step':
            w=surf.get(s,'grass'); y=snd('s_water',['small0','small1','small2'][cnt%3]) if w=='s_water' else snd('s_foot',f'{w}{cnt%4}'); add(fx,y,at,(1.5 if w=='s_water' else 3.4)*(1.35 if s in('arch','chase') else .75 if s=='creep' else 1),p*.3)
        elif n=='creature:step' and cr in hvy:
            k,g=hvy[cr]; at2=at; q=min(1,9/max(d,3)); add(fx,snd('s_beast',f'{k}{cnt%4}'),at2,g*q*(1.5 if cr=='tyrant' else 1.),p*.6)
V=lambda b,c,s,o,g,p=0.: add(fx,snd(b,c),T[s][0]+o,g,p)
V('v_tyrant','king1','x_canopy',.15,.75,-.55); V('v_longneck','call1','x_canopy',1.0,.85,.6); V('v_tyrant','call0','x_canopy',2.6,.40,.35); V('v_skywing','call1','x_canopy',2.0,.45,.4); V('v_skywing','call3','x_canopy',3.2,.35,-.4)
V('v_longneck','call2','x_lake',.2,1.8,.1); V('v_longneck','call0','x_lake',1.9,.9,-.5)
for o,c in ((.1,'wade0'),(1.0,'wade1'),(1.9,'wade2'),(2.8,'wade0'),(3.6,'wade1')): V('s_beast',c,'x_lake',o,1.7,(-.3,.3)[int(o*10)%2])
V('v_skywing','call0','x_tall',.5,.7,-.3); V('v_skywing','call2','x_tall',2.1,.5,.4); V('s_nature','rockfall1','x_tall',1.2,.5,.5)
V('s_water','big1','x_falls',.2,.8,.3)
V('s_thunder','near0','x_storm',.12,.75,.3); V('s_thunder','near2','x_storm',1.0,1.0,-.1); V('s_thunder','near1','x_storm',1.85,.6,.4); V('s_thunder','far0','x_storm',2.75,.9,-.3); V('v_tyrant','king1','x_storm',.68,3.0,0.); V('v_tyrant','roar2','x_storm',.75,1.7,.15)
V('s_nature','rustle0','creep',.3,1.2,-.3); V('s_nature','twig1','creep',1.7,1.4,.2); V('v_tyrant','call1','creep',.9,.10,-.4)
V('v_longneck','call0','giants',.25,1.5,-.2); V('v_duckbill','honk1','giants',2.7,.8,.3); V('v_duckbill','call1','giants',3.3,.5,.5)
V('v_threehorn','snort1','horn',.35,2.4,.1); V('v_threehorn','call1','horn',1.0,1.5,.1)
V('s_water','dive0','dive',-.12,1.9)
for o,c in ((.5,'bub0'),(1.3,'bub2'),(2.1,'bub3')): V('s_water',c,'dive',o,1.6,.2)
V('v_skywing','call0','arch',.5,.7,-.3); 
V('s_thunder','far1','stalk',.1,.9,.3); V('v_tyrant','sniff0','stalk',1.0,1.6,-.4); V('v_tyrant','idle1','stalk',1.9,1.5,-.3)
V('v_tyrant','king0','roar',.12,2.9,.05); V('v_tyrant','roar1','roar',.2,1.6,-.1); V('s_thunder','near1','roar',.62,.8,-.3)
V('v_tyrant','attack0','chase',2.55,2.6,.2); V('v_tyrant','threat1','chase',.4,1.5,.2)
V('v_longneck','call2','end',.5,.7,-.3)
# duck the music under the roar, sum, tame, normalise
g=np.ones(N)
for a,e,q in ((T['roar'][0]-.1,2.3,.42),(T['x_storm'][0]+.65,1.7,.62)): g[int(a*R):int((a+e)*R)]=q
g=lp(g[:,None],3)[:,0]; g[:R//2]=1
fxr=np.stack([fftconvolve(fx[:,c],ir[:,c])[:N] for c in (0,1)],1)
rms=lambda x:np.sqrt((x**2).mean()); mus*=.085/rms(mus); mix=mus*g[:,None]+amb*.85+fx*.62+fxr*.10
mix=hp(mix,26); mix*=.17/rms(mix); mix=np.tanh(mix); mix*=.92/abs(mix).max(); mix*=env(N,.03,.9)[:,None]
print('events',cnt,'len',round(N/R,2),'peak',abs(mix).max().round(3),{s:round(20*np.log10(rms(mix[int(a*R):int(b*R)])),1) for s,(a,b) in T.items()})
import wave; w=wave.open('video/mix2_raw.wav','wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(R); q=(np.clip(mix,-1,1)*8388607).astype('<i4'); w.writeframes(q.reshape(-1).view('u1').reshape(-1,4)[:,:3].tobytes()); w.close()
subprocess.run(['ffmpeg','-v','error','-y','-i','video/mix2_raw.wav','-af','volume=0dB','-ar','48000','video/mix2.wav'])
