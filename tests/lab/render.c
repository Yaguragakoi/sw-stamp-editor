// 三角形スープを斜めから描く。使い方：render in.bin out.ppm W H fov  cx cy cz  tx ty tz
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef float f;
int main(int c,char**v){FILE*F=fopen(v[1],"rb");unsigned n,z;fread(&n,4,1,F);fread(&z,4,1,F);f*P=malloc(n*36);unsigned char*C=malloc(n*9);fread(P,36,n,F);fread(C,9,n,F);fclose(F);
int W=atoi(v[3]),H=atoi(v[4]);f fov=atof(v[5])*M_PI/180,e[3],t[3];for(int i=0;i<3;i++){e[i]=atof(v[6+i]);t[i]=atof(v[9+i]);}
int S=2;W*=S;H*=S;f d[3]={t[0]-e[0],t[1]-e[1],t[2]-e[2]};f l=sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]);for(int i=0;i<3;i++)d[i]/=l;
/* 左手系：右 = up x d */ f r[3]={d[2],0,-d[0]};l=hypotf(r[0],r[2]);r[0]/=l;r[2]/=l;f u[3]={d[1]*r[2]-d[2]*r[1],d[2]*r[0]-d[0]*r[2],d[0]*r[1]-d[1]*r[0]};
f k=H/2/tanf(fov/2);f*Z=malloc(4*W*H);unsigned char*I=malloc(3*W*H);for(int i=0;i<W*H;i++){Z[i]=1e9;f g=(f)(i/W)/H;I[i*3]=170+30*g;I[i*3+1]=195+25*g;I[i*3+2]=220+15*g;}
f L[3]={.45,.75,-.48};
for(unsigned q=0;q<n+2;q++){f T[9];unsigned char col[3];if(q<n){memcpy(T,P+q*9,36);memcpy(col,C+q*9,3);if(col[0]==255&&col[1]==0)continue;}else{f a=900;f sq[2][9]={{-a,0,-a,a,0,-a,a,0,a},{-a,0,-a,a,0,a,-a,0,a}};memcpy(T,sq[q-n],36);col[0]=58;col[1]=104;col[2]=140;}
f A[3],B[3],N[3];for(int i=0;i<3;i++){A[i]=T[3+i]-T[i];B[i]=T[6+i]-T[i];}N[0]=A[1]*B[2]-A[2]*B[1];N[1]=A[2]*B[0]-A[0]*B[2];N[2]=A[0]*B[1]-A[1]*B[0];l=sqrtf(N[0]*N[0]+N[1]*N[1]+N[2]*N[2]);if(l<1e-9)continue;f s=0;for(int i=0;i<3;i++)N[i]/=l;f vw=0;for(int i=0;i<3;i++)vw+=N[i]*(e[i]-T[i]);if(vw<0)for(int i=0;i<3;i++)N[i]=-N[i];for(int i=0;i<3;i++)s+=N[i]*L[i];s=.5+.5*(s>0?s:s*.25);
f Q[4][3];int m=0;f V[3][3];for(int i=0;i<3;i++){f p[3]={T[i*3]-e[0],T[i*3+1]-e[1],T[i*3+2]-e[2]};V[i][0]=p[0]*r[0]+p[1]*r[1]+p[2]*r[2];V[i][1]=p[0]*u[0]+p[1]*u[1]+p[2]*u[2];V[i][2]=p[0]*d[0]+p[1]*d[1]+p[2]*d[2];}
f nr=.3;for(int i=0;i<3;i++){f*a=V[i],*b=V[(i+1)%3];if(a[2]>=nr){memcpy(Q[m++],a,12);}if((a[2]>=nr)!=(b[2]>=nr)){f w=(nr-a[2])/(b[2]-a[2]);for(int j=0;j<3;j++)Q[m][j]=a[j]+(b[j]-a[j])*w;m++;}}
for(int g=1;g+1<m;g++){f*R[3]={Q[0],Q[g],Q[g+1]};f X[3],Y[3],W1[3];for(int i=0;i<3;i++){W1[i]=1/R[i][2];X[i]=W/2+R[i][0]*k*W1[i];Y[i]=H/2-R[i][1]*k*W1[i];}
f D=(X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0]);if(fabsf(D)<1e-9)continue;int x0=fmaxf(0,floorf(fminf(X[0],fminf(X[1],X[2])))),x1=fminf(W-1,ceilf(fmaxf(X[0],fmaxf(X[1],X[2])))),y0=fmaxf(0,floorf(fminf(Y[0],fminf(Y[1],Y[2])))),y1=fminf(H-1,ceilf(fmaxf(Y[0],fmaxf(Y[1],Y[2]))));
for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){f px=x+.5f,py=y+.5f;f b=((px-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(py-Y[0]))/D,cc=((X[1]-X[0])*(py-Y[0])-(px-X[0])*(Y[1]-Y[0]))/D,a=1-b-cc;if(a<0||b<0||cc<0)continue;f zz=1/(a*W1[0]+b*W1[1]+cc*W1[2]);int id=y*W+x;if(zz<Z[id]){Z[id]=zz;f fog=zz/2600;if(fog>.6)fog=.6;for(int i=0;i<3;i++)I[id*3+i]=(1-fog)*fminf(255,col[i]*s*1.25f)+fog*(i==0?180:i==1?205:225);}}}}
F=fopen(v[2],"wb");fprintf(F,"P6 %d %d 255\n",W/S,H/S);for(int y=0;y<H;y+=S)for(int x=0;x<W;x+=S)for(int i=0;i<3;i++){int a=0;for(int j=0;j<S;j++)for(int g=0;g<S;g++)a+=I[((y+j)*W+x+g)*3+i];fputc(a/(S*S),F);}fclose(F);return 0;}
