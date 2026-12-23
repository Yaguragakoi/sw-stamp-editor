#include <math.h>
#include <stdlib.h>
#include <string.h>
// 上から見た高さと色。H は -1e9 で初期化
void rast(const float*T,const unsigned char*C,const unsigned char*K,int n,double x0,double z0,double px,int W,int Hh,float*H,unsigned char*I,unsigned char*KI){
 for(int i=0;i<n;i++){const float*t=T+9*i;double ax=(t[0]-x0)/px,az=(t[2]-z0)/px,bx=(t[3]-x0)/px,bz=(t[5]-z0)/px,cx=(t[6]-x0)/px,cz=(t[8]-z0)/px;
  double D=(bz-cz)*(ax-cx)+(cx-bx)*(az-cz);if(fabs(D)<1e-12)continue;
  int i0=(int)ceil(fmin(ax,fmin(bx,cx))-.5),i1=(int)floor(fmax(ax,fmax(bx,cx))-.5),j0=(int)ceil(fmin(az,fmin(bz,cz))-.5),j1=(int)floor(fmax(az,fmax(bz,cz))-.5);
  if(i0<0)i0=0;if(j0<0)j0=0;if(i1>=W)i1=W-1;if(j1>=Hh)j1=Hh-1;
  double nx=(t[4]-t[1])*(double)(t[8]-t[2])-(t[5]-t[2])*(double)(t[7]-t[1]),ny=(t[5]-t[2])*(double)(t[6]-t[0])-(t[3]-t[0])*(double)(t[8]-t[2]),nz=(t[3]-t[0])*(double)(t[7]-t[1])-(t[4]-t[1])*(double)(t[6]-t[0]);double L=sqrt(nx*nx+ny*ny+nz*nz)+1e-12;if(ny<0){nx=-nx;ny=-ny;nz=-nz;}
  double sh=.62+.45*fmax(0,(nx*-.45+ny*.75+nz*.48)/L);
  for(int j=j0;j<=j1;j++)for(int k=i0;k<=i1;k++){double x=k+.5,z=j+.5;double u=((bz-cz)*(x-cx)+(cx-bx)*(z-cz))/D,v=((cz-az)*(x-cx)+(ax-cx)*(z-cz))/D,w=1-u-v;if(u<-1e-7||v<-1e-7||w<-1e-7)continue;float y=u*t[1]+v*t[4]+w*t[7];long q=(long)j*W+k;if(y>H[q]){H[q]=y;for(int c=0;c<3;c++){double q_=C[3*i+c]*sh;I[3*q+c]=q_>255?255:q_;}if(KI)KI[q]=K[i];}}}
}
typedef struct{int nx,nz;double x0,z0,s;int*st,*id;const float*T;int n;}G;
void* mk(const float*T,int n,double x0,double z0,double x1,double z1,double s){G*g=malloc(sizeof(G));g->T=T;g->n=n;g->x0=x0;g->z0=z0;g->s=s;g->nx=(int)ceil((x1-x0)/s)+1;g->nz=(int)ceil((z1-z0)/s)+1;long M=(long)g->nx*g->nz;g->st=calloc(M+2,4);
 for(int p=0;p<2;p++){for(int i=0;i<n;i++){const float*t=T+9*i;int a=(int)floor((fmin(t[0],fmin(t[3],t[6]))-x0)/s-1e-6),b=(int)floor((fmax(t[0],fmax(t[3],t[6]))-x0)/s+1e-6),c=(int)floor((fmin(t[2],fmin(t[5],t[8]))-z0)/s-1e-6),d=(int)floor((fmax(t[2],fmax(t[5],t[8]))-z0)/s+1e-6);if(a<0)a=0;if(c<0)c=0;if(b>=g->nx)b=g->nx-1;if(d>=g->nz)d=g->nz-1;
   for(int j=c;j<=d;j++)for(int k=a;k<=b;k++){long q=(long)j*g->nx+k;if(!p)g->st[q+2]++;else g->id[g->st[q+1]++]=i;}}
  if(!p){for(long q=1;q<M+2;q++)g->st[q]+=g->st[q-1];g->id=malloc(4*(long)(g->st[M+1]+1));}}
 return g;}
void fr(G*g){free(g->st);free(g->id);free(g);}
static double top(G*g,double x,double z,double ymax){int k=(int)floor((x-g->x0)/g->s),j=(int)floor((z-g->z0)/g->s);if(k<0||j<0||k>=g->nx||j>=g->nz)return -1e9;long q=(long)j*g->nx+k;double b=-1e9;for(int e=g->st[q];e<g->st[q+1];e++){const float*t=g->T+9*g->id[e];double D=(t[5]-t[8])*(double)(t[0]-t[6])+(t[6]-t[3])*(double)(t[2]-t[8]);if(fabs(D)<1e-9)continue;double u=((t[5]-t[8])*(x-t[6])+(t[6]-t[3])*(z-t[8]))/D,v=((t[8]-t[2])*(x-t[6])+(t[0]-t[6])*(z-t[8]))/D;if(u<-1e-6||v<-1e-6||u+v>1+1e-6)continue;double y=u*t[1]+v*t[4]+(1-u-v)*t[7];if(y>b&&y<=ymax)b=y;}return b;}
void tops(G*g,const double*P,int n,double*o){for(int i=0;i<n;i++)o[i]=top(g,P[3*i],P[3*i+1],P[3*i+2]);}
static int seg(G*g,const double*a,const double*b){double mx=fmin(a[0],b[0]),Mx=fmax(a[0],b[0]),mz=fmin(a[2],b[2]),Mz=fmax(a[2],b[2]);int k0=(int)floor((mx-g->x0)/g->s),k1=(int)floor((Mx-g->x0)/g->s),j0=(int)floor((mz-g->z0)/g->s),j1=(int)floor((Mz-g->z0)/g->s);double d[3]={b[0]-a[0],b[1]-a[1],b[2]-a[2]};
 for(int j=j0;j<=j1;j++)for(int k=k0;k<=k1;k++){if(k<0||j<0||k>=g->nx||j>=g->nz)continue;long q=(long)j*g->nx+k;for(int e=g->st[q];e<g->st[q+1];e++){const float*t=g->T+9*g->id[e];double e1[3]={t[3]-t[0],t[4]-t[1],t[5]-t[2]},e2[3]={t[6]-t[0],t[7]-t[1],t[8]-t[2]};double p[3]={d[1]*e2[2]-d[2]*e2[1],d[2]*e2[0]-d[0]*e2[2],d[0]*e2[1]-d[1]*e2[0]};double D=e1[0]*p[0]+e1[1]*p[1]+e1[2]*p[2];if(fabs(D)<1e-10)continue;double s[3]={a[0]-t[0],a[1]-t[1],a[2]-t[2]};double u=(s[0]*p[0]+s[1]*p[1]+s[2]*p[2])/D;if(u<-1e-4||u>1+1e-4)continue;double r[3]={s[1]*e1[2]-s[2]*e1[1],s[2]*e1[0]-s[0]*e1[2],s[0]*e1[1]-s[1]*e1[0]};double v=(d[0]*r[0]+d[1]*r[1]+d[2]*r[2])/D;if(v<-1e-4||u+v>1+1e-4)continue;double w=(e2[0]*r[0]+e2[1]*r[1]+e2[2]*r[2])/D;if(w>=0&&w<=1)return 1;}}return 0;}
void segs(G*g,const double*P,int n,int*o){for(int i=0;i<n;i++)o[i]=seg(g,P+6*i,P+6*i+3);}
