# 市街地の地面を舗装の色に（通りのそばの草の色だけ変える）。形と当たり判定はそのまま
import sys,os,pickle,re,collections;sys.path[:0]=['/home/claude/yk','/home/claude/models']
import numpy as np,geo,shore
from scipy.spatial import cKDTree
O=sys.argv[1].rstrip('/')+'/';shore.OUT=O
BIG={'新宿','大宮','大宮新幹線','宇都宮','新横浜','新大阪','東京新幹線','名古屋新幹線','京都新幹線','東京','横浜','名古屋','大阪','京都'};MID={'八王子','高崎','高崎新幹線','小山','小山新幹線','宇都宮新幹線','長野新幹線','熊谷','上田新幹線','甲府','上諏訪','塩尻','松本','長野','中津川','多治見','静岡新幹線','小田原新幹線','大船','横須賀','静岡','浜松','小田原','岐阜','豊橋','沼津','逗子','鎌倉','伊東','熱海'}
ST=pickle.load(open('/home/claude/town/st.pkl','rb'));P=np.concatenate([p for _,p in ST]);W=np.concatenate([np.full(len(p),1. if n in BIG else .55 if n in MID else 0.) for n,p in ST]);K=cKDTree(P);n=0
for X,Y in shore.tiles:
    c=np.array([(X-2)*1000+500.,(Y-3)*1000+500.])
    if not len(K.query_ball_point(c,740)): continue
    for q in shore.ref(X,Y):
        T,C=shore.load(q);C=(C[:,0] if C.ndim==3 else C)[:,:3].astype(float);m=T.mean(1)[:,[0,2]]+c;d,i=K.query(m);g=(C[:,1]>C[:,0]+3)&(C[:,1]>C[:,2]+6)&(d<27)&(W[i]>0)&(T.max(1)[:,1]>1.2)
        nn=np.cross(T[:,2]-T[:,0],T[:,1]-T[:,0]);g&=np.abs(nn[:,1])/(np.linalg.norm(nn,axis=1)+1e-9)>.93
        if not g.any(): continue
        w=(W[i]*np.clip((30-d)/9,.35,1))[g,None];r=np.random.default_rng(X*99+Y).uniform(.97,1.03,(int(g.sum()),1));C[g]=np.clip((C[g]*(1-w)+np.array((158,155,144.))*w)*r,0,255);os.makedirs(os.path.dirname(O+q),exist_ok=True)
        geo.write_mesh(np.asarray(T,float),C.round().astype(np.uint8),O+q);n+=int(g.sum())
print('舗装の色',n)
