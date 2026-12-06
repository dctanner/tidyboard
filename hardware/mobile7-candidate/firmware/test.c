#include <assert.h>
#include <stdio.h>
#include "park.h"
static void ms(Gov*g,Physical*a,unsigned n,bool core,bool closed,int p){while(n--){tick(g,p,core?150:0,core);physical(g,a,core,closed,p<=18 && !core,700);}}
static void ready(Gov*g,Physical*a){ms(g,a,1200,0,0,0);ms(g,a,1014,0,1,0);assert(!g->main_ok);ms(g,a,1,0,1,0);assert(g->main_ok&&!g->mot_ok);ms(g,a,1300,1,1,150);assert(g->mot_ok&&!g->park);}
int main(void){Gov g={0};Physical a={0};ms(&g,&a,5000,0,1,0);assert(!g.main_ok&&!g.mot_ok); /* stuck high all boot */
 g=(Gov){0};a=(Physical){0};ms(&g,&a,1300,0,0,0);ms(&g,&a,1010,0,1,0);ms(&g,&a,1,0,1,25);ms(&g,&a,10,0,1,0);assert(!g.main_ok); /* high off-state current resets dwell */
 g=(Gov){0};a=(Physical){0};ms(&g,&a,200,0,0,0);ms(&g,&a,1,1,1,150);assert(a.failed&&!g.mot_ok&&!g.main_ok);
 g=(Gov){0};a=(Physical){0};ready(&g,&a);ms(&g,&a,1,1,0,700);assert(g.park);ms(&g,&a,698,1,0,150);assert(!a.failed&&g.park);ms(&g,&a,1,1,0,150);assert(a.failed&&!g.mot_ok);ms(&g,&a,3000,1,1,150);assert(!g.mot_ok);
 g=(Gov){0};a=(Physical){0};ready(&g,&a);ms(&g,&a,1,1,0,700);ms(&g,&a,185,1,0,150);ms(&g,&a,508,1,1,150);assert(a.started&&!a.waiting&&!a.failed);ms(&g,&a,1,0,0,0);ms(&g,&a,1,1,1,150);assert(!g.mot_ok&&!g.main_ok);
 g=(Gov){0};a=(Physical){0};ready(&g,&a);ms(&g,&a,1,1,0,700);ms(&g,&a,400,1,1,150);ms(&g,&a,1,1,0,150);ms(&g,&a,300,1,1,150);assert(a.failed&&!g.mot_ok);
 puts("PASS open/close cold proof, held/early core, full low reset, late physical PARK, debounce, non-cancellable deadline, cold restart; synthetic 700 ticks only");}
