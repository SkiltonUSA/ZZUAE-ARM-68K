/* Native feedback is painted before loading, with its own refresh handling. */
#include "splash-art.h"
#include "../../distribution/layout/native_splash.h"
static struct Window *loading_window;
static struct Window *splash_create(int loading){
 static const char *const keys[]={"Amiga+Esc   Menu / release mouse","F9          Fullscreen scanlines","Amiga+F10   Exit to launcher","F5          Test screenshot"};
 return zz_panel_open(loading?"ZZUAE Loading":"ZZUAE", "Version " ZU_VERSION,"Amiga OCS/ECS/AGA on ZZ9000",keys,config.testing?4:3,NULL,splash_body,splash_colours,SPLASH_DEPTH,loading?2:1);
}
static int splash_events(struct Window*w,int loading){(void)loading;return w?zz_panel_poll():0;}
static ULONG splash_signal(void){return zz_panel_signal();}
static void loading_end(void){zz_panel_close();loading_window=NULL;set(win,MUIA_Window_Sleep,FALSE);}
static void loading_begin(void){set(win,MUIA_Window_Sleep,TRUE);loading_window=splash_create(1);}
static void startup_splash(void){
 struct Window*w=splash_create(0);if(!w)return;
 timer->tr_node.io_Command=TR_ADDREQUEST;timer->tr_time.tv_secs=3;timer->tr_time.tv_micro=0;
 SendIO((struct IORequest*)timer);timer_pending=1;
 while(!CheckIO((struct IORequest*)timer)&&!splash_events(w,0))Wait(zz_panel_signal()|(1ul<<timerport->mp_SigBit));
 if(!CheckIO((struct IORequest*)timer))AbortIO((struct IORequest*)timer);
 WaitIO((struct IORequest*)timer);timer_pending=0;zz_panel_close();
}
