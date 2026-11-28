#include <assert.h>
#include <stdio.h>
#include "usb_read_cache.h"
static struct zu_read_cache cache;
struct disk {uint64_t total;unsigned calls,last_bytes,fail;};
static unsigned char pattern(uint64_t a){return (unsigned char)(a^(a>>9)^(a>>32));}
static int read_disk(void *context,uint64_t offset,void *data,unsigned bytes){
 struct disk *d=context;d->calls++;d->last_bytes=bytes;
 assert(bytes && !(bytes&511) && bytes<=ZU_CACHE_BYTES);
 assert(offset<=d->total && bytes<=d->total-offset);
 memset(data,0xcc,bytes);
 if(d->fail==3)return -1;
 if(d->fail==2 || (d->fail==1 && bytes>512))return 0;
 for(unsigned i=0;i<bytes;i++)((unsigned char*)data)[i]=pattern(offset+i);
 return 1;
}
static void check(struct disk*d,uint64_t offset,unsigned bytes){
 const unsigned char*p=zu_cache_read(&cache,d,d->total,offset,bytes,read_disk);
 assert(p);
 for(unsigned i=0;i<bytes;i++)assert(p[i]==pattern(offset+i));
}
int main(void){
 struct disk d={(1ull<<32)+1048576,0,0,0};zu_cache_init(&cache);
 check(&d,(1ull<<32)+512,512);assert(d.last_bytes==2048);
 check(&d,(1ull<<32)+1024,1024);assert(d.calls==1 && cache.hits==1);
 check(&d,d.total-512,512);assert(d.last_bytes==512);
 unsigned calls=d.calls;
 assert(!zu_cache_read(&cache,&d,d.total,UINT64_MAX,512,read_disk));
 assert(!zu_cache_read(&cache,&d,d.total,1,512,read_disk));
 assert(!zu_cache_read(&cache,&d,d.total,0,513,read_disk));
 assert(!zu_cache_read(&cache,&d,d.total,0,32768,read_disk));
 assert(!zu_cache_read(&cache,&d,d.total,d.total,512,read_disk));
 assert(d.calls==calls);
 zu_cache_init(&cache);d.calls=0;
 for(unsigned i=0;i<4;i++)check(&d,i*65536,512);
 check(&d,0,512);check(&d,4*65536,512);check(&d,0,512);
 assert(d.calls==5);check(&d,65536,512);assert(d.calls==6);
 zu_cache_init(&cache);d.calls=0;d.fail=1;
 check(&d,0,512);assert(d.calls==2 && cache.fetched==512);
 d.fail=2;
 assert(!zu_cache_read(&cache,&d,d.total,65536,512,read_disk));
 for(unsigned i=0;i<ZU_CACHE_SLOTS;i++)assert(cache.slots[i].length==0);
 d.fail=0;calls=d.calls;check(&d,0,512);assert(d.calls==calls+1);
 d.fail=3;calls=d.calls;
 assert(!zu_cache_read(&cache,&d,d.total,65536,512,read_disk));
 assert(d.calls==calls+1);
 for(unsigned i=0;i<ZU_CACHE_SLOTS;i++)assert(cache.slots[i].length==0);
 d.fail=0;
 uint32_t random=1;
 for(unsigned i=0;i<5000;i++){
  random=random*1664525u+1013904223u;
  unsigned bytes=((random>>24)%32+1)*512;
  uint64_t offset=(1ull<<32)+(random%1900)*512;
  check(&d,offset,bytes);
 }
 zu_cache_init(&cache);assert(!cache.hits&&!cache.misses&&!cache.reads);
 puts("PASS USB cache: byte parity, 64-bit offsets, LRU, end-of-media, exact fallback, failed-read invalidation and session reset");
}
