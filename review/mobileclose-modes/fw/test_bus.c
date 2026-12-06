/* Inject register-level faults at the same acquisition boundary compiled on AVR. Not an I2C electrical model. */
#include <assert.h>
#include <stdio.h>
#include "governor.h"
#define CFG 16u
#define TRIG 0x3000u
static struct {uint16_t pk0,pkspan,mt0,mtspan,vbspan;int32_t z[2],span[2];} c={0,614,0,614,838,{0,0},{256000,256000}};
static uint16_t time,regs[2][12],ar[8],excess;static uint32_t sh[2],bus[2];static bool nack,stuck,newready,wrongchan;
#define NOW() time
static uint16_t adc(uint8_t m){return ar[m];}
static bool regw(uint8_t a,uint8_t r,uint16_t v){time+=120;if(nack||a<0x40||a>0x41)return false;regs[a&1][r]=v;regs[a&1][11]=newready?0x8003:0x8001;return true;}
static bool regr(uint8_t a,uint8_t r,uint8_t n,uint32_t *v){if(a<0x40||a>0x41||n!=3||nack)return false;*v=r==4?sh[a&1]:bus[a&1];time+=180+excess;return !wrongchan;}
static bool eq(uint8_t a,uint8_t r,uint16_t v){time+=150;uint16_t val=regs[a&1][r];if(r==11&&!stuck)regs[a&1][r]&=~2u;return val==v;}
#include "measure.h"
static void cold(void){time=0;for(unsigned i=0;i<2;i++){regs[i][0]=CFG;regs[i][1]=TRIG;sh[i]=(uint32_t)(i?850:3590)*64*16;bus[i]=(25600UL<<4);}newready=true;stuck=nack=wrongchan=false;excess=0;ar[0]=600;ar[1]=510;ar[2]=860;ar[3]=460;ar[7]=842;}
static bool get(struct frame *f){*f=(struct frame){0};return sense(f);}
int main(void){struct frame f;cold();assert(get(&f)&&f.five>4440&&f.five<=4500&&f.vcore==5000);regs[1][0]=0;assert(!get(&f));cold();regs[0][1]=0;assert(!get(&f));cold();newready=false;assert(!get(&f));cold();stuck=true;assert(!get(&f));cold();nack=true;assert(!get(&f));cold();excess=900;assert(!get(&f));cold();sh[1]=(0x100000UL-641)<<4;assert(!get(&f));cold();sh[1]=(0x100000UL-630)<<4;assert(get(&f)&&f.five>3590);cold();sh[0]=524287UL<<4;assert(!get(&f));cold();bus[1]=0x800000;assert(!get(&f));cold();ar[1]=1023;assert(!get(&f));cold();sh[0]|=1;assert(!get(&f));puts("pass: actual acquisition callbacks checked against reset, NACK, stale ready, sticky flags, timeouts, reverse, saturation, reserved bits, rail voltage & ADC faults");}
