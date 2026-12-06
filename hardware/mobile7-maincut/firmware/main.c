/* Offline candidate only; no pack/host programming. Blank EEPROM is deliberately fail-closed. */
#include <avr/io.h>
#include <avr/eeprom.h>
#include <avr/wdt.h>
#include <util/crc16.h>
#include <stdint.h>
#include "governor.h"
/* Packed little-endian PCB-specific calibration, written only with pack/loads absent.
 * Offsets at zero, ADC deltas at 6.000A/6.000A/2.000A reference fixture.
 * CRC-16/IBM, init FFFF, all preceding bytes. No operational defaults. */
typedef struct __attribute__((packed)){uint16_t tag,z[3],span[3],crc;} Cal;
static Cal EEMEM nv;static Cal c;static Gov g;
static bool valid(void){uint16_t crc=0xffff;for(uint8_t i=0;i<sizeof(Cal)-2;i++)crc=_crc16_update(crc,((uint8_t*)&c)[i]);
 return c.tag==0x37a1 && c.crc==crc && c.z[0]<8 && c.z[1]<8 && c.z[2]>=304 && c.z[2]<=322 && c.span[0]>=588 && c.span[0]<=612 && c.span[1]>=588 && c.span[1]<=612 && c.span[2]>=96 && c.span[2]<=104;}
static uint16_t convert(uint8_t channel){ADMUX=_BV(REFS0)|channel;ADCSRA|=_BV(ADSC);while(ADCSRA&_BV(ADSC)){};(void)ADC; /* discard first sample after mux */
 ADCSRA|=_BV(ADSC);while(ADCSRA&_BV(ADSC)){};return ADC;}
static int16_t scale(uint8_t i,uint16_t raw){return ((int32_t)raw-c.z[i])*(i==2?200:600)/c.span[i];}
/* Output-only low or Z: loss of the AVR immediately biases both block gates ON, PARK asserted, mode USB. */
static void outputs(void){DDRA=(g.mot_ok?_BV(PA4):0)|(g.main_ok?_BV(PA5):0)|(g.mode && g.mot_ok?_BV(PA6):0);
 DDRB=!g.park?_BV(PB2):0;}
static void stop(void){DDRA=DDRB=0;for(;;){wdt_reset();}}
int main(void){PORTA=PORTB=DDRA=DDRB=0; MCUSR=0;wdt_enable(WDTO_30MS);
 eeprom_read_block(&c,&nv,sizeof(c));if(!valid())stop();
 DIDR0=_BV(ADC0D)|_BV(ADC1D)|_BV(ADC2D)|_BV(ADC3D);
 ADCSRA=_BV(ADEN)|_BV(ADPS2)|_BV(ADPS1); /* /64 =125 kHz. See Table 16-3 for AREF mux. */
 (void)convert(1);TCCR1B=_BV(WGM12)|_BV(CS11);OCR1A=999; /* 8 MHz /8/1000 */
 for(;;){while(!(TIFR1&_BV(OCF1A))){};TIFR1=_BV(OCF1A);
  uint16_t x=convert(1),y=convert(2),z=convert(3);int16_t p=scale(0,x),v=scale(1,y),m=scale(2,z);
  bool core=PINA&_BV(PA7),mv=z>=275 && z<=650; /* ~ -0.75 to +6.75 A; not an energy dump */
  if(x>=1000 || y>=1000)g.trip=1;
  /* With core on and reasonable inputs, energy cannot emerge from a persistently zero pack reading.
   * Leave precise cross-channel power consistency, fast reverse events to independent qualification. */
  if(core && (p<10 && (v>100 || (mv && m>100))))g.trip=1;
  tick(&g,p,v,m,core,mv);if(TIFR1&_BV(OCF1A))stop();outputs();wdt_reset();
 }
}
