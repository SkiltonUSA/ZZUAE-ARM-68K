#!/usr/bin/env python3
"""Check the public release summary against its version/build record."""
import argparse
import hashlib
import json
from pathlib import Path
import re
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--launcher',type=Path);p.add_argument('--installer',type=Path)
p.add_argument('--installed-launcher',type=Path)
p.add_argument('--installed-player',type=Path)
a=p.parse_args()
record=json.loads((R/'docs/installer-refresh-inputs.json').read_text())
readme=(R/'README.md').read_text();notes=(R/'docs/release-notes.md').read_text()
version=record['application_version'];number=re.match(r'\d+\.\d+\.\d+',version).group()
title=readme.split('<!-- current-release -->',1)[0]
deployment=re.search(r'\[Installed build identities\]\((docs/production-[0-9]+\.json)\)', readme)
if record.get('updated_executables'):
 assert deployment, 'Missing link to production build identities'
if deployment:
 installed=json.loads((R/deployment[1]).read_text())
 assert title.startswith('# ZZUAE '+installed['version']+' '), 'README title differs from installed version'
 assert '## Public AmiPkg download — '+version in readme, 'Public version is not clearly identified'
 assert installed['version']==version and installed['launcher_sha256']==record['launcher_sha256'], 'Release differs from deployed launcher'
 assert record['release_tag']=='v'+record['package_version'] and record['package_version']==version.lower().replace(' ', '-')
 assert '/releases/download/'+record['release_tag']+'/ZZUAE-'+record['package_version']+'-amipkg.lha' in readme, 'Missing current AmiPkg download'
 screenshot='docs/screenshots/launcher-'+number.replace('.', '')+'.png'
 assert re.search(r'!\[[^\]]*\]\('+re.escape(screenshot)+r'\)',readme) and (R/screenshot).is_file(), 'Missing current launcher screenshot'
 for item in installed['players']:
  assert record['updated_executables']['ZZUAE/Support/Runtime/'+item['player']]==item['sha256']
 for name,digest in installed['retained_players'].items():
  assert record['retained_executables'][name]==digest
 if a.installed_launcher or a.installed_player:
  assert a.installed_launcher and a.installed_player, 'Supply both installed binaries'
  player=next(item for item in installed['players'] if item['player']=='ZZUAE-JIT')
  for file,digest in [(a.installed_launcher,installed['launcher_sha256']),(a.installed_player,player['sha256'])]:
   data=file.read_bytes()
   assert installed['version'].encode() in data, 'Installed version mismatch: '+file.name
   assert hashlib.sha256(data).hexdigest()==digest, 'Installed hash mismatch: '+file.name
  print('PASS installed launcher and player:',installed['version'])
else:
 assert not (a.installed_launcher or a.installed_player), 'Installed build record missing'
 assert number in title, 'README title needs current version'
assert version in readme and version in notes,'Current app version missing'
assert re.fullmatch(r'\d+\.\d+\.\d+-(dev|beta|alpha)',record['package_version']), 'Nonstandard package version'
assert record['release_tag'] in readme, 'Current download missing'
assert 'docs/release-notes.md' in readme and 'docs/release-process.md' in readme
for name in ['docs/release-notes.md','docs/release-process.md']:
 assert (R/name).is_file()
if (R/'amiga/c64/launcher.c').exists():
 assert 'New disk' in readme and 'docs/c64-save-disks.md' in readme
 for obsolete in ['Read-only media; FastSID','PRG; read-only D64/D71/D81','Live swapping; read-only images.']:
  assert obsolete not in readme, 'Stale C64 write support: '+obsolete
if a.launcher:
 data=a.launcher.read_bytes();assert version.encode() in data,'Binary version mismatch'
 assert hashlib.sha256(data).hexdigest()==record['launcher_sha256'],'Binary is not recorded release build'
if a.installer:
 from refresh_amipkg_release import read_lha,distribution_documents
 outer=read_lha(a.installer.read_bytes())
 catpath=next(n for n in outer if n.endswith('/Repository/packages.json'))
 cat=json.loads(outer[catpath]);payload={}
 documents=distribution_documents(R)
 folder=catpath.rsplit('/Repository/',1)[0]
 for n,b in documents.items():assert outer[folder+'/'+n]==b, 'Stale/missing installer document: '+n
 for pkg in cat['packages']:
  assert pkg['version']==record['package_version']
  archive=outer[catpath.rsplit('/',1)[0]+'/'+pkg['archive']['url'].rsplit('/',1)[1]]
  assert hashlib.sha256(archive).hexdigest()==pkg['archive']['sha256']
  members=read_lha(archive)
  for n,b in documents.items():assert members[n]==b, 'Stale/missing component document: '+n
  payload.update(members)
 member=record['launcher_member'];data=payload[member]
 assert hashlib.sha256(data).hexdigest()==record['launcher_sha256'], 'Installed launcher differs'
 assert version.encode() in data, 'Installed launcher has stale version'
 assert payload[record['readme_member']]==documents['readme.txt'], 'Installed README is stale'
 for group in ('retained_executables','updated_executables'):
  for name,digest in record.get(group,{}).items():
   assert hashlib.sha256(payload[name]).hexdigest()==digest, 'Incorrect executable: '+name
 if deployment:
  assert payload['ZZUAE/Support/Docs/Production-builds.json']==(R/deployment[1]).read_bytes()
  index='ZZUAE/Support/Docs/SHA256SUMS'
  hashes={line[66:]:line[:64] for line in payload[index].decode().splitlines()}
  assert hashes=={n[len('ZZUAE/'):]:hashlib.sha256(b).hexdigest() for n,b in payload.items() if n.startswith('ZZUAE/') and n!=index}, 'Incomplete application checksum index'
 installed_readme=member.rsplit('/',1)[0]+'/ReadMe.txt'
 if installed_readme in payload:
  assert payload[installed_readme]==documents['readme.txt'], 'Installed ReadMe.txt differs from the main README'
 assert len(payload)==len({n.lower() for n in payload}), 'Case-insensitive duplicate path'
 assert sum(n.rsplit('/',1)[-1]==member.rsplit('/',1)[-1] for n in payload)==1, 'Duplicate launcher location'
 print('PASS installer entry point:',member)
print('PASS release docs: version, download, feature guide, checklist'+(' and launcher hash' if a.launcher else ''))
