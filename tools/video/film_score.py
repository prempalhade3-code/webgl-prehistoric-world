#!/usr/bin/env python3
"""Soundtrack for the gameplay video: original score (synthesised here) + the game's own sounds, timed from shots/film/ev_*.json. -> video/mix.wav"""
import json, os, subprocess, numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
R=48000; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT); rng=np.random.default_rng(7)
SHOTS=[('dawn',3.8),('walk',4.4),('creep',3),('giants',5.2),('horn',2.8),('splash',2.8),('dive',2.8),('arch',3.6),('stalk',3.4),('roar',2.8),('chase',4.6),('end',4.4)]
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
# dawn - walk - creep: open, quiet
chord([38,50,57,64,69],0,3.9,.62,a=1.4,bright=5); chord([34,46,53,62,65],A('walk'),4.4,.66,a=.9,bright=6); chord([31,43,58,62,69],A('creep'),2.9,.6,a=.7,bright=5)
for i,(m,b) in enumerate([(62,0),(65,.8),(69,1.6),(67,2.7),(65,3.4)]): add(mus,strings(m+12,.7,.16,.7,3.2,.006),A('walk')+.35+b,.36,.25)
# giants: wide and warm, the theme
G=A('giants'); chord([34,46,53,58,65,70],G,2.6,.92,a=.25,bright=10); chord([29,41,53,60,65,69],G+2.6,2.6,.95,a=.25,bright=11)
for m,b,d in [(65,0,.8),(70,.85,1.05),(72,1.95,.6),(74,2.6,1.3),(72,3.95,1.1)]: add(mus,brass(m-12,d),G+b,.62,-.15); add(mus,strings(m+12,d,.12,.5,6),G+b,.34,.2)
add(mus,taiko(1.,44,2.2),G,.75); add(mus,taiko(.8,46,1.8),G+2.6,.6)
chord([36,48,55,60,64],A('horn'),2.8,.72,a=.35,bright=7); add(mus,taiko(.6,50),A('horn'),.5)
# water: softer, then submerged
chord([31,46,53,58,69],A('splash'),2.8,.62,a=.5,bright=6)
u=np.zeros((N,2)); 
for m in [31,43,55,62,65,72]: add(u,strings(m,2.7,.3,.5,5),A('dive'),.72)
mus+=lp(u,520,2)*1.5
# arch: full motion
B=.30; Q=A('arch')
chord([34,46,58,62,65],Q,1.8,.8,a=.08,bright=9); chord([36,48,60,64,67],Q+1.8,1.75,.9,a=.08,bright=11)
for i in range(12): r=[46,58,53,58][i%4]+(2 if i>=6 else 0); add(mus,pluck(r,1. if i%3==0 else .7),Q+i*B,.95,(-.3,.3)[i%2])
for i in (0,3,5,6,9,10,11): add(mus,taiko(.8 if i%3==0 else .5,54,.8),Q+i*B,.62)
for m,b,d in [(74,0,.85),(77,.9,.85),(79,1.8,.85),(82,2.7,.8)]: add(mus,brass(m-12,d),Q+b,.55,-.1)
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
for s,bs in {'dawn':[('b_dawn',1.),('b_lake',.8)],'walk':[('b_forest_day',1.3),('b_wind_canopy',.4)],'creep':[('b_forest_day',1.2),('b_swamp',.3)],'giants':[('b_open_day',.9),('b_wind_grass',.8)],'horn':[('b_open_day',.8),('b_wind_grass',.6)],'splash':[('b_river',1.5),('b_forest_day',.5)],'dive':[('b_underwater',2.2)],'arch':[('b_wind_grass',1.1),('b_open_day',.5)],'stalk':[('b_rain_leaves',1.5),('b_wind_canopy',.4)],'roar':[('b_rain_leaves',1.5),('b_wind_canopy',.6)],'chase':[('b_wind_grass',1.0)],'end':[('b_open_night',.6),('b_wind_grass',.7),('b_lake',.4)]}.items():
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
V('v_skywing','call1','dawn',.7,.35,.5); V('v_skywing','call3','dawn',2.3,.22,-.5)
V('s_nature','rustle0','creep',.3,1.2,-.3); V('s_nature','twig1','creep',1.7,1.4,.2); V('v_tyrant','call1','creep',.9,.10,-.4)
V('v_longneck','call0','giants',.25,1.5,-.2); V('v_duckbill','honk1','giants',2.7,.8,.3); V('v_duckbill','call1','giants',3.3,.5,.5)
V('v_threehorn','snort1','horn',.35,2.4,.1); V('v_threehorn','call1','horn',1.0,1.5,.1)
for o,c in ((.2,'swim0'),(1.1,'swim2'),(2.0,'swim3')): V('s_water',c,'splash',o,2.2)
V('s_water','med1','splash',.6,1.5,-.2)
V('s_water','dive0','dive',-.12,1.9)
for o,c in ((.5,'bub0'),(1.3,'bub2'),(2.1,'bub3')): V('s_water',c,'dive',o,1.6,.2)
V('v_skywing','call0','arch',.5,.7,-.3); 
V('s_thunder','far1','stalk',.1,.9,.3); V('v_tyrant','sniff0','stalk',1.0,1.6,-.4); V('v_tyrant','idle1','stalk',1.9,1.5,-.3)
V('v_tyrant','king0','roar',.12,2.9,.05); V('v_tyrant','roar1','roar',.2,1.6,-.1); V('s_thunder','near1','roar',.62,.8,-.3)
V('v_tyrant','attack0','chase',2.55,2.6,.2); V('v_tyrant','threat1','chase',.4,1.5,.2)
V('v_longneck','call2','end',.5,.7,-.3)
# duck the music under the roar, sum, tame, normalise
g=np.ones(N); a=T['roar'][0]; i0,i1=int((a-.1)*R),int((a+2.2)*R); g[i0:i1]=.42; g=lp(g[:,None],3)[:,0]; g[:R//2]=1
fxr=np.stack([fftconvolve(fx[:,c],ir[:,c])[:N] for c in (0,1)],1)
rms=lambda x:np.sqrt((x**2).mean()); mus*=.085/rms(mus); mix=mus*g[:,None]+amb*.85+fx*.62+fxr*.10
mix=hp(mix,26); mix*=.17/rms(mix); mix=np.tanh(mix); mix*=.92/abs(mix).max(); mix*=env(N,.03,.9)[:,None]
print('events',cnt,'len',round(N/R,2),'peak',abs(mix).max().round(3),{s:round(20*np.log10(rms(mix[int(a*R):int(b*R)])),1) for s,(a,b) in T.items()})
import wave; w=wave.open('video/mix_raw.wav','wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(R); q=(np.clip(mix,-1,1)*8388607).astype('<i4'); w.writeframes(q.reshape(-1).view('u1').reshape(-1,4)[:,:3].tobytes()); w.close()
subprocess.run(['ffmpeg','-v','error','-y','-i','video/mix_raw.wav','-af','loudnorm=I=-14:TP=-1.2:LRA=9','-ar','48000','video/mix.wav'])
