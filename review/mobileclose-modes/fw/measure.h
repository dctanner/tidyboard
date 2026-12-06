/* Compiled identically into the AVR and the bus fault-injection executable. Callbacks include deadlines. */
#pragma once
static uint16_t stamp;
static uint16_t ma(uint16_t raw,uint16_t zero,uint16_t span,uint16_t load){return raw<=zero?0:((uint32_t)(raw-zero)*load+span-1)/span;}
static uint16_t up(uint16_t a,uint16_t off){return a+(a+399)/400+off;}
static bool sense(struct frame *f){uint32_t v,s[2],bus[2];uint16_t pk=adc(0),mt=adc(1),ou=adc(2),ov=adc(3),vb=adc(7);
 if(pk>=1018||mt>=1018||ou>=1018||ov>=1018||vb>=1018)return false;
 f->pack=up(ma(pk,c.pk0,c.pkspan,6000),74); /* 40 bypass, 19 additive, 15 dynamic */
 f->motor=up(ma(mt,c.mt0,c.mtspan,3000),24);f->bootmv=((uint32_t)vb*12500)/c.vbspan;
 f->outmv=((uint32_t)ou*14250)/1024;f->ovpinmv=((uint32_t)ov*2500)/1024;
 for(uint8_t i=0;i<2;i++)if(!eq(0x40+i,0,CFG)||!eq(0x40+i,11,0x8001))return false;
 stamp=NOW();for(uint8_t i=0;i<2;i++)if(!regw(0x40+i,1,TRIG))return false;
 for(uint8_t i=0;i<2;i++){uint8_t a=0x40+i;
  if(!eq(a,11,0x8003)||!regr(a,4,3,&s[i])||!regr(a,5,3,&bus[i])||!eq(a,1,TRIG))return false;
 } /* Verify CONFIG+prior CNVRF low BEFORE trigger; CNVRF high ONLY after both conversions. Read consumes it (ALATCH=1). Validate this trigger's ADC_CONFIG readback, reject continuous/torn samples. Never use MODE alone as completion. */
 for(uint8_t i=0;i<2;i++){
  v=bus[i];if((s[i]&15)||(v&15)||(v&0x800000))return false;
  int32_t counts=s[i]>>4;if(counts&0x80000)counts-=0x100000L;
  if(counts<=-524280L||counts>=524280L)return false;
  int32_t corrected=counts-c.z[i];if(corrected*4000L < -10L*c.span[i])return false;
  /* No reverse current credit. Round reading up to whole mA, then positive per-rail upper = (r+2)/0.9955. */
  uint16_t load=corrected>0?((uint32_t)corrected*4000+c.span[i]-1)/c.span[i]:0;
  f->five+=(((uint32_t)load+FIVE_ZERO_MA)*10000+FIVE_GAIN_DEN-1)/FIVE_GAIN_DEN+FIVE_DYNAMIC_MA; /* +3 mA dynamic per path; conditional, see contract */
  uint32_t mv=((v>>4)*25UL)/128;if(mv>6000)return false;if(i)f->vhost=mv;else f->vcore=mv;
 }return (uint16_t)(NOW()-stamp)<=SOURCE_AGE_TICKS; /* 1.470ms at 2MHz timer; final check after governor */}
