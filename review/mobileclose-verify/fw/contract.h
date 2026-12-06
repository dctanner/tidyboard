/* Monitor/controller joint limits. Unit conversions are dimensioned in timing.py; no received register supplies proof. */
#pragma once
#define SOURCE_TWBR 13u
/* Paired 3900h epochs use MON_DECIDE_BY=9200 and MON_TOP=9999, never single-rail 1.47ms samples. */
#define FIVE_GAIN_DEN 9955UL    /* (1-0.0045)*10000 */
#define FIVE_ZERO_MA 2u
#define FIVE_DYNAMIC_MA 3u      /* 23 uA/ms * 75.1 ms + 1200 uA < 3000 uA */
#define FIVE_SLEW_UA_PER_MS 23u
#define FIVE_RIPPLE_UA 1200u
#define PACK_DYNAMIC_MA 110u /* 1320 uA/ms x 75.1 ms + 8 mA pairwise ripple */
#define MOTOR_DYNAMIC_MA 69u /* 865 uA/ms x 75.0051 ms + 4 mA pairwise ripple */
#define FUTURE_FRAMES 16u       /* >=75.1 ms at fastest permissible clock */
#define MAX_WD_US 25000u
#define MAX_UNLOAD_US 15000u
#define PACK_SLEW 1320u
#define MOTOR_SLEW 865u
#define PACK_RIPPLE_UA 8000u
#define MOTOR_RIPPLE_UA 4000u
struct proof {uint32_t serial, report; uint16_t slew_ua_per_ms,ripple_ua,max_wd_us,unload_us,age_us,pack_slew,motor_slew,pack_ripple,motor_ripple,model_rev;};
static inline bool matches(struct proof p,uint32_t serial){return serial!=0 && p.serial==serial && p.report!=0 && p.slew_ua_per_ms<=FIVE_SLEW_UA_PER_MS && p.ripple_ua<=FIVE_RIPPLE_UA && p.max_wd_us>0 && p.max_wd_us<=MAX_WD_US && p.unload_us>0 && p.unload_us<=MAX_UNLOAD_US && p.age_us>0 && p.age_us<=4603 && p.pack_slew<=PACK_SLEW && p.motor_slew<=MOTOR_SLEW && p.pack_ripple<=PACK_RIPPLE_UA && p.motor_ripple<=MOTOR_RIPPLE_UA && p.model_rev==3;}
