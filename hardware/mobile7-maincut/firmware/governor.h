/* Aggregate governor only. No motor telemetry or host messages participate in protection. */
#ifndef GOVERNOR_H
#define GOVERNOR_H
#include <stdint.h>
#include <stdbool.h>
typedef struct {
    uint16_t cool,burst,startup,lo5,tail,quiet,settle;
    uint8_t trip,shed,priority,mode,seen,permit,ready;
    bool main_ok,mot_ok,park;
} Gov;
/* Tick 1 ms nominal; p,v in centiamps of measured pack and complete 5V rail. */
static inline void tick(Gov *s,int16_t p,int16_t v,bool core){
    if(s->cool)s->cool--;
    if(s->burst)s->burst--;
    s->main_ok=s->mot_ok=false; s->park=true;
    if(!core && s->seen)s->trip=1;
    if(s->trip)return;
    if(!s->permit){
        if(core||p>18||v>12){s->startup=0;return;}
        if(++s->startup<1200)return;
        s->permit=1;
    }
    s->main_ok=true;
    if(!core)return;
    s->seen=1;
    if(!s->ready){if(p<=670 && v<710){if(++s->settle>=1000)s->ready=1;}else s->settle=0;}
    if(!s->priority && !s->mode && v<440){if(++s->lo5>=1000)s->mode=1;}
    else s->lo5=0;
    bool revoke=s->mode && v>=460;
    if(v>=460){s->priority=1;s->mode=0;}
    bool over=p>=678,peak=p>=781 || v>=710;
    if(over && !s->cool && !s->shed){s->cool=10400;s->burst=920;}
    if(p<662)s->burst=0; /* unused burst time cannot be banked */
    if(peak || (over && !s->burst))s->shed=1;
    s->mot_ok=s->ready&&!s->shed; /* release only a veto; motor latch must independently permit */
    /* If shed doesn't clear the aggregate fault, disconnect main even if motor switch failed closed. */
    if(s->shed){if(s->tail<24)s->tail++;else if(p>=678 || v>=710){s->trip=1;s->main_ok=false;s->mot_ok=false;}}
    if(over || peak || revoke || s->shed || !s->ready)s->quiet=0;
    else if(s->quiet<200 && p<=670)s->quiet++;
    else if(s->quiet<200)s->quiet=0;
    s->park=s->quiet<200;
}
#endif
