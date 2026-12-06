/* Inject register-level faults at the same acquisition boundary compiled on AVR. Not an I2C electrical model. */
#include <assert.h>
#include <stdio.h>
#include "governor.h"
#define CFG 16u
#define TRIG 0x3000u
static struct {uint16_t pk0,pkspan,mt0,mtspan,vbspan;int32_t z[2],span[2];} c={0,614,0,614,838,{0,0},{256000,256000}};
static uint16_t time,regs[2][12],ar[8],excess;static uint32_t sh[2],bus[2];static bool nack,stuck,newready,wrongchan,badmode;static uint16_t due[2];
#define NOW() time
static uint16_t adc(uint8_t m){return ar[m];}
static bool regw(uint8_t a,uint8_t r,uint16_t v){time+=202;if(nack||a<0x40||a>0x41)return false;regs[a&1][r]=badmode?0xB900:v;regs[a&1][11]&=~2u;due[a&1]=time+320;return true;}
static bool regr(uint8_t a,uint8_t r,uint8_t n,uint32_t *v){if(a<0x40||a>0x41||n!=3||nack)return false;*v=r==4?sh[a&1]:bus[a&1];time+=297+excess;return !wrongchan;}
static bool eq(uint8_t a,uint8_t r,uint16_t v){time+=250;uint8_t i=a&1;if(due[i]&&time>=due[i]&&newready){regs[i][11]|=2;due[i]=0;}uint16_t val=regs[i][r];if(r==11&&!stuck)regs[a&1][r]&=~2u;return val==v;}
#include "measure.h"
static void cold(void){time=0;for(unsigned i=0;i<2;i++){due[i]=0;regs[i][0]=CFG;regs[i][1]=TRIG;regs[i][11]=0x8001;sh[i]=(uint32_t)(i?850:3590)*64*16;bus[i]=(25600UL<<4);}newready=true;stuck=nack=wrongchan=badmode=false;excess=0;ar[0]=600;ar[1]=510;ar[2]=860;ar[3]=460;ar[7]=842;}
static bool get(struct frame *f){*f=(struct frame){0};return sense(f);}
static uint32_t highrail(uint32_t mA){/* worst high static sign to count precision; show the guarded applied-current interiors */return ((mA*10045UL*64+9999)/10000+128)<<4;}
static void applied(void){struct frame f;cold();sh[0]=highrail(3590);sh[1]=highrail(850);ar[1]=491;assert(get(&f)&&f.five==4496&&f.motor<2500);/* ~2.38A mission + adverse indicated error */
 cold();sh[0]=highrail(3359);sh[1]=highrail(3561);assert(get(&f)&&f.five==7000);/* both-host envelope, zero remaining arithmetic margin */
 cold();sh[0]=highrail(3600);sh[1]=highrail(900);ar[1]=512;assert(get(&f)&&f.five>4500&&f.motor>2500);/* strict endpoint counterexample */
 cold();sh[0]=3500UL*64*16;sh[1]=3580UL*64*16;assert(get(&f)&&f.five>7000);}
int main(void){applied();struct frame f;cold();assert(get(&f)&&f.five>4440&&f.five<=4500&&f.vcore==5000);regs[1][0]=0;assert(!get(&f));cold();badmode=true;assert(!get(&f));cold();newready=false;assert(!get(&f));cold();stuck=true;regs[1][11]=0x8003;assert(!get(&f));cold();stuck=true;assert(get(&f));assert(!get(&f));cold();regs[0][11]=0x8000;assert(!get(&f));cold();nack=true;assert(!get(&f));cold();excess=900;assert(!get(&f));cold();sh[1]=(0x100000UL-641)<<4;assert(!get(&f));cold();sh[1]=(0x100000UL-630)<<4;assert(get(&f)&&f.five>3590);cold();sh[0]=524287UL<<4;assert(!get(&f));cold();bus[1]=0x800000;assert(!get(&f));cold();ar[1]=1023;assert(!get(&f));cold();sh[0]|=1;assert(!get(&f));puts("pass: actual acquisition callbacks checked against reset, NACK, stale ready, sticky flags, timeouts, reverse, saturation, reserved bits, rail voltage & ADC faults");}
