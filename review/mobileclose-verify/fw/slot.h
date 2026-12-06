/* J940.5 open drain, idle HIGH. Request low 2..6 frames then RELEASE; a held request never starts a ticket.
 * A granted ticket alone schedules LOW HIGH LOW HIGH. During reply and until observed idle high again,
 * disregard echoes/new requests. Advisory for a constrained load; no control software can set a grant. */
#pragma once
#include <stdbool.h>
#include <stdint.h>
struct slot_wire {uint8_t low,phase;bool inhibit;};
static inline bool request(struct slot_wire *s,bool low){
 if(s->phase)return false;
 if(s->inhibit){if(!low)s->inhibit=false;return false;}
 if(low){if(s->low<7)s->low++;return false;}
 bool ok=s->low>=2&&s->low<=6;s->low=0;return ok;
}
static inline bool reply(struct slot_wire *s,bool granted,bool alive){
 if(!alive){s->phase=s->low=0;s->inhibit=true;return false;}
 if(granted){s->phase=4;s->low=0;s->inhibit=true;}
 if(!s->phase)return false;
 return !(s->phase--&1u);
}
