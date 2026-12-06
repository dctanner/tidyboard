/* Monitor/controller joint limits. Unit conversions are dimensioned in timing.py; no received register supplies proof. */
#pragma once
#define SOURCE_TWBR 13u
#define SOURCE_AGE_TICKS 2940u  /* 0.5 us nominal Timer1 tick */
#define FIVE_GAIN_DEN 9955UL    /* (1-0.0045)*10000 */
#define FIVE_ZERO_MA 2u
#define FIVE_DYNAMIC_MA 3u      /* 28 uA/ms * 62 ms + 1200 uA < 3000 uA */
#define FIVE_SLEW_UA_PER_MS 28u
#define FIVE_RIPPLE_UA 1200u
#define FUTURE_FRAMES 13u       /* >=62 ms at fastest permissible clock */
struct proof {uint32_t serial, report; uint16_t slew_ua_per_ms,ripple_ua,max_wd_us,unload_us,age_us;};
static inline bool matches(struct proof p,uint32_t serial){return serial!=0 && p.serial==serial && p.report!=0 && p.slew_ua_per_ms<=FIVE_SLEW_UA_PER_MS && p.ripple_ua<=FIVE_RIPPLE_UA && p.max_wd_us>0 && p.max_wd_us<=25000 && p.unload_us>0 && p.unload_us<=5000 && p.age_us>0 && p.age_us<=1500;}
