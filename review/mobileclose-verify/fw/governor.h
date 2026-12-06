/* Inspection firmware, no calibration record or operational image issued. 5 ms crystal frames. */
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include "contract.h"
#define BUCKETS 402u
#define LIMIT2 49000000UL
#define PEAK 185u
#define SPACING 2206u /* count from grant; leave >=10s even if preceding physical pulse starts at LAST possible tail */
#define DWELL 202u
#define MAXCREDIT 490000000000ULL
struct frame { bool valid,warn,arm,core,armed,pg,pgfell,park,beat,slot,mobile,clear;
 uint16_t bootmv,outmv,ovpinmv,pack,pack_lower,motor,five,vcore,vhost; }; /* currents are conservative forward upper mA */
struct gov {bool main_ready,mot_ready,lastarm,lastcore,lastarmed,lastpg,lastslot,mobile,runpg,peak_seen;uint16_t quiet,locked,pulse,pgwait,settle,clocked,bin[BUCKETS],pos,sub,hostquiet,offbad,offcharged;uint64_t sum,credit;};
static inline uint32_t sq(uint16_t x){return (uint32_t)x*x;}
static inline void init(struct gov *g){*g=(struct gov){0};for(unsigned i=0;i<BUCKETS;i++)g->bin[i]=7000;g->sum=(uint64_t)BUCKETS*LIMIT2;g->locked=SPACING;}
static inline void stopmot(struct gov *g){g->mot_ready=false;g->runpg=g->peak_seen=false;g->pulse=g->pgwait=g->hostquiet=0;}
static inline void stopall(struct gov *g){g->main_ready=false;g->quiet=0;stopmot(g);}
static inline bool hotbus(uint16_t v){return v>=4765 && v<=5485;}
/* Reserve future dose BEFORE leaving either grant enabled. Any point inside an active frame can be the last observation before a failed next transaction. */
static inline bool enough(const struct gov *g,uint16_t ceiling){
 uint32_t power=sq(ceiling),excess=power>LIMIT2?power-LIMIT2:0;
 if(g->credit<(uint64_t)FUTURE_FRAMES*(excess+(excess+999u)/1000u))return false;
 uint64_t total=g->sum;uint16_t i=g->pos,sub=g->sub,high=g->bin[i];
 /* A fixed future ceiling changes a 5-frame bucket only on its FIRST touched frame. Jump between boundaries, preserving the every-frame predicate without 14 divisions/modulos per grant. */
 for(uint8_t left=FUTURE_FRAMES;left;){
  if(!sub){if(++i==BUCKETS)i=0;total-=sq(g->bin[i]);high=0;}
  if(ceiling>high)total+=power-sq(high);
  if(total>400ULL*LIMIT2*999/1000)return false;
  uint8_t span=5-sub;if(left<=span)break;left-=span;sub=0;
 }return true;}
static inline void tick(struct gov *g,struct frame f){
 /* A locked power-up history requires measured fresh off frames. Unknown values never become zero current. */
 const uint16_t b=f.valid?f.pack:16000; if(!g->sub){g->pos=(g->pos+1)%BUCKETS;g->sum-=sq(g->bin[g->pos]);g->bin[g->pos]=0;}
 if(b>g->bin[g->pos]){g->sum+=sq(b)-sq(g->bin[g->pos]);g->bin[g->pos]=b;}g->sub=(g->sub+1)%5;
 bool edge=f.arm&&!g->lastarm,slot=f.slot&&!g->lastslot,armedfall=g->lastarmed&&!f.armed,corefall=g->lastcore&&!f.core;
 g->lastarm=f.arm;g->lastslot=f.slot;g->lastarmed=f.armed;g->lastcore=f.core;
 if(g->locked)g->locked--;
 if(g->pulse)g->pulse--;
 if(!f.valid || f.pack>8000 || corefall || (f.core && g->sum>400ULL*LIMIT2*999/1000)){stopall(g);return;}
 if(f.core){uint32_t s=sq(b);if(s>LIMIT2){uint32_t d=s-LIMIT2;d+=(d+999u)/1000u;if(g->credit<d){stopall(g);return;}g->credit-=d;}
 else{uint32_t d=LIMIT2-s;g->credit+=d-(d+999u)/1000u;if(g->credit>MAXCREDIT)g->credit=MAXCREDIT;}}
 if(!f.core){g->credit=0;stopmot(g);g->settle=g->offbad=g->offcharged=0;
  if(!f.warn || f.bootmv<12400 || f.pack>145+PACK_DYNAMIC_MA || f.motor>75+MOTOR_DYNAMIC_MA || f.five>100 || f.vcore>285 || f.vhost>285 || !f.park){stopall(g);return;}
  if(!f.arm){if(g->quiet<DWELL)g->quiet++;if(g->quiet>=DWELL)g->main_ready=true;}else if(!g->main_ready||edge)g->quiet=0;
  return;}
 if(!g->main_ready){stopall(g);return;} /* no permission merely from a GPIO level or a live bus */
 if(g->settle<200)g->settle++;
 bool rails=hotbus(f.vhost)&&hotbus(f.vcore);
 if(!rails && (g->settle>=200 || f.armed)){stopall(g);return;}
 if(f.five>7000 || (f.pack>7000&&!g->pulse) || !enough(g,g->pulse?8000:7000)){stopall(g);return;}
 /* Motor-only shed first. A stuck conducting motor path is not fixed by repeatedly clearing its latch. Escalate to the independent main veto. PG is NOT a proof of zero torque/current. */
 if(!g->mot_ready){if(f.armed||f.pg||f.motor>75+MOTOR_DYNAMIC_MA){if(++g->offbad>=3){stopall(g);return;}}else g->offbad=0;
  if(f.outmv>1000){if(++g->offcharged>=260){stopall(g);return;}}else g->offcharged=0;
 }else g->offbad=g->offcharged=0;
 if(!f.warn || !f.beat || !rails || f.ovpinmv>1155 || armedfall || f.pgfell || (g->mot_ready&&g->mobile!=f.mobile)){stopmot(g);return;}
 if(!g->mot_ready){
  if(!f.arm && !f.armed && !f.pg && f.outmv<600 && f.park && f.motor<=75+MOTOR_DYNAMIC_MA && f.five<=(f.mobile?4500:7000)){
   if(g->hostquiet<DWELL)g->hostquiet++;
   if(g->hostquiet>=DWELL){g->mot_ready=true;g->mobile=f.mobile;}
  }else g->hostquiet=0;return;}
 if(f.five>(g->mobile?4500:7000)){stopmot(g);return;}
 if(!f.armed){if(!f.park || f.pg){stopmot(g);}return;}
 /* Lower measured pack cannot exceed worst possible input from all reported load uppers in bounded operation. Allow +200 mA for unmodeled input bias/charging; diagnostic ONLY, never raises a cap. Missing 9.70V/eta/storage bound is a commissioning hold. */
 if(g->runpg&&(uint32_t)f.pack_lower*8245UL>5500UL*f.five+12250UL*(f.motor+45UL)+240UL*8245UL){stopall(g);return;}
 if(!g->runpg){if(f.pg && f.outmv>=11000)g->runpg=true;else if(++g->pgwait>16){stopmot(g);return;}}
 else if(!f.pg || f.outmv<10500){stopmot(g);return;}
 if(!f.clear){stopmot(g);return;}
 if(slot && g->runpg && !g->locked && enough(g,8000)){g->pulse=PEAK;g->peak_seen=false;g->locked=SPACING;}
 if(g->pulse){bool excess=f.pack>7000||f.motor>(g->mobile?2500:1400);if(excess)g->peak_seen=true;else if(g->peak_seen)g->pulse=0;}
 if(f.motor>(g->mobile?(g->pulse?3000:2500):(g->pulse?2000:1400)))stopmot(g);
}
