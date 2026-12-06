/* Run real dual epoch, count/ADC codec and governor from a known physical current/clock trace.
 * Endpoints are explicit negative controls. No EEPROM, IO pin drive or test substitute in main.c. */
#include <math.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "governor.h"
#include "slot.h"
static struct {uint16_t pk0,pkspan,mt0,mtspan,vbspan;int32_t z[2],span[2];} c={0,614,0,614,838,{0,0},{256000,256000}};
#include "measure.h"
struct sim {uint16_t t,g,wrtime[2],adc[2];bool ready[2],published[2];uint32_t raw[2],v[2];};
static uint16_t ticks(void*x){return ((struct sim*)x)->t;}static uint16_t gen(void*x){return ((struct sim*)x)->g;}static bool wrap(void*x){return ticks(x)>9999;}
static bool write2(void*x,uint8_t a,uint8_t r,uint16_t v){struct sim*s=x;unsigned j=a-0x40;assert(j<2&&r==1&&v==0x3900);s->t+=225;s->wrtime[j]=s->t;s->ready[j]=s->published[j]=false;s->adc[j]=v;return true;}
static bool readn(void*x,uint8_t a,uint8_t r,uint8_t n,uint32_t*v){struct sim*s=x;unsigned j=a-0x40;assert(j<2&&s->wrtime[0]&&s->wrtime[1]);s->t+=n==2?275:330;
 if(!s->published[j]&&s->t-s->wrtime[j]>=2260){s->published[j]=true;s->ready[j]=true;}
 if(r==0)*v=16;else if(r==1)*v=s->adc[j];else if(r==11){*v=0x8001|(2*s->ready[j]);s->ready[j]=false;}else if(r==4)*v=s->raw[j];else if(r==5)*v=s->v[j];else assert(0);return true;}
static bool loc(void*x){((struct sim*)x)->t+=2090;return true;}static bool waitto(void*x,uint16_t t){struct sim*s=x;if(s->t<t)s->t=t;return true;}
struct trace {struct gov g;struct frame f;struct sim sim;double core,host,motor,pack;int signs;};
/* Extremal representable indications WITHIN the declared error bands (already include quantization). */
static unsigned counts(double i,int sign,double gain,double off,double per){double worst=i*(1+sign*gain)+sign*off;return (unsigned)fmax(0,sign>0?floor(worst/per):ceil(worst/per));}
static void frame(struct trace *p){struct sim*s=&p->sim;s->t=32;s->g++;double a[2]={p->core,p->host};for(int i=0;i<2;i++){s->raw[i]=counts(a[i],(p->signs&(1<<i))?1:-1,.0045,2,1.0/64)<<4;s->v[i]=(p->f.core?26368UL:0)<<4;}
 mon_io io={s,ticks,wrap,gen,write2,readn,loc,waitto};mon_epoch e;assert(mon_acquire(&io,&e));struct local_raw l={counts(fmax(0,p->pack-40),(p->signs&4)?1:-1,.0025,19,6000./614),counts(p->motor,(p->signs&8)?1:-1,.0025,19,3000./614),p->f.pg?865:0,450,845};assert(decode(&p->f,&e,l));p->f.valid=true;tick(&p->g,p->f);assert(mon_in_frame(&io,&e));}
static void many(struct trace *p,int n){while(n--)frame(p);}
static double pack(struct trace*p);
static void running(struct trace*p,bool mobile,int signs){memset(p,0,sizeof(*p));p->pack=40;p->signs=signs;p->f.park=p->f.warn=p->f.beat=true;p->f.mobile=mobile;init(&p->g);many(p,2200);assert(p->g.main_ready);p->f.arm=true;frame(p);p->f.core=true;p->f.arm=false;/* Growing LOAD, not a claim about actual precharge. 0.022 A/s per source; motion held by absent heartbeat. */
 p->f.beat=false;double u=mobile?3590:3359,v=mobile?850:3561;while(p->core<u||p->host<v){p->core=fmin(u,p->core+.110);p->host=fmin(v,p->host+.110);p->pack=(5.50*p->host+5.25*p->core)/(9.70*.85)+40;frame(p);assert(p->g.main_ready&&!p->g.mot_ready);}p->f.beat=true;many(p,240);assert(p->g.mot_ready);p->f.armed=p->f.clear=p->f.arm=true;frame(p);p->f.arm=false;for(int k=1;k<=12;k++){p->pack=(5.50*p->host+5.25*p->core+12.25*45*k/12)/(9.70*.85)+40;frame(p);}p->f.pg=true;frame(p);assert(p->g.runpg);p->f.park=false;}
static double pack(struct trace*p){return (5.50*p->host+5.25*p->core+12.25*(p->motor+45))/(9.70*.85)+40;}
static void profile(bool mobile,int signs){struct trace p;running(&p,mobile,signs);
 /* Prepared, separately bounded 5V consumers: hot-plug/5V ramp is not modeled as a safe step. Start trace with all quiet loads already established. */
 p.core=mobile?3590:3359;p.host=mobile?850:3561;double steady=mobile?2380:1280,peak=mobile?2750:1650;
 while(p.motor<steady){p.motor=fmin(steady,p.motor+4.25);p.pack=pack(&p);frame(&p);assert(p.g.mot_ready);}many(&p,2300);assert(p.g.main_ready&&p.g.mot_ready);
 for(unsigned cycle=0;cycle<2;cycle++){
  p.f.slot=true;frame(&p);assert(p.g.pulse==PEAK);p.f.slot=false;
  for(unsigned i=1;i<=PEAK;i++){/* 20 ms ACK wait then 0.85 A/s ramps, plateau, complete by expiry. */
   p.motor=steady+fmin(peak-steady,fmin(fmax(0,(double)i-4),PEAK-i)*4.25);p.pack=pack(&p);frame(&p);assert(p.g.mot_ready&&p.g.main_ready);}
  assert(!p.g.pulse);p.motor=steady;p.pack=pack(&p);many(&p,SPACING-PEAK);assert(p.g.mot_ready);
 }
 /* No raising strict thresholds to gain endpoint acceptance. */
 if(signs==15){p.core=mobile?3650:3439;p.host=mobile?850:3561;p.motor=mobile?2500:1400;p.pack=pack(&p);frame(&p);assert(!p.g.mot_ready&&p.f.five>(mobile?4500:7000)&&p.f.motor>(mobile?2500:1400));}
}
static void over(bool mobile,int signs,double a,double b){struct trace p;running(&p,mobile,signs);p.core=a;p.host=b;p.pack=pack(&p);frame(&p);assert(!p.g.mot_ready);}
int main(void){for(int sign=0;sign<16;sign++){profile(true,sign);profile(false,sign);over(true,sign,3710,850);over(false,sign,3519,3561);}
 struct trace fault;running(&fault,false,15);fault.motor=1200;fault.pack=pack(&fault);frame(&fault);assert(fault.g.mot_ready);fault.host=0;/* plausible stuck-zero host monitor, actual pack read unchanged */frame(&fault);assert(!fault.g.main_ready&&!fault.g.mot_ready);
 struct slot_wire s={.inhibit=true};assert(!request(&s,true)&&!request(&s,false));for(int k=0;k<7;k++)assert(!request(&s,true));assert(!request(&s,false));assert(!request(&s,true)&&!request(&s,true)&&request(&s,false));assert(reply(&s,true,true));assert(!request(&s,true)&&!reply(&s,false,true));assert(!request(&s,false)&&reply(&s,false,true));assert(!request(&s,true)&&!reply(&s,false,true));assert(!request(&s,false));puts("pass: 16 signed corners x two modes, two repeated bounded ramps via paired epochs, ADC code, actual governor and guards; 4.56/7.08 & exact-edge refusal; slot echoes and stuck line");}
