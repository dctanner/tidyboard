/* Pure state machine, tick = 1.000 ms nominal from external resonator. All inputs in centiamps. */
#ifndef GOVERNOR_H
#define GOVERNOR_H
#include <stdint.h>
#include <stdbool.h>
typedef struct {
    uint16_t cool,burst,startup,lo5,tail,quiet; uint8_t trip,shed,priority,mode,seen,permit,valid_seen;
    bool main_ok,mot_ok,park;
} Gov;
/* Any unexpected main fault is sticky until physical loss of AON. IRQ/host cannot unlock. */
static inline void tick(Gov *s,int16_t p,int16_t v,int16_t m,bool core,bool motor_valid){
    if(s->cool)s->cool--;
    if(s->burst)s->burst--;
    s->main_ok=s->mot_ok=false; s->park=true;
    if(!core && s->seen)s->trip=1; /* main latch was cleared (or path failed); do not pre-arm again */
    if(s->trip)return;
    if(!s->permit){
        if(core||p>18||v>12){s->startup=0;return;}
        if(++s->startup<1200)return;
        s->permit=1;
    }
    s->main_ok=true;
    if(!core)return;
    s->seen=1;
    if(motor_valid && !s->priority && !s->mode && v<440 && m<130){if(++s->lo5>=1000)s->mode=1;}
    else s->lo5=0;
    bool revoke=s->mode && v>=460;
    if(v>=460){s->priority=1;s->mode=0;}
    /* Missing/floating motor pickoff: 47k to ground. Do not latch the inevitable host-off code during startup. */
    if(!motor_valid){if(s->valid_seen)s->shed=1;s->mode=0;s->lo5=0;m=0;}
    else {s->valid_seen=1;if(!s->shed)s->mot_ok=true;}
    bool over=p>=678 || m>=(s->mode?257:147);
    bool peak=p>=781 || v>=710 || (motor_valid && m>=(s->mode?307:207));
    if(over && !s->cool && !s->shed){s->cool=10400;s->burst=920;}
    if(p<662 && (!motor_valid || m<(s->mode?245:135)))s->burst=0; /* no independent second pulse in unused slot */
    if(peak || (over && !s->burst))s->shed=1;
    if(s->shed)s->mot_ok=false;
    /* After motor shed do not leave a 5 V / failed-switch overload supplied. Never oscillate USB. */
    if(s->shed){if(s->tail<24)s->tail++;else if(p>=678 || v>=710 || (motor_valid && m>=147)){s->trip=1;s->main_ok=false;s->mot_ok=false;}}
    if(over || peak || revoke || s->shed || !motor_valid)s->quiet=0;
    else if(s->quiet<200 && p<=670 && m<=(s->mode?252:142))s->quiet++;
    else if(s->quiet<200)s->quiet=0;
    s->park=s->quiet<200; /* min quiet dwell + dead band; clearing does not command movement */
}
#endif
