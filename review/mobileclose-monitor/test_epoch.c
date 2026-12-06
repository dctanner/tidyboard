#include <assert.h>
#include <stdio.h>
#include "epoch.h"
/* Discrete transaction simulator, not target WCET or a load fixture. 1 nominal Timer1 tick = .5us.
 * Writing TRIG invalidates ready from previous epoch. Completion follows independent elapsed time. */
typedef struct {uint16_t t,gen,start[2],delay[2],cfg[2];int fail;bool written[2],ready[2],published[2],roll;} sim;
static void adv(sim*s,uint16_t n){unsigned x=(unsigned)s->t+n;if(x>MON_TOP){s->roll=true;s->gen++;}s->t=x%(MON_TOP+1);}
static uint16_t ticks(void*x){return ((sim*)x)->t;}static bool wrap(void*x){return ((sim*)x)->roll;}static uint16_t gen(void*x){return ((sim*)x)->gen;}
static bool wr(void*x,uint8_t a,uint8_t r,uint16_t v){sim*s=x;unsigned j=a-0x40;assert(j<2&&r==1&&v==0x3900);adv(s,s->fail==7?350:225);if(s->fail==1&&j)return false;s->written[j]=true;s->published[j]=false;s->start[j]=s->t;if(s->fail!=2)s->ready[j]=false;s->cfg[j]=v;return true;}
static bool rd(void*x,uint8_t a,uint8_t r,uint8_t n,uint32_t *v){sim*s=x;unsigned j=a-0x40;assert(s->written[0]&&s->written[1]);adv(s,n==2?275:330);if(s->fail==3&&r==5)return false;
 if(!s->published[j]&&(uint16_t)(s->t-s->start[j])>=s->delay[j]){s->ready[j]=true;s->published[j]=true;}
 if(r==11){*v=0x8001|(s->ready[j]?2:0);if(s->fail!=4)s->ready[j]=false;}
 else if(r==0)*v=MON_CFG;else if(r==1)*v=s->fail==5?0x3000:s->cfg[j];else if(r==4)*v=(j?227904u:220096u)<<4;else if(r==5)*v=(s->fail==11?0u:26368u)<<4;else assert(0);
 return true;
}
static bool loc(void*x){sim*s=x;adv(s,s->fail==6?10000:2090);return true;}static bool wt(void*x,uint16_t t){sim*s=x;if(s->t<t)adv(s,t-s->t);return !s->roll;}
static sim reset(int f){return(sim){.t=32,.gen=65535,.fail=f,.delay={2235, f==8?12000:2280},.ready={true,true}};}
int main(void){sim s=reset(0);mon_io io={&s,ticks,wrap,gen,wr,rd,loc,wt};mon_epoch e={0};assert(mon_acquire(&io,&e)&&mon_in_frame(&io,&e));assert(e.first==32&&e.t2==482&&e.done<=8140);s.t=8501;assert(!mon_in_frame(&io,&e));s=reset(0);assert(mon_acquire(&io,&e));adv(&s,10000);assert(!mon_in_frame(&io,&e));s.roll=false;assert(s.gen==0&&!mon_in_frame(&io,&e));s=reset(0);s.gen=0;assert(mon_acquire(&io,&e)&&mon_in_frame(&io,&e));
 for(int f=1;f<=8;f++){s=reset(f);assert(!mon_acquire(&io,&e)&&!e.complete);}
 s=reset(0);s.t=161;assert(!mon_acquire(&io,&e));s=reset(0);s.roll=true;assert(!mon_acquire(&io,&e));
 s=reset(11);assert(mon_acquire(&io,&e));rail_frame pair[2];for(int i=0;i<2;i++)pair[i]=(rail_frame){.addr=(uint8_t)(0x40+i),.cfg=MON_CFG,.adc=MON_ADC,.mid=0x5449,.did=0x2281,.ready=true,.cal_ok=true,.io_ok=true,.raw_bus=e.bus[i],.raw_shunt=e.shunt[i],.age_us=(uint32_t)(e.done-e.first+1)/2};rail_evidence ev;assert(!dual_current(pair,&ev));puts("paired frozen shunt+VBUS epoch, NACK, stale/stuck ready, bad config, late/skew, timer wrap/generation rollover, disconnected VBUS: passed");}
