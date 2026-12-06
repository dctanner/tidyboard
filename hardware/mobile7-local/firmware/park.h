/* J945 electrical proof is a necessary veto, NOT mechanical safety certification.
 * Independent electrical cuts may precede PARK. Missing/stuck evidence never grants a first ARM.
 * A credible false-closed physical channel still requires external independent diagnostics and restraint.
 */
#ifndef MOBILE_PARK_H
#define MOBILE_PARK_H
#include "../../mobile7-maincut/firmware/governor.h"
typedef struct {uint16_t off,rest,age,open_ticks;bool witnessed_open,checked_off,seen_core,started,request,waiting,failed;} Physical;
/* 1 ms nominal ±1.2%. 508 ticks => >500ms even with quantization and fastest clock.
 * Limit is calibrated per article; MUST budget worst clock, sample, propagation and stop energy.
 * Closed series dry contacts mean ALL independent restraints/position/current checks confirm PARK.
 */
static inline void physical(Gov*g,Physical*a,bool core,bool closed,bool electrical_quiet,uint16_t limit){
 if(limit<508 || limit>3000) a->failed=true;
 if(!core){
  if(a->seen_core)a->failed=true;  /* power cycle and inspection, not a timer retry */
  if(!closed && electrical_quiet){if(a->open_ticks<25)++a->open_ticks;if(a->open_ticks==25)a->witnessed_open=true;}else a->open_ticks=0;
  if(!g->permit || !a->witnessed_open || !closed || !electrical_quiet){a->off=0;a->checked_off=false;}
  else if(a->off<1015)++a->off;
  if(a->off==1015)a->checked_off=true;
  g->main_ok &= a->checked_off;g->mot_ok=false;g->park=true;
 }else{
  /* Actual U903.Q rising only after a full observed core-low/reset interval and
   * SW900 positive clock. Held SW900 while CLEAR asserted cannot clock it. */
  if(!a->seen_core){if(!a->checked_off || !closed)a->failed=true;a->seen_core=true;}
  bool req=g->park;
  if(req&&!a->request&&!a->waiting){a->waiting=true;a->age=a->rest=0;}
  if(req && a->request && !a->waiting && !closed)a->failed=true;
  a->request=req;
  if(a->waiting){
   ++a->age;if(closed){if(a->rest<508)++a->rest;}else a->rest=0;
   if(a->rest==508){a->waiting=false;a->started=true;}
   else if(a->age>=limit)a->failed=true;
   g->park=true; /* a transient request cannot cancel the pending physical deadline */
  }
  /* Do not use loss of PARK proof to remove holding torque while stopping.
   * But an initially unverified core/physical start never releases MOTOR veto. */
  if(!g->ready || !a->started || (g->park && !a->waiting && closed))g->mot_ok=false; /* verified supported PARK: hold local latch clear */
 }
 if(a->failed){g->shed=1;g->mot_ok=false;g->park=true;}
 if(a->failed&&(!a->checked_off||!core))g->main_ok=false;
}
#endif
