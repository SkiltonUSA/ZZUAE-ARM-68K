/* GPL-3.0-or-later. Replace reused app artwork without losing drawer metadata. */
#include <workbench/icon.h>
#include "folder_art.h"
static const char *zz_media_role(const char *name){
 if(!strcmp(name,"ROMs"))return "ROMS";
 if(!strcmp(name,"Disks"))return "DISK";
 if(!strcmp(name,"Drives"))return "DRIVE";
 if(!strcmp(name,"Games"))return "GAME";
 if(!strcmp(name,"Programs")||!strcmp(name,"Applications"))return "APPS";
 if(!strcmp(name,"Shared"))return "SHARE";
 if(!strcmp(name,"Artwork"))return "ART";
 if(!strcmp(name,"Snapshots"))return "SNAP";
 if(!strcmp(name,"Music"))return "MUSIC";
 return NULL;
}
static int zz_media_icon(const char *path,struct DiskObject *old,const char *brand,const char *role){
 static UWORD planes[512];struct Image image;struct DiskObject *n,*check,saved;int ok;
 zz_icon_art(brand,role);memset(planes,0,sizeof planes);
 for(unsigned y=0;y<64;y++)for(unsigned x=0;x<64;x++){
  unsigned c=zz_icon_pixels[y*64+x],v=c>=4&&c<=6?1:c==11||c==12?3:c?2:0;
  for(unsigned b=0;b<2;b++)if(v&(1u<<b))planes[b*256+y*4+x/16]|=0x8000u>>(x&15);
 }
 n=IconBase->lib_Version>=44?NewDiskObject(WBDRAWER):old;if(!n)return 0;saved=*n;
 n->do_Type=WBDRAWER;n->do_DefaultTool=old->do_DefaultTool;n->do_ToolTypes=old->do_ToolTypes;
 n->do_ToolWindow=old->do_ToolWindow;n->do_DrawerData=old->do_DrawerData;n->do_StackSize=old->do_StackSize;
 n->do_CurrentX=old->do_CurrentX;n->do_CurrentY=old->do_CurrentY;n->do_Gadget.UserData=old->do_Gadget.UserData;
 memset(&image,0,sizeof image);image.Width=image.Height=64;image.Depth=2;image.ImageData=planes;image.PlanePick=3;
 n->do_Gadget.GadgetRender=&image;n->do_Gadget.SelectRender=NULL;n->do_Gadget.Width=n->do_Gadget.Height=64;
 n->do_Gadget.Flags=GFLG_GADGIMAGE|GFLG_GADGHCOMP;
 if(IconBase->lib_Version>=44){
  ok=IconControl(n,ICONCTRLA_SetWidth,64,ICONCTRLA_SetHeight,64,
   ICONCTRLA_SetPaletteSize1,16,ICONCTRLA_SetPalette1,zz_icon_palette,
   ICONCTRLA_SetTransparentColor1,0,ICONCTRLA_SetImageData1,zz_icon_pixels,
   ICONCTRLA_SetImageData2,NULL,ICONCTRLA_SetFrameless,TRUE,TAG_DONE)==8;
  if(ok)ok=PutIconTags((CONST_STRPTR)path,n,ICONPUTA_NotifyWorkbench,TRUE,TAG_DONE);
  if(!ok)printf("Folder artwork write failed: %s (%ld)\n",path,(long)IoErr());
 }else ok=PutDiskObject((STRPTR)path,n);
 if(ok){
  check=GetDiskObject((STRPTR)path);ok=check&&check->do_Type==WBDRAWER&&check->do_CurrentX==n->do_CurrentX&&check->do_CurrentY==n->do_CurrentY;
  if(ok&&IconBase->lib_Version>=44){UBYTE *pixels=NULL,*palette=NULL;LONG width=0,height=0,size=0,transparent=-1;
   IconControl(check,ICONCTRLA_GetWidth,&width,ICONCTRLA_GetHeight,&height,
    ICONCTRLA_GetImageData1,&pixels,ICONCTRLA_GetPalette1,&palette,
    ICONCTRLA_GetPaletteSize1,&size,ICONCTRLA_GetTransparentColor1,&transparent,TAG_DONE);
   ok=width==64&&height==64&&pixels&&palette&&size>0&&size<=256;
   /* icon.library may reorder palette entries while writing. Compare colours. */
   for(unsigned i=0;ok&&i<4096;i++){
    unsigned expected=zz_icon_pixels[i],actual=pixels[i];
    ok=expected?(actual<(unsigned)size&&(LONG)actual!=transparent&&!memcmp(palette+actual*3,zz_icon_palette[expected],3)):(LONG)actual==transparent;
   }
   if(!ok)printf("Folder artwork readback failed: %s\n",path);
  }
  if(check)FreeDiskObject(check);
 }
 *n=saved;if(n!=old)FreeDiskObject(n);return ok;
}
