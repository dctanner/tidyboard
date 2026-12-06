#include <assert.h>
#include <stdio.h>
#include "governor.h"
static void ms(Gov*s,int t,int p,int v,int m,bool on,bool valid){while(t-->0)tick(s,p,v,m,on,valid);}
static Gov armed(void){Gov s={0};ms(&s,1199,3,0,0,0,0);assert(!s.main_ok);ms(&s,1,3,0,0,0,0);assert(s.main_ok && !s.mot_ok);ms(&s,1001,120,120,0,1,1);assert(s.mode && s.mot_ok);return s;}
int main(void){Gov a=armed();ms(&a,10000,667,450,250,1,1);assert(a.mode&&a.main_ok&&a.mot_ok);ms(&a,910,741,450,300,1,1);assert(a.park&&a.main_ok&&a.mot_ok);ms(&a,10000,660,440,240,1,1);ms(&a,900,741,450,300,1,1);assert(a.mot_ok);
 Gov b=armed();ms(&b,20,662,700,140,1,1);assert(!b.mode&&b.mot_ok);ms(&b,900,752,700,200,1,1);assert(b.main_ok&&b.mot_ok);ms(&b,100,610,690,120,1,1);ms(&b,1,752,700,200,1,1);assert(b.shed&&!b.mot_ok&&b.main_ok);ms(&b,30000,530,700,0,1,1);assert(b.main_ok&&!b.mot_ok);ms(&b,1,720,701,0,1,1);assert(!b.main_ok&&b.trip);
 Gov c=armed();ms(&c,920,740,430,300,1,1);assert(c.mot_ok);ms(&c,1,740,430,300,1,1);assert(c.shed&&!c.mot_ok);ms(&c,24,740,430,300,1,1);assert(c.trip);ms(&c,12000,0,0,0,0,0);assert(!c.main_ok);
 Gov d=armed();ms(&d,1,530,700,0,1,0);assert(d.shed&&!d.mot_ok&&d.main_ok);ms(&d,20000,200,200,0,1,1);assert(!d.mot_ok);ms(&d,1,0,0,0,0,0);assert(d.trip&&!d.main_ok);
 Gov e=armed();ms(&e,10000,100,460,0,1,1);ms(&e,20000,100,100,0,1,1);assert(!e.mode&&e.priority);ms(&e,25,730,715,0,1,1);assert(e.trip);
 puts("PASS: cold arm, both steady/pulse rows, nonretrigger, full cooldown, sticky priority/inhibit, main fault/return-to-off, invalid motor monitor, preserved VBUS after successful shed");}
