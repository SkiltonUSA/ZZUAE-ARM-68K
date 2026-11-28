#include <assert.h>
#include <stdio.h>
#include "audio_gap_trace.h"
int main(void){
 struct ua_gap_trace t={0};
 uint8_t pcm[8]={0};unsigned i;
 assert(!ua_gap_signal(pcm,2,0)&&!ua_gap_signal(pcm,2,1));
 pcm[1]=1;assert(ua_gap_signal(pcm,2,0)&&!ua_gap_signal(pcm,2,1));
 pcm[1]=0;pcm[6]=255;assert(ua_gap_signal(pcm,2,0)&&ua_gap_signal(pcm,2,1));
 ua_gap_submit(&t,100,0,0,0); /* Initial priming is not a gap. */
 ua_gap_submit(&t,100,0,1,0);
 ua_gap_submit(&t,50,1,1,0);
 ua_gap_submit(&t,50,1,1,UA_GAP_CLOSING);
 ua_gap_submit(&t,20,0,1,UA_GAP_FORCED);
 assert(t.count==4&&t.frames==320&&t.events[0].frame==100&&t.events[3].frame==300);
 for(i=0;i<4;i++)assert(t.classes[i]==1);
 assert(t.forced==1&&t.closing==1&&t.events[2].flags==11&&t.events[3].flags==5);
 for(i=4;i<UA_GAP_EVENTS+7;i++)ua_gap_submit(&t,1,0,1,0);
 assert(t.count==UA_GAP_EVENTS&&t.dropped==7);
 assert(t.classes[0]==UA_GAP_EVENTS+4);
 puts("PASS audio gap trace: backend precision, transitions, drain context, bounds");
 return 0;
}
