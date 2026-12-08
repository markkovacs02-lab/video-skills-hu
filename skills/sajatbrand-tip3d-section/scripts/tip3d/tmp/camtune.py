import numpy as np, math, sys
def pos(tgt,d,yaw,pitch):
    y,p=math.radians(yaw),math.radians(pitch); T=np.array(tgt,float)
    return T+d*np.array([math.sin(y)*math.cos(p),-math.cos(y)*math.cos(p),math.sin(p)])
def proj(P,tgt,d,yaw,pitch,lens=50):
    C=pos(tgt,d,yaw,pitch); f=np.array(tgt)-C; f/=np.linalg.norm(f); r=np.cross(f,[0,0,1]); r/=np.linalg.norm(r); u=np.cross(r,f)
    v=np.array(P)-C; x,y,z=v@r,v@u,v@f; k=lens/36*1080
    return round(540+k*x/z), round(960-k*y/z)
PTS=dict(shaft_r=(1.67,0,0.05),shaft_rb=(1.63,0,-1.1),slope=(-2.0,0,1.4),wallbase=(0,0,-1.0),pkg=(-0.65,0,-0.12),excr=(1.45+0.8,3.6-0.5,0.4),bedL=(-1.1,0,-1.0))
for line in sys.stdin:
    if not line.strip(): continue
    name,tgt,d,yaw,pitch=eval(line)
    print(name, {k:proj(v,tgt,d,yaw,pitch) for k,v in PTS.items()})
