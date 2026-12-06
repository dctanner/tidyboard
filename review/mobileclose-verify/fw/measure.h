/* Common to target acquisition/atomic arbiter and register-level tests. Epoch is reset per frame. */
#pragma once
#include "epoch.h"
static inline uint16_t ma(uint16_t raw,uint16_t zero,uint16_t span,uint16_t ref){return raw<=zero?0:((uint32_t)(raw-zero)*ref+span-1)/span;}
static inline uint16_t upper(uint16_t indicated,uint8_t zero,uint16_t den){return (((uint32_t)indicated+zero)*10000+den-1)/den;}
struct local_raw {uint16_t pk,mt,out,ov,vb;};
static inline bool decode(struct frame *f,const mon_epoch *e,struct local_raw r){
 if(!e->complete||r.pk>=1018||r.mt>=1018||r.out>=1018||r.ov>=1018||r.vb>=1018)return false;
 /* Screened ADC errors ±0.25% of true plus 19mA incl quantization. Distinct trajectory reserves.
    Bypass goes in once, upstream of R934. Reverse/branch cancellation has no certified coverage. */
 uint16_t pk=ma(r.pk,c.pk0,c.pkspan,6000);f->pack=upper(pk,19,9975)+PACK_DYNAMIC_MA+40;
 uint16_t low=pk>20?((uint32_t)(pk-20)*10000)/10025:0;f->pack_lower=low>PACK_DYNAMIC_MA?low-PACK_DYNAMIC_MA:0;
 f->motor=upper(ma(r.mt,c.mt0,c.mtspan,3000),19,9975)+MOTOR_DYNAMIC_MA;
 f->bootmv=(uint32_t)r.vb*12500/c.vbspan;f->outmv=(uint32_t)r.out*14250/1024;f->ovpinmv=(uint32_t)r.ov*2500/1024;
 f->five=0;
 for(uint8_t i=0;i<2;i++){
  uint32_t s=e->shunt[i],v=e->bus[i];if(s>0xffffffUL||v>0xffffffUL||(s&15)||(v&15)||(v>>4)>28416)return false;
  int32_t counts=s>>4;if(counts&0x80000)counts-=0x100000L;
  if(counts<=-524280L||counts>=524280L)return false;
  int32_t corrected=counts-c.z[i];if(corrected*4000L < -10L*c.span[i])return false;
  uint16_t load=corrected>0?((uint32_t)corrected*4000+c.span[i]-1)/c.span[i]:0;
  f->five+=upper(load,FIVE_ZERO_MA,FIVE_GAIN_DEN)+FIVE_DYNAMIC_MA;
  uint16_t mv=((v>>4)*25UL)/128;if(i)f->vhost=mv;else f->vcore=mv;
 }return true;
}
