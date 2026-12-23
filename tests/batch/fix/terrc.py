import numpy as np
def fam(C,v): v=np.array(v,float);k=C.sum(1)/v.sum();return (k>.93)&(k<1.07)&(np.abs(C-v*k[:,None]).max(1)<=2.6)
def terr(C): return (np.abs(C-[113,105,93]).max(1)<=9)|fam(C,(84,122,134))|fam(C,(190,204,206))|fam(C,(172,168,154))|((C[:,1]>C[:,0]+5)&(C[:,1]>C[:,2]+8))|((C[:,0]>C[:,2]+20))|(np.abs(C-[116,118,102]).max(1)<=9)
