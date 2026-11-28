#include <assert.h>
#include "storage_trace.h"
int main(void){
 for(unsigned i=0;i<US_TRACE_CAPACITY+17;i++)
  us_trace_read((1ull<<32)+512ull*i,512,i*10,7,1);
 assert(us_trace_count==US_TRACE_CAPACITY && us_trace_dropped==17);
 assert(us_trace_entries[0].offset==(1ull<<32));
 assert(us_trace_entries[US_TRACE_CAPACITY-1].elapsed_us==7);
 us_trace_count=1;us_trace_dump();
 puts("PASS bounded storage trace: high offsets, capacity and dropped records");
}
