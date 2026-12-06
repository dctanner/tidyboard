#include <assert.h>
#include <stdio.h>
#include "governor.h"
static struct {uint16_t pk0,pkspan,mt0,mtspan,vbspan;int32_t z[2],span[2];} c={0,614,0,614,838,{0,0},{256000,256000}};
#include "measure.h"
int main(void){mon_epoch e={.complete=true,.shunt={3200UL*64*16,3400UL*64*16},.bus={25600UL<<4,26368UL<<4}};struct frame f={0};struct local_raw r={648,279,861,450,845};assert(decode(&f,&e,r)&&f.five<7000&&f.five>6600&&hotbus(f.vhost));
 e.shunt[1]=(0x100000UL-641)<<4;assert(!decode(&f,&e,r));e.shunt[1]=(0x100000UL-630)<<4;assert(decode(&f,&e,r)&&f.five>3200);e.shunt[1]=524287UL<<4;assert(!decode(&f,&e,r));e.shunt[1]=0x80000UL<<4;assert(!decode(&f,&e,r));e.shunt[1]=1;assert(!decode(&f,&e,r));e.shunt[1]=0;e.bus[1]=0;assert(decode(&f,&e,r)&&!hotbus(f.vhost));assert(!hotbus(4750)&&!hotbus(5500)&&hotbus(4765)&&hotbus(5485));e.bus[1]=28417UL<<4;assert(!decode(&f,&e,r));e.bus[1]=26368UL<<4;r.mt=1023;assert(!decode(&f,&e,r));r.mt=0;e.complete=false;assert(!decode(&f,&e,r));puts("pass: 20-bit reverse, no cancellation credit, saturation, reserved, no late or overrange measurements, both voltage guard bands and local clipping");}
