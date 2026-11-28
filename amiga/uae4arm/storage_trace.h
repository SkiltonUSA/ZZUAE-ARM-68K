#pragma once
/* Diagnostic-only bounded host trace. Printing happens after disk close. */
#include <stdint.h>
#include <stdio.h>
#define US_TRACE_CAPACITY 2048u
struct us_trace_entry {
 uint64_t offset;
 unsigned bytes,start_us,elapsed_us,ok;
};
static struct us_trace_entry us_trace_entries[US_TRACE_CAPACITY];
static unsigned us_trace_count,us_trace_dropped;
static void us_trace_read(uint64_t offset,unsigned bytes,unsigned start,
                          unsigned elapsed,int ok){
 if(us_trace_count==US_TRACE_CAPACITY){us_trace_dropped++;return;}
 struct us_trace_entry *entry=&us_trace_entries[us_trace_count++];
 entry->offset=offset;entry->bytes=bytes;entry->start_us=start;
 entry->elapsed_us=elapsed;entry->ok=ok;
}
static void us_trace_dump(void){
 for(unsigned i=0;i<us_trace_count;i++){
  const struct us_trace_entry *e=&us_trace_entries[i];
  printf("USB_READ high=%u offset=%u bytes=%u start_us=%u elapsed_us=%u ok=%u\n",
   (unsigned)(e->offset>>32),(unsigned)e->offset,e->bytes,e->start_us,e->elapsed_us,e->ok);
 }
 printf("USB_TRACE recorded=%u dropped=%u\n",us_trace_count,us_trace_dropped);
}
