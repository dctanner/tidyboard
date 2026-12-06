/* Simulator-only cycle experiment. NO DDR writes, no granting hardware, no calibration image.
 * Real AVR machine instructions for epoch, codec & ring/lookahead, Timer1/8. Peripheral transactions
 * occupy explicit wall-time slots, not full TWI/ADC/interrupt WCET or a clock-stretch guarantee. */
#include <avr/io.h>
#include "governor.h"
static struct {uint16_t pk0,pkspan,mt0,mtspan,vbspan;int32_t z[2],span[2];} c={0,614,0,614,838,{0,0},{256000,256000}};
#include "measure.h"
static struct gov g;static uint16_t generation=1,trigger[2];static uint8_t status[2];
volatile uint16_t stamps[8];volatile uint8_t done;
static uint16_t ticks(void*x){(void)x;return TCNT1;}static bool wrap(void*x){(void)x;return TIFR1&_BV(OCF1A);}static uint16_t gen(void*x){(void)x;return generation;}
static bool waitto(void*x,uint16_t t){(void)x;while(TCNT1<t&&!wrap(0)){}return !wrap(0);}static bool cost(uint16_t n){return waitto(0,TCNT1+n);}
static bool wr(void*x,uint8_t a,uint8_t r,uint16_t v){(void)x;if(!cost(225)||r!=1||v!=MON_ADC)return false;trigger[a&1]=TCNT1;status[a&1]=0;return true;}
static bool rd(void*x,uint8_t a,uint8_t r,uint8_t n,uint32_t*v){(void)x;if(!cost(n==2?275:330))return false;unsigned i=a&1;
 if(r==11){bool ready=!status[i]&&TCNT1>=trigger[i]+2260;*v=0x8001|(ready?2:0);if(ready)status[i]=1;}else if(r==0)*v=MON_CFG;else if(r==1)*v=MON_ADC;else if(r==4)*v=3100UL*64*16;else if(r==5)*v=26368UL<<4;else return false;return true;}
static bool local(void*x){(void)x;return cost(2100);}static const mon_io io={0,ticks,wrap,gen,wr,rd,local,waitto};
int main(void){init(&g);for(unsigned j=0;j<BUCKETS;j++)g.bin[j]=6600;g.sum=(uint64_t)BUCKETS*6600*6600;g.main_ready=g.mot_ready=g.runpg=true;g.credit=MAXCREDIT;g.locked=0;struct frame f={.valid=true,.warn=true,.beat=true,.clear=true,.armed=true,.pg=true,.core=true,.slot=true};struct local_raw r={655,250,869,450,846};OCR1A=MON_TOP;TCNT1=0;TIFR1=_BV(OCF1A);TCCR1B=_BV(WGM12)|_BV(CS11);mon_epoch e;
 if(!mon_acquire(&io,&e)){done=1;for(;;){}}stamps[0]=e.t2;stamps[1]=e.done;if(!decode(&f,&e,r)){done=2;for(;;){}}stamps[2]=TCNT1;tick(&g,f);stamps[3]=TCNT1;stamps[4]=g.pulse;stamps[5]=f.pack;stamps[6]=f.motor;stamps[7]=f.five;done=(mon_in_frame(&io,&e)&&g.pulse==PEAK&&g.mot_ready)?10:3;for(;;){} }
