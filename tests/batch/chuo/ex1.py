from lines import *
P,W_=pickle.load(open('lines.pkl','rb'))
c=rcost([P.l,W_.l]);c=np.where(c<0,c,c+np.where(RIV,3,0))
X_=[(23080,5175)]+[ll(*X[k]) for k in('調布','国立府中','八王子I')]+[(21560,5600)]+[ll(*X[k]) for k in('相模湖I','大月I')]+[(19650,5990),(19400,6200)]+[ll(*X[k]) for k in('勝沼I','甲府南','甲府昭和','韮崎I','須玉','小淵沢I','諏訪南')]+[(17330,8990),(17130,9030),(16960,9120),(16870,9280)]+[ll(*X[k]) for k in('伊北','伊那','駒ヶ根','松川','飯田','園原','中津川I','恵那I','土岐I','多治見I','小牧東')]+[(11010,7085)]
q=auto(c,X_,.12);I=dp(q,34.);l,R=curve(I,600.);g=hgt(l);print(len(l)*5,'折れ点',len(I),sorted(round(r) for r in R)[:20]);pickle.dump((I,l),open('ex1.pkl','wb'));print([tuple(int(v) for v in p) for p in I])
import ov as O;O.big=lambda:(np.where(NA,np.nan,h),0)
O.ov(17000,24500,4500,10000,'e.png',w=27,dpi=60,lines=[(l,'m-'),(P.l,'r-'),(W_.l,'r-')],pts={k:ll(*v) for k,v in X.items()});O.ov(10500,18500,6000,10500,'w.png',w=27,dpi=60,lines=[(l,'m-'),(P.l,'r-'),(W_.l,'r-')],pts={k:ll(*v) for k,v in X.items()})
