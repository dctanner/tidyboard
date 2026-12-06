/* Host build exercises EXACT production tick, not an idealized oracle. No peripheral/HIL qualification. */
#include <assert.h>
#include <stdio.h>
#include "governor.h"
static struct gov g;static struct frame f;
static void step(unsigned n){while(n--)tick(&g,f);}
static void cold(void){init(&g);f=(struct frame){.valid=true,.park=true,.warn=true,.bootmv=12600,.pack=80,.motor=25,.five=28};}
static void arm(bool mobile){cold();step(2200);assert(g.main_ready&&!g.mot_ready);f.arm=true;step(1);f.core=true;f.arm=false;f.vcore=5100;f.vhost=5240;f.five=500;f.pack=500;f.beat=true;f.mobile=mobile;step(240);assert(g.main_ready&&g.mot_ready);f.arm=true;f.armed=true;f.clear=true;step(2);assert(g.mot_ready&&!g.runpg);f.arm=false;f.pg=true;f.outmv=12000;step(1);assert(g.runpg);f.park=false;}
static void run(bool mobile){arm(mobile);f.five=mobile?4250:6975;f.pack=mobile?6882:6839;f.motor=mobile?2450:1380;step(2050);assert(g.mot_ready);f.slot=true;step(1);assert(g.pulse==PEAK);f.motor=mobile?2970:1960;f.pack=mobile?7628:7736;step(PEAK-1);assert(g.mot_ready&&g.pulse==1);f.motor=mobile?2450:1380;f.pack=mobile?6882:6839;step(1);assert(!g.pulse&&g.mot_ready);step(2100);assert(!g.pulse&&g.mot_ready);f.slot=false;step(1);f.slot=true;step(1);assert(g.pulse==PEAK);}
int main(void){cold();f.bootmv=11000;step(3000);assert(!g.main_ready);f.bootmv=12600;f.arm=true;step(300);assert(!g.main_ready);f.arm=false;step(DWELL-1);assert(!g.main_ready);f.park=false;step(1);f.park=true;step(DWELL);assert(g.main_ready);run(true);run(false);
 arm(false);f.five=7050;step(1);assert(!g.mot_ready&&!g.main_ready);arm(false);f.motor=1401;step(1);assert(!g.mot_ready);arm(true);f.motor=2480;f.five=4600;step(1);assert(!g.mot_ready);arm(true);f.pack=7100;step(1);assert(!g.main_ready);arm(true);f.slot=true;step(1);f.pack=8050;step(1);assert(!g.main_ready);
 arm(true);f.slot=true;step(1);f.slot=false;step(PEAK);f.slot=true;step(1);assert(!g.pulse);arm(true);f.slot=true;step(1);f.motor=3020;step(1);assert(!g.mot_ready);
 arm(true);f.slot=true;step(1);f.pack=7750;step(PEAK);assert(!g.main_ready);arm(true);f.pgfell=true;f.pg=true;step(1);assert(!g.mot_ready);f.arm=true;f.pgfell=false;f.pg=false;f.armed=false;f.park=true;f.outmv=0;step(2000);assert(!g.mot_ready);
 arm(true);f.beat=false;step(1);assert(!g.mot_ready);arm(true);f.ovpinmv=1190;step(1);assert(!g.mot_ready);arm(true);f.mobile=false;step(1);assert(!g.mot_ready);arm(true);f.valid=false;step(1);assert(!g.main_ready&&!g.mot_ready);
 arm(true);f.beat=false;step(1);assert(!g.mot_ready&&g.main_ready);f.armed=false;f.motor=500;f.pg=false;step(2);assert(g.main_ready);step(1);assert(!g.main_ready);/* stuck motor switch after shed -> main veto */
 arm(true);f.beat=false;step(1);f.armed=f.pg=false;f.motor=100;f.outmv=1900;step(260);assert(!g.main_ready);/* downstream backfeed, not a discharge timer grant */
 /* Sliding vs whole-run independent counterexamples: burn credit in thermal history; at cold no credit ever lent. */
 arm(true);f.pack=7000;step(2200);assert(!g.main_ready);arm(true);g.credit=100000000;f.slot=true;step(1);assert(!g.pulse);/* credit insufficient for worst watchdog horizon */arm(true);g.credit=0;g.pulse=100;f.pack=7300;step(1);assert(!g.main_ready);struct proof blank={0},p={74,123,23,1200,25000,15000,4603,1320,865,8000,4000,3};assert(!matches(blank,74)&&matches(p,74)&&!matches(p,75));p.unload_us++;assert(!matches(p,74));puts("pass: healthy boot, physical-edge model, both profiles, priority, missing PG/heartbeat/observation, OV, peak expiry/spacing, RMS windows and no credit on reset");}
