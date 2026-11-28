#pragma once
/* Experimental session-local cache for read-only physical USB media. */
#include <stdint.h>
#include <string.h>
#define ZU_CACHE_SLOTS 4u
#define ZU_CACHE_BYTES 16384u
#define ZU_CACHE_AHEAD 2048u
struct zu_cache_slot {uint64_t offset;unsigned length;unsigned char data[ZU_CACHE_BYTES];};
struct zu_read_cache {
 struct zu_cache_slot slots[ZU_CACHE_SLOTS];
 unsigned order[ZU_CACHE_SLOTS],hits,misses,reads,fetched;
};
/* Positive: complete read; zero: exact retry permitted; negative: terminal
 * device/timeout error, which must not start a second blocking request. */
typedef int (*zu_cache_reader)(void *,uint64_t,void *,unsigned);
static void zu_cache_init(struct zu_read_cache *c){
 memset(c,0,sizeof *c);
 for(unsigned i=0;i<ZU_CACHE_SLOTS;i++)c->order[i]=i;
}
static void zu_cache_touch(struct zu_read_cache *c,unsigned position){
 unsigned index=c->order[position];
 for(unsigned i=position;i;i--)c->order[i]=c->order[i-1];
 c->order[0]=index;
}
static const unsigned char *zu_cache_read(struct zu_read_cache *c,void *disk,
 uint64_t total,uint64_t offset,unsigned bytes,zu_cache_reader read){
 if(!bytes || bytes>ZU_CACHE_BYTES || (offset&511) || (bytes&511) ||
    offset>total || bytes>total-offset)return NULL;
 for(unsigned i=0;i<ZU_CACHE_SLOTS;i++){
  struct zu_cache_slot *s=&c->slots[c->order[i]];
  if(offset>=s->offset && offset-s->offset<=s->length &&
     bytes<=s->length-(unsigned)(offset-s->offset)){
   c->hits++;zu_cache_touch(c,i);return s->data+(unsigned)(offset-s->offset);
  }
 }
 c->misses++;
 struct zu_cache_slot *s=&c->slots[c->order[ZU_CACHE_SLOTS-1]];
 unsigned fetch=bytes<ZU_CACHE_AHEAD?ZU_CACHE_AHEAD:bytes;
 if(fetch>total-offset)fetch=(unsigned)(total-offset);
 s->length=0;c->reads++;
 int ok=read(disk,offset,s->data,fetch);
 if(ok<=0){
  /* Failed/short reads never publish cache bytes. Speculative sectors must
   * not reject an otherwise readable guest request. Invalidate old entries
   * before the exact retry so media errors cannot leave stale cache hits. */
  for(unsigned i=0;i<ZU_CACHE_SLOTS;i++)c->slots[i].length=0;
  if(ok<0 || fetch==bytes)return NULL;
  fetch=bytes;c->reads++;ok=read(disk,offset,s->data,fetch);
 }
 if(ok<=0)return NULL;
 c->fetched+=fetch;s->offset=offset;s->length=fetch;
 zu_cache_touch(c,ZU_CACHE_SLOTS-1);return s->data;
}
