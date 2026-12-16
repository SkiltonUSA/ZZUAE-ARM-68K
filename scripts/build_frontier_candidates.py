#!/usr/bin/env python3
"""Build isolated Frontier candidates from verified retained release objects.

Run from the development workspace. Requires the retained 0.6.4 input records.
Outputs diagnostic players only, without installing or changing defaults.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
from prepare_copper_spans import COPPER_SPANS
from prepare_frontier_candidates import division_tail, direct_memory, multiply_groups, zero_blit

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--engine', choices=['000', '020'], required=True)
p.add_argument('--output', type=Path, required=True)
p.add_argument('--candidate', choices=['reference', 'division', 'memory', 'groups', 'clear', 'combined'], required=True)
p.add_argument('--copper', nargs='+', choices=['wait','dma','palette','spans','neon','plain','baseline'],
               help='Isolated chipset variants, with --candidate reference only')
p.add_argument('--host', action='store_true')
p.add_argument('--deferred-output', action='store_true', help='Skip unused AGA output packing on deferred frames')
p.add_argument('--combat-profile', action='store_true', help='Profile the 4,000–6,000 guest frame interval')
p.add_argument('--banshee-p96', choices=('scalar', 'burst'),
               help='Bounded A1200 gameplay, P96 timers and 32-bit store selection')
p.add_argument('--counters', action='store_true', help='Count operations by 2000-frame bin; combined candidate only')
p.add_argument('--timeout-seconds', type=int, default=120, choices=(120,240))
p.add_argument('--connection', default='podman-machine-default-root')
a = p.parse_args()
if a.deferred_output and (a.combat_profile or a.engine != '020' or a.copper != list(COPPER_SPANS)):
    p.error('Deferred output needs the full 020 Copper build without the profiler')
if a.combat_profile and (a.banshee_p96 != 'scalar' or a.copper != list(COPPER_SPANS)):
    p.error('Combat profiling requires the full Copper 020 build with scalar P96 stores')
if a.banshee_p96 and (a.engine != '020' or not a.copper or a.counters):
    p.error('--banshee-p96 needs a 020 Copper or baseline build without counters')
if a.copper and (a.candidate != 'reference' or ('baseline' in a.copper and len(a.copper) != 1)):
    p.error('Copper tests require reference and cannot mix baseline with optimisations')
R = Path.cwd()
C = Path(__file__).resolve().parents[1]
O = a.output.resolve()
try:
    O.relative_to(R)
except ValueError:
    p.error('--output must be inside the development workspace for relocatable build records')
O.mkdir(parents=True, exist_ok=False)
sha = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
run = lambda cmd: subprocess.run(list(map(str, cmd)), check=True)
B = R / ('.context/uae-model-ram/r2-' + a.engine)
release = R / '.context/uae-release064' / ('compatible-r2' if a.engine == '000' else 'accelerated')
j = json.loads((B / 'build.json').read_text())
previous = json.loads((R / j['base'] / 'build.json').read_text())
core = R / previous['base']
archives = json.loads((core / 'build-manifest.json').read_text())['archives']
objects = []
for name, digest in j['objects'].items():
    obj = R / name
    assert sha(obj) == digest, name
    objects.append(obj)
for name, digest in archives.items():
    assert sha(R / name) == digest, name
flags = previous['effective_flags'][:]
src = next(Path(f[2:]) for f in flags if f.startswith('-I') and Path(f[2:]).name == 'src')
assert src.is_dir()
shutil.copytree(src, O / 'src')
flags = [f.replace(str(src), str(O / 'src')) for f in flags]
# Resolve the local copies before shared integration headers.
flags.insert(0, '-I' + str(O / 'src'))
for name in ('jit_event_ops.h', 'jit_direct.inc'):
    shutil.copy2(C / 'amiga/uae4arm' / name, O / 'src' / name)
if a.candidate in ('division', 'combined'):
    f = O / 'src/newcpu_common.cpp'
    f.write_text(division_tail(f.read_text()))
if a.candidate in ('clear', 'combined'):
    f = O / 'src/blitfunc.cpp'
    f.write_text(zero_blit(f.read_text()))
if a.candidate in ('memory', 'groups'):
    assert a.engine == '020'
if a.candidate == 'memory':
    f = O / 'src/jit/compemu_midfunc_arm2.cpp'
    f.write_text(direct_memory(f.read_text(), (O / 'src/jit_direct.inc').read_text()))
if a.candidate == 'groups':
    f = O / 'src/jit_event_ops.h'
    f.write_text(multiply_groups(f.read_text()))
if a.counters:
    assert a.candidate == 'combined'
    f = O / 'src/newcpu_common.cpp'
    s = f.read_text()
    at = s.index('int getDivs68kCycles (')
    counter = '''#include "machine.h"
#ifdef ZZUAE_PROFILE
#error Frontier counters reserve the stage-profiler mailbox
#endif
static uae_u32 zz_frontier_counts[12];
extern uae_u32 timeframes;
void zz_frontier_add(unsigned index,unsigned amount) {
 const uae_u32 value=zz_frontier_counts[index]+=amount;
 // Publish to the existing uncached diagnostic mailbox. A host cache clear
 // cannot make a private ARM write-back global visible to the 68K.
 volatile uint8_t *p=uae_shared+0x482900u+index*4;
 p[0]=value>>24;p[1]=value>>16;p[2]=value>>8;p[3]=value;
}
'''
    s = s[:at] + counter + s[at:]
    at = s.index('{', s.index('int getDivs68kCycles ('))
    s = s[:at+1] + '\nzz_frontier_add(timeframes<4000?timeframes/2000:2,1);\n' + s[at+1:]
    f.write_text(s)
    f = O / 'src/blitfunc.cpp'
    s = f.read_text().replace('static bool zu_contiguous_zero(', 'extern void zz_frontier_add(unsigned,unsigned);\nextern uae_u32 timeframes;\nstatic bool zu_contiguous_zero(')
    s = s.replace(' if(!ptd ||', ' const unsigned bin=timeframes<4000?timeframes/2000:2;\n zz_frontier_add(3+bin,1);\n if(!ptd ||')
    s = s.replace(' memset(chipmem_bank.baseaddr+offset,0,bytes);', ' zz_frontier_add(6+bin,1);zz_frontier_add(9+bin,bytes);\n memset(chipmem_bank.baseaddr+offset,0,bytes);')
    f.write_text(s)
names = {'newcpu_common.o': 'newcpu_common.cpp', 'blitfunc.o': 'blitfunc.cpp'}
if a.engine == '020':
    names.update({'newcpu.o': 'newcpu.cpp', 'guest-compemu_support.cpp.o': 'jit/compemu_support.cpp'})
if a.copper:
    from prepare_copper_spans import prepare_custom, prepare_drawing
    names = {}
    # Use the original chipset compiler and include paths. The host's newer
    # compiler and picolibc headers change code even with no optimisation.
    custom_flags = json.loads((next(o for o in objects if o.name == 'custom.o').parent / 'compile.json').read_text())['flags']
    drawing_flags = [x.replace(str(R), '/work') for x in previous['effective_flags']]
    compiler = ['podman', '--connection', a.connection, 'exec', '-w', '/work',
                'zzffmpeg-toolchain', 'arm-none-eabi-g++']
    def mounted(path):
        return '/work/' + str(path.relative_to(R))
    # Keep __FILE__ strings from inline headers identical to the retained build.
    prefix = f"-fmacro-prefix-map={mounted(O/'src')}={mounted(src)}"
    custom_flags.append(prefix)
    drawing_flags.append(prefix)
    for stem, transform in [('drawing',prepare_drawing), ('custom',prepare_custom)]:
        f = O / 'src' / (stem + '.cpp')
        source = f.read_bytes().decode()
        result = transform(source, a.copper)
        if source != result or 'baseline' in a.copper:
            f.write_bytes(result.encode())
            names[stem+'.o'] = f.name
    if 'neon' in a.copper:
        asm = C / 'amiga/uae4arm/copper_fill.S'
        run([*compiler, '-mcpu=cortex-a9','-marm','-mfloat-abi=soft','-c',mounted(asm),'-o',mounted(O/'copper_fill.o')])
        objects.append(O/'copper_fill.o')
if a.deferred_output:
    import prepare_deferred_output as deferred
    for name in ('custom','drawing'):
        source = O / 'src' / (name + '.cpp')
        source.write_bytes(getattr(deferred,name)(source.read_bytes().decode()).encode())
if a.combat_profile:
    import prepare_banshee_profile as combat
    for name, transform in [('newcpu', combat.cpu), ('drawing', combat.drawing), ('custom', combat.custom)]:
        source = O / 'src' / (name + '.cpp')
        source.write_bytes(transform(source.read_bytes().decode()).encode())
        names[name + '.o'] = source.name
inputs = {}
for name, source in names.items():
    f = O / 'src' / source
    target = O / name
    if a.copper:
        flags = drawing_flags if name == 'drawing.o' else custom_flags
        run([*compiler, *flags, '-c', mounted(f), '-o', mounted(target)])
        if 'baseline' in a.copper:
            assert sha(target) == sha(next(o for o in objects if o.name == name)), name
    else:
        run(['arm-none-eabi-g++', *flags, '-c', f, '-o', target])
    assert sum(o.name == name for o in objects) == 1, name
    objects = [target if o.name == name else o for o in objects]
    inputs[source] = sha(f)
if a.banshee_p96:
    # The input-driven player replaces zzuae_test_button. Keep a second
    # ELF with the verified standard input adapter for ARM model checks.
    standard_input, = [obj for obj in objects if obj.name == 'model-platform.o']
    from prepare_p96_test import prepare
    inputs.update(prepare(C / 'amiga/uae4arm', O, objects, previous['effective_flags'],
                          a.banshee_p96 == 'burst', run, sha))
link = ['/opt/homebrew/opt/lld/bin/ld.lld', '-shared', '-Bsymbolic', '--no-undefined', '--gc-sections', '-T', core / 'machine/payload.ld', *objects, '--exclude-libs=ALL', *[R / f for f in archives], '-o', O / 'uae.elf']
run(link)
if a.banshee_p96:
    model_link = link.copy()
    model_link[model_link.index(O / 'model-platform.o')] = standard_input
    model_link[-1] = O / 'standard.elf'
    run(model_link)
spec = importlib.util.spec_from_file_location('elf', C / 'amiga/uae4arm/elf.py')
elf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(elf)
payload, relocations, entry = elf.unpack((O / 'uae.elf').read_bytes(), allocation_size=j['runtime_allocation_bytes'])
header = (release / 'zz_payload.h').read_text()
header = re.sub(r'#define ZZ_ENTRY \d+u', f'#define ZZ_ENTRY {entry}u', header)
header = re.sub(r'(zz_image\[\]=\{)[^}]*(\})', lambda m: m[1] + ','.join(map(str, payload)) + m[2], header)
header = re.sub(r'(zz_relocations\[\]=\{)[^}]*(\})', lambda m: m[1] + ','.join(map(str, relocations)) + m[2], header)
(O / 'zz_payload.h').write_text(header)
for name in ('mmu.h', 'mmu_plan.h'):
    shutil.copy2(release / name, O / name)
symbols = {v[2]: int(v[0], 16) for line in subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm', O / 'uae.elf'], text=True).splitlines() if len(v := line.split()) == 3}
host = re.sub(r'#define UAE_DISK1_OFFSET \d+u', f'#define UAE_DISK1_OFFSET {symbols["zzuae_disk1_image"]}u', (release / 'host.c').read_text())
marker = '        return registered_run(argv);'
assert host.count(marker) == 1
host = host.replace(marker, 'if(!frame_limit){puts("ERROR Bounded Frontier diagnostic only");return 20;}\n' + marker)
if a.copper:
    host = host.replace('Bounded Frontier diagnostic', 'Bounded Copper diagnostic')
if a.combat_profile:
    host = combat.host(host)
    host = host.replace('    ULONG token=(sequence+1)', '    if(op==MB_BENCH)timeout=240000000u;\n    ULONG token=(sequence+1)')
if a.banshee_p96:
    host = host.replace('Bounded Copper diagnostic', 'Bounded Banshee P96 diagnostic')
else:
    host = host.replace('    ULONG token=(sequence+1)', f'    if(op==MB_BENCH)timeout={a.timeout_seconds*1000000}u;\n    ULONG token=(sequence+1)')
if a.counters:
    start = host.index('    syncio->pull(shared+0x482900u,96,NULL);')
    end = host.index('    printf("BOOT elapsed_us=', start)
    host = host[:start] + host[end:]
    marker = '    printf("BOOT elapsed_us='
    at = host.index(marker)
    code = '    syncio->pull(shared+0x482900u,48,NULL);\n'
    code += '    for(unsigned i=0;i<12;i++)printf("FRONTIER_COUNTER index=%u count=%u\\n",i,ad_get(shared,0x482900u+i*4));\n'
    host = host[:at] + code + host[at:]
(O / 'host.c').write_text(host)
record = {'candidate': a.candidate, 'engine': a.engine, 'release_base': str(release.relative_to(R)), 'compiler': subprocess.check_output(['arm-none-eabi-g++', '--version'], text=True).splitlines()[0], 'flags': flags, 'inputs': inputs, 'objects': {str(o.relative_to(R)): sha(o) for o in objects}, 'link': list(map(str, link)), 'arm_elf_sha256': sha(O / 'uae.elf')}
record['integration_headers'] = {name: sha(O / 'src' / name) for name in ('jit_event_ops.h', 'jit_direct.inc')}
record['host_source_sha256'] = sha(O / 'host.c')
record['transforms_sha256'] = sha(C / 'scripts/prepare_frontier_candidates.py')
if a.copper:
    record['copper'] = a.copper
    record['flags'] = {'custom.cpp':custom_flags, 'drawing.cpp':drawing_flags}
    record['compiler'] = subprocess.check_output([*compiler, '--version'], text=True).splitlines()[0]
    record['transforms_sha256'] = sha(C / 'scripts/prepare_copper_spans.py')
    if 'neon' in a.copper:
        record['inputs']['copper_fill.S'] = sha(asm)
record['counters'] = a.counters
if a.deferred_output:
    record['deferred_output'] = sha(C / 'scripts/prepare_deferred_output.py')
if a.banshee_p96:
    record['banshee_p96'] = a.banshee_p96
    record['model_check_elf_sha256'] = sha(O / 'standard.elf')
    record['model_check_input_sha256'] = sha(standard_input)
    if a.combat_profile:
        record['flags']['newcpu.cpp'] = custom_flags
        record['combat_profile'] = sha(C / 'scripts/prepare_banshee_profile.py')
        record['timeout_seconds'] = 240
    else:
        record['timeout_policy'] = 'player frame budget'
    record['adapter_compiler'] = subprocess.check_output(['arm-none-eabi-g++', '--version'], text=True).splitlines()[0]
    record['adapter_features'] = ['ZZUAE_SILENT_CADENCE', 'ZZUAE_DISK_SWAP', 'ZZUAE_PCMCIA']
    if a.banshee_p96 == 'burst':
        record['adapter_features'].append('ZZUAE_NEON_P96_STORE')
else:
    record['timeout_seconds'] = a.timeout_seconds
# Preserve the completed ARM build record even if a host toolchain is unavailable.
(O / 'build.json').write_text(json.dumps(record, indent=2) + '\n')
if a.host:
    promotion = json.loads((release / 'promotion.json').read_text())
    old, new = str(release.relative_to(R)), str(O.relative_to(R))
    cmd = [s.replace('${WORKSPACE}', str(R)).replace(old, new) for s in promotion['compile_command']]
    cmd[cmd.index('--connection') + 1] = a.connection
    cmd += ['-DZZ_APP_VERSION="' + promotion['version'] + '"', '-o', new + ('/ZZUAE-CopperTest' if a.copper else '/ZZUAE-FrontierTest')]
    run(cmd)
    record.update(host_command=cmd, host_sha256=sha(R / cmd[-1]))
(O / 'build.json').write_text(json.dumps(record, indent=2) + '\n')
print('Built', a.engine, a.candidate, O, flush=True)
