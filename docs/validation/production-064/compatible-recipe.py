import argparse,hashlib,json,shutil,subprocess,importlib.util
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('kind',choices=['compatible','accelerated','fpu','cyclone']);a=p.parse_args()
R=Path.cwd();C=R/'.context/ZZUAE-ARM-68K';O=R/'.context/uae-release064'/(a.kind+'-r2' if a.kind=='compatible' else a.kind)
sources={'compatible':('.context/uae-model-ram/r2-000','ZZUAE-Player'),'accelerated':('.context/uae-model-ram/r2-020','ZZUAE-Player'),'fpu':('.context/uae-storage-next/fpu-r2','ZZUAE-FPU'),'cyclone':('.context/uae-storage-next/cyclone-r4/machine','ZZUAE-Cyclone')}
path,name=sources[a.kind];B=R/path;manifest=B/'build.json' if a.kind!='cyclone' else B.parent/'build-manifest.json';j=json.loads(manifest.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not O.exists();O.mkdir(parents=True)
for f in ['host.c','mmu.h','mmu_plan.h','zz_payload.h','uae.elf']:shutil.copy2(B/f,O/f)
assert sha(B/name)==j['artifacts'][name]
s=importlib.util.spec_from_file_location('elf',C/'amiga/uae4arm/elf.py');elf=importlib.util.module_from_spec(s);s.loader.exec_module(elf)
size=j['runtime_allocation_bytes'];payload=bytes(elf.unpack((B/'uae.elf').read_bytes(),allocation_size=size)[0]);assert payload in (B/name).read_bytes()
flags=['-DZZUAE_AUDIO_RESERVE',f'-DZZ_BLOCK_SIZE={size}','-DZZ_CONTROL=0x480000',f'-DMB_ALLOCATION={size}u','-DMB_MMU','-DMB_DCACHE','-DZZUAE_DISK_SWAP']
if a.kind!='fpu':flags+=['-DZZUAE_RGB565_FULLSCREEN']
if j.get('pcmcia'):flags+=['-DZZUAE_PCMCIA']
app='ZZUAE-FPU' if a.kind=='fpu' else 'ZZUAE-Cyclone Experimental Core' if a.kind=='cyclone' else 'ZZUAE'
rel=lambda p:str(p.relative_to(R));image=json.loads((R/'amiga/upstream.json').read_text())['image']
cmd=['podman','--connection','nuflix-converter-root','run','--rm','--platform','linux/amd64','-v',str(R)+':/work','-w','/work',image,'m68k-amigaos-gcc','-std=c99','-noixemul','-m68020','-O2','-Wall','-Wextra','-Werror',*flags,'-I'+rel(O),'-I'+rel(C/'amiga/uae4arm'),'-Iamiga/mesen_bench','-Iamiga/arm_debug','-Iamiga/arm_debug/zz9000','-DZZ_HEADLESS_BENCH','-DFF_DIRECT','-DZZ_RELEASE','-DZZ_HEADLESS_MMU','-DZZ_HEADLESS_ICACHE','-DZZ_APP_NAME="'+app+'"','-DZZ_MIN_STACK=131072','-DUAE_BOOT','-DZZUAE_SESSION_MENU','-Dmain=zzuae_main',rel(C/'amiga/uae4arm/audio_host.c'),'amiga/arm_debug/zz9000/launcher.c',rel(O/'host.c'),'-lamiga']
for version,output in [(j['version'],'Reference'),('0.6.4-dev',name)]:
 subprocess.run([*cmd,'-DZZ_APP_VERSION="'+version+'"','-o',rel(O/output)],check=True)
 if output=='Reference':assert sha(O/output)==sha(B/name),'Reference mismatch: '+a.kind
 else:assert payload in (O/output).read_bytes()
record={'version':'0.6.4-dev','candidate':rel(B/name),'candidate_sha256':sha(B/name),'base_manifest_sha256':sha(manifest),'reference_reproduced':True,'arm_payload_unchanged':True,'host_source_unchanged':sha(O/'host.c')==sha(B/'host.c'),'artifact':name,'artifact_sha256':sha(O/name),'arm_elf_sha256':sha(O/'uae.elf'),'sources':{rel(f):sha(f) for f in [C/'amiga/uae4arm/audio_host.c',Path(__file__).resolve()]},'compile_command':cmd}
(O/'promotion.json').write_text(json.dumps(record,indent=2)+'\n');print('PASS',a.kind,flush=True)
