/* GPL-3.0-or-later. Installation roles shared by launcher and migrator. */
#ifndef ZZ_INSTALL_LAYOUT_H
#define ZZ_INSTALL_LAYOUT_H
#include <string.h>
#include <strings.h>
#include <stdio.h>
struct zz_move {const char *from,*to;};
static const struct zz_move zz_moves[]={
 {"States","Support/States"},
 {"Profiles","Support/Config/Profiles"},
 {"Players","Support/Runtime/Players"},
 {"Tools","Support/Runtime/Tools"},
 {"Assets","Support/Runtime/Assets"},
 {"Scanlines","Support/Runtime/Scanlines"},
 {"PackageManager","Support/PackageManager"},
 {"Backup","Support/Backup"},
 {"Licenses","Support/Licenses"},
 {"Notices","Support/Licenses/Notices"},
 {"zx84","Support/Licenses/zx84"},
 {"records","Support/Docs/records"},
 {"Screenshots","Support/Runtime/Screenshots"},
 {"Cache","Support/Cache"},
 {NULL,NULL}};
static const char *zz_runtime[]={"ZZClock","Install-Scanlines","ZZNextAudio","ZZNextDisk","ZZC64Player","ZZFceux-ui","ZZSnes-ui","ZZSnes-FX","ZZUAE-Player","ZZUAE-JIT","ZZUAE-FPU","ZZUAE-Cyclone",NULL};
static const char *zz_installers[]={"MakeIcon","ZZUAE-MakeIcon","ZZ8-Bit-MakeIcon",NULL};
static int zz_in(const char*n,const char*const*v){for(;*v;v++)if(!strcasecmp(n,*v))return 1;return 0;}
static int zz_ends(const char*n,const char*s){size_t a=strlen(n),b=strlen(s);return a>=b&&!strcasecmp(n+a-b,s);}
/* Unknown files are retained in place; do not guess at user data. */
static const char *zz_folder(const char *n){
 if(zz_ends(n,".log"))return "Support/Logs";
 if(strstr(n,".cfg")||strstr(n,".CFG")||!strncasecmp(n,"Library.",8)||!strcasecmp(n,"InstalledModels")||!strcasecmp(n,"InstalledModels.bak")||!strcasecmp(n,"Controller.bak"))return "Support/Config";
 if(zz_in(n,zz_runtime))return "Support/Runtime";
 if(zz_in(n,zz_installers))return "Support/PackageManager";
 if(!strncasecmp(n,"xfer-",5)||!strcasecmp(n,"Run-player")||!strcasecmp(n,"Player.ready")||!strcasecmp(n,"Player.exit"))return "Support/Cache";
 if(!strncasecmp(n,"LICENSE",7)||!strncasecmp(n,"COPYING",7)||!strcasecmp(n,"Cyclone-GPLv2.txt"))return "Support/Licenses";
 if(zz_ends(n,".md")||zz_ends(n,".txt")||zz_ends(n,".json")||!strcasecmp(n,"SHA256SUMS"))return "Support/Docs";
 if(zz_ends(n,".png"))return "Support/Assets";
 return NULL;
}
static int zz_relative(char *out,size_t cap,const char *n){
 const char *folder;char first[256];size_t k=strcspn(n,"/");int result;
 if(k>=sizeof first)return 0;memcpy(first,n,k);first[k]=0;
 for(unsigned i=0;zz_moves[i].from;i++)if(!strcasecmp(first,zz_moves[i].from)){
  result=snprintf(out,cap,"%s%s",zz_moves[i].to,n+k);return result>=0&&(size_t)result<cap;
 }
 folder=zz_folder(first);
 result=folder?snprintf(out,cap,"%s/%s",folder,n):snprintf(out,cap,"%s",n);
 return result>=0&&(size_t)result<cap;
}
#endif
