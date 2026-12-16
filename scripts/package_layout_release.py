#!/usr/bin/env python3
"""Repack a signed accepted release, relocating paths without rebuilding its cores.

Requires the accepted AmiPkg LHA, an isolated launcher/helper build and the
release signing tools. Input and retained executable hashes are recorded.
"""
from pathlib import Path
import argparse,json,hashlib,importlib.util,copy
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--base',type=Path,required=True)
p.add_argument('--output-dir',type=Path,required=True)
p.add_argument('--version',required=True,help='Normal numeric version, e.g. 1.0.1')
p.add_argument('--signing-key',type=Path,required=True)
p.add_argument('--signer',type=Path,required=True)
p.add_argument('--lha',type=Path,required=True)
args=p.parse_args();r=Path(__file__).resolve().parents[1];out=args.output_dir.resolve();base=args.base.resolve();version=args.version
if not out.is_relative_to(r/'.context'):p.error('Output must be isolated under this checkout .context')
if len(version.split('.'))!=3 or not all(x.isdigit() for x in version.split('.')):p.error('Use a three-part numeric version')
pol=json.loads((r/'distribution/layout/layout.json').read_text());app=pol['app'];k={'ZZNES':'NES','ZZSNES':'SNES','ZZUAE':'UAE','ZZ8-Bit':'8Bit'}[app]
changelog='docs/ChangeLog.md' if k=='8Bit' else 'CHANGELOG.md'
stage=out/'package';stage.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
sp=importlib.util.spec_from_file_location('refresh',r/'scripts/refresh_amipkg_release.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
pol=json.loads((r/'distribution/layout/layout.json').read_text());outer=m.read_lha(base.read_bytes());cp=next(n for n in outer if n.endswith('/Repository/packages.json'));folder=cp.rsplit('/Repository/',1)[0];cat=json.loads(outer[cp]);relocations={};changes={};recipes={};retained={};allfiles={}
def role(rel):
 if rel in [app,app+'.info','readme.txt','ReadMe.txt','licence.txt']:return rel
 first,sep,tail=rel.partition('/');suffix=''
 if not sep and first.endswith('.info'):first=first[:-5];suffix='.info'
 if first in pol['moves']:return pol['moves'][first]+('/'+tail if sep else '')+suffix
 if first in pol['keep']:return rel
 if sep:return rel
 if first in pol['runtime']:return 'Support/Runtime/'+first+suffix
 if first in pol['installer']:return 'Support/PackageManager/'+first+suffix
 if first.lower().startswith(('license','copying')):return 'Support/Licenses/'+first+suffix
 if first.lower().endswith('.png'):return 'Support/Assets/'+first+suffix
 return 'Support/Docs/'+first+suffix
def change(ident,name,data):
 p=stage/ident/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);changes.setdefault(ident,{})[name]={'source':str(p),'sha256':sha(data)}
for pkg in cat['packages']:
 ident=pkg['id'];files=m.read_lha(outer[folder+'/Repository/'+pkg['archive']['url'].rsplit('/',1)[-1]]);relocations[ident]={};allfiles[ident]=files
 for name,data in files.items():
  if not name.startswith(app+'/'):continue
  rel=name[len(app)+1:];dest=app+'/'+role(rel)
  if dest!=name:relocations[ident][name]=dest
  if data[:4]==bytes.fromhex('000003f3') and rel!=app:retained[dest]=sha(data)
 if app+'/'+app in files:mainid=ident
 rec=copy.deepcopy(pkg['recipe'])
 for op in rec['ops']:
  if 'lines' in op:op['lines']=[s.replace('ZZEMUDEST:Install-Scanlines','ZZEMUDEST:Support/Runtime/Install-Scanlines') for s in op['lines']]
 recipes[ident]=rec
change(mainid,app+'/'+app,(out/app).read_bytes())
for n in ['ZZOrganize','ZZDocIcons']:change(mainid,app+'/Support/PackageManager/'+n,(out/n).read_bytes())
for n,data in m.distribution_documents(r).items():change(mainid,app+('/Support/Docs/' if n=='about.txt' else '/')+n,data)
for name,source in [('README.md','README.md'),('installation-layout.md','docs/installation-layout.md'),('Release-notes.md','docs/release-notes.md'),('CHANGELOG.md',changelog)]:change(mainid,app+'/Support/Docs/'+name,(r/source).read_bytes())
# Avoid two different cased README filenames in a case-insensitive target.
for ident,files in allfiles.items():
 for name in files:
  if name==app+'/ReadMe.txt':relocations[ident][name]=None
build={'application_version':version+' Beta','package_version':version+'-beta','launcher_sha256':sha((out/app).read_bytes()),'layout':1,'base_installer_sha256':sha(base.read_bytes()),'retained_executables':retained,'player_policy':'Exact accepted 1.0.0 runtime executables; launcher/install paths changed.'}
if k=='UAE' and version=='1.0.2':
 production=json.loads((r/'docs/production-102.json').read_text())
 prior=json.loads((r/'docs/releases/1.0.1-installer-builds.json').read_text())
 if build['base_installer_sha256']!=prior['base_installer_sha256'] or retained!=prior['retained_executables']:
  p.error('Expected the accepted 1.0.0 Beta installer as the base')
 if build['application_version']!=production['version'] or build['launcher_sha256']!=production['launcher_sha256']:
  p.error('Launcher differs from the tested release')
 player,=production['players']
 path=app+'/Support/Runtime/'+player['player']
 binary=(out/player['player']).read_bytes()
 if retained.pop(path)!=player['original_sha256'] or sha(binary)!=player['sha256']:
  p.error('68020 player differs from the tested release')
 change(mainid,path,binary)
 build['updated_executables']={path:sha(binary)}
 build['player_policy']='Updated 68020 player. Standard 68000, FPU and Cyclone retained from 1.0.0 Beta.'
 change(mainid,app+'/Support/Docs/Production-builds.json',(r/'docs/production-102.json').read_bytes())
 change(mainid,app+'/Support/Docs/launcher-102.md',(r/'docs/launcher-102.md').read_bytes())
change(mainid,app+'/Support/Docs/Release-builds.json',(json.dumps(build,indent=2)+'\n').encode())
if k in ['NES','SNES']:
 change(mainid,app+'/Support/Docs/Version.txt',(app+' '+version+' Beta\nRetained runtime builds: see Release-builds.json.\n').encode())
change(mainid,app+'/Support/Docs/Previous-builds.json',(r/'docs/releases/1.0.0-installer-builds.json').read_bytes())
# Refresh copied release metadata, without changing historical player IDs.
for ident,files in allfiles.items():
 for name,data in files.items():
  if name==app+'/Candidate-builds.json':
   j=json.loads(data);j['version']=version+' Beta';j['status']='Organised layout; unchanged recorded players';j.setdefault('replacements',{})[app]={'sha256':sha((out/app).read_bytes()),'source':str((out/app).relative_to(r))};change(ident,app+'/Support/Docs/Candidate-builds.json',(json.dumps(j,indent=2)+'\n').encode())
# Checksums describe the new paths; historical build identities stay separate.
manifest={}
for ident,files in allfiles.items():
 for name,data in files.items():
  target=relocations[ident].get(name,name)
  if target and target.startswith(app+'/'):manifest[target]=data
for ident,replacements in changes.items():
 for name,item in replacements.items():manifest[name]=Path(item['source']).read_bytes()
sums=''.join(sha(data)+'  '+name[len(app)+1:]+'\n' for name,data in sorted(manifest.items()) if not name.endswith('/SHA256SUMS'))
change(mainid,app+'/Support/Docs/SHA256SUMS',sums.encode())
assign='ZZ8DEST:' if k=='8Bit' else 'ZZEMUDEST:'
# Icons are generated before AmiPkg records hashes, so receipts match disk.
rec=recipes[mainid];post=next((o for o in rec['ops'] if o['op']=='postScript'),None)
if post is None:post={'op':'postScript','lines':['FailAt 5','Stack 65536']};rec['ops'].append(post)
post['lines'] += [assign+'Support/PackageManager/ZZDocIcons '+assign]
script=outer[folder+'/Install'].decode();script=script.replace('/PackageManager','/Support/PackageManager')
needle='If NOT EXISTS "$target/Support/PackageManager"';script=script.replace(needle,'Tools/ZZOrganize "$target"\n'+needle)
script=script.replace('ZZEMUDEST:Install-Scanlines','ZZEMUDEST:Support/Runtime/Install-Scanlines')
script=script.replace(assign+'States',assign+('Support/Runtime/States' if k=='8Bit' else 'Support/States'))
if k=='UAE':script=script.replace(assign+'Screenshots',assign+'Support/Runtime/Screenshots')
# Keep useful media drawers visible without exposing internal helpers.
for drawer in pol['keep']:
 script+='\nIf EXISTS "'+assign+drawer+'"\n  If NOT EXISTS "'+assign+drawer+'.info"\n    Copy Drawer.info "'+assign+drawer+'.info"\n  EndIf\nEndIf\n'
# AmiPkg bootstraps a one-line self receipt only once; refresh its moved path.
script+='\nEcho \"$target/Support/PackageManager/amipkg\" >ZZPKG:db/files/amipkg.files\n'
installer={}
def outerchange(n,data):
 p=stage/'outer'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);installer[n]={'source':str(p),'sha256':sha(data)}
outerchange('Install',script.encode());outerchange('Tools/ZZOrganize',(out/'ZZOrganize').read_bytes());outerchange('Folder-layout.txt',(r/'docs/installation-layout.md').read_bytes())
if k=='UAE':
 outerchange('Installer-notes.txt',(r/'docs/release-notes.md').read_bytes())
 outerchange('Installer-guide.md',(r/'docs/amiga-uae4arm-installer.md').read_bytes())
if k=='8Bit':outerchange('Tools/ZZ8BitInstall',(out/'installer/ZZ8BitInstall').read_bytes())
spec={'base':str(base),'base_sha256':sha(base.read_bytes()),'version':version+'-beta','installer_folder':app+'-'+version+'-Installer','relocations':relocations,'changes':changes,'recipes':recipes,'installer_changes':installer,'notes':str(r/'docs/release-notes.md')};sf=stage/'spec.json';sf.write_text(json.dumps(spec,indent=2)+'\n')
record={**build,'release_tag':'v'+version+'-beta','launcher_member':app+'/'+app,'readme_member':app+'/readme.txt'};(r/'docs/installer-refresh-inputs.json').write_text(json.dumps(record,indent=2)+'\n')
dest=out/'release'/(app+'-'+version+'-beta-amipkg.lha');dest.parent.mkdir(exist_ok=True)
m.refresh(spec,args.signing_key,args.signer,args.lha,dest)
print('PACKAGED',k,flush=True)
