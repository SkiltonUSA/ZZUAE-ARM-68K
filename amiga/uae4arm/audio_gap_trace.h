/* GPL-3.0-or-later. Diagnostic only; sample positions are not wall time. */
#pragma once
#include <stdint.h>
#define UA_GAP_EVENTS 1024u
#define UA_GAP_PREVIOUS_SIGNAL 1u
#define UA_GAP_NEXT_SIGNAL 2u
#define UA_GAP_FORCED 4u
#define UA_GAP_CLOSING 8u
struct ua_gap_event { uint32_t frame, flags; };
struct ua_gap_trace {
 uint32_t frames, previous_signal, count, dropped, classes[4], forced, closing;
 struct ua_gap_event events[UA_GAP_EVENTS];
};
/* Inspect what this backend delivers: Paula uses the high signed byte of each
 * big-endian channel, while AHI retains both bytes. Nonzero is not audibility. */
static inline unsigned ua_gap_signal(const uint8_t *pcm,unsigned frames,unsigned paula){
 unsigned i;
 for(i=0;i<frames*4u;i+=paula?2u:1u)if(pcm[i])return 1;
 return 0;
}
/* Worker-owned; no allocation, clock, printing or shared ARM-memory access. */
static inline void ua_gap_submit(struct ua_gap_trace *t,uint32_t frames,
 unsigned signal,unsigned gap,unsigned context){
 if(gap){
  uint32_t flags=(t->previous_signal?UA_GAP_PREVIOUS_SIGNAL:0u)|
    (signal?UA_GAP_NEXT_SIGNAL:0u)|context;
  t->classes[flags&3u]++;
  if(flags&UA_GAP_FORCED)t->forced++;
  if(flags&UA_GAP_CLOSING)t->closing++;
  if(t->count<UA_GAP_EVENTS){
   t->events[t->count].frame=t->frames;
   t->events[t->count++].flags=flags;
  }else t->dropped++;
 }
 t->frames+=frames;t->previous_signal=signal!=0;
}
