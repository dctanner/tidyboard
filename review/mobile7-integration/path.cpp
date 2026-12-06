// Bounded multi-layer grid search for inspection seams. Vias traverse all layers, always through.
#include <vector>
#include <queue>
#include <cmath>
#include <algorithm>
extern "C" int path(int W,int H,const unsigned char* ok,const unsigned char* via,const int* ss,int ns,const int* gg,int ng,int* out,int limit){
 int N=W*H*6,S=W*H;std::vector<int> parent(N,-1),dist(N,2000000000);std::vector<char>goal(N,0);
 int lx=W,ly=H,hx=0,hy=0;for(int j=0;j<ng;j++){int g=gg[j],x=g%W,y=g/W%H;goal[g]=1;lx=std::min(lx,x);hx=std::max(hx,x);ly=std::min(ly,y);hy=std::max(hy,y);}
 auto heur=[&](int x,int y){int dx=std::max({lx-x,0,x-hx}),dy=std::max({ly-y,0,y-hy});return 10*std::max(dx,dy)+4*std::min(dx,dy);};
 using P=std::pair<int,int>;std::priority_queue<P,std::vector<P>,std::greater<P>> q;
 for(int j=0;j<ns;j++){int s=ss[j];dist[s]=0;parent[s]=s;q.push({heur(s%W,s/W%H),s});}
 while(!q.empty()){auto [c,u]=q.top();q.pop();int x=u%W,y=u/W%H,l=u/S,d=dist[u];if(c!=d+heur(x,y))continue;
 if(goal[u]){int z=0;while(z<limit){out[z++]=u;if(parent[u]==u) return z;u=parent[u];}return -1;}
 auto relax=[&](int v,int cost){if(d+cost<dist[v]){dist[v]=d+cost;parent[v]=u;q.push({d+cost+heur(v%W,v/W%H),v});}};
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){if(!i&&!j)continue;int X=x+i,Y=y+j,v=u+i+j*W;if(X<0||X>=W||Y<0||Y>=H||!ok[v])continue;relax(v,((i&&j)?14:10)+(l==1?5:(l==0||l==5?0:1)));}
 if(via[u%S])for(int L=0;L<6;L++)if(L!=l&&ok[L*S+u%S])relax(L*S+u%S,370);
 }return 0;
}
