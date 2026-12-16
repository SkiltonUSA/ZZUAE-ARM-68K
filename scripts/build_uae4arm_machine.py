#!/usr/bin/env python3
"""Build bounded A500/OCS diagnostics; --hardware also packages 68K launchers."""
import json,subprocess,re,sys
from uae4arm_version import VERSION
from build_uae4arm import ROOT,OUT,SRC,RUN,inside,prepare,BUILD_CONFIG
guest_jit='--guest-jit' in sys.argv
guest_fpu='--guest-fpu' in sys.argv
audio_reserve='--legacy-audio' not in sys.argv
audio_diagnostic='--audio-diagnostic' in sys.argv
build_config=json.loads((OUT/'compile.json').read_text())
copper_spans=build_config.get('copper_spans',[])
if copper_spans:
 BUILD_CONFIG['copper_spans']=copper_spans
 if build_config.get('deferred_output'):
  if '-DZZUAE_EARLY_DRAW' not in build_config['flags']:raise ValueError('Deferred output needs early draw')
  BUILD_CONFIG['deferred_output']=True
 if '--scalar-renderer' in sys.argv:raise ValueError('Rebuild without --copper-spans for scalar-only rendering')
prepare()
cyclone_core=build_config.get('experimental_core')=='Cyclone68000'
flags=build_config['flags']+['-DZZUAE_SILENT_CADENCE']
# Accelerated players retain the 32 MiB executable cache plus a 16 MiB heap.
# Eight additional MiB keep A600 Fast RAM disjoint from the cache and stack.
allocation=max(build_config.get('allocation_bytes',0x2000000),0x4800000 if guest_jit else 0x4000000)
flags=[f for f in flags if not f.startswith('-DZU_ALLOCATION_SIZE=')]
flags.append(f'-DZU_ALLOCATION_SIZE={allocation}u')
neon_experiment='--scalar-renderer' not in sys.argv
if neon_experiment:flags+=['-DZZUAE_NEON_EXPERIMENT']
neon_rgb565=neon_experiment and '--scalar-rgb565' not in sys.argv
rgb565_fullscreen='--rgb32-fullscreen' not in sys.argv
if neon_rgb565:
 flags+=['-DZZUAE_NEON_RGB565']
jit_cache_test='--jit-cache-test' in sys.argv
if jit_cache_test:flags+=['-DZZUAE_JIT_CACHE_TEST']
if guest_jit:flags+=['-DZZUAE_GUEST_JIT']
if guest_fpu:flags+=['-DZZUAE_GUEST_FPU']
if audio_reserve:flags+=['-DZZUAE_AUDIO_RESERVE']
flags+=['-I'+inside(OUT),'-I/work/amiga/mesen_bench','-I/work/amiga/arm_debug','-I/work/amiga/arm_debug/zz9000']
obj=OUT/'machine_probe.o'
subprocess.run([*RUN,'arm-none-eabi-g++',*flags,'-c',inside(SRC/'machine_probe.cpp'),'-o',inside(obj)],check=True)
objects=[obj]
if copper_spans:
 target=OUT/'copper_fill.o'
 subprocess.run([*RUN,'arm-none-eabi-gcc','-mcpu=cortex-a9','-marm','-mfloat-abi=soft','-c',inside(SRC/'copper_fill.S'),'-o',inside(target)],check=True)
 objects.append(target)
if '-DZZUAE_NEON_BITPLANES' in flags:
 if not neon_experiment:raise ValueError('NEON bitplanes require the preserved-context NEON leaves')
 from prepare_uae4arm_bitplanes import generate
 from build_uae4arm import UP
 generate(UP,OUT/'bitplanes_neon.S')
 target=OUT/'bitplanes_neon.o'
 subprocess.run([*RUN,'arm-none-eabi-gcc','-mcpu=cortex-a9','-c',inside(OUT/'bitplanes_neon.S'),'-o',inside(target)],check=True)
 objects.append(target)
for source in [SRC/'machine_platform.cpp',SRC/'live_arm.cpp',SRC/'profile.cpp',SRC/'media.cpp',SRC/'storage_arm.cpp',ROOT/'amiga/ffmpeg_bench/heap.c',ROOT/'amiga/mesen_snes/system/memory.c',SRC/'runtime.c',SRC/'jump.S']+([SRC/'convert_neon.S'] if neon_experiment else [])+([SRC/'jit_cache.cpp'] if jit_cache_test or guest_jit else [])+([SRC/'jit_fault.cpp',SRC/'jit_fault.S',SRC/('fpu_runtime.cpp' if guest_fpu else 'jit_fpu.cpp')] if guest_jit else []):
 target=OUT/('machine-'+source.name+'.o')
 cpp=source.suffix=='.cpp'
 opts=flags if cpp else [f for f in flags if f not in ['-std=gnu++11','-fno-exceptions','-fno-rtti','-fpermissive']]
 subprocess.run([*RUN,'arm-none-eabi-g++' if cpp else 'arm-none-eabi-gcc',*opts,'-c',inside(source),'-o',inside(target)],check=True)
 objects.append(target)
objects+=[OUT/(n+'.o') for n in ['cpuemu_11','cpustbl','cpudefs','readcpu','newcpu','newcpu_common','custom','cia','events','memory','blitter','blitfunc','blittable','drawing','audio','gfxutil','keybuf','disk','diskutil','rommgr','cfgfile','crc32','inputdevice','rtc','ide']]
if guest_fpu:
 objects.append(OUT/'fpp.o')
 target=OUT/'fpu_state.o'
 subprocess.run([*RUN,'arm-none-eabi-gcc','-mcpu=cortex-a9','-c',inside(SRC/'fpu_state.S'),'-o',inside(target)],check=True)
 objects.append(target)
if guest_jit:objects+=[OUT/(n+'.o') for n in ['cpuemu_0','cpuemu_40','guest-compemu.cpp','guest-compstbl.cpp','guest-compemu_support.cpp']]
link=(ROOT/'amiga/pocketsnes/payload.ld').read_text().replace('0x100000','0x400000').replace('0x220000','0x640000').replace('0x17d0000',hex(allocation-0x30000)).replace('ENTRY(_start)','ENTRY(mesen_test)')
if guest_jit:link=link.replace('.bss 0x640000 (NOLOAD) : {','.bss 0x640000 (NOLOAD) : { . += 0x1000;')
(OUT/'machine.ld').write_text(link)
subprocess.run(['/opt/homebrew/opt/lld/bin/ld.lld','-shared','-Bsymbolic','--no-undefined','--gc-sections','--error-limit=0','-T',str(OUT/'machine.ld'),*map(str,objects),'--exclude-libs=ALL',str(ROOT/'.context/amiga/pocketsnes/libc.a'),str(OUT/'libgcc.a'),'-o',str(OUT/'uae-machine.elf')],check=True)

def audit_integer_context(elf):
 # jump.S deliberately saves integer context only. Optional NEON is confined
 # to audited assembly leaves. Reject floating-point archive helpers, other
 # SIMD instructions and A7 hardware division before packaging for the A9.
 code=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-objdump','-d',str(elf)],text=True)
 bad=[];function=''
 fp_symbols=set()
 if guest_fpu:
  fp_symbols={line.split()[-1] for line in subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--defined-only',str(OUT/'fpp.o'),str(OUT/'fpu_state.o')],text=True).splitlines() if len(line.split())==3}
 # The optional FPU runs under a complete VFP context boundary, including
 # its pinned picolibc libm callees. Other compiler-generated SIMD stays banned.
 if guest_fpu:
  fp_symbols.update('__kernel_cos __kernel_rem_pio2 __kernel_sin __kernel_tan __math_divzero __math_invalid __math_oflow __rem_pio2 acosl asinl atanhl atanl coshl expl expm1l floorl fmodl frexpl log10l log1pl log2l logl powl remainderl roundl scalbnl sinhl sinl tanhl truncl'.split())
 for line in code.splitlines():
  label=re.match(r'^[0-9a-f]+ <([^>]+)>:',line)
  if label:function=label[1]
  if re.search(r'\t[us]div\s',line):bad.append(line)
  if re.search(r'\tv[a-z][a-z0-9.]*\s',line) and function not in fp_symbols and not(copper_spans and function=='zu_fill32') and not(neon_experiment and function in {'zu_neon_available','zu_neon_snapshot','zu_convert_neon','zu_convert_neon320','zu_bitplane_neon','zu_convert_rgb565'}):bad.append(line)
 if bad:raise ValueError('Unsupported instruction in integer-only worker:\n'+'\n'.join(bad[:10]))

audit_integer_context(OUT/'uae-machine.elf')

# Optional isolated Amiga diagnostic package. All media stays external/private.
import sys,re,importlib.util,hashlib
if '--hardware' in sys.argv:
 hw=OUT/'machine';hw.mkdir(exist_ok=True)
 common=(['-DZZUAE_AUDIO_DIAGNOSTIC'] if audio_diagnostic else [])+(['-DZZUAE_AUDIO_RESERVE'] if audio_reserve else [])+[f'-DZZ_BLOCK_SIZE={allocation}','-DZZ_CONTROL=0x480000',f'-DMB_ALLOCATION={allocation}u','-DMB_MMU','-DMB_DCACHE']
 if rgb565_fullscreen:common+=['-DZZUAE_RGB565_FULLSCREEN']
 for name in ['worker.cpp','mmu.c','mmu.h','mmu_asm.S','mmu_plan.h']:
  data=(ROOT/'amiga/mesen_bench'/name).read_text()
  if name=='mmu_plan.h':
   moves={'0x40000u':'0x400000u','0x50000u':'0x420000u','0x60000u':'0x430000u','0x80000u':'0x480000u','0x84000u':'0x640000u','0x82000u':'0x482000u','0x82400u':'0x482400u'}
   data=re.sub('|'.join(moves),lambda m:moves[m[0]],data)
  if name=='worker.cpp':
   data='#include "machine.h"\n'+data
   data=data.replace('    shared=base;','    shared=base;zzuae_shared(base);')
  (hw/name).write_text(data)
 hwobjects=objects.copy()
 for name in ['worker.cpp','mmu.c','mmu_asm.S']:
  source=hw/name;target=hw/(name+'.o');cpp=source.suffix=='.cpp'
  opts=flags if cpp else [f for f in flags if f not in ['-std=gnu++11','-fno-exceptions','-fno-rtti','-fpermissive']]
  subprocess.run([*RUN,'arm-none-eabi-g++' if cpp else 'arm-none-eabi-gcc','-I'+inside(hw),*opts,*common,'-c',inside(source),'-o',inside(target)],check=True)
  hwobjects.append(target)
 (hw/'payload.ld').write_text(link.replace('ENTRY(mesen_test)','ENTRY(_start)'))
 elf=hw/'uae.elf'
 subprocess.run(['/opt/homebrew/opt/lld/bin/ld.lld','-shared','-Bsymbolic','--no-undefined','--gc-sections','-T',str(hw/'payload.ld'),*map(str,hwobjects),'--exclude-libs=ALL',str(ROOT/'.context/amiga/pocketsnes/libc.a'),str(OUT/'libgcc.a'),'-o',str(elf)],check=True)
 audit_integer_context(elf)
 spec=importlib.util.spec_from_file_location('uaeelf',SRC/'elf.py');packer=importlib.util.module_from_spec(spec);spec.loader.exec_module(packer)
 payload,relocations,entry=packer.unpack(elf.read_bytes(),allocation_size=allocation)
 symbols={p[2]:int(p[0],16) for line in subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm',str(elf)],text=True).splitlines() if len(p:=line.split())==3}
 disk1_offset=symbols['zzuae_disk1_image']
 assert disk1_offset%64==0 and 0x640000<=disk1_offset and disk1_offset+901120<=allocation-0x30000
 from build_zz9000_debug import unpack_elf
 mapping,rel,point=unpack_elf((OUT/'mapping.elf').read_bytes());assert not rel and not point
 array=lambda name,data:'static const unsigned char '+name+'[]={'+','.join(map(str,data))+'};\n'
 (hw/'zz_payload.h').write_text(f'#define ZZ_ENTRY {entry}u\n'+array('zz_image',payload)+array('zz_mapping_probe',mapping)+'static const unsigned long zz_relocations[]={'+','.join(map(str,relocations))+'};\n')
 host=(ROOT/'amiga/mesen_bench/host.c').read_text().replace('#include "expected.h"','#include "machine.h"\n#include "profiles.h"\n#include <stdlib.h>\n#include <errno.h>\n#include <string.h>\n#ifdef UAE_BOOT\nstatic const char *disk_path="RAM:WB12.adf",*rom_path="RAM:Kick12.rom";\nstatic ULONG frame_limit=UAE_BOOT_FRAMES,boot_options,frame_period=20000,profile=ZP_LEGACY,audio_mode,joystick_mode=1,display_rate=50,scanline_mode,show_fps,fullscreen_mode;\n#endif').replace('10000000u','120000000u')
 host=f'#define UAE_DISK1_OFFSET {disk1_offset}u\n'+host
 host=host.replace('static const char *disk_path=', 'static unsigned rtc_mode,ntsc_mode,persistent_mode;\nstatic const char *disk1_path="",*hdf_path="";\nstatic const char *disk_path=')
 start=host.index('    if(!request(MB_VERIFY))goto done;');end=host.index('\ndone:',start)
 host=host[:start]+'''    #ifdef UAE_BOOT
    ad_put(shared,UAE_VIDEO_NTSC,ntsc_mode);syncio->push(shared+UAE_VIDEO_NTSC,4,NULL);
    ad_put(shared,UAE_DF0_EMPTY,!*disk_path);syncio->push(shared+UAE_DF0_EMPTY,4,NULL);
    if(!us_host_open())goto done;
    puts("STARTUP Loading Kickstart and DF0...");
    if(!load_media(rom_path,UAE_ROM,zp_rom_size(profile)) || (*disk_path && !load_media(disk_path,UAE_DISK,UAE_DISK_SIZE)))goto done;
    if(*disk1_path && !load_media(disk1_path,UAE_DISK1_OFFSET,UAE_DISK_SIZE))goto done;
    ad_put(shared,UAE_DF1_PRESENT,*disk1_path!=0);syncio->push(shared+UAE_DF1_PRESENT,4,NULL);syncio->barrier(NULL);
    if(*disk1_path)printf("MEDIA df1=%s\\n",disk1_path);
    {struct DateStamp stamp;DateStamp(&stamp);
     ULONG seconds=(ULONG)stamp.ds_Days*86400u+(ULONG)stamp.ds_Minute*60u+(ULONG)stamp.ds_Tick/TICKS_PER_SECOND+252460800u;
     ad_put(shared,UAE_RTC_ENABLE,rtc_mode);ad_put(shared,UAE_RTC_SECONDS,seconds);
     syncio->push(shared+UAE_RTC_ENABLE,8,NULL);syncio->barrier(NULL);
     if(rtc_mode)printf("STARTUP RTC enabled; host wall-clock seconds=%u\\n",seconds);}

    {const volatile UBYTE *rom=shared+UAE_ROM;ULONG major=((ULONG)rom[12]<<8)|rom[13],rev=((ULONG)rom[14]<<8)|rom[15],sum=0,crc=0xffffffffu;
     for(ULONG at=0;at<zp_rom_size(profile);at+=4){ULONG old=sum;sum+=ad_get(rom,at);if(sum<old)sum++;}
     for(ULONG at=0;at<zp_rom_size(profile);at++)crc=zp_crc_byte(crc,rom[at]);
     if(!zp_rom_target_ok(crc^0xffffffffu) || sum!=0xffffffffu || !zp_rom_matches(profile,major,rev)){puts("ERROR Kickstart does not match selected machine or checksum failed");goto done;}
     printf("STARTUP Kickstart %u.%u verified\\n",major,rev);}
    printf("MEDIA df0=%s target_frames=%u input=%u volatile_write=%u\\n",disk_path,frame_limit,boot_options&3u,(boot_options&4u)!=0);
    ad_put(shared,UAE_OPTIONS,frame_limit);ad_put(shared,UAE_OPTIONS+4,boot_options);ad_put(shared,UAE_OPTIONS+20,profile==ZP_LEGACY?0:profile+1);ad_put(shared,UAE_OPTIONS+40,display_rate);syncio->push(shared+UAE_OPTIONS,44,NULL);syncio->barrier(NULL);
    if((boot_options&8u) && !live_open(timer))goto done;
    if(!ua_audio_host_open(shared,syncio,audio_mode))goto done;
    printf("STARTUP Booting %s...\\n",profile==0?"A1000":profile==2?"A500 Plus":profile==3?"A600":profile==4?"A1200":"A500");
    t0=us();
    {int completed=request(MB_BENCH);
     syncio->pull(shared+UAE_OPTIONS+112,8,NULL);
     printf("MEMORY startup_heap_peak=%u metadata_limit=%u\\n",ad_get(shared,UAE_OPTIONS+112),ad_get(shared,UAE_OPTIONS+116));
     if(!completed)goto done;}
    if(*disk1_path){syncio->pull(shared+UAE_DF1_CRC,4,NULL);printf("DF1 loaded_crc32=%08x\\n",ad_get(shared,UAE_DF1_CRC));}
    syncio->pull(shared+UAE_LIVE,32,NULL);
    syncio->pull(shared+UAE_OPTIONS+56,16,NULL);
    printf("DRAW frames=%u skipped=%u\\n",ad_get(shared,UAE_OPTIONS+64),ad_get(shared,UAE_OPTIONS+68));
    printf("BITPLANES neon_rows=%u scalar_rows=%u\\n",ad_get(shared,UAE_OPTIONS+56),ad_get(shared,UAE_OPTIONS+60));
    printf("PIXELS neon_rows=%u scalar_rows=%u simd_checks=%u simd_errors=%u\\n",ad_get(shared+UAE_LIVE,UL_NEON_ROWS),ad_get(shared+UAE_LIVE,UL_SCALAR_ROWS),ad_get(shared+UAE_LIVE,UL_SIMD_CHECKS),ad_get(shared+UAE_LIVE,UL_SIMD_ERRORS));
    syncio->pull(shared+0x482a00u,16,NULL);
    if(ad_get(shared,0x482a00u))printf("JITCACHE magic=%08x checks=%u commits=%u released=%u (cache witness only)\\n",ad_get(shared,0x482a00u),ad_get(shared,0x482a04u),ad_get(shared,0x482a08u),ad_get(shared,0x482a0cu));
    syncio->pull(shared+0x482900u,96,NULL);
    for(unsigned stage=0;stage<6;stage++)if(ad_get(shared,0x482908u+stage*16))
      printf("STAGE id=%u ticks_hi=%u ticks_lo=%u calls=%u\\n",stage,ad_get(shared,0x482900u+stage*16),ad_get(shared,0x482904u+stage*16),ad_get(shared,0x482908u+stage*16));
    printf("BOOT elapsed_us=%u rendered_frames=%u\\n",(ULONG)(us()-t0),value(9));
    #else
    if(!request(MB_VERIFY))goto done;
    if(value(0)!=100000 || value(2)!=1000010 || value(3)!=0x60000000u || value(7)!=0x108)goto done;
    #endif
    printf("UAE_MACHINE instructions=%u cycles=%u hash=%08x pc=%08x frames=%u ticks=%u\\n",value(0),value(2),value(3),value(7),value(9),value(6));
    #ifdef UAE_BOOT
    if(frame_limit)
    #endif
    {
      ULONG bytes;
      BPTR output;
      #ifdef UAE_BOOT
      bytes=640*256*2;output=Open("RAM:ZZUAE-Boot.rgb565",MODE_NEWFILE);
      #else
      bytes=320*256*2;output=Open("RAM:ZZUAE-OCS.rgb565",MODE_NEWFILE);
      #endif
      if(!output)goto done;
      syncio->pull(shared+UAE_FRAME,bytes,NULL);
      if(Write(output,(APTR)(shared+UAE_FRAME),bytes)!=(LONG)bytes){Close(output);goto done;}
      Close(output);
    }
    #ifdef UAE_BOOT
    if(frame_limit && !live_quit && value(9)!=frame_limit)puts("UAE_MACHINE instruction bound reached before frame target; capture retained");
    #endif
    syncio->pull(shared+UAE_OPTIONS+8,12,NULL);
    syncio->pull(shared+UAE_OPTIONS+128,16,NULL);
    printf("FAST_MEMORY configured=%u address=%08x exec_total=%u verified=%u\\n",ad_get(shared,UAE_OPTIONS+128),ad_get(shared,UAE_OPTIONS+132),ad_get(shared,UAE_OPTIONS+136),ad_get(shared,UAE_OPTIONS+140));
    printf("MEMORY chip=%u slow=%u verified=%u\\n",ad_get(shared,UAE_OPTIONS+8),ad_get(shared,UAE_OPTIONS+12),ad_get(shared,UAE_OPTIONS+16));
    puts("UAE_MACHINE PASS; execution and transport check; audible quality requires listening");fflush(stdout);rc=0;
''' +host[end:]
 host=host.replace('MESEN CPU-ONLY','UAE MACHINE DIAGNOSTIC').replace('ULONG t0,t1,rate,i;','ULONG t0,t1,rate;')
 # Wrapper supplies optional diagnostic media/frame arguments; the shared
 # launcher and its mapping/teardown implementation remain byte-for-byte source.
 host+='''
#undef main
extern int zzuae_main(int,char **);
/* The polling loops handle Ctrl-C cooperatively. libc must never abort
 * during ARM restoration, port removal or allocation release. */
void __chkabort(void){}
#ifdef UAE_BOOT
static int registered_run(char **argv) {
    struct MsgPort *port;char name[48];int rc;
    snprintf(name,sizeof(name),"ZZUAE.Run.%.8s",argv[1]);
    port=CreateMsgPort();if(!port)return 20;
    port->mp_Node.ln_Name=name;
    Forbid();if(FindPort(name)){Permit();DeleteMsgPort(port);return 20;}
    AddPort(port);Permit();
    puts("STARTUP Preparing ZZ9000...");
    struct Process *process=(struct Process*)FindTask(NULL);
    APTR previous_window=process->pr_WindowPtr;process->pr_WindowPtr=(APTR)-1;
    rc=zzuae_main(3,argv);
    process->pr_WindowPtr=previous_window;
    RemPort(port);DeleteMsgPort(port);return rc;
}
#endif
int main(int argc,char **argv) {
    setvbuf(stdout,NULL,_IONBF,0);
    #ifdef UAE_BOOT
    if(argc>=4 && argc<=48) {
        disk_path=argv[3];
        if(argc>=5){char *end;errno=0;frame_limit=strtoul(argv[4],&end,10);
            if(errno || !*argv[4] || *end || frame_limit>6000)return 20;}
        {int i;for(i=5;i<argc;i++) {
            if(!strcmp(argv[i],"ROM") && i+1<argc)rom_path=argv[++i];
            else if(!strcmp(argv[i],"RTC") && i+1<argc){
                const char *value=argv[++i];
                if(!strcmp(value,"ON"))rtc_mode=1;
                else if(!strcmp(value,"OFF"))rtc_mode=0;
                else {puts("ERROR RTC must be ON or OFF");return 20;}
            }
            else if(!strcmp(argv[i],"VIDEO") && i+1<argc){const char*v=argv[++i];if(!strcmp(v,"PAL"))ntsc_mode=0;else if(!strcmp(v,"NTSC"))ntsc_mode=1;else return 20;}
            else if(!strcmp(argv[i],"HDF") && i+1<argc)hdf_path=argv[++i];
            else if(!strcmp(argv[i],"SAVE")){persistent_mode=1;boot_options|=4u;}
            else if(!strcmp(argv[i],"DF1") && i+1<argc)disk1_path=argv[++i];
            else if(!strcmp(argv[i],"FPS") && i+1<argc){
                const char *rate=argv[++i];
                if(!strcmp(rate,"25"))frame_period=40000;
                else if(!strcmp(rate,"30"))frame_period=33334;
                else if(!strcmp(rate,"50"))frame_period=20000;
                else if(!strcmp(rate,"60"))frame_period=16667;
                else if(!strcmp(rate,"MAX"))frame_period=0;
                else return 20;
            }
            else if(!strcmp(argv[i],"RAM") && i+1<argc){
                const char *ram=argv[++i];
                if(!strcmp(ram,"1M") || !strcmp(ram,"EXPANDED"))boot_options|=32u;
                else if(!strcmp(ram,"FAST2"))boot_options|=32u|128u;
                else if(!strcmp(ram,"FAST4"))boot_options|=32u|256u;
                else if(!strcmp(ram,"FAST8"))boot_options|=32u|384u;
                else if(!strcmp(ram,"512K") || !strcmp(ram,"BASE"))boot_options&=~32u;
                else return 20;
            }
            else if(!strcmp(argv[i],"MODEL") && i+1<argc){
                const char *model=argv[++i];
                if(!strcmp(model,"A1000"))profile=ZP_A1000;
                else if(!strcmp(model,"A500"))profile=ZP_A500;
                else if(!strcmp(model,"A500PLUS"))profile=ZP_A500PLUS;
                else if(!strcmp(model,"A600"))profile=ZP_A600;
                else if(!strcmp(model,"A1200"))profile=ZP_A1200;
                else return 20;
            }
            else if(!strcmp(argv[i],"SCANLINES") && i+1<argc){
                const char *value=argv[++i];
                if(value[0]<'0' || value[0]>'3' || value[1])return 20;
                scanline_mode=value[0]-'0';
            }
            else if(!strcmp(argv[i],"JOY") && i+1<argc){
                const char *joy=argv[++i];
                if(!strcmp(joy,"OFF"))joystick_mode=0;
                else if(!strcmp(joy,"PORT2"))joystick_mode=1;
                else if(!strcmp(joy,"USB"))joystick_mode=2;
                else return 20;
            }
            else if(!strcmp(argv[i],"RATE") && i+1<argc){
                const char *rate=argv[++i];
                if(strcmp(rate,"0") && strcmp(rate,"22050") && strcmp(rate,"27000"))return 20;
                if(!ua_audio_host_rate(!strcmp(rate,"0")?0:!strcmp(rate,"27000")?27000:22050))return 20;
            }
            else if(!strcmp(argv[i],"AUDIO") && i+1<argc){
                const char *sound=argv[++i];
                if(!strcmp(sound,"OFF"))audio_mode=0;
                else if(!strcmp(sound,"PAULA"))audio_mode=1;
                else if(!strcmp(sound,"AHI"))audio_mode=2;
                else return 20;
            }
            else if(!strcmp(argv[i],"SHOWFPS"))show_fps=1;
            else if(!strcmp(argv[i],"FULLSCREEN"))fullscreen_mode=1;
            else if(!strcmp(argv[i],"FULLSCREENHIRES"))fullscreen_mode=2;
            else if(!strcmp(argv[i],"WRITE"))boot_options|=4u;
            else if(!strcmp(argv[i],"LIVE"))boot_options|=24u;
            else if(!strcmp(argv[i],"COPY"))boot_options|=8u;
            else if(!strcmp(argv[i],"LMB"))boot_options=(boot_options&~3u)|1u;
            else if(!strcmp(argv[i],"FIRE"))boot_options=(boot_options&~3u)|2u;
            else if(!strcmp(argv[i],"SPACE"))boot_options=(boot_options&~3u)|3u;
            else return 20;
        }}
        if(*hdf_path && profile!=ZP_A600 && profile!=ZP_A1200){puts("ERROR IDE HDF requires A600 or A1200");return 20;}
        if(show_fps && !frame_limit){puts("ERROR SHOWFPS is a bounded test-only option");return 20;}
        if((!frame_limit || fullscreen_mode || show_fps) && !(boot_options&UAE_OPT_LIVE))return 20;
        if(audio_mode){
            if(!(boot_options&UAE_OPT_LIVE))return 20;
            display_rate=frame_period==40000?25:frame_period==33334?30:frame_period==20000?50:frame_period==16667?60:ntsc_mode?60:50;
            boot_options|=UAE_OPT_AUDIO;frame_period=0; /* PCM consumption paces PAL guest time. */
        }
        return registered_run(argv);
    }
    if(argc==3)return registered_run(argv);
    #endif
    return zzuae_main(argc,argv);
}
'''
 pos=host.index('int ff_window(')
 host=host[:pos]+'''#ifdef UAE_BOOT
static int load_media(const char *name,ULONG offset,ULONG size) {
    BPTR f=Open((STRPTR)name,MODE_OLDFILE);ULONG n=0;UBYTE b[8192];LONG got;
    if(!f){printf("Missing media %s\\n",name);return 0;}
    while(n<size){ULONG want=size-n;if(want>sizeof b)want=sizeof b;
        got=Read(f,b,want);if(got!=(LONG)want){Close(f);return 0;}
        CopyMem(b,(APTR)(shared+offset+n),want);n+=want;
    }
    got=Read(f,b,1);Close(f);if(got!=0)return 0;
    syncio->push(shared+offset,size,NULL);syncio->barrier(NULL);return 1;
}
#endif
''' +host[pos:]
 if cyclone_core:
  marker='    printf("STARTUP Booting %s...'
  assert host.count(marker)==1
  host=host.replace(marker,'    puts("STARTUP CPU: ZZUAE-Cyclone Experimental Core (68000; no prefetch or FPU)");\n'+marker)
 if guest_jit:
  host=host.replace('            if(ad_get(reply,MB_ERROR))printf', '            if(ad_get(reply,MB_ERROR))printf("GUEST_ERROR reason=%u\\n",value(4));\n            if(ad_get(reply,MB_ERROR))printf')
  host=host.replace('display_rate=50,scanline_mode,show_fps,fullscreen_mode;', 'display_rate=50,scanline_mode,show_fps,fullscreen_mode,engine;')
  host=host.replace('argc<=24','argc<=26')
  host=host.replace('else if(!strcmp(argv[i],"SCANLINES")', 'else if(!strcmp(argv[i],"ENGINE") && i+1<argc){const char *e=argv[++i];if(!strcmp(e,"JIT"))engine=1;else if(!strcmp(e,"INTERPRETER020"))engine=2;else return 20;}\n            else if(!strcmp(argv[i],"SCANLINES")')
  host=host.replace('syncio->push(shared+UAE_OPTIONS,44,NULL);', 'ad_put(shared,UAE_OPTIONS+44,engine);syncio->push(shared+UAE_OPTIONS,48,NULL);')
  host=host.replace('    t0=us();\n    if(!request(MB_BENCH))', '    printf("STARTUP CPU: %s\\n",engine==1?"68020 JIT (experimental)":engine==2?"68020 interpreter (experimental)":"68000 compatible");\n    t0=us();\n    if(!request(MB_BENCH))')
  host=host.replace('    printf("UAE_MACHINE instructions=', '    #ifdef UAE_BOOT\n    syncio->pull(shared+UAE_OPTIONS+48,8,NULL);\n    printf("JIT_PLAYER translated_sites=%u fallback_sites=%u engine=%u\\n",ad_get(shared,UAE_OPTIONS+48),ad_get(shared,UAE_OPTIONS+52),engine);\n    #endif\n    printf("UAE_MACHINE dispatches=')
 if guest_jit:
  host=host.replace('#include "machine.h"', '#include "machine.h"\n#include "jit_profile.h"')
  marker='    printf("BOOT elapsed_us='
  report='''    syncio->pull(shared+ZJ_PROFILE_BASE,ZJ_PROFILE_BYTES,NULL);
    if(ad_get(shared,ZJ_PROFILE_BASE)==ZJ_PROFILE_MAGIC){
      printf("JIT_PROFILE dispatches=%u samples=%u\\n",ad_get(shared,ZJ_PROFILE_BASE+4),ad_get(shared,ZJ_PROFILE_BASE+8));
      for(unsigned i=0;i<ZJ_STAGES;i++)printf("JIT_STAGE id=%u ticks_hi=%u ticks_lo=%u calls=%u\\n",i,ad_get(shared,ZJ_PROFILE_BASE+16+16*i),ad_get(shared,ZJ_PROFILE_BASE+20+16*i),ad_get(shared,ZJ_PROFILE_BASE+24+16*i));
    }
'''
  host=host.replace(marker,report+marker)
 if guest_fpu:
  host=host.replace('if(value(0)!=100000 || value(2)!=1000010 || value(3)!=0x60000000u || value(7)!=0x108)goto done;', 'if(value(0)!=10 || !value(2) || value(1) || value(4))goto done;\n    puts("GUEST_FPU VERIFY PASS: arithmetic, sqrt, rounding, extended storage");')
  host=host.replace('fullscreen_mode,engine;', 'fullscreen_mode,engine,guest_fpu;')
  host=host.replace('argc<=26','argc<=28')
  host=host.replace('else if(!strcmp(argv[i],"ENGINE")','else if(!strcmp(argv[i],"FPU") && i+1<argc){const char *f=argv[++i];if(!strcmp(f,"68882"))guest_fpu=1;else if(!strcmp(f,"OFF"))guest_fpu=0;else return 20;}\n            else if(!strcmp(argv[i],"ENGINE")')
  host=host.replace('if(show_fps && !frame_limit)', 'if(guest_fpu && !engine){puts("ERROR Guest FPU requires an accelerated 68020 CPU");return 20;}\n        if(show_fps && !frame_limit)')
  host=host.replace('syncio->push(shared+UAE_OPTIONS,48,NULL);','ad_put(shared,UAE_OPTIONS+72,guest_fpu);syncio->push(shared+UAE_OPTIONS,80,NULL);')
  host=host.replace('    t0=us();\n    if(!request(MB_BENCH))','    printf("STARTUP Guest FPU: %s (ARM VFP, experimental double precision)\\n",guest_fpu?"68882":"Off");\n    t0=us();\n    if(!request(MB_BENCH))')
  host=host.replace('    printf("UAE_MACHINE dispatches=', '    syncio->pull(shared+UAE_OPTIONS+72,24,NULL);\n    if(ad_get(shared,UAE_OPTIONS+80)){puts("ERROR FPU state mismatch");goto done;}\n    printf("GUEST_FPU model=%u instructions=%u state_mismatch=%u\\n",ad_get(shared,UAE_OPTIONS+72)?68882:0,ad_get(shared,UAE_OPTIONS+76),ad_get(shared,UAE_OPTIONS+80));\n    printf("GUEST_FPU_ACTIVITY data_ops=%u saves=%u restores=%u\\n",ad_get(shared,UAE_OPTIONS+84),ad_get(shared,UAE_OPTIONS+88),ad_get(shared,UAE_OPTIONS+92));\n    printf("UAE_MACHINE dispatches=')
 # Optional live mode shares the same allocation and mandatory teardown.
 marker='static int request(ULONG op) {'
 host=host.replace(marker,'#ifdef UAE_BOOT\n#include "audio_host.h"\n#include "live_host.h"\n#include "storage_host.h"\n#endif\n'+marker)
 host=host.replace('        syncio->pull(reply,96,NULL);', '#ifdef UAE_BOOT\n        if(!ua_audio_host_service()){live_abort();}\n        if(!us_host_service()){live_abort();}\n        if(live_window){\n#ifdef ZZUAE_SESSION_MENU\n            ULONG paused=live_paused_us;live_poll();start+=live_paused_us-paused;\n#else\n            live_poll();\n#endif\n        }\n#endif\n        syncio->pull(reply,96,NULL);')
 host=host.replace('            if(ad_get(reply,MB_ERROR))printf', '#ifdef UAE_BOOT\n            if(live_quit && ad_get(reply,MB_ERROR)==2)return !live_failed;\n#endif\n            if(ad_get(reply,MB_ERROR))printf')
 host=host.replace('        if(SetSignal(0,SIGBREAKF_CTRL_C)&SIGBREAKF_CTRL_C)return 0;', '#ifdef UAE_BOOT\n        if(!live_window)\n#endif\n        if(SetSignal(0,SIGBREAKF_CTRL_C)&SIGBREAKF_CTRL_C)return 0;')
 host=host.replace('    ULONG token=(sequence+1)', '#ifdef UAE_BOOT\n    ULONG timeout=(live_window && op==MB_BENCH)?zu_run_timeout(frame_limit,audio_mode?20000:frame_period):120000000u;\n#else\n    ULONG timeout=120000000u;\n#endif\n    ULONG token=(sequence+1)')
 host=host.replace('} while((ULONG)(us()-start)<120000000u);', '''} while(
#ifdef UAE_BOOT
        zu_request_wait(us(),start,timeout,live_quit,live_stop_time)
#else
        (ULONG)(us()-start)<timeout
#endif
    );''')
 host=host.replace('        Delay(1);', '#ifdef UAE_BOOT\n        if(live_window)live_idle();else\n#endif\n        Delay(1);')
 host=host.replace('done:\n    if(opened)', 'done:\n#ifdef UAE_BOOT\n    if(live_window)live_elapsed=us()-live_started;\n    {ULONG drain_start=us();while(ua_audio_host_pending() && (ULONG)(us()-drain_start)<2000000u){if(!ua_audio_host_service())break;Delay(1);}}\n    if(!ua_audio_host_close())rc=20;\n#endif\n    if(opened)')
 host += '\nvoid ff_cleanup(void) {\n#ifdef UAE_BOOT\n live_close();us_host_close();\n#endif\n}\n'
 from prepare_uae4arm_clock import host_clock
 host=host_clock(host)
 from prepare_uae4arm_cadence import host_cadence
 host=host_cadence(host)
 from prepare_uae4arm_audio_rate import host_audio_rate
 host=host_audio_rate(host)
 from prepare_uae4arm_picture import host_picture
 host=host_picture(host)
 (hw/'host.c').write_text(host)
 from amiga import PIN
 includes=['-I'+str(hw.relative_to(ROOT)),'-I'+str(SRC.relative_to(ROOT)),'-Iamiga/mesen_bench','-Iamiga/arm_debug','-Iamiga/arm_debug/zz9000']
 if '-DZZUAE_DISK_SWAP' in flags:common.append('-DZZUAE_DISK_SWAP')
 for boot in [False,True]:
  name='ZZUAEBoot' if boot else 'ZZUAEOCS'
  appname='ZZUAE-Cyclone Experimental Core' if cyclone_core and boot else name
  command=['podman','--connection','nuflix-converter-root','run','--rm','--platform','linux/amd64','-v',str(ROOT)+':/work','-w','/work',PIN['image'],'m68k-amigaos-gcc','-std=c99','-noixemul','-m68020','-O2','-Wall','-Wextra','-Werror',*common,*includes,'-DZZ_HEADLESS_BENCH','-DFF_DIRECT','-DZZ_RELEASE','-DZZ_HEADLESS_MMU','-DZZ_HEADLESS_ICACHE','-DZZ_APP_NAME="'+name+'"','-DZZ_APP_VERSION="'+VERSION+'"','-DZZ_MIN_STACK=131072']
  if cyclone_core and boot:
   command[command.index('-DZZ_APP_NAME="'+name+'"')]='-DZZ_APP_NAME="'+appname+'"'
  if boot:command+=['-DUAE_BOOT','-DZZUAE_SESSION_MENU',str((SRC/'audio_host.c').relative_to(ROOT))]
  command+=['-Dmain=zzuae_main','amiga/arm_debug/zz9000/launcher.c',str((hw/'host.c').relative_to(ROOT)),'-lamiga','-o',str((hw/name).relative_to(ROOT))]
  subprocess.run(command,check=True)
 print('Built hardware diagnostics',len(payload),'ARM bytes')

if '--hardware' in sys.argv:
 subprocess.run(['podman','--connection','nuflix-converter-root','run','--rm','--platform','linux/amd64','-v',str(ROOT)+':/work','-w','/work',PIN['image'],'m68k-amigaos-gcc','-std=c99','-noixemul','-m68020','-O2','-Wall','-Wextra','-Werror',str((SRC/'preview.c').relative_to(ROOT)),'-lamiga','-o',str((hw/'ZZUAEPreview').relative_to(ROOT))],check=True)

if '--hardware' in sys.argv:
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 sources=[*SRC.rglob('*'),*ROOT.glob('scripts/*uae4arm*.py'),*ROOT.glob('tests/amiga/uae4arm/*')]
 if copper_spans:sources.append(ROOT/'scripts/prepare_copper_spans.py')
 if BUILD_CONFIG.get('deferred_output'):sources.append(ROOT/'scripts/prepare_deferred_output.py')
 sources.append(ROOT/'amiga/common/rtg_mapping.h')
 sources += [ROOT/'amiga/c64/next'/name for name in ('journal.h','block_store.h','journal_io.h')]
 sources += [ROOT/p for p in ['amiga/mesen_bench/worker.cpp','amiga/mesen_bench/mmu.c','amiga/mesen_bench/mmu_asm.S','amiga/mesen_bench/mmu_plan.h','amiga/mesen_bench/host.c','amiga/arm_debug/zz9000/launcher.c']]
 record={'version':VERSION,'guest_jit':guest_jit,'guest_fpu':guest_fpu,'jit_cache_test':jit_cache_test,'neon_renderer':neon_experiment,'neon_bitplanes':'-DZZUAE_NEON_BITPLANES' in flags,'neon_half':'-DZZUAE_NEON_HALF' in flags,'early_draw':'-DZZUAE_EARLY_DRAW' in flags,'early_pressure':'-DZZUAE_EARLY_PRESSURE' in flags,'copper_prediction':'-DZZUAE_COPPER_PREDICT' in flags,'profile_stages':'-DZZUAE_PROFILE' in flags,'upstream':json.loads((OUT/'compile.json').read_text()),
  'compiler':subprocess.check_output([*RUN,'arm-none-eabi-g++','--version'],text=True).splitlines()[0],
  'sources':{str(p.relative_to(ROOT)):sha(p) for p in sources if p.is_file() and '__pycache__' not in str(p)},
  'archives':{str(p.relative_to(ROOT)):sha(p) for p in [OUT/'libgcc.a',ROOT/'.context/amiga/pocketsnes/libc.a']},
  'artifacts':{p.name:sha(p) for p in [OUT/'uae-machine.elf',hw/'uae.elf',hw/'ZZUAEOCS',hw/'ZZUAEBoot',hw/'ZZUAEPreview']},
  'scope':'PAL/NTSC OCS/ECS and experimental A1200 AGA; optional 68020 JIT/interpreter' if guest_jit else 'PAL/NTSC OCS/ECS compatible 68000 player'}
 if cyclone_core:record['scope']='Optional experimental Cyclone 68000, no prefetch or FPU'
 record['silent_cadence']=True
 record['runtime_allocation_bytes']=allocation
 record['effective_flags']=flags
 record['usb_audio_reserve']=audio_reserve
 record['audio_diagnostic']=audio_diagnostic
 record['rgb565_fullscreen']=rgb565_fullscreen
 record['neon_rgb565']=neon_rgb565
 (OUT/'build-manifest.json').write_text(json.dumps(record,indent=2)+'\n')
