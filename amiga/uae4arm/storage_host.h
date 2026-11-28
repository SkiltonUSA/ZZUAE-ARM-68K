#pragma once
#include "storage_file.h"
#include "usb_disk.h"
#include "storage_reply.h"
#ifdef ZZUAE_STORAGE_DIAGNOSTIC
#include "storage_trace.h"
#endif
static struct zu_usb_disk us_usb;
#ifdef ZZUAE_USB_READ_CACHE
#include "usb_read_cache.h"
static struct zu_read_cache us_cache;
static int us_cache_read_disk(void *context,uint64_t offset,void *data,unsigned bytes){
 struct zu_usb_disk *disk=context;
 if(zu_usb_read(disk,offset,data,bytes))return 1;
 return disk->io->io_Error?-1:0;
}
#endif
struct us_host_file {char path[512];unsigned size;BPTR lock;char lockpath[1024];};
static struct us_host_file us_files[3];
static unsigned us_last,us_reads,us_writes,us_errors;
static void us_close_file(struct us_host_file *f){
 if(f->lock){Close(f->lock);f->lock=0;DeleteFile((STRPTR)f->lockpath);}
 memset(f,0,sizeof *f);
}
static int us_prepare_file(struct us_host_file *f,unsigned unit,const char*path,int writable){
 if(strlen(path)>=sizeof f->path)return 0;
 strcpy(f->path,path);if(!*path)return 1;
 if(unit==2&&!strncmp(path,"USBSD:",6)){
  if(writable){puts("ERROR Physical USB SD is read only; select Read only.");return 0;}
  if(!zu_usb_open(&us_usb,path))return 0;
#ifdef ZZUAE_USB_READ_CACHE
  zu_cache_init(&us_cache);
#endif
  f->size=(unsigned)us_usb.bytes;return 1;
 }
 /* Open an exclusive session marker. A stale marker is reusable after crash. */
 struct zn_journal_paths j;if(!zn_journal_paths(path,&j))return 0;
 snprintf(f->lockpath,sizeof f->lockpath,"%s",j.temporary);
 size_t n=strlen(f->lockpath);memcpy(f->lockpath+n-3,"zul",3);
 f->lock=Open((STRPTR)f->lockpath,MODE_NEWFILE);if(!f->lock)return 0;
 if(writable){if(!zn_journal_recover(path))return 0;}
 else if(!zn_journal_absent(j.pending)||!zn_journal_absent(j.temporary)){
  puts("ERROR Image needs journal recovery; open read/write first.");return 0;
 }
 FILE*image=fopen(path,"rb");if(!image)return 0;
 int ok=!fseek(image,0,SEEK_END);long size=ok?ftell(image):-1;
 if(fclose(image))ok=0;
 if(!ok || size<512 || size>0x7ffffe00L || (size&511))return 0;
 if(unit<2 && size!=UAE_DISK_SIZE)return 0;
 f->size=(unsigned)size;return 1;
}
static int us_open_file(unsigned unit,const char *path,int writable){
 return us_prepare_file(&us_files[unit],unit,path,writable);
}
static int us_host_open(){
 int writable=persistent_mode!=0;
 if(!us_open_file(0,disk_path,writable)||!us_open_file(1,disk1_path,writable)||!us_open_file(2,hdf_path,writable)){
  puts("ERROR Storage unavailable, busy, invalid or needs recovery.");return 0;
 }
 ad_put(shared,US_HDF_SIZE,us_files[2].size);ad_put(shared,US_WRITABLE,writable);
 ad_put(shared,US_USB_DISK,us_usb.opened);ad_put(shared,US_HDF_HIGH,(unsigned)(us_usb.bytes>>32));
 syncio->push(shared+US_HDF_SIZE,16,NULL);syncio->barrier(NULL);
#ifdef ZZUAE_PCMCIA
 ad_put(shared,US_HDF_BUS,pcmcia_mode);
 syncio->push(shared+US_HDF_BUS,4,NULL);syncio->barrier(NULL);
 if(pcmcia_mode)puts("STORAGE bus=PCMCIA ATA (experimental)");
#endif
 if(us_usb.opened)printf("STORAGE USB SD sectors=%lu read only\n",(unsigned long)(us_usb.bytes>>9));
 else if(*hdf_path)printf("STORAGE IDE %s bytes=%u %s\n",hdf_path,us_files[2].size,writable?"journalled read/write":"read only");
 return 1;
}
static int us_host_service(){
 syncio->pull(shared+US_REQUEST,24,NULL);unsigned seq=ad_get(shared,US_REQUEST);
 if(seq==us_last)return 1;
 unsigned op=ad_get(shared,US_OPERATION),unit=ad_get(shared,US_UNIT),off=ad_get(shared,US_OFFSET),n=ad_get(shared,US_LENGTH);
 unsigned high=ad_get(shared,US_OFFSET_HIGH);
 int raw=unit==2&&us_usb.opened;
 uint64_t offset=((uint64_t)high<<32)|off;
 int ok=raw ? us_bounds64(us_usb.bytes,offset,n) : (!high&&unit<3&&us_files[unit].size&&us_bounds(us_files[unit].size,off,n));
 static unsigned char data[US_CAPACITY];
 if(ok&&op==US_READ){
  const unsigned char *read_data=data;
#ifdef ZZUAE_STORAGE_DIAGNOSTIC
  unsigned started=us();
#endif
#ifdef ZZUAE_USB_READ_CACHE
  if(raw){read_data=zu_cache_read(&us_cache,&us_usb,us_usb.bytes,offset,n,us_cache_read_disk);ok=read_data!=NULL;}
  else ok=us_file_read(us_files[unit].path,us_files[unit].size,off,data,n);
#else
  ok=raw?zu_usb_read(&us_usb,offset,data,n):us_file_read(us_files[unit].path,us_files[unit].size,off,data,n);
#endif
#ifdef ZZUAE_STORAGE_DIAGNOSTIC
  if(raw)us_trace_read(offset,n,started-live_started,us()-started,ok);
#endif
  if(ok){CopyMem((APTR)read_data,(APTR)(shared+US_DATA),n);syncio->push(shared+US_DATA,n,NULL);us_reads++;}
 }else if(ok&&op==US_WRITE&&persistent_mode&&!raw){
  syncio->pull(shared+US_DATA,n,NULL);CopyMem((APTR)(shared+US_DATA),data,n);
  ok=us_file_write(us_files[unit].path,us_files[unit].size,off,data,n);if(ok)us_writes++;
 }else ok=0;
 if(!ok){us_errors++;puts("ERROR Guest disk IO failed; journal retained if recovery is needed.");}
 us_publish_reply(shared,syncio,seq,ok?n:0);us_last=seq;
 return ok;
}
static void us_host_close(){
#ifdef ZZUAE_USB_READ_CACHE
 if(us_usb.opened)printf("USB_CACHE hits=%u misses=%u physical_reads=%u fetched_bytes=%u\n",us_cache.hits,us_cache.misses,us_cache.reads,us_cache.fetched);
#endif
 zu_usb_close(&us_usb);
 for(unsigned i=0;i<3;i++)us_close_file(&us_files[i]);
#ifdef ZZUAE_STORAGE_DIAGNOSTIC
 us_trace_dump();
#endif
 printf("STORAGE reads=%u writes=%u errors=%u\n",us_reads,us_writes,us_errors);
}

#ifdef ZZUAE_DISK_SWAP
#include "disk_swap_storage.inc"
#endif
