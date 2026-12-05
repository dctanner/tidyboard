// Section-floorplan screening only. Units mm, integer grid; output lower-left
// in source drawing axes (y down) and quarter-turn clockwise index. USB/CM5
// geometry fixed. Score includes air corridors and rectilinear terminal span.
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>
#include <stdexcept>
#include <string>
using namespace std;
struct R {double x,y,X,Y;}; struct P{double x,y;}; struct M{int x,y,a;};
#ifdef CELLS
constexpr int N=7,w[]={53,60,32,39,30,64,45},h[]={75,38,24,30,21,45,46};
#else
constexpr int N=5,w[]={106,60,32,39,30},h[]={78,38,24,30,21};
#endif
using L=array<M,N>; // battery/protector, guard, 5V, servo12, UART [,charge,select]
struct Table{int x,y,w,h;vector<unsigned short>d;int at(int dx,int dy)const{int a=dx+x,b=dy+y;return a<0||b<0||a>=w||b>=h?0:d[b*w+a];}};Table lut[N][N][8][8];bool use=false;
int W(int i,int a){return a%2?h[i]:w[i];}int H(int i,int a){return a%2?w[i]:h[i];}
void load(const string&dir){for(int i=0;i<N;i++)for(int j=i+1;j<N;j++){auto*fp=fopen((dir+"/"+to_string(i)+"-"+to_string(j)+".bin").c_str(),"rb");if(!fp)throw runtime_error("missing LUT");for(int a=0;a<(i?8:4);a++)for(int b=0;b<8;b++){auto&t=lut[i][j][a][b];t.x=W(j,b);t.y=H(j,b);t.w=W(i,a)+t.x+1;t.h=H(i,a)+t.y+1;t.d.resize(t.w*t.h);if(fread(t.d.data(),2,t.d.size(),fp)!=t.d.size())throw runtime_error("truncated LUT");}fclose(fp);}use=true;}
P f(int i,const M&m,double x,double y){if(m.a>=4)x=w[i]-x;switch(m.a%4){case 1:return {m.x+h[i]-y,m.y+x};case 2:return {m.x+w[i]-x,m.y+h[i]-y};case 3:return {m.x+y,m.y+w[i]-x};default:return {m.x+x,m.y+y};}}
R box(int i,const M&m,double x,double y,double X,double Y){P a=f(i,m,x,y),b=f(i,m,X,Y);return {min(a.x,b.x),min(a.y,b.y),max(a.x,b.x),max(a.y,b.y)};}
double cross(R a,R b){return max(0.,min(a.X,b.X)-max(a.x,b.x))*max(0.,min(a.Y,b.Y)-max(a.y,b.y));}
double dist(P a,P b){return hypot(a.x-b.x,a.y-b.y);}
double score(const L&l){R body[N+2]={{121.6,87.8,177.5,130},{136.4,68.325,178,87.8}};
 R air[]={{-300,88.5,121.65,128.5},{177.55,89,500,112},{138.5,-300,161.5,68.325},box(0,l[0],8,-45,39,0)}; double lx=121.6,ty=68.325,rx=178,by=130,pen=0.;
 for(int i=0;i<N;i++){R r=body[i+2]=box(i,l[i],0,0,w[i],h[i]);lx=min(lx,r.x);ty=min(ty,r.y);rx=max(rx,r.X);by=max(by,r.Y);for(int j=0;j<i+2;j++){if(j>=2&&use)pen+=.25*lut[j-2][i][l[j-2].a][l[i].a].at(l[i].x-l[j-2].x,l[i].y-l[j-2].y);else pen+=cross(r,body[j]);}for(int j=0;j<4;j++)if(i||j!=3)pen+=cross(r,air[j]);}
 pen+=cross(body[0],air[3])+cross(body[1],air[3]);for(int j=0;j<3;j++)pen+=cross(air[j],air[3]);
 auto p=[&](int i,double x,double y){return f(i,l[i],x,y);};
 P source=N==5?p(0,87,14):p(6,41,7);double wire=10*dist(source,p(1,2.8,7.28))+3*dist(p(1,20,5),p(2,2.7,10))+dist(p(1,20,5),p(3,5,22.5))+dist(p(3,36.6,25.5),p(1,36,6))+3*dist(p(4,7.5,17),p(1,45.7,6))+1.5*dist(p(4,3.7,17),p(1,3,29))+5*dist(p(2,27.25,10),{150,125});
 if(N==7)wire+=5*dist(p(0,46.92,18),p(6,21,17))+5*dist(p(0,15,43),p(6,35.92,7))+2*dist(p(5,52,17),p(6,21,12));double W=rx-lx,H=by-ty;return 3*max(W,H)+.6*(W+H)+(N==7?.022:.065)*wire+5*pen;}
void improve(L &z){for(int pass=0;pass<4;pass++)for(int j=0;j<N;j++)if(int i=N-j-1;true){L n=z;double curr=score(z);for(int x=90;x<230;x++)for(int y=70;y<213;y++)for(int a=0;a<(i?8:4);a++){n[i]={x,y,a};double s=score(n);if(s<curr){z[i]=n[i];curr=s;}}}printf("refined %.2f",score(z));for(auto m:z)printf(" %d,%d,%d",m.x,m.y,m.a);puts("");}
int main(int ac,char**av){mt19937 rng(ac>1?atoi(av[1]):1234);if(ac>3)load(av[3]);if(ac>=4+N*3){L z;for(int i=0;i<N;i++)z[i]={atoi(av[4+3*i]),atoi(av[5+3*i]),atoi(av[6+3*i])};improve(z);return 0;}uniform_real_distribution<double>u(0,1);double best=1e6;for(int restart=0;restart<140;restart++){L z;for(auto &m:z)m={40+int(rng()%190),int(rng()%165)-30,int(rng()%4)};double s=score(z); for(int it=0;it<65000;it++){double t=22*exp(-7.*it/65000);L n=z;int i=rng()%N;M&m=n[i];if(rng()%11==0)m.a=rng()%(use&&i?8:4);if(i==0&&ac>2&&atoi(av[2])>=0)m.a=atoi(av[2]);int step=1+rng()%(1+int(1.5*t));m.x+=step*(int(rng()%3)-1);m.y+=step*(int(rng()%3)-1);double v=score(n);if(v<s||u(rng)<exp((s-v)/t)){z=n;s=v;}if(s<best){best=s;if(s<1000){printf("%.2f",s);for(auto m:z)printf(" %d,%d,%d",m.x,m.y,m.a);puts("");}}}}}
