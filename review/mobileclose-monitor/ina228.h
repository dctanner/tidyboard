/* Inspection-only, no peripheral/pin actuator. Returns CURRENT EVIDENCE, not a RUN bit. */
#ifndef MOBILECLOSE_INA228_H
#define MOBILECLOSE_INA228_H
#include <stdbool.h>
#include <stdint.h>
#define MON_CFG UINT16_C(0x0010) /* 00h ADCRANGE=1, no shunt tempco correction */
#define MON_ADC UINT16_C(0x3900) /* 01h one-shot shunt+bus; both results frozen until retrigger; 540us each, AVG=1. */
#define MON_ACQ_AGE_MAX_US 4272u /* 8500 Timer1 ticks @16MHz/8 -0.5% clock; commit only in the same epoch. NOT the inter-frame horizon. */
typedef struct { uint8_t addr; uint32_t raw_shunt,raw_bus,age_us; uint16_t cfg,adc,mid,did; bool ready,io_ok,cal_ok; int32_t zero_nV,slope_ppm; } rail_frame;
typedef struct { int32_t signed_uA[2]; uint32_t positive_uA,static_upper_uA; uint16_t mV[2]; } rail_evidence;
typedef enum { RAIL_INVALID=0,RAIL_TRANSITION=1,RAIL_PROVEN_LOW=2,RAIL_BOTH_VALID=3 } rail_state;
/* Caller must clear/reobserve CNVRF, coordinate reads, bound total age incl ADC aperture,
 * supply, calibration record/CRC/temp/service life, detect NACK/retried/stuck/invalid state.
 * Untrusted bytes don't set validity flags. 0=>no evidence; consumer must inhibit.
 * Never cast negative measurement to unsigned, use raw CURRENT or a typical ratio.
 */
static inline rail_state dual_probe(const rail_frame *f,rail_evidence *out){
 if(!out)return false;
 *out=(rail_evidence){0}; if(!f)return false; rail_evidence ev={0};
 for(unsigned i=0;i<2;i++){
  if(f[i].addr!=0x40u+i||!f[i].ready||!f[i].io_ok||!f[i].cal_ok||f[i].age_us>MON_ACQ_AGE_MAX_US||f[i].mid!=0x5449||f[i].did!=0x2281||f[i].cfg!=MON_CFG||f[i].adc!=MON_ADC)return false;
  uint32_t v=f[i].raw_bus,s=f[i].raw_shunt;
  if(v>0xffffffu||s>0xffffffu||(v&15u)||(s&15u)||v/16u>28416)return RAIL_INVALID; /* VBUS 195.3125 uV/bit, >5.55 V => fault */
  ev.mV[i]=(uint16_t)((v>>4)*25UL/128UL);
  if(f[i].slope_ppm < -7000 || f[i].slope_ppm > 7000 || f[i].zero_nV < -10000 || f[i].zero_nV > 10000)return false;
  int32_t c=(int32_t)(s>>4); if(c&0x80000)c-=1048576; if(c<=-524286||c>=524286)return false;
  /* nV/count = 625/8. nV/5 mOhm = 0.2 uA. Rounded UP, incl negative. Gain correction multiplies voltage by 1+slope_ppm/1e6. */
  int64_t a=((int64_t)c*625-8*(int64_t)f[i].zero_nV)*(1000000+f[i].slope_ppm),den=40000000;
  int32_t u=(int32_t)(a<0 ? a/den : (a+den-1)/den); if(u< -10000)return false;
  ev.signed_uA[i]=u;if(u>0)ev.positive_uA+=(uint32_t)u;
  if(u> -2000)ev.static_upper_uA+=(uint32_t)(((int64_t)(u+2000)*1000000+995499)/995500);
 }
 *out=ev;
 /* Board-qualified total bus-voltage error <=15mV, including integer rounding. Distinguish known deenergized rails from missing/NACK; neither permits motor run. */
 if(ev.mV[0]<=285 && ev.mV[1]<=285 && ev.static_upper_uA<=100000)return RAIL_PROVEN_LOW;
 if(ev.mV[0]>=4765 && ev.mV[1]>=4765 && ev.mV[0]<=5485 && ev.mV[1]<=5485)return RAIL_BOTH_VALID;
 return RAIL_TRANSITION;
}
static inline bool dual_current(const rail_frame *f,rail_evidence *out){return dual_probe(f,out)==RAIL_BOTH_VALID;}
/* Evaluates only this cap dimension; cannot grant RUN. Actual commissioned slope, gate-tail and
 * watchdog-off limits must be validity-checked by the assembly-specific supervisor. No defaults. */
static inline bool rail_cap_ok(const rail_frame *f,bool usb,bool trajectory_qualified,uint32_t sum_slew_mA_s,uint32_t gate_us,uint32_t wd_off_us){
 rail_evidence e; if(!trajectory_qualified||!dual_current(f,&e)||gate_us>10000000UL||wd_off_us>10000000UL)return false;
 uint32_t horizon=9297UL+gate_us+wd_off_us; uint64_t guard=((uint64_t)sum_slew_mA_s*horizon+999)/1000; /* mA/s * us /1000 = uA */
 return guard+(uint64_t)e.static_upper_uA<=(usb?7000000UL:4500000UL);
}
#endif
