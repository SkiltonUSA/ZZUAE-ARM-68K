#!/usr/bin/env python3
"""Build an isolated launcher and folder-migration helpers; retain accepted cores."""
from pathlib import Path
import argparse,json,os,subprocess,sys,hashlib
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--output-dir',type=Path,required=True)
p.add_argument('--connection',default='podman-machine-default-root')
a=p.parse_args();root=Path(__file__).resolve().parents[1];out=a.output_dir.resolve()
if not out.is_relative_to(root/'.context'):p.error('Output must be isolated under .context')
out.mkdir(parents=True,exist_ok=True)
app=json.loads((root/'distribution/layout/layout.json').read_text())['app']
run=['podman','--connection',a.connection,'run','--rm','--platform','linux/amd64']
env=dict(os.environ,ZZ8_PODMAN_CONNECTION=a.connection,ZZUAE_PODMAN_CONNECTION=a.connection,BETA_CONTAINER_COMMAND=json.dumps(run))
if app in ['ZZNES','ZZSNES']:
 command=['scripts/build_launcher.py','--output-dir',str(out)]+(['--expanded'] if app=='ZZSNES' else [])
 config='docs/current-build.json'
elif app=='ZZUAE':command=['scripts/build_uae4arm_launcher.py','--output',str(out)];config='amiga/upstream.json'
else:command=['scripts/c64/launcher.py','--next-states','--output-dir',str(out)];config='amiga/c64/toolchain.json'
subprocess.run([sys.executable]+command,cwd=root,env=env,check=True)
image=json.loads((root/config).read_text())['image']
for target,source in [('ZZOrganize','organize.c'),('ZZDocIcons','doc_icons.c')]:
 subprocess.run(run+['-v',str(root)+':/work','-w','/work',image,'m68k-amigaos-gcc','-std=c99','-noixemul','-m68020','-O2','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-misleading-indentation','-DZZ_APP="'+app+'"','distribution/layout/'+source,'-lamiga','-o',str((out/target).relative_to(root))],check=True)
if app=='ZZ8-Bit':subprocess.run([sys.executable,'scripts/c64/build_installer.py','--output-dir',str(out/'installer')],cwd=root,env=env,check=True)
subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-Wno-unused-function','-fsanitize=address,undefined',str(root/'distribution/layout/test_layout.c'),'-o',str(out/'layout-test')],check=True)
subprocess.run([str(out/'layout-test')],check=True)
files=[out/app,out/'ZZOrganize',out/'ZZDocIcons']
if app=='ZZ8-Bit':files.append(out/'installer/ZZ8BitInstall')
(out/'layout-build.json').write_text(json.dumps({'image':image,'files':{str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}},indent=2)+'\n')
