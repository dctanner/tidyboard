/* ATmega328P-AU inspection build. Failure defaults to asserted Q940/Q941 gates. No flash recipe. */
#include <avr/io.h>
#include <avr/eeprom.h>
#include <avr/pgmspace.h>
#include <avr/wdt.h>
#include <avr/interrupt.h>
#include <util/twi.h>
#include <util/crc16.h>
#include <string.h>
#include "governor.h"
#define B(n) _BV(n)
#define hz 16000000UL
#define CFG 0x0010u
#define TRIG 0x3000u
static struct gov g;
/* Per-assembly calibration in raw ADC counts. Analog pack@6A, cable@3A; INA counts @4A/5mOhm; VBAT-divider @12.500V. No nominal fallbacks. */
struct __attribute__((packed)) cal {uint32_t tag,serial;uint16_t pk0,pkspan,mt0,mtspan,vbspan;int32_t z[2],span[2];uint16_t crc;};static struct cal c;static struct cal EEMEM nv;
/* No measured hot-harness/discharge/clock report exists. Empty read-only authorization table: calibration alone must NEVER enable this inspection article. Real entries require a separately reviewed build, matching physical assembly and installed load profile. */
static const struct proof authorized[] PROGMEM={{0}};
static bool installed(uint32_t serial){struct proof p;for(unsigned i=0;i<sizeof(authorized)/sizeof(*authorized);i++){memcpy_P(&p,&authorized[i],sizeof(p));if(matches(p,serial))return true;}return false;}
static volatile uint8_t completed,watch_frames,lostpg;static volatile bool pgarmed;
static void halt(void){DDRD&=~(B(PD5)|B(PD6));for(;;){} } /* watchdog resets from independent 128kHz domain */
static void deadline(void){if(TIFR1&B(OCF1A))halt();}
static bool calok(void){uint16_t crc=0xffff;for(unsigned i=0;i<sizeof(c)-2;i++)crc=_crc16_update(crc,((uint8_t*)&c)[i]);return c.tag==0x47563431ul && c.serial && c.serial!=UINT32_MAX && c.crc==crc && c.pk0<=12&&c.mt0<=12 && c.pkspan>=590&&c.pkspan<=638&&c.mtspan>=590&&c.mtspan<=638&&c.vbspan>=818&&c.vbspan<=858 && c.span[0]>=250000&&c.span[0]<=262000&&c.span[1]>=250000&&c.span[1]<=262000&&c.z[0]>=-512&&c.z[0]<=512&&c.z[1]>=-512&&c.z[1]<=512;}
ISR(INT0_vect){/* Falling PG after first good assertion: destroy U931 grant asynchronously while system PG is still low. */if(pgarmed){DDRD&=~B(PD6);lostpg=1;}}
ISR(WDT_vect){/* independent oscillator checks COMPLETED frames; reset mode remains armed if this ISR never executes */
 static uint8_t prev;uint8_t now=completed,n=now-prev;prev=now;watch_frames=0;
 if(n<2 || n>5)halt();
 WDTCSR|=B(WDIE);}
static bool waittw(uint8_t code){while(!(TWCR&B(TWINT)))deadline();return TW_STATUS==code;}
static bool start(bool rep){TWCR=B(TWINT)|B(TWSTA)|B(TWEN);return waittw(rep?TW_REP_START:TW_START);}
static bool send(uint8_t data,uint8_t st){TWDR=data;TWCR=B(TWINT)|B(TWEN);return waittw(st);}
static void stop(void){TWCR=B(TWINT)|B(TWSTO)|B(TWEN);while(TWCR&B(TWSTO))deadline();}
static bool regw(uint8_t a,uint8_t r,uint16_t v){bool ok=start(false)&&send(a<<1,TW_MT_SLA_ACK)&&send(r,TW_MT_DATA_ACK)&&send(v>>8,TW_MT_DATA_ACK)&&send(v,TW_MT_DATA_ACK);stop();return ok;}
static bool regr(uint8_t a,uint8_t r,uint8_t n,uint32_t *v){bool ok=start(false)&&send(a<<1,TW_MT_SLA_ACK)&&send(r,TW_MT_DATA_ACK)&&start(true)&&send((a<<1)|1,TW_MR_SLA_ACK);*v=0;while(ok&&n){--n;TWCR=B(TWINT)|B(TWEN)|(n?B(TWEA):0);ok=waittw(n?TW_MR_DATA_ACK:TW_MR_DATA_NACK);*v=(*v<<8)|TWDR;}stop();return ok;}
static bool eq(uint8_t a,uint8_t r,uint16_t expect){uint32_t v;return regr(a,r,2,&v)&&v==expect;}
static uint16_t adc(uint8_t mux){ADMUX=mux;for(uint8_t j=0;j<2;j++){ADCSRA|=B(ADSC);while(ADCSRA&B(ADSC))deadline();}return ADC;}
#define NOW() TCNT1
#include "measure.h"
int main(void){PORTD=0;DDRD=0;MCUSR=0;wdt_enable(WDTO_15MS);PORTB=B(PB1)|B(PB2);DDRB=B(PB3); /* alternating physical contact excitation; parked only if returned challenge tracks */
 PORTD=B(PD7);DIDR0=B(ADC0D)|B(ADC1D)|B(ADC2D)|B(ADC3D);TWSR=0;TWBR=SOURCE_TWBR;TWCR=B(TWEN); /* /42, nominal 380.95kHz; max <400kHz under crystal bound */
 ADCSRA=B(ADEN)|B(ADPS2)|B(ADPS1)|B(ADPS0);OCR1A=9999;TCCR1B=B(WGM12)|B(CS11);TIFR1=B(OCF1A);EICRA=B(ISC01);EIFR=B(INTF0);EIMSK=B(INT0);sei();
 eeprom_read_block(&c,&nv,sizeof(c));if(!calok()||!installed(c.serial))halt();init(&g);
 for(uint8_t a=0x40;a<=0x41;a++){uint32_t id;if(!eq(a,0x3e,0x5449)||!regr(a,0x3f,2,&id)||(id>>4)!=0x228||!regw(a,0,CFG)||!regw(a,11,0x8000)||!regw(a,1,TRIG))halt();
  /* Discard one genuine warm-up conversion. Poll only cleared/not-ready; timeout, wrong flags or trim fault never arms. */
  uint32_t diag;do{if(!regr(a,11,2,&diag)||(diag!=0x8003 && diag!=0x8001))halt();deadline();}while(diag!=0x8003);
 }
 wdt_reset();WDTCSR|=B(WDIE);bool prevbeat=false;uint8_t age=255,edges=0;uint16_t parkshift=0;
 for(;;){while(!(TIFR1&B(OCF1A))){}TIFR1=B(OCF1A);struct frame f={0};f.valid=sense(&f);uint8_t b=PINB,d=PIND;
  bool ex=PORTB&B(PB3),ret=b&B(PB4);parkshift=(parkshift<<1)|(ex==ret);f.park=parkshift==0xffff;PORTB^=B(PB3);
  bool beat=!!(b&B(PB1));if(beat!=prevbeat){edges=(age>=2&&age<=8)?(edges<4?edges+1:4):0;age=0;}else if(age<255)age++;prevbeat=beat;f.beat=age<=8&&edges>=4;
  f.slot=!(b&B(PB2));f.mobile=!(d&B(PD7));f.arm=d&B(PD3);f.core=d&B(PD4);f.armed=b&B(PB0);f.warn=d&B(PD0);f.clear=d&B(PD1);f.pg=d&B(PD2);f.pgfell=lostpg;
  /* Board-only cross checks: uncalibrated/stuck ADC cannot prove safety. Gross power without pack response is invalid. */
  if(f.core&&f.five>1000&&f.pack<200)f.valid=false;
  tick(&g,f);deadline();cli();if((uint16_t)(NOW()-stamp)>SOURCE_AGE_TICKS)stopall(&g);if(lostpg)stopmot(&g);pgarmed=g.runpg;if(!pgarmed)lostpg=0;
  if(g.main_ready)DDRD|=B(PD5);else DDRD&=~B(PD5);if(g.mot_ready)DDRD|=B(PD6);else DDRD&=~B(PD6);if(++watch_frames>6)halt();completed++;sei();
 }
}
