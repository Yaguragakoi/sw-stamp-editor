#include <stdlib.h>
#include <math.h>
typedef struct{double k;int i;}N;
static N*hp;static int hn;
static void push(double k,int i){int c=hn++;while(c&&hp[(c-1)/2].k>k){hp[c]=hp[(c-1)/2];c=(c-1)/2;}hp[c].k=k;hp[c].i=i;}
static N pop(){N r=hp[0],l=hp[--hn];int c=0;for(;;){int a=2*c+1;if(a>=hn)break;if(a+1<hn&&hp[a+1].k<hp[a].k)a++;if(hp[a].k>=l.k)break;hp[c]=hp[a];c=a;}hp[c]=l;return r;}
/* c:費用(負は通れない) h:高さ。勾配がきついほど高い */
int gd(const float*c,const float*h,int nz,int nx,int s,const int*T,int nt,double g0,double*D,int*P){
 int n=nz*nx;hp=malloc(sizeof(N)*(size_t)n*8);hn=0;for(int i=0;i<n;i++){D[i]=1e300;P[i]=-1;}
 static const int dx[16]={1,1,0,-1,-1,-1,0,1,2,1,-1,-2,-2,-1,1,2},dz[16]={0,1,1,1,0,-1,-1,-1,1,2,2,1,-1,-2,-2,-1};
 char*g=calloc(n,1);for(int i=0;i<nt;i++)g[T[i]]=1;D[s]=0;push(0,s);int e=-1;
 while(hn){N q=pop();if(q.k>D[q.i])continue;if(g[q.i]){e=q.i;break;}int z=q.i/nx,x=q.i%nx;
  for(int k=0;k<16;k++){int X=x+dx[k],Z=z+dz[k];if(X<0||Z<0||X>=nx||Z>=nz)continue;int j=Z*nx+X;if(c[j]<0)continue;
   double L=sqrt(dx[k]*dx[k]+dz[k]*dz[k]),m=c[q.i]<0?3:c[q.i];double cc=(m+c[j])*.5;
   if(k>7){int a=z*nx+x;int m1=(z+dz[k]/2)*nx+x+dx[k]/2;if(c[m1]<0)continue;cc=(m+c[j]+c[m1])/3;}
   double gr=fabs(h[j]-h[q.i])/(L*10)/g0;double w=L*cc*(1+gr*gr*gr*2.5);
   if(q.k+w<D[j]){D[j]=q.k+w;P[j]=q.i;push(D[j],j);}}}
 free(hp);free(g);return e;}
