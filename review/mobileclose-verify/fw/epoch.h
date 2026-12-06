/* Portable acquisition engine; bind I/O to deadline-checked private TWI operations only.
 * Numbers are Timer1 /8 ticks at 16 MHz nominal (joint clock qualification +/-500 ppm).
 * No free-running sample, no last-known-good substitute, no grant from this function.
 * I/O wrappers MUST abort/drive both inhibits even when SCL/TWSTO is stuck (deadline in waits).
 */
#ifndef MOBILECLOSE_EPOCH_H
#define MOBILECLOSE_EPOCH_H
#include <stdbool.h>
#include <stdint.h>
#include <stdint.h>
#include <stdbool.h>
#define MON_CFG UINT16_C(0x0010)
#define MON_ADC UINT16_C(0x3900)
enum { MON_TOP=9999,MON_ENTER=160,MON_TRIG_WINDOW=560,MON_CLEARED_BY=1450,MON_LOCAL_BY=3850,MON_BOTH_READY_BY=4550,MON_READY_DELAY=2400,MON_READ_BY=7700,MON_DECIDE_BY=9200 };
typedef struct { void *ctx; uint16_t (*ticks)(void*); bool (*wrapped)(void*); uint16_t (*generation)(void*); bool (*write)(void*,uint8_t,uint8_t,uint16_t); bool (*read)(void*,uint8_t,uint8_t,uint8_t,uint32_t*); bool (*local)(void*); bool (*wait)(void*,uint16_t); } mon_io;
typedef struct { uint16_t first,t2,done,tag; uint32_t shunt[2],bus[2]; bool complete; } mon_epoch;
static inline bool mon_time(const mon_io *x,uint16_t end){return !x->wrapped(x->ctx)&&x->ticks(x->ctx)<=end&&!x->wrapped(x->ctx);}
static inline bool mon_rd(const mon_io *x,uint8_t a,uint8_t reg,uint8_t n,uint32_t *v,uint16_t end){return mon_time(x,end)&&x->read(x->ctx,a,reg,n,v)&&mon_time(x,end);}
static inline bool mon_is(const mon_io *x,uint8_t a,uint8_t reg,uint16_t val,uint16_t end){uint32_t v;return mon_rd(x,a,reg,2,&v,end)&&v==val;}
static inline bool mon_acquire(const mon_io *x,mon_epoch *dest){
 if(!dest)return false;
 *dest=(mon_epoch){0};mon_epoch e={0};if(!x||!mon_time(x,MON_ENTER))return false;e.first=x->ticks(x->ctx);e.tag=x->generation(x->ctx);
 for(uint8_t a=0x40;a<=0x41;a++)if(!x->write(x->ctx,a,1,MON_ADC)||!mon_time(x,e.first+MON_TRIG_WINDOW))return false;
 e.t2=x->ticks(x->ctx);/* Conservative skew bound includes BOTH write transactions: no guessing when inside the ACK a conversion actually starts. */
 for(uint8_t a=0x40;a<=0x41;a++)if(!mon_is(x,a,11,0x8001,MON_CLEARED_BY))return false; /* old CNVRF must have cleared BEFORE first possible completion */
 if(!x->local(x->ctx)||!mon_time(x,MON_LOCAL_BY))return false;
 if(x->ticks(x->ctx)<e.t2+MON_READY_DELAY && !x->wait(x->ctx,e.t2+MON_READY_DELAY))return false;
 if(!mon_time(x,MON_LOCAL_BY)||x->ticks(x->ctx)<e.t2+MON_READY_DELAY)return false;
 for(uint8_t a=0x40;a<=0x41;a++)if(!mon_is(x,a,11,0x8003,MON_BOTH_READY_BY))return false;
 for(uint8_t i=0;i<2;i++){
  uint8_t a=0x40+i;
  if(!mon_is(x,a,0,MON_CFG,MON_READ_BY)||!mon_is(x,a,1,MON_ADC,MON_READ_BY)||!mon_rd(x,a,4,3,&e.shunt[i],MON_READ_BY)||!mon_rd(x,a,5,3,&e.bus[i],MON_READ_BY)||!mon_is(x,a,11,0x8001,MON_READ_BY))return false;
 }
 e.done=x->ticks(x->ctx);if(e.done<e.t2||e.tag!=x->generation(x->ctx)||!mon_time(x,MON_READ_BY))return false;e.complete=true;*dest=e;return true;
}
/* Use before the atomic commit of policy outputs; frame compare/CPU reset must invalidate e. */
static inline bool mon_in_frame(const mon_io *x,const mon_epoch *e){return e&&e->complete&&e->tag==x->generation(x->ctx)&&mon_time(x,MON_DECIDE_BY)&&x->ticks(x->ctx)>=e->done;}
#endif
