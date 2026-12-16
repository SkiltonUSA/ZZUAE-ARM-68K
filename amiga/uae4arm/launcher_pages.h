/* Native MUI pages. Keep each setting in one gadget, shared by both
 * normal and test launches. Switching a page never changes the model. */
#include "about-art.h"
static const char *sections[]={"Quick start","CPU & memory","Display","Audio & input","Settings",NULL};
static Object *navigation,*navigation_view,*pages,*heading,*context,*machine_summary,*summary,*about;
static Object *rombutton,*diskbutton,*disk1button,*ejecthdfbutton,*eject1button,*eject0button,*joybutton,*scanbutton;
static char context_text[ZU_PATH+48],summary_text[192],machine_text[180];
static unsigned active_page;
enum {ID_SECTION=100,ID_ABOUT,ID_SUMMARY};
#define PANEL GroupFrame,MUIA_Background,MUII_GroupBack,InnerSpacing(compact?3:7,compact?3:7),MUIA_Group_Spacing,compact?3:6
#define FORM MUIA_VertWeight,0,MUIA_Group_Spacing,compact?3:6

static Object *title(const char *s, const char *style){
    return TextObject,MUIA_Font,title_font?(ULONG)title_font:(ULONG)MUIV_Font_Title,
        MUIA_Text_PreParse,(ULONG)style,MUIA_Text_Contents,(ULONG)s,End;
}
static Object *tip(const char *s){
    return TextObject,MUIA_Text_Contents,(ULONG)s,MUIA_Text_SetMin,FALSE,End;
}
static Object *choices(Object *g){
    return HGroup,Child,HGroup,MUIA_FixWidth,compact?264:292,Child,g,End,Child,HSpace(0),End;
}
static Object *disk_actions(Object **pick,Object **eject,int hard){
    return HGroup,MUIA_Group_Spacing,4,MUIA_FixWidth,compact?180:208,
        Child,*pick=media_button(hard?"Mount...":"Browse...",compact?68:80),
        Child,hard?(usbbutton=media_button("USB SD",compact?56:64)):HSpace(compact?64:72),
        Child,eject?(*eject=media_button("Eject",compact?44:52)):HSpace(compact?52:60),End;
}
static Object *start_page(void){
    return VGroup,Child,ColGroup(2),FORM,GroupFrame,
        Child,TextObject,MUIA_FixWidth,compact?96:105,MUIA_Text_Contents,(ULONG)"Machine",End,Child,HGroup,
            Child,machine=cycle(machines),Child,chipset=readout(config.profile<2?"OCS":config.profile==ZP_A1200?"AGA":"ECS"),End,
        Child,label("Configuration"),Child,machine_summary=tip(""),End,
        Child,ColGroup(3),FORM,GroupFrameT("Boot media"),
            Child,label("Kickstart"),Child,romfield=field(),Child,disk_actions(&rombutton,NULL,0),
            Child,label("DF0"),Child,diskfield=field(),Child,disk_actions(&diskbutton,&eject0button,0),
            Child,label("DF1"),Child,disk1field=field(),Child,disk_actions(&disk1button,&eject1button,0),
            Child,hdfbus=cycle(disk_buses),Child,hdffield=field(),Child,disk_actions(&hdfbutton,&ejecthdfbutton,1),End,
        Child,HGroup,FORM,Child,HSpace(6),Child,TextObject,MUIA_FixWidth,compact?96:105,MUIA_Text_Contents,(ULONG)"Disk writes",End,Child,choices(writes=cycle(write_modes)),End,
        Child,tip("Use DF0 for a boot disk. Hard disks and USB SD require an A600 or A1200."),
        Child,VSpace(0),End;
}
static Object *cpu_page(void){
    return VGroup,
        Child,ColGroup(2),FORM,GroupFrameT("Processor and RAM"),
            Child,label("CPU"),Child,choices(engine=cycle(engines)),
            Child,label("FPU"),Child,choices(fpu=cycle(fpus)),
            Child,label("Memory"),Child,choices(ram=cycle(memory_entries(config.profile))),
            Child,label("RTC"),Child,choices(rtc=cycle(scan_switch)),End,
        Child,tip("The A1200 uses the 68020 interpreter by default."),
        Child,tip("Fast RAM requires an interpreter with the FPU off."),
        Child,VSpace(0),End;
}
static Object *display_page(void){
    return VGroup,Child,ColGroup(2),FORM,GroupFrameT("Picture"),
        Child,label("Output"),Child,choices(output=cycle(outputs)),
        Child,label("Video"),Child,choices(video=cycle(video_modes)),
        Child,label("Position"),Child,choices(picture=cycle(pictures)),
        Child,label("Frame rate"),Child,choices(fps=cycle(rates)),End,
        Child,ColGroup(2),FORM,GroupFrameT("ZZScanlines"),
        Child,label("Scanlines"),Child,HGroup,Child,HGroup,MUIA_FixWidth,compact?210:292,Child,scanlines=cycle(scan_switch),Child,scanstyle=cycle(scan_modes),End,Child,HSpace(0),Child,scanbutton=button("ZZScanlines..."),End,End,
        Child,tip("Choose Fullscreen for scanlines. F9 cycles the styles during play."),
        Child,VSpace(0),End;
}
static Object *input_page(void){
    return VGroup,Child,ColGroup(2),FORM,GroupFrameT("Audio"),
        Child,label("Output"),Child,choices(sound=cycle(sounds)),
        Child,label("PCM rate"),Child,choices(pcm=cycle(pcm_rates)),End,
        Child,tip("Paula uses native stereo output. AHI uses unit 0."),
        Child,ColGroup(2),FORM,GroupFrameT("Controller"),
        Child,label("Joystick"),Child,HGroup,Child,choices(joystick=cycle(joy_modes)),
        Child,joybutton=button("Joystick test"),End,End,
        Child,tip("Map a USB controller to lowlevel port 2 before testing."),
        Child,VSpace(0),End;
}
static Object *settings_page(void){
    return VGroup,Child,zzclock_panel(),
        Child,tip("Refresh checks the board. Apply changes the clock for all apps."),
        Child,ColGroup(2),FORM,GroupFrameT("Testing"),MUIA_ShowMe,config.testing,
            Child,label("FPS counter"),Child,choices(showfps=cycle(scan_switch)),
            Child,label("Run limit"),Child,choices(limit=cycle(limits)),
            Child,label("Test output"),Child,choices(testoutput=cycle(test_outputs)),
            Child,label("Renderer"),Child,choices(renderer=cycle(renderers)),End,
        Child,VSpace(0),End;
}
static Object *launcher_contents(void){
    return VGroup,MUIA_Font,launcher_font?(ULONG)launcher_font:(ULONG)MUIV_Font_Normal,
        MUIA_Background,(ULONG)"2:rdddddddd,dddddddd,dddddddd",InnerSpacing(4,4),MUIA_Group_Spacing,4,
        Child,HGroup,
          Child,VGroup,MUIA_FixWidth,compact?108:136,
            Child,title("ZZUAE","\33c\33b"),
            Child,navigation_view=ListviewObject,MUIA_CycleChain,1,MUIA_Listview_ScrollerPos,MUIV_Listview_ScrollerPos_None,
              MUIA_Listview_List,navigation=ListObject,InputListFrame,MUIA_Font,launcher_font?(ULONG)launcher_font:(ULONG)MUIV_Font_Normal,MUIA_List_AutoVisible,TRUE,
              MUIA_List_MinLineHeight,compact?21:27,MUIA_List_SourceArray,(ULONG)sections,End,End,
            Child,HGroup,Child,HSpace(0),Child,save=button("Save settings"),Child,HSpace(0),End,End,
          Child,VGroup,MUIA_Group_Spacing,4,
            Child,HGroup,MUIA_VertWeight,0,Child,heading=title(sections[0],"\33b"),
              Child,context=TextObject,MUIA_Text_SetMin,FALSE,MUIA_Text_PreParse,(ULONG)"\33r",End,
              Child,about=BodychunkObject,MUIA_FixWidth,ABOUT_WIDTH,MUIA_FixHeight,ABOUT_HEIGHT,
                MUIA_ShortHelp,(ULONG)"About ZZUAE",InnerSpacing(0,0),MUIA_InputMode,MUIV_InputMode_RelVerify,MUIA_CycleChain,TRUE,
                MUIA_Bitmap_Width,ABOUT_WIDTH,MUIA_Bitmap_Height,ABOUT_HEIGHT,MUIA_Bodychunk_Depth,4,
                MUIA_Bodychunk_Body,(ULONG)about_body,MUIA_Bodychunk_Compression,0,MUIA_Bodychunk_Masking,0,
                MUIA_Bitmap_SourceColors,(ULONG)about_colours,MUIA_Bitmap_Transparent,0,End,End,
            Child,settings=VGroup,PANEL,Child,pages=PageGroup,
              Child,start_page(),Child,cpu_page(),Child,display_page(),Child,input_page(),Child,settings_page(),End,End,
            Child,HGroup,MUIA_VertWeight,0,Child,summary=tip(""),Child,cancel=button("Close"),Child,start=launch_button(),End,End,End,
        Child,ListviewObject,MUIA_VertWeight,40,MUIA_FixHeight,compact?64:108,MUIA_Listview_Input,FALSE,
          MUIA_Listview_List,loglist=ListObject,ReadListFrame,MUIA_Font,log_font?(ULONG)log_font:(ULONG)MUIV_Font_Fixed,
          MUIA_List_ConstructHook,MUIV_List_ConstructHook_String,MUIA_List_DestructHook,MUIV_List_DestructHook_String,End,End,
        Child,HGroup,MUIA_VertWeight,0,Child,tip("Amiga+Esc   Menu      F9   Scanlines      Amiga+F10   Exit"),
          Child,TextObject,MUIA_Text_PreParse,(ULONG)"\33r",MUIA_Text_Contents,(ULONG)"Rev " ZU_VERSION,End,End,End;
}
static void update_summary(void){
    const char *name=(const char*)val(diskfield,MUIA_String_Contents);
    const char *drive="DF0";
    if(!*name){name=(const char*)val(hdffield,MUIA_String_Contents);drive="HD";}
    if(!strncasecmp(name,"USBSD:",6))snprintf(context_text,sizeof context_text,"%s    USB SD unit %s",machines[config.profile],name+6);
    else if(*name)snprintf(context_text,sizeof context_text,"%s    %s   %s",machines[config.profile],drive,FilePart((STRPTR)name));
    else snprintf(context_text,sizeof context_text,"%s",machines[config.profile]);
    snprintf(summary_text,sizeof summary_text,"%s    %s    %s",video_modes[val(video,MUIA_Cycle_Active)],
        outputs[val(output,MUIA_Cycle_Active)],sounds[val(sound,MUIA_Cycle_Active)]);
    snprintf(machine_text,sizeof machine_text,"%s    /    %s",engines[val(engine,MUIA_Cycle_Active)],
        memory_entries(config.profile)[val(ram,MUIA_Cycle_Active)]);
    set(machine_summary,MUIA_Text_Contents,(ULONG)machine_text);
    set(context,MUIA_Text_Contents,(ULONG)context_text);
    set(summary,MUIA_Text_Contents,(ULONG)summary_text);
}
static void select_page(void){
    ULONG n=val(navigation,MUIA_List_Active);
    if(n>=sizeof sections/sizeof sections[0]-1 || n==active_page)return;
    active_page=n;
    set(heading,MUIA_Text_Contents,(ULONG)sections[n]);
    set(pages,MUIA_Group_ActivePage,n);
}
