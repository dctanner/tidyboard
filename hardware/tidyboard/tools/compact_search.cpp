// Section-floorplan screening only. Units mm, integer grid; output lower-left
// in source drawing axes (y down) and quarter-turn clockwise index. USB/CM5
// geometry fixed. Score includes air corridors and rectilinear terminal span.
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
using namespace std;
struct R {double x,y,X,Y;}; struct P{double x,y;}; struct M{int x,y,a;};
using L=array<M,5>; // battery, guard, 5V, servo12, UART
constexpr int w[]={106,60,32,39,30},h[]={78,38,24,30,21};
P f(int i,const M&m,double x,double y){switch(m.a){case 1:return {m.x+h[i]-y,m.y+x};case 2:return {m.x+w[i]-x,m.y+h[i]-y};case 3:return {m.x+y,m.y+w[i]-x};default:return {m.x+x,m.y+y};}}
R box(int i,const M&m,double x,double y,double X,double Y){P a=f(i,m,x,y),b=f(i,m,X,Y);return {min(a.x,b.x),min(a.y,b.y),max(a.x,b.x),max(a.y,b.y)};}
double cross(R a,R b){return max(0.,min(a.X,b.X)-max(a.x,b.x))*max(0.,min(a.Y,b.Y)-max(a.y,b.y));}
double dist(P a,P b){return hypot(a.x-b.x,a.y-b.y);}
double score(const L&l){R body[7]={{121.6,87.8,177.5,130},{136.4,68.325,178,87.8}};
 R air[]={{80,88.5,121.65,128.5},{177.55,89,218,112},{138.5,28,161.5,68.325},box(0,l[0],8,-45,39,0)}; double lx=121.6,ty=68.325,rx=178,by=130,pen=0.;
 for(int i=0;i<5;i++){R r=body[i+2]=box(i,l[i],0,0,w[i],h[i]);lx=min(lx,r.x);ty=min(ty,r.y);rx=max(rx,r.X);by=max(by,r.Y);for(int j=0;j<i+2;j++)pen+=cross(r,body[j]);for(int j=0;j<4;j++)if(i||j!=3)pen+=cross(r,air[j]);}
 pen+=cross(body[0],air[3])+cross(body[1],air[3]);for(int j=0;j<3;j++)pen+=cross(air[j],air[3]);
 auto p=[&](int i,double x,double y){return f(i,l[i],x,y);};
 double wire=10*dist(p(0,87,14),p(1,2.8,7.28))+3*dist(p(1,20,5),p(2,2.7,10))+dist(p(1,20,5),p(3,5,22.5))+dist(p(3,36.6,25.5),p(1,36,6))+dist(p(4,7.5,17),p(1,45.7,6))+.7*dist(p(4,3.7,17),p(1,3,29))+5*dist(p(2,27.25,10),{150,125});
 double W=rx-lx,H=by-ty;return 2*max(W,H)+.35*(W+H)+.095*wire+5*pen;}
int main(int ac,char**av){mt19937 rng(ac>1?atoi(av[1]):1234);uniform_real_distribution<double>u(0,1);double best=1e6;for(int restart=0;restart<140;restart++){L z;for(auto &m:z)m={90+int(rng()%130),110+int(rng()%70),int(rng()%4)};double s=score(z); for(int it=0;it<65000;it++){double t=22*exp(-7.*it/65000);L n=z;int i=rng()%5;M&m=n[i];if(rng()%11==0)m.a=rng()%4;if(i==0&&ac>2)m.a=atoi(av[2]);int step=1+rng()%(1+int(1.5*t));m.x+=step*(int(rng()%3)-1);m.y+=step*(int(rng()%3)-1);double v=score(n);if(v<s||u(rng)<exp((s-v)/t)){z=n;s=v;}if(s<best){best=s;if(s<700){printf("%.2f",s);for(auto m:z)printf(" %d,%d,%d",m.x,m.y,m.a);puts("");}}}}}
