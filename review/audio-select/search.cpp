// Four signal-layer grid search. 0/1 mask: clear/blocked. Reference planes never carry signal traces.
#include <cmath>
#include <vector>
#include <queue>
#include <algorithm>
#include <limits>
#include <cstdint>
struct Q{float f,c;int v;bool operator<(const Q& b)const{return f>b.f;}};
extern "C" int path(int X,int Y,int layers,const uint8_t* block,const uint8_t* barrel,int src,int dst,int* result,int cap){
 int N=X*Y,M=N*layers,dx0=dst%X,dy0=(dst%N)/X,dl=dst/N; auto H=[&](int i){int x=abs(i%X-dx0),y=abs((i%N)/X-dy0);return (float)(std::max(x,y)+.41421356*std::min(x,y)+(i/N!=dl?45.:0.));};
 std::vector<float> g(M,std::numeric_limits<float>::infinity());std::vector<int> p(M,-1);std::priority_queue<Q> q;g[src]=0;q.push({H(src),0,src});
 auto put=[&](int a,int b,float w){if(block[b])return;float c=g[a]+w;if(c+.0001f<g[b]){g[b]=c;p[b]=a;q.push({c+H(b)*1.13f,c,b});}};
 while(!q.empty()){auto [f,c,a]=q.top();q.pop();if(c!=g[a])continue;if(a==dst){std::vector<int> r;for(int t=a;t!=-1;t=p[t])r.push_back(t);if((int)r.size()>cap)return -1;std::reverse(r.begin(),r.end());std::copy(r.begin(),r.end(),result);return r.size();}int l=a/N,x=a%X,y=(a%N)/X;
 for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){if(!(dx||dy)||x+dx<=0||x+dx>=X-1||y+dy<=0||y+dy>=Y-1)continue;int b=a+dy*X+dx;if(dx&&dy&&(block[a+dy*X]||block[a+dx]))continue;float w=(dx&&dy?1.41421356:1.0);if(l>=4)w*=32;put(a,b,w);}
 if(!barrel[a%N])for(int j=0;j<layers;j++)if(j!=l)put(a,a%N+j*N,90.0);
 }return 0;}
