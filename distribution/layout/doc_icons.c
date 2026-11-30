/* GPL-3.0-or-later. Snapshot a compact, icons-only application drawer. */
#include <proto/exec.h>
#include <proto/icon.h>
#include <proto/dos.h>
#include <proto/intuition.h>
#include <workbench/workbench.h>
#include <string.h>
#include <stdio.h>
struct Library *IconBase;
struct IntuitionBase *IntuitionBase;
#include "folder_icon.h"
static int exists(const char *path){BPTR l=Lock((STRPTR)path,ACCESS_READ);if(l)UnLock(l);return !!l;}
static int join(char *path,const char *root,const char *name){if(strlen(root)>=512)return 0;strcpy(path,root);return AddPart(path,(STRPTR)name,512);}
int main(int argc,char **argv){
 char root[512],path[512];int ok=1,count=0,width=680,height,columns,screenh=480;
 if(argc!=2)return 20;BPTR l=Lock(argv[1],ACCESS_READ);if(!l)return 20;
 ok=NameFromLock(l,root,sizeof root);UnLock(l);if(!ok)return 20;
 IconBase=OpenLibrary("icon.library",39);if(!IconBase)return 20;
 IntuitionBase=(struct IntuitionBase*)OpenLibrary("intuition.library",39);
 if(IntuitionBase){struct Screen*s=LockPubScreen(NULL);if(s){if(width>s->Width-32)width=s->Width-32;screenh=s->Height;UnlockPubScreen(NULL,s);}}
 if(width<280)width=280;columns=(width-36)/145;if(columns<1)columns=1;
 const char *names[]={"ZZUAE","ROMs","Games","Programs","Disks","Shared","Artwork","Snapshots","Music","readme.txt","licence.txt",NULL};
 int total=0;for(unsigned i=0;names[i];i++)if(join(path,root,names[i])&&exists(path))total++;
 int rows=(total+columns-1)/columns,step=105;if(rows&&52+rows*step>screenh-48)step=(screenh-100)/rows;if(step<88)step=88;
 for(unsigned i=0;names[i];i++){
  if(!join(path,root,names[i])){ok=0;break;}if(!exists(path))continue;
  struct DiskObject*d=GetDiskObject(path);int document=i>=9;
  if(!d)d=GetDefDiskObject(document?WBPROJECT:i?WBDRAWER:WBTOOL);if(!d){ok=0;break;}
  STRPTR old=d->do_DefaultTool;
  if(document){d->do_DefaultTool=(STRPTR)"SYS:Utilities/MultiView";d->do_StackSize=32768;}
  /* Reserve enough vertical space for 64-pixel artwork and its filename. */
  const char *role=zz_media_role(names[i]);
  int iw=role?64:d->do_Gadget.Width,ih=role?64:d->do_Gadget.Height;
  d->do_CurrentX=18+(count%columns)*145+(120-iw)/2;
  d->do_CurrentY=12+(count/columns)*step+(64-ih>0?64-ih:0);
  ok=(role?zz_media_icon(path,d,"ZZUAE",role):PutDiskObject(path,d))&&ok;d->do_DefaultTool=old;FreeDiskObject(d);count++;
 }
 struct DiskObject*d=GetDiskObject(root);if(!d)d=GetDefDiskObject(WBDRAWER);
 if(d){struct DrawerData*dd=d->do_DrawerData;
  if(dd){height=52+((count+columns-1)/columns)*step;if(height>screenh-48)height=screenh-48;
   dd->dd_NewWindow.LeftEdge=16;dd->dd_NewWindow.TopEdge=32;dd->dd_NewWindow.Width=width;dd->dd_NewWindow.Height=height;
   dd->dd_CurrentX=dd->dd_CurrentY=0;dd->dd_Flags=(dd->dd_Flags&~DDFLAGS_SHOWMASK)|DDFLAGS_SHOWICONS;dd->dd_ViewModes=DDVM_BYICON;
   d->do_Gadget.UserData=(APTR)(((ULONG)d->do_Gadget.UserData&~WB_DISKREVISIONMASK)|WB_DISKREVISION);
   ok=PutDiskObject(root,d)&&ok;
   struct DiskObject*check=GetDiskObject(root);
   if(!check||!check->do_DrawerData||check->do_DrawerData->dd_NewWindow.Width!=width||check->do_DrawerData->dd_NewWindow.Height!=height||check->do_DrawerData->dd_ViewModes!=DDVM_BYICON||(check->do_DrawerData->dd_Flags&DDFLAGS_SHOWMASK)!=DDFLAGS_SHOWICONS)ok=0;
   if(check)FreeDiskObject(check);
  }else ok=0;FreeDiskObject(d);
 }else ok=0;
 if(IntuitionBase)CloseLibrary((struct Library*)IntuitionBase);CloseLibrary(IconBase);
 printf("Drawer: %d icons, %d columns, saved icon view; %s\n",count,columns,ok?"OK":"failed");return ok?0:20;
}
