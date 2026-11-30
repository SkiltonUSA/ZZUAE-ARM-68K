/* GPL-3.0-or-later. Same-volume layout migration; media paths never change. */
#include <proto/exec.h>
#include <proto/dos.h>
#include <dos/dosextens.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "layout.h"
#ifndef ZZ_APP
#error ZZ_APP required
#endif
#define LIMIT 512
#define PATH 512
struct change {char from[PATH],to[PATH];int directory;};
static struct change changes[LIMIT];static unsigned count,done;
static char created[128][PATH];static unsigned created_count;
static int exists(const char*p){BPTR l=Lock((STRPTR)p,ACCESS_READ);if(l)UnLock(l);return !!l;}
static int join(char*p,const char*base,const char*name){if(strlen(base)>=PATH)return 0;strcpy(p,base);return AddPart(p,(STRPTR)name,PATH);}
static int mkdirs(const char*p){
 char parent[PATH];if(exists(p))return 1;if(strlen(p)>=sizeof parent)return 0;strcpy(parent,p);char*part=(char*)PathPart(parent);
 if(part!=parent&&*part=='/'){*part=0;if(!mkdirs(parent))return 0;}
 BPTR l=CreateDir((STRPTR)p);if(!l)return 0;UnLock(l);
 if(created_count==128){DeleteFile((STRPTR)p);return 0;}strcpy(created[created_count++],p);return 1;
}
static int parents(const char*p){char s[PATH];strcpy(s,p);char*q=(char*)PathPart(s);if(q==s||*q!='/')return 1;*q=0;return mkdirs(s);}
static int plan(const char*root,const char*name,const char*dest,int directory){
 if(count==LIMIT)return 0;struct change*m=&changes[count];if(!join(m->from,root,name)||!join(m->to,root,dest))return 0;
 if(exists(m->to)){printf("Collision: %s. Nothing moved.\n",m->to);return 0;}
 for(unsigned i=0;i<count;i++)if(!stricmp(changes[i].to,m->to)){puts("Duplicate destination. Nothing moved.");return 0;}
 m->directory=directory;count++;return 1;
}
int main(int argc,char**argv){
 char root[PATH],marker[PATH],name[256],rel[PATH],journal[PATH];struct FileInfoBlock fib;BPTR lock;int ok=1,check=argc==3&&!strcmp(argv[2],"CHECK");
 if(argc<2||argc>3||(argc==3&&!check)){puts("ZZOrganize destination [CHECK]");return 20;}
 if(!check&&(FindPort("Sixies.ARM.Debug.Owner")||FindPort(ZZ_APP ".1")||FindPort("ZZC64.1")||FindPort("ZZC64.Launcher")||FindPort("ZZUAE.Launcher")||FindPort("ZZNES_LIBRARY")||FindPort("ZZSNES_LIBRARY"))){puts("Close the running emulator before changing folders.");return 10;}
 lock=Lock(argv[1],ACCESS_READ);if(!lock)return 20;ok=NameFromLock(lock,root,sizeof root);UnLock(lock);if(!ok)return 20;
 join(marker,root,"Support/Config/Layout-v1");if(exists(marker)){puts("Organised layout already installed.");return 0;}
 lock=Lock(root,ACCESS_READ);if(!lock)return 20;if(!Examine(lock,&fib)){UnLock(lock);return 20;}
 while(ExNext(lock,&fib)){
  snprintf(name,sizeof name,"%s",fib.fib_FileName);int info=zz_ends(name,".info");if(info)name[strlen(name)-5]=0;
  if(!stricmp(name,ZZ_APP)||!stricmp(name,"Support")||!stricmp(name,"readme.txt")||!stricmp(name,"licence.txt"))continue;
  if(!zz_relative(rel,sizeof rel,name)){ok=0;break;}
  if(!strcmp(name,rel)){if(fib.fib_DirEntryType<0&&!info)printf("Preserved user file: %s\n",name);continue;}
  if(info){strcat(name,".info");if(strlen(rel)+5>=sizeof rel){ok=0;break;}strcat(rel,".info");}
  if(!plan(root,name,rel,!info&&fib.fib_DirEntryType>0)){ok=0;break;}
 }
 if(ok&&IoErr()!=ERROR_NO_MORE_ENTRIES)ok=0;UnLock(lock);if(!ok)return 10;
 /* A loose file can target a directory that has not moved yet. Check its
  * future contents, then move whole directories before their loose siblings. */
 for(unsigned i=0;i<count;i++)for(unsigned j=0;j<count;j++)if(i!=j&&changes[j].directory){
  size_t n=strlen(changes[j].to);char existing[PATH];
  if(!strnicmp(changes[i].to,changes[j].to,n)&&changes[i].to[n]=='/'){
   if(!join(existing,changes[j].from,changes[i].to+n+1)||exists(existing)){
    printf("Collision inside moved directory: %s. Nothing moved.\n",changes[i].to);return 10;
   }
  }
 }
 for(unsigned i=1;i<count;i++)if(changes[i].directory){
  struct change move=changes[i];unsigned j=i;
  while(j&&!changes[j-1].directory){changes[j]=changes[j-1];j--;}changes[j]=move;
 }
 for(unsigned i=0;i<count;i++)printf("%s -> %s\n",changes[i].from,changes[i].to);
 if(check){printf("CHECK: %u moves, no files changed.\n",count);return 0;}
 if(!join(rel,root,"Support/Logs")||!mkdirs(rel))return 20;
 join(journal,root,"Support/Logs/Layout-v1.log");FILE*log=fopen(journal,"w");if(!log)return 20;
 for(done=0;done<count;done++){
  if(!parents(changes[done].to)||!Rename(changes[done].from,changes[done].to)){
   printf("Move failed (%ld): %s -> %s\n",(long)IoErr(),changes[done].from,changes[done].to);goto rollback;}
  fprintf(log,"%s -> %s\n",changes[done].from,changes[done].to);if(fflush(log)) {done++;goto rollback;}
 }
 const char*dirs[]={"Support/Config","Support/Runtime","Support/Cache","Support/States","Support/Runtime/States","Support/Docs","Support/Licenses","Support/PackageManager","Support/Backup",NULL};
 for(unsigned i=0;dirs[i];i++)if(!join(rel,root,dirs[i])||!mkdirs(rel))goto rollback;
 {FILE*f=fopen(marker,"w");if(!f)goto rollback;ok=fputs("1\n",f)>=0;if(fclose(f))ok=0;if(!ok){DeleteFile(marker);goto rollback;}}
 fclose(log);printf("Layout complete: %u moves; ROM/media paths retained.\n",count);return 0;
rollback:
 puts("Migration failed; restoring original paths.");
 while(done){done--;if(!Rename(changes[done].to,changes[done].from))fprintf(log,"RESTORE FAILED %s\n",changes[done].from);}
 fclose(log);while(created_count)DeleteFile(created[--created_count]);return 20;
}
