/* GPL-3.0-or-later. Paint launch feedback before starting blocking file work.
 * This window owns its Intuition refresh events; MUI manages the launcher. */
#ifndef ZZ_NATIVE_SPLASH_H
#define ZZ_NATIVE_SPLASH_H
#include <proto/graphics.h>
#include <proto/intuition.h>
#include <intuition/screens.h>
static struct {
 struct Window *window;struct Screen *screen;struct DrawInfo *draw;
 struct TextFont *font;int font_owned,dismiss,count,depth;
 const char *title,*version,*subtitle;const char *const *lines;
 const UBYTE *body;const ULONG *colours;LONG pens[256];
} zz_panel;
static void zz_panel_text(int x,int y,const char *text){
 struct RastPort*r=zz_panel.window->RPort;size_t n=strlen(text);
 int available=zz_panel.window->Width-zz_panel.window->BorderRight-x-12;
 while(n&&TextLength(r,(STRPTR)text,n)>available)n--;
 Move(r,x,zz_panel.window->BorderTop+y);Text(r,(STRPTR)text,n);
}
static void zz_panel_draw(void){
 struct Window*w=zz_panel.window;if(!w)return;struct RastPort*r=w->RPort;
 int x=zz_panel.depth?156:20,line=zz_panel.font?zz_panel.font->tf_YSize+5:16;
 SetFont(r,zz_panel.font?zz_panel.font:zz_panel.draw->dri_Font);SetDrMd(r,JAM1);
 SetAPen(r,zz_panel.draw->dri_Pens[BACKGROUNDPEN]);RectFill(r,w->BorderLeft,w->BorderTop,w->Width-w->BorderRight-1,w->Height-w->BorderBottom-1);
 SetAPen(r,zz_panel.draw->dri_Pens[TEXTPEN]);
 SetSoftStyle(r,FSF_BOLD,AskSoftStyle(r));zz_panel_text(x,line+5,zz_panel.title);SetSoftStyle(r,0,AskSoftStyle(r));
 zz_panel_text(x,2*line+5,zz_panel.version);zz_panel_text(x,3*line+5,zz_panel.subtitle);
 for(int i=0;i<zz_panel.count;i++)zz_panel_text(x,(i+5)*line+5,zz_panel.lines[i]);
 /* Text is painted first, so palette remapping cannot leave an empty plate. */
 if(zz_panel.body)for(unsigned y=0;y<128;y++)for(unsigned px=0;px<128;px++){
  unsigned v=0;for(int b=0;b<zz_panel.depth;b++)if(zz_panel.body[(y*zz_panel.depth+b)*16+px/8]&(128>>(px&7)))v|=1u<<b;
  if(v){SetAPen(r,zz_panel.pens[v]>=0?zz_panel.pens[v]:zz_panel.draw->dri_Pens[TEXTPEN]);WritePixel(r,w->BorderLeft+12+px,w->BorderTop+16+y);}
 }
}
static void zz_panel_close(void){
 if(zz_panel.window){CloseWindow(zz_panel.window);zz_panel.window=NULL;}
 if(zz_panel.screen){for(unsigned i=1;i<(1u<<zz_panel.depth);i++)if(zz_panel.pens[i]>=0)ReleasePen(zz_panel.screen->ViewPort.ColorMap,zz_panel.pens[i]);
  if(zz_panel.draw)FreeScreenDrawInfo(zz_panel.screen,zz_panel.draw);UnlockPubScreen(NULL,zz_panel.screen);}
 if(zz_panel.font_owned&&zz_panel.font)CloseFont(zz_panel.font);
 memset(&zz_panel,0,sizeof zz_panel);
}
static struct Window *zz_panel_open(const char *title,const char *version,const char *subtitle,const char *const *lines,int count,struct TextFont *font,const UBYTE *body,const ULONG *colours,int depth,int dismiss){
 struct TextAttr attr={(STRPTR)"topaz.font",8,0,0};zz_panel_close();
 zz_panel.screen=LockPubScreen(NULL);if(!zz_panel.screen)return NULL;
 zz_panel.draw=GetScreenDrawInfo(zz_panel.screen);if(!zz_panel.draw){zz_panel_close();return NULL;}
 zz_panel.font=font;if(!font){zz_panel.font=OpenFont(&attr);zz_panel.font_owned=1;}
 zz_panel.title=title;zz_panel.version=version;zz_panel.subtitle=subtitle;zz_panel.lines=lines;zz_panel.count=count;zz_panel.body=body;zz_panel.colours=colours;zz_panel.depth=body?depth:0;zz_panel.dismiss=dismiss;
 for(unsigned i=0;i<256;i++)zz_panel.pens[i]=-1;
 int line=zz_panel.font?zz_panel.font->tf_YSize+5:16;
 int height=(count+5)*line+12;if(height<164)height=164;
 int width=body?580:460;if(width>zz_panel.screen->Width-24)width=zz_panel.screen->Width-24;
 zz_panel.window=OpenWindowTags(NULL,WA_Title,(ULONG)title,WA_PubScreen,(ULONG)zz_panel.screen,
  WA_Left,(zz_panel.screen->Width-width)/2,WA_Top,(zz_panel.screen->Height-height-24)/2,
  WA_InnerWidth,width,WA_InnerHeight,height,WA_DragBar,TRUE,WA_DepthGadget,TRUE,WA_CloseGadget,dismiss,WA_Activate,TRUE,
  WA_SimpleRefresh,TRUE,WA_IDCMP,IDCMP_REFRESHWINDOW|IDCMP_CLOSEWINDOW|IDCMP_MOUSEBUTTONS,TAG_DONE);
 if(!zz_panel.window){zz_panel_close();return NULL;}
 /* Paint text before any potentially slow palette allocation. */
 const UBYTE *art=zz_panel.body;zz_panel.body=NULL;zz_panel_draw();zz_panel.body=art;
 for(unsigned i=1;i<(1u<<zz_panel.depth);i++)zz_panel.pens[i]=ObtainBestPen(zz_panel.screen->ViewPort.ColorMap,colours[3*i],colours[3*i+1],colours[3*i+2],TAG_DONE);
 zz_panel_draw();return zz_panel.window;
}
static int zz_panel_poll(void){
 if(!zz_panel.window)return 0;struct IntuiMessage*m;int close=0;
 while((m=(struct IntuiMessage*)GetMsg(zz_panel.window->UserPort))){ULONG cl=m->Class;UWORD code=m->Code;ReplyMsg((struct Message*)m);
  if(zz_panel.dismiss&&(cl==IDCMP_CLOSEWINDOW||(zz_panel.dismiss==1&&cl==IDCMP_MOUSEBUTTONS&&code==SELECTUP)))close=1;
  if(cl==IDCMP_REFRESHWINDOW){BeginRefresh(zz_panel.window);zz_panel_draw();EndRefresh(zz_panel.window,TRUE);}
 }return close;
}
static ULONG zz_panel_signal(void){return zz_panel.window?1ul<<zz_panel.window->UserPort->mp_SigBit:0;}
#endif
