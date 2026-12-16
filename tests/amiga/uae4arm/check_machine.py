#!/usr/bin/env python3
"""Bounded ARM instruction-model chipset check; optional boot requires private media.
No cache/MMU or physical timing claim. Boot can take several minutes.
"""
from pathlib import Path
import sys,struct,subprocess,time,json,hashlib
from unicorn import *
from unicorn.arm_const import *
root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root/'amiga/uae4arm'))
from elf import unpack
host_fpscr=int(sys.argv[sys.argv.index('--host-fpscr')+1],0) if '--host-fpscr' in sys.argv else 0x01000000
out=root/'.context/amiga/uae4arm';base=0x12000040;block=0x4000000 if '--cache32' in sys.argv else 0x2000000
capture=out
if '--capture-dir' in sys.argv:
 capture=Path(sys.argv[sys.argv.index('--capture-dir')+1])
 (capture/'audio').mkdir(parents=True,exist_ok=True)
if '--allocation-mib' in sys.argv:
 block=int(sys.argv[sys.argv.index('--allocation-mib')+1])*1024*1024
 assert block in (0x2000000,0x4000000,0x4800000)
elf=Path(sys.argv[sys.argv.index('--elf')+1]) if '--elf' in sys.argv else out/'uae-machine.elf'
image,rel,_=unpack(elf.read_bytes(),allocation_size=block)
for at in rel:struct.pack_into('<I',image,at,struct.unpack_from('<I',image,at)[0]+base)
symbol_rows=[p for line in subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm',elf],text=True).splitlines() if len(p:=line.split())==3]
sym={p[2]:int(p[0],16)+base for p in symbol_rows}
u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
if '--trace-copper-fill' in sys.argv:
 fill_counts=[0,0]
 def copper_fill(uc,*args):
  blocks=uc.reg_read(UC_ARM_REG_R2)
  assert 4 <= blocks <= 40 and not (uc.reg_read(UC_ARM_REG_R0)&3)
  fill_counts[0]+=1
  fill_counts[1]+=blocks*16
 u.hook_add(UC_HOOK_CODE,copper_fill,begin=sym['zu_fill32'],end=sym['zu_fill32'])
beam_read_cycles=[]
if '--exact-event-state' in sys.argv:
 def beam_read(uc,*args):
  if uc.reg_read(UC_ARM_REG_R0)&0x1ff==6:
   beam_read_cycles.append(struct.unpack('<I',uc.mem_read(sym['currcycle'],4))[0])
 u.hook_add(UC_HOOK_CODE,beam_read,begin=sym['_ZL11custom_wgetm'],end=sym['_ZL11custom_wgetm'])
frontier_calls={}
if '--frontier-counters' in sys.argv:
 def frontier_entry(uc,address,size,name):frontier_calls[name]=frontier_calls.get(name,0)+1
 for name,address in sym.items():
  if any(part in name for part in ('getDivs68kCycles','blitdofast_0','zu_contiguous_zero')):
   u.hook_add(UC_HOOK_CODE,frontier_entry,user_data=name,begin=address,end=address)
buffer_calls = {}
if '--buffer-report' in sys.argv:
 # Count actual out-of-line calls, not elapsed time or all memory traffic.
 # Compiler-inlined copies/clears are deliberately outside this measurement.
 def buffer_entry(uc, address, size, data):
  name = 'memcpy' if address == sym['memcpy'] else 'memset'
  frame = struct.unpack('<I', uc.mem_read(sym['timeframes'], 4))[0]
  phase = 'before-first-frame' if frame == 0 else 'after-first-frame'
  caller = uc.reg_read(UC_ARM_REG_LR) - base - 4
  key = (phase, name, caller)
  row = buffer_calls.setdefault(key, {'calls': 0, 'bytes': 0, 'max_bytes': 0})
  length = uc.reg_read(UC_ARM_REG_R2)
  row['calls'] += 1; row['bytes'] += length
  row['max_bytes'] = max(row['max_bytes'], length)
 for name in ('memcpy', 'memset'):
  u.hook_add(UC_HOOK_CODE, buffer_entry, begin=sym[name], end=sym[name])
if '--trace-halt' in sys.argv:
 def halted(uc,*args):
  pc,pointer,origin=struct.unpack('<3I',uc.mem_read(sym['regs']+72,12))
  opcode=struct.unpack('<H',uc.mem_read(sym['regs']+84,2))[0]
  frame=struct.unpack('<I',uc.mem_read(sym['timeframes'],4))[0]
  print('GUEST_REGS', ['%08x'%v for v in struct.unpack('<16I',uc.mem_read(sym['regs'],64))],flush=True)
  raise RuntimeError('guest halt reason=%d pc=%08x opcode=%04x frame=%d' % (uc.reg_read(UC_ARM_REG_R0),(pc+pointer-origin)&0xffffffff,opcode,frame))
 u.hook_add(UC_HOOK_CODE,halted,begin=sym['_Z8cpu_halti'],end=sym['_Z8cpu_halti'])
neon_calls=[];neon_half_calls=[]
if '--neon' in sys.argv:
 u.reg_write(UC_ARM_REG_C1_C0_2,0xf00000);u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
 for i in range(32):u.reg_write(UC_ARM_REG_D0+i,0x123456789abcdef0^i)
 u.reg_write(UC_ARM_REG_FPSCR,host_fpscr)
 # Compare supported bits: unsupported exception-enable bits read as zero.
 host_fpscr=u.reg_read(UC_ARM_REG_FPSCR)
 def cpacr(uc,address,*args):
  uc.reg_write(UC_ARM_REG_R1,uc.reg_read(UC_ARM_REG_C1_C0_2));uc.reg_write(UC_ARM_REG_PC,address+4)
 u.hook_add(UC_HOOK_CODE,cpacr,begin=sym['zu_neon_available'],end=sym['zu_neon_available'])
 def neon_call(*args):neon_calls.append(1)
 u.hook_add(UC_HOOK_CODE,neon_call,begin=sym['zu_convert_neon'],end=sym['zu_convert_neon'])
 if '--require-neon-half' in sys.argv:
  u.hook_add(UC_HOOK_CODE,lambda *args:neon_half_calls.append(1),begin=sym['zu_convert_neon320'],end=sym['zu_convert_neon320'])
u.mem_map(base&~4095,block+8192);u.mem_write(base,bytes(image));u.mem_map(0xf8f00000,4096)
cycle_accounting={'started':False,'raw':0,'reported':0,'remainders':0,'writes':0}
if '--exact-event-state' in sys.argv and 'zzuae_run_accelerated' in sym:
 def cycle_entry(uc,*args):
  if not cycle_accounting['started']:
   cycle_accounting.update(started=True,last=struct.unpack('<I',uc.mem_read(sym['currcycle'],4))[0])
 def cycle_write(uc,kind,address,size,value,data):
  if not cycle_accounting['started']:return
  now=struct.unpack('<I',uc.mem_read(sym['currcycle'],4))[0]
  delta=(now-cycle_accounting['last'])&0xffffffff
  previous=struct.unpack('<I',uc.mem_read(address,4))[0]
  assert value-previous==delta//256,(value,previous,delta)
  cycle_accounting['last']=now;cycle_accounting['raw']+=delta
  cycle_accounting['reported']+=value-previous
  cycle_accounting['remainders']+=delta%256;cycle_accounting['writes']+=1
 u.hook_add(UC_HOOK_CODE,cycle_entry,begin=sym['zzuae_run_accelerated'],end=sym['zzuae_run_accelerated'])
 u.hook_add(UC_HOOK_MEM_WRITE,cycle_write,begin=base+0x480208,end=base+0x480208)
u.mem_write(base+0x480000,bytes.fromhex('0000a0e31eff2fe1'))
u.mem_write(sym['uae_shared'],struct.pack('<I',base))
timer_divisor=int(sys.argv[sys.argv.index('--timer-divisor')+1]) if '--timer-divisor' in sys.argv else 333
assert timer_divisor in (333,400)
if '--timer-divisor' in sys.argv:u.mem_write(base+0x482890,struct.pack('>I',timer_divisor))
ide_image=None
pcmcia_fixture='--pcmcia-fixture' in sys.argv
if '--ide-fixture' in sys.argv or pcmcia_fixture:
 ide_image=bytearray((i*7+3)&255 for i in range(8*1024*1024))
 u.mem_write(base+0x483148,struct.pack('>2I',len(ide_image),1))
 if pcmcia_fixture:u.mem_write(base+0x483158,struct.pack('>I',1))
 def storage_reply(uc,kind,a,n,v,data):
  seq,op,unit,offset,length=struct.unpack('>5I',uc.mem_read(base+0x483100,20))
  assert unit==2 and op in (1,2) and 0<length<=16384 and offset+length<=len(ide_image)
  if op==1:uc.mem_write(base+0x488000,bytes(ide_image[offset:offset+length]))
  else:ide_image[offset:offset+length]=uc.mem_read(base+0x488000,length)
  uc.mem_write(base+0x483140,struct.pack('>2I',seq,length))
 u.hook_add(UC_HOOK_MEM_READ,storage_reply,begin=base+0x483140,end=base+0x483140)
if '--rtc' in sys.argv:
 u.mem_write(base+0x482868,struct.pack('>2I',1,1793188800))
if '--ntsc' in sys.argv:u.mem_write(base+0x482878,struct.pack('>I',1))
df1_data=None
if '--df1' in sys.argv:
 df1_data=bytes(range(256))*(901120//256)
 u.mem_write(sym['zzuae_disk1_image'],df1_data)
 u.mem_write(base+0x482860,struct.pack('>I',1))
if '--disable-jit-nibbles' in sys.argv or '--disable-byte-destination' in sys.argv:
 disabled={int(n,16) for n in sys.argv[sys.argv.index('--disable-jit-nibbles')+1].split(',')} if '--disable-jit-nibbles' in sys.argv else set()
 destination=sys.argv[sys.argv.index('--disable-byte-destination')+1] if '--disable-byte-destination' in sys.argv else None
 def filter_translator(uc,*args):
  if uc.reg_read(UC_ARM_REG_R0)!=1:return
  for table_name in ['_ZL11compfunctbl','_ZL13nfcompfunctbl']:
   for n in disabled:uc.mem_write(sym[table_name]+n*4096*4,bytes(4096*4))
   if destination:
    for op in range(0x1000,0x2000):
     if (((op>>6)&7)==0)==(destination=='register'):uc.mem_write(sym[table_name]+op*4,bytes(4))
 u.hook_add(UC_HOOK_CODE,filter_translator,begin=sym['_Z15set_cache_statei'],end=sym['_Z15set_cache_statei'])
if '--engine' in sys.argv:
 engine=int(sys.argv[sys.argv.index('--engine')+1]);assert engine in (1,2)
 assert 'zzuae_run_accelerated' in sym,'player has no accelerated CPU integration'
 u.mem_write(base+0x48282c,struct.pack('>I',engine))
 table=(base+0x400000+16383)&~16383;l2=table+16384
 for index,section in enumerate(range(base>>20,(base+block-1>>20)+1)):
  leaf=l2+index*1024;u.mem_write(table+section*4,struct.pack('<I',leaf|1))
  for n in range(256):
   page=(section<<20)+(n<<12)
   u.mem_write(leaf+n*4,struct.pack('<I',page|0x117))
if len(sys.argv)>1:
 if '--synthetic-rom' not in sys.argv:
  u.mem_write(base+0x4e0000,(out/'media/kick12.rom').read_bytes())
  u.mem_write(base+0x560000,(out/'media/wb12.adf').read_bytes())
 requested=int(sys.argv[1])
 u.mem_write(base+0x482800,struct.pack('>I',requested))
profile=None
if '--profile' in sys.argv:
 profile=int(sys.argv[sys.argv.index('--profile')+1]);assert 0<=profile<5
 u.mem_write(base+0x482814,struct.pack('>I',profile+1))
 expanded='--ram1m' in sys.argv
 if '--synthetic-rom' in sys.argv:
  rom=bytearray(524288 if profile>=2 else 262144)
  pc=0xf80040 if profile>=2 else 0xfc0040
  struct.pack_into('>II',rom,0,0x20000,pc)
  struct.pack_into('>HH',rom,12,37 if profile>=2 else 33 if profile==0 else 34,350 if profile in (3,4) else 175)
  rom[64:]=bytes.fromhex('33fc0f0000dff18060fe')+rom[74:]
  u.mem_write(base+0x4e0000,bytes(rom))
 else:
  path=out/'media'/('kick12.rom' if profile==0 else 'kick13-clean.rom' if profile==1 else 'kick204.rom' if profile==2 else 'kick205.rom')
  u.mem_write(base+0x4e0000,path.read_bytes())
if '--rom' in sys.argv:u.mem_write(base+0x4e0000,Path(sys.argv[sys.argv.index('--rom')+1]).read_bytes())
if '--no-fpu-fixture' in sys.argv:
 assert '--synthetic-rom' in sys.argv and engine in (1,2)
 start=0xf80040 if profile>=2 else 0xfc0040
 program=bytearray.fromhex('13fc000200bfe001') # remove ROM overlay
 program+=struct.pack('>HII',0x23fc,start+40,0x2c) # line-F vector
 program+=bytes.fromhex('207c00002000') # A0 = empty FPU frame
 no_fpu_pc=start+len(program)
 program+=bytes.fromhex('f3507255528260fc') # FRESTORE(A0), marker, ADDQ loop
 program+=bytes(40-len(program))
 program+=bytes.fromhex('202f000206af0000000200024e73') # save stacked PC, skip opcode, RTE
 u.mem_write(base+0x4e0040,bytes(program))
if '--fpu-fixture' in sys.argv:
 u.mem_write(base+0x482848,struct.pack('>I',0 if '--fpu-off' in sys.argv else 1))
 fixture=Path(sys.argv[sys.argv.index('--fpu-program')+1]) if '--fpu-program' in sys.argv else out/'fpu-execution/fpu_guest.bin'
 program=fixture.read_bytes()
 u.mem_write(base+0x4e0040,program)
live='--live' in sys.argv or '--direct-live' in sys.argv
direct_live='--direct-live' in sys.argv
live_seen=[]
media_test=None
if '--disk-swap' in sys.argv:
 assert live and not direct_live and '--synthetic-rom' in sys.argv
 from disk_swap_model import DiskSwap
 media_test=DiskSwap(u,sym,base)
if live:
 u.mem_write(base+0x482804,struct.pack('>I',24 if direct_live else 8))
 wait_reads={};held={};presented_at=[]
 if direct_live:
  direct_height=512 if "--hires" in sys.argv else 480
  direct_address=0x003ff000;direct_span=640*direct_height*4
  u.mem_map(0x00300000,0x300000)
  grants=[]
  def grant(u,kind,address,size,value,data):
   p=base+0x482c00;seq=struct.unpack('>I',u.mem_read(p,4))[0]
   if not seq or seq in grants:return
   assert not grants or grants[-1] in live_seen,'new grant before previous frame acknowledged'
   nonce=seq^0xabcd1234
   u.mem_write(direct_address,struct.pack('>I',nonce))
   u.mem_write(direct_address+direct_span-4,struct.pack('>I',nonce^0x31415926))
   u.mem_write(p+76,struct.pack('>4I',direct_address,2560,3,nonce))
   u.mem_write(p+100,struct.pack('>2I',640,direct_height))
   u.mem_write(p+72,struct.pack('>I',seq));grants.append(seq)
  u.hook_add(UC_HOOK_MEM_READ,grant,begin=base+0x482c48,end=base+0x482c4b)
 def acknowledge(u,kind,address,size,value,data):
  p=base+0x482c00
  seq=struct.unpack('>I',u.mem_read(p,4))[0]
  ack=struct.unpack('>I',u.mem_read(p+64,4))[0]
  if not seq or seq==ack:return
  if media_test and media_test.hold(seq):return
  image_at=direct_address if direct_live else base+0x490000
  image_size=direct_span if direct_live else 327680
  if direct_live:
   assert struct.unpack('>2I',u.mem_read(p+8,8))==(seq,0),'ACK before ARM render completion'
  wait_reads[seq]=wait_reads.get(seq,0)+1
  if wait_reads[seq]==1:held[seq]=bytes(u.mem_read(image_at,image_size))
  if wait_reads[seq]==16:
   assert bytes(u.mem_read(image_at,image_size))==held[seq], 'published frame changed before acknowledgement'
   if '--copper-fixture' in sys.argv and audio:
    presented_at.append(struct.unpack('<I',u.mem_read(sym['timeframes'],4))[0])
   if seq==1:
    u.mem_write(p+256,struct.pack('>2I',0x10040,0x100c0))
    u.mem_write(p+68,struct.pack('>I',2))
   u.mem_write(p+64,struct.pack('>I',seq));live_seen.append(seq)
 u.hook_add(UC_HOOK_MEM_READ,acknowledge,begin=base+0x482c40,end=base+0x482c43)
if '--ram1m' in sys.argv:
 flags=struct.unpack('>I',u.mem_read(base+0x482804,4))[0]
 u.mem_write(base+0x482804,struct.pack('>I',flags|32))
fast_mib=0
if '--fast-mib' in sys.argv:
 fast_mib=int(sys.argv[sys.argv.index('--fast-mib')+1]);assert fast_mib in (2,4,8)
 assert profile==3 and '--ram1m' in sys.argv
 flags=struct.unpack('>I',u.mem_read(base+0x482804,4))[0]
 u.mem_write(base+0x482804,struct.pack('>I',flags|({2:1,4:2,8:3}[fast_mib]<<7)))
audio='--audio' in sys.argv
if '--trace-deferred-output' in sys.argv:
 assert live and audio and '--audio-pressure' in sys.argv
 deferred_reads=set()
 def observe_skip(uc,access,address,size,value,data):
  if uc.mem_read(address,1)[0]:
   deferred_reads.add(struct.unpack('<I',uc.mem_read(sym['timeframes'],4))[0])
 flag=sym['zu_deferred_output']
 u.hook_add(UC_HOOK_MEM_READ,observe_skip,begin=flag,end=flag)
pcm_blocks=[]
if audio:
 flags=struct.unpack('>I',u.mem_read(base+0x482804,4))[0]
 u.mem_write(base+0x482804,struct.pack('>I',flags|64))
 u.mem_write(base+0x483044,struct.pack('>I',32000))
 rate=int(sys.argv[sys.argv.index('--display-rate')+1]) if '--display-rate' in sys.argv else 25
 u.mem_write(base+0x482828,struct.pack('>I',rate))
 if '--audio-pressure' in sys.argv:u.mem_write(base+0x48304c,struct.pack('>I',2 if '--usb-audio-pressure' in sys.argv else 1))
 if '--synthetic-rom' in sys.argv:
  program=bytearray.fromhex("13fc000200bfe001") # CIA-A: remove ROM overlay before filling Chip RAM
  def movew(v,a):program.extend(struct.pack('>HHI',0x33fc,v,a))
  for i in range(16):movew(0x4040 if i<8 else 0xc0c0,0x2000+i*2)
  for channel in range(2):
   reg=0xdff0a0+channel*16
   for offset,value in [(0,0),(2,0x2000),(4,16),(6,200+channel*200),(8,64)]:movew(value,reg+offset)
  movew(0x8203,0xdff096)
  program.extend(bytes.fromhex('5287538760fa')) # hot fixed-cycle work while Paula DMA runs
  u.mem_write(base+0x4e0040,bytes(program))
 def consume_audio(u,*args):
  if '--audio-pressure' in sys.argv:
   frame=struct.unpack('<I',u.mem_read(sym['timeframes'],4))[0]
   u.mem_write(base+0x483048,struct.pack('>I',0 if frame<requested//2 else 3072))
  w,r=struct.unpack('>I',u.mem_read(base+0x483000,4))[0],struct.unpack('>I',u.mem_read(base+0x483040,4))[0]
  assert (w-r)&0xffffffff<=4
  while r!=w:
   pcm_blocks.append(bytes(u.mem_read(base+0x484000+(r%4)*4096,4096)));r=(r+1)&0xffffffff
  u.mem_write(base+0x483040,struct.pack('>I',r))
 u.hook_add(UC_HOOK_MEM_READ,consume_audio,begin=base+0x483040,end=base+0x483043)
if '--timing-fixture' in sys.argv:
 assert '--synthetic-rom' in sys.argv and profile is not None
 kind=sys.argv[sys.argv.index('--timing-fixture')+1]
 assert kind in ('beam','branch','irq','pressure','groups','bits','memory','multiply','division','zero-blit')
 program=bytearray.fromhex('13fc000200bfe001') # remove ROM overlay
 if kind=='irq':
  vector=len(program)
  program.extend(struct.pack('>HII',0x23fc,0,0x6c))
  program.extend(bytes.fromhex('46fc200033fcc02000dff09a'))
 if kind=='bits':program.extend(bytes.fromhex('7201')) # nonzero register shift count
 if kind=='pressure':
  program.extend(bytes.fromhex('7c7f528751cefffc')) # warm one translated site
 loop=len(program)
 program.extend(bytes.fromhex('303900dff006')) # VHPOSR before work
 if kind=='division':
  program.extend(bytes.fromhex('203c00012345720381c172fd203cffff123481c1')*16)
 elif kind=='multiply':
  # Register multiplies mixed with moves and shifts, including signed extremes.
  program.extend(bytes.fromhex('203cffff80007203c1c1e280243c0000ffff7607c4c3e28a')*32)
 elif kind=='zero-blit':
  # Initialise a nonzero buffer; zero-minterm clear must preserve DMA timing.
  program.extend(bytes.fromhex('207c00004000303c03ff30fc55aa51c8fffa'))
  def blitword(value,address):program.extend(struct.pack('>HHI',0x33fc,value,address))
  for value,address in [(0x8240,0xdff096),(0x0100,0xdff040),(0,0xdff042),
    (0,0xdff066),(0,0xdff054),(0x4000,0xdff056),(0x0820,0xdff058)]:
   blitword(value,address)
  # BTST #6,DMACONR high byte; BNE until Blitter busy clears.
  program.extend(bytes.fromhex('0839000600dff00266f6'))
  program.extend(bytes.fromhex('23f90000400000002100'))
 elif kind in ('pressure','groups'):
  # Memory operations force separate traces even when register grouping is on.
  program.extend(bytes.fromhex('4a10' if kind=='pressure' else '4e71')*(20000 if kind=='pressure' else 1024))
 elif kind=='memory':
  # 68020 aligned/unaligned data reads, a ROM read and normal MMIO timing.
  assert profile==4
  program.extend(bytes.fromhex('23fc1122334400010000203900010000223900010001'
   '34390001000116390001000323c00000210023c10000210423c20000210823c30000210c'
   '283900f8000023c400002110'))
 elif kind=='bits':
  # Register bit operations, condition-byte writes and all shift/rotate classes.
  program.extend(bytes.fromhex('0800001f0840000f0880000708c0000057c3e2a0e3a0e2a8e3a8e2b8e3b8e2b0e3b0e318e258e330e270')*8)
 elif kind=='irq':
  program.extend(bytes.fromhex('4e71')*8)
  program.extend(bytes.fromhex('33fc802000dff09c')) # force level-3 IRQ
 elif kind=='beam':
  program.extend(bytes.fromhex('5281')*24)
 else:
  # Repeated DBRA sees both taken and expired paths at the same PC.
  program.extend(bytes.fromhex('7207528251c9fffc'))
 program.extend(bytes.fromhex('343900dff00633c00000200033c200002002'))
 if kind in ('pressure','groups'):program.extend(struct.pack('>Hi',0x60ff,loop-len(program)-2))
 else:program.extend(struct.pack('>Hh',0x6000,loop-len(program)-2))
 if kind=='irq':
  struct.pack_into('>I',program,vector+2,pc+len(program))
  program.extend(bytes.fromhex('528533fc002000dff09c4e73'))
 u.mem_write(base+0x4e0040,bytes(program))
if '--copper-fixture' in sys.argv:
 from copper_fixture import program as copper_program
 assert '--synthetic-rom' in sys.argv and profile in (1,3,4)
 fixture=sys.argv[sys.argv.index('--copper-fixture')+1]
 assert fixture in ('horizontal','skip','cpuwrites','colorwrite','listtoggle','restart','lineend','masked','dense','border','blitwait','planes','wideplanes')
 if fixture=='wideplanes':assert profile==4
 u.mem_write(base+0x4e0040,copper_program(fixture,audio))
if '--smc-fixture' in sys.argv:
 from smc_machine import program as smc_program
 smc_suite='extended' if '--smc-extended' in sys.argv else 'basic'
 assert '--synthetic-rom' in sys.argv
 assert not any(x in sys.argv for x in ('--timing-fixture','--fpu-fixture','--copper-fixture'))
 u.mem_write(base+0x4e0040,smc_program(smc_suite))
u.reg_write(UC_ARM_REG_SP,base+block-4112);u.reg_write(UC_ARM_REG_LR,base+0x480100)
for r,v in zip([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3],[0 if len(sys.argv)>1 else 1,base+0x480200,base+0x480000,base+0x480000]):u.reg_write(r,v)
clock=int(sys.argv[sys.argv.index('--timer-us')+1],0)*timer_divisor if '--timer-us' in sys.argv else 0
def timer(u,kind,a,n,v,data):
 global clock
 if a==0xf8f00200:
  clock+=timer_divisor*100;u.mem_write(a,struct.pack('<Q',clock))
u.hook_add(UC_HOOK_MEM_READ,timer,begin=0xf8f00200,end=0xf8f00200)
def fatal(u,a,n,data):raise RuntimeError('abort '+hex(a))
u.hook_add(UC_HOOK_CODE,fatal,begin=sym['abort'],end=sym['abort'])
print('START',len(image),'relocations',len(rel),flush=True)
# Count complete Unicorn execution budgets. This bounds model work only,
# independent of the host clock. No conversion to Cortex-A9 cycles or FPS.
measure_work='--count-batches' in sys.argv
quantum=100000 if measure_work else 100000000
try:
 for batch in range(12000000000//quantum):
  u.emu_start(sym['mesen_test'] if batch==0 else (u.reg_read(UC_ARM_REG_PC)|((u.reg_read(UC_ARM_REG_CPSR)>>5)&1)),base+0x480100,count=quantum)
  if u.reg_read(UC_ARM_REG_PC)==base+0x480100:break
  if measure_work:continue
  print('PROGRESS',batch,hex(u.reg_read(UC_ARM_REG_PC)),hex(u.reg_read(UC_ARM_REG_LR)),flush=True)
except Exception as e:print('ERROR',repr(e),'PC',hex(u.reg_read(UC_ARM_REG_PC)),'LR',hex(u.reg_read(UC_ARM_REG_LR)));raise
if measure_work:
 print('BATCHES complete=%d quantum=%d'%(batch,quantum))
if media_test:media_test.verify()
if '--smc-fixture' in sys.argv:
 from smc_machine import verify as verify_smc
 verify_smc(u,sym,smc_suite)
if '--expect-border' in sys.argv:
 color=int(sys.argv[sys.argv.index('--expect-border')+1],0)
 pixels=struct.unpack('<163840H',u.mem_read(base+0x490000,640*256*2))
 assert pixels.count(color)>len(pixels)//2,(hex(color),pixels.count(color))
 print('PASS guest diagnostic border:',hex(color),pixels.count(color),'pixels')
# Include the final published PCM block regardless of which hook drained it.
if audio:consume_audio(u)
if '--require-neon-bitplanes' in sys.argv:
 rows={name:struct.unpack('<I',u.mem_read(sym[name],4))[0]
       for name in ['zu_bitplanes_neon_rows','zu_bitplanes_scalar_rows']}
 assert rows['zu_bitplanes_neon_rows']>0,rows
 assert all(u.reg_read(UC_ARM_REG_D0+i)==(0x123456789abcdef0^i) for i in range(32))
 assert u.reg_read(UC_ARM_REG_FPSCR)==host_fpscr,(hex(u.reg_read(UC_ARM_REG_FPSCR)),hex(host_fpscr))
 print('PASS integrated NEON bitplanes: rows and full SIMD restoration',rows)
if '--engine' in sys.argv:
 translated,fallback=struct.unpack('>2I',u.mem_read(base+0x482830,8))
 assert (translated>0) if engine==1 else (translated==0),(engine,translated)
 assert u.cpr_read(15,0,12,0,0,0,False)==0,'VBAR not restored'
 print('ENGINE',engine,'translated sites',translated,'fallback sites',fallback,flush=True)
 if '--timing-fixture' in sys.argv and kind=='pressure' and engine==1:
  reclaimed=struct.unpack('<I',u.mem_read(sym['zz_jit_metadata_flushes'],4))[0]
  assert reclaimed>0,'metadata budget did not trigger reclamation'
  print('PASS bounded JIT metadata reclamation:',reclaimed,flush=True)
if '--require-event-blocks' in sys.argv and engine==1:
 assert 'zz_jit_max_group' in sym,'candidate has no event-aware grouping'
 counts={name:struct.unpack('<I',u.mem_read(sym[name],4))[0]for name in ['zz_jit_grouped_compiles','zz_jit_max_group','zz_jit_event_fallbacks']}
 if kind in ('beam','irq','groups'):assert counts['zz_jit_max_group']>1,counts
 print('EVENT_BLOCKS',counts,flush=True)
if '--require-jit-profile' in sys.argv:
 magic,total,samples,stage_count=struct.unpack('>4I',u.mem_read(base+0x482980,16))
 assert stage_count==7
 assert magic==0x4a505232 and total==struct.unpack('<I',u.mem_read(base+0x480200,4))[0]
 assert 0<samples<total
 stages=[struct.unpack('>QII',u.mem_read(base+0x482990+16*i,16))for i in range(7)]
 assert sum(stage[0] for stage in stages)>0
 assert stages[2][1]+stages[3][1]==samples
 assert stages[0][1]>=2*samples and stages[4][1]==samples
 if engine==2:assert stages[1][1]==stages[2][1]==0 and stages[3][1]==samples
 print('PASS JIT sampled profile: dispatches',total,'samples',samples,'stages',stages,flush=True)
if '--no-fpu-fixture' in sys.argv:
 assert '--synthetic-rom' in sys.argv and engine in (1,2)
 start=0xf80040 if profile>=2 else 0xfc0040
 program=bytearray.fromhex('13fc000200bfe001') # remove ROM overlay
 program+=struct.pack('>HII',0x23fc,start+40,0x2c) # line-F vector
 program+=bytes.fromhex('207c00002000') # A0 = empty FPU frame
 no_fpu_pc=start+len(program)
 program+=bytes.fromhex('f3507255528260fc') # FRESTORE(A0), marker, ADDQ loop
 program+=bytes(40-len(program))
 program+=bytes.fromhex('202f000206af0000000200024e73') # save stacked PC, skip opcode, RTE
 u.mem_write(base+0x4e0040,bytes(program))
if '--fpu-fixture' in sys.argv:
 chip=struct.unpack('<I',u.mem_read(sym['chipmem_bank']+32,4))[0]
 if '--fpu-extended' in sys.argv:
  values=struct.unpack('>17i',u.mem_read(chip+0x11000,68))
  expected=(0,)*17 if '--fpu-off' in sys.argv else (-3,-2,-3,-2,1,-1,12,-12,1,2,3,4,5,6,7,8,0x46505532)
 else:
  values=struct.unpack('>10I',u.mem_read(chip+0x10000,40))
  expected=(0,)*10 if '--fpu-off' in sys.argv else (16,4,0x40030000,0x80000000,0,2,3,2,4,0x46505531)
 assert values==expected,(values,expected)
 for i in range(32):assert u.reg_read(UC_ARM_REG_D0+i)==(0x123456789abcdef0^i),i
 assert u.reg_read(UC_ARM_REG_FPSCR)==host_fpscr,(hex(u.reg_read(UC_ARM_REG_FPSCR)),hex(host_fpscr))
 label='negative rounding, modulo/remainder, scaling, comparison and FP0-FP7 memory restore' if '--fpu-extended' in sys.argv else 'arithmetic, sqrt, extended storage, directed rounding and ties-even'
 print('PASS: FPU Off rejects guest instructions' if '--fpu-off' in sys.argv else 'PASS: guest FPU '+label+'; full host VFP restoration',values)
if '--timing-fixture' in sys.argv and kind=='memory':
 chip=struct.unpack('<I',u.mem_read(sym['chipmem_bank']+32,4))[0]
 values=struct.unpack('>5I',u.mem_read(chip+0x2100,20))
 assert values==(0x11223344,0x22334400,0x2233,0x44,0x20000),values
 print('PASS actual 68020 aligned/unaligned Chip RAM and ROM reads',values)
if '--trace-copper-fill' in sys.argv:
 print('BORDER calls=%d pixels=%d'%tuple(fill_counts))
 assert bool(fill_counts[0])==('--neon' in sys.argv)
if '--state-report' in sys.argv:
 if '--frontier-counters' in sys.argv:print('FRONTIER_CALLS',frontier_calls,flush=True)
 # Pinned ARM ABI: addrbank.baseaddr follows eight 32-bit function pointers.
 # Compare guest RAM, register/CCR prefix (no native pointers), frame and PCM.
 chip=struct.unpack('<I',u.mem_read(sym['chipmem_bank']+32,4))[0]
 chip_size=struct.unpack('>I',u.mem_read(base+0x482808,4))[0]
 if '--copper-fixture' in sys.argv and fixture=='blitwait':
  # A missing COPCON enable silently stops the list before the first blit.
  assert bytes(u.mem_read(chip+0x10000,4096))==b'\xff'*4096, 'Copper blit did not finish'
  print('PASS Copper D-only fill completed')
 result=list(struct.unpack('<11I',u.mem_read(base+0x480200,44)))
 result[6]=0 # host timing is deliberately excluded
 digest=lambda address,size:hashlib.sha256(bytes(u.mem_read(address,size))).hexdigest()
 # Compare architectural flags: NZCV uses bits 31..28; GET_XFLG uses bit 0.
 # Compiled code may retain unrelated bits in both backing words.
 registers=bytes(u.mem_read(sym['regs'],64))
 nzcv,x=struct.unpack('<2I',u.mem_read(sym['regs']+64,8))
 cpu_state=registers+struct.pack('<2I',nzcv&0xf0000000,x&1)
 if '--trace-ccr' in sys.argv:print('REGISTERS',struct.unpack('<16I',registers),'NZCV/X',hex(nzcv),hex(x),flush=True)
 state={'result':result,'cpu_registers_ccr':hashlib.sha256(cpu_state).hexdigest(),
        'chip_ram':digest(chip,chip_size),'pixels':digest(base+0x490000,640*256*2),
        'pcm':hashlib.sha256(b''.join(pcm_blocks)).hexdigest()}
 if '--frontier-mailbox' in sys.argv:
  state['frontier_counts']=list(struct.unpack('>12I',u.mem_read(base+0x482900,48)))
  print('FRONTIER_COUNTERS',state['frontier_counts'])
 if '--exact-event-state' in sys.argv:
  state['events']={name:struct.unpack('<I',u.mem_read(sym[name],4))[0]
                   for name in ('currcycle','nextevent','vpos','hsync_counter','timeframes')}
  state['beam_read_cycles']=beam_read_cycles
  state['cycle_accounting']=cycle_accounting
 if '--trace-deferred-output' in sys.argv:
  assert deferred_reads, 'shifter never consulted a deferred frame'
  print('PASS deferred shifter reads in frames',sorted(deferred_reads))
 if live and ('--copper-fixture' in sys.argv or (direct_live and not audio)):
  if audio:
   state['presented_at']=presented_at
  else:assert len(live_seen)==requested
  state['frame_hashes']=[hashlib.sha256(held[n]).hexdigest() for n in live_seen]
 Path(sys.argv[sys.argv.index('--state-report')+1]).write_text(json.dumps(state,indent=2)+'\n')
if '--buffer-report' in sys.argv:
 import bisect
 # Keep duplicate local names and exclude data/absolute symbols from attribution.
 symbols = sorted((int(p[0],16), p[2]) for p in symbol_rows if p[1] in ('t','T'))
 addresses = [address for address, name in symbols]
 rows = []
 for (phase, function, caller), counts in sorted(buffer_calls.items()):
  index = bisect.bisect_right(addresses, caller) - 1
  origin, name = symbols[index] if index >= 0 else (0, 'unknown')
  rows.append({'phase': phase, 'function': function, 'caller': hex(caller),
               'nearest_symbol': name, 'symbol_offset': caller - origin, **counts})
 report = {'scope': 'out-of-line memcpy/memset calls through main emulation return; excludes inlined operations',
           'rows': rows}
 Path(sys.argv[sys.argv.index('--buffer-report')+1]).write_text(json.dumps(report, indent=2)+'\n')
if '--ram1m' in sys.argv and profile is None:
 assert u.reg_read(UC_ARM_REG_R0)==0
 assert struct.unpack('>3I',u.mem_read(base+0x482808,12))==(524288,524288,1)
 print('PASS: mapped 512K Slow RAM full-bank pattern/alias test and clear')
if profile is not None:
 assert u.reg_read(UC_ARM_REG_R0)==0
 expected_chip=([0x40000,0x80000],[0x80000,0x80000],[0x100000,0x200000],[0x100000,0x200000],[0x200000,0x200000])[profile][int(expanded)]
 expected_slow=0x80000 if profile==1 and expanded else 0
 assert struct.unpack('>3I',u.mem_read(base+0x482808,12))==(expected_chip,expected_slow,1)
 mask,compat,overlay=struct.unpack('>3I',u.mem_read(base+0x482818,12))
 assert mask==(7 if profile==4 else 3 if profile>=2 else 0),(profile,mask)
 assert compat==[8,5,6,7,9][profile] and overlay==(0 if profile in (3,4) else 1)
 print('PASS: profile',profile,'Chip',expected_chip,'Slow',expected_slow,'chipset',mask,'overlay',overlay)
if '--require-early-pressure' in sys.argv:
 drawn,skipped=[struct.unpack('<I',u.mem_read(sym[name],4))[0]for name in ['zu_drawn_frames','zu_skipped_frames']]
 assert drawn+skipped==requested and drawn<requested*rate//50,(drawn,skipped)
 print('PASS pressure skips before drawing:',drawn,skipped,flush=True)
if audio:
 if '--audio-pressure' in sys.argv:
  deferred=struct.unpack('>I',u.mem_read(base+0x483008,4))[0]
  assert deferred>0 and len(live_seen)>=2,(deferred,live_seen)
  print('PASS audio pressure: deferred display, bounded refresh and continued emulation/input',deferred,len(live_seen))
 raw=b''.join(pcm_blocks)
 print('PCM diagnostics',len(raw),'write',struct.unpack('>I',u.mem_read(base+0x483000,4))[0],'nonzero',struct.unpack('>I',u.mem_read(base+0x483004,4))[0], 'sample_evtime',struct.unpack('<I',u.mem_read(sym['scaled_sample_evtime'],4))[0],flush=True)
 assert raw and any(raw), 'silent or absent Paula PCM'
 samples=list(struct.iter_unpack('>hh',raw))
 assert any(l and r for l,r in samples), 'missing stereo channel'
 assert any(l!=r for l,r in samples), 'stereo collapsed'
 (capture/'audio/model-stereo.pcm').write_bytes(raw)
 print('PASS: guest Paula DMA generates stereo BE PCM, frames',len(samples),'nonzero',sum(bool(l or r) for l,r in samples))
print('END',hex(u.reg_read(UC_ARM_REG_PC)),u.reg_read(UC_ARM_REG_R0),struct.unpack('<11I',u.mem_read(base+0x480200,44)),flush=True)
pixels=next((v for k,v in sym.items() if k=='_ZL6pixels'))
(capture/('boot.rgb565' if len(sys.argv)>1 else 'machine.rgb565')).write_bytes(u.mem_read(pixels,(640 if len(sys.argv)>1 else 320)*256*2))

assert u.reg_read(UC_ARM_REG_PC)==base+0x480100, 'instruction bound exceeded'

assert u.reg_read(UC_ARM_REG_R0)==0, 'diagnostic failed'
if '--no-fpu-fixture' in sys.argv:
 d0,d1=struct.unpack('<2I',u.mem_read(sym['regs'],8))
 assert d0==no_fpu_pc and d1==0x55,(hex(d0),hex(no_fpu_pc),hex(d1))
 print('PASS missing FPU: exception stacks the opcode PC and handler resumes after FRESTORE')
if live:
 assert live_seen and live_seen==list(range(1,len(live_seen)+1)),live_seen
 assert struct.unpack('>I',u.mem_read(base+0x482c04,4))[0]==2,'input was not consumed'
 print('PASS: live publication waits for ACK, holds pixels stable, consumes ordered input',len(live_seen))
if len(sys.argv)>1:
 result=struct.unpack('<11I',u.mem_read(base+0x480200,44))
 assert result[9]==requested,(result,requested)
 print('PASS: big-endian 68K frame request decoded by little-endian ARM:',requested)
 def call(name,*args):
  sp=base+block-4112
  u.mem_write(sp,b'\0'*32)
  u.reg_write(UC_ARM_REG_SP,sp);u.reg_write(UC_ARM_REG_LR,base+0x480100)
  for reg,value in zip([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3],args):u.reg_write(reg,value)
  if len(args)>4:u.mem_write(sp,struct.pack('<%dI'%(len(args)-4),*args[4:]))
  u.emu_start(sym[name],base+0x480100,count=20000000)
  assert u.reg_read(UC_ARM_REG_PC)==base+0x480100,name
  return u.reg_read(UC_ARM_REG_R0)
 if fast_mib:
  def fastcall(name,*args):return call(next(k for k in sym if name in k),*args)
  fastcall('zu_fc_bput',0xe8004a,0)
  fastcall('zu_fc_bput',0xe80048,0x20)
  size=fast_mib*1024*1024
  for offset in range(0,size,65536):
   fastcall('zu_fast_lput',0x200000+offset,offset^0x12345678)
   assert fastcall('zu_fast_lget',0x200000+offset)==offset^0x12345678
  fastcall('zu_fast_lput',0x200000+size-4,0xabcdef01)
  assert fastcall('zu_fast_lget',0x200000+size-4)==0xabcdef01
  assert fastcall('zu_fast_check',0x200000+size-4,4)==1
  assert fastcall('zu_fast_check',0x200000+size-4,5)==0
  print('PASS ARM Fast RAM Autoconfig and every 64 KiB bank:',fast_mib,'MiB')
 if '--cpu-clock-fixture' in sys.argv:
  assert '--synthetic-rom' in sys.argv and '--rom' not in sys.argv and engine==2
  # The pinned 68020 interpreter charges BRA.S nine CPU clocks.
  # A1200 halves that cost in chipset time, preserving the half-clock.
  u.mem_write(sym['uae_frame_limit'],bytes(4))
  counts=base+0x480280
  u.mem_write(counts,bytes(8))
  call('zzuae_run_accelerated',1,counts,counts+4)
  executed,cost=struct.unpack('<2I',u.mem_read(counts,8))
  raw_cost=struct.unpack('<I',u.mem_read(sym['cpu_cycles'],4))[0]
  assert executed==1 and raw_cost==(1152 if profile==4 else 2304),(executed,cost,raw_cost)
  print('PASS CPU/chipset clock ratio: BRA.S cost',cost)
 if ide_image is not None:
  def io(name,*args):return call(next(k for k in sym if name in k),*args)
  if pcmcia_fixture:
   assert struct.unpack('<I',u.mem_read(sym['mem_banks']+0xa0*4,4))[0]==sym['_ZL12zu_card_bank']
   assert io('profile_io_bget',0xda8000)&0x40
   assert io('profile_io_wget',0xda2000)==0xffff,'IDE aliases the PCMCIA image'
   assert io('zu_card_bget',0xa00000)==1,'CIS missing'
   io('zu_card_bput',0xa00200,1)
  def reg(n,v):
   if pcmcia_fixture:io('zu_card_bput',0xa20000+n,v)
   else:io('profile_io_bput',0xda2000+n*4,v)
  def word_read():return io('zu_card_wget',0xa20008) if pcmcia_fixture else io('profile_io_wget',0xda2000)
  def word_write(v):
   if pcmcia_fixture:io('zu_card_wput',0xa20008,v)
   else:io('profile_io_wput',0xda2000,v)
  def sector(lba,count,command):
   reg(6,0xe0|((lba>>24)&15));reg(2,count);reg(3,lba&255);reg(4,(lba>>8)&255);reg(5,(lba>>16)&255);reg(7,command)
  if pcmcia_fixture:
   # Exercise the real ATA completion -> Gayle -> Paula interrupt route.
   saved_intreq=bytes(u.mem_read(sym['intreq'],2))
   u.mem_write(sym['intreq'],bytes(2))
   io('profile_io_bput',0xdaa000,4)
  sector(3,2,0x20)
  if pcmcia_fixture:
   device=struct.unpack('<I',u.mem_read(sym['_ZL6zu_ide'],4))[0]
   for _ in range(8):
    io('ide_interrupt_hsync',device);io('zu_ide_rethink')
   assert struct.unpack('<H',u.mem_read(sym['intreq'],2))[0]&8,'PCMCIA level-2 IRQ missing'
   u.mem_write(sym['intreq'],bytes(2));io('profile_io_bput',0xdaa000,5)
   io('zu_ide_rethink')
   assert struct.unpack('<H',u.mem_read(sym['intreq'],2))[0]&0x2000,'PCMCIA level-6 IRQ missing'
   io('profile_io_bput',0xdaa000,0);u.mem_write(sym['intreq'],saved_intreq)
   print('PASS actual ARM PCMCIA ATA completion routes to level 2 or 6')
  raw=b''.join(struct.pack('>H',word_read()) for _ in range(512))
  assert raw==ide_image[1536:2560],(raw[:16],ide_image[1536:1552])
  data=bytes((i*13+9)&255 for i in range(1024))
  sector(3,2,0x30)
  for word, in struct.iter_unpack('>H',data):word_write(word)
  assert ide_image[1536:2560]==data
  sector(3,2,0x20)
  raw=b''.join(struct.pack('>H',word_read()) for _ in range(512))
  assert raw==data
  u.mem_write(base+0x48314c,struct.pack('>I',0))
  sector(3,2,0x30)
  for word, in struct.iter_unpack('>H',bytes(1024)):word_write(word)
  assert ide_image[1536:2560]==data, 'read-only HDF changed'
  status=io('zu_card_bget',0xa20007) if pcmcia_fixture else io('profile_io_bget',0xda201c)
  assert status&1, 'failed write did not report ATA error'
  if pcmcia_fixture:
   io('zu_card_bput',0xa00200,2)
   assert io('zu_card_bget',0xa00200)==2
   io('zu_card_bput',0xa201f6,0xe0);io('zu_card_bput',0xa201f2,1);io('zu_card_bput',0xa201f3,3)
   io('zu_card_bput',0xa201f4,0);io('zu_card_bput',0xa201f5,0);io('zu_card_bput',0xa201f7,0x20)
   raw=b''.join(struct.pack('>H',io('zu_card_wget',0xa201f0)) for _ in range(256))
   assert raw==data[:512]
   io('profile_io_bput',0xda8000,1)
   assert not io('zu_card_bget',0xa00000) and not(io('profile_io_bget',0xda8000)&0x40)
   io('profile_io_bput',0xda8000,0);io('zu_card_bput',0xa40000,0)
   assert not io('zu_card_bget',0xa00200)
  print('PASS actual ARM '+('PCMCIA ATA linear/PC IO, reset and disable' if pcmcia_fixture else 'Gayle/IDE')+' two-sector read, write, readback and read-only rejection')
 # The normal UAE floppy LED callback publishes activity in ARM-owned status.
 for led,state,expected in [(1,1,1),(0,0,1),(1,3,1),(1,0,0)]:
  call('_Z7gui_lediii',led,state,0)
  assert struct.unpack('>I',u.mem_read(base+0x482c20,4))[0]==expected
 print('PASS: DF0 activity on/off and write state; unrelated LEDs leave it unchanged')
 if '--engine' in sys.argv:
  peak,budget=struct.unpack('>2I',u.mem_read(base+0x482870,8))
  assert 0<budget<=2*1024*1024 and budget<=(16*1024*1024-peak)//2
  print('PASS: metadata budget fits startup heap headroom:',peak,budget)
 read_seq=list(struct.unpack('>2I',u.mem_read(base+0x482c24,8)))
 for led,unit,state in [(1,0,1),(1,1,1),(1,2,1),(1,-1,1),(1,0,2),(0,0,1)]:
  call('_Z15gui_flicker_lediii',led,unit&0xffffffff,state)
  if led==1 and unit in (0,1) and state==1:read_seq[unit]=(read_seq[unit]+1)&0xffffffff
  assert list(struct.unpack('>2I',u.mem_read(base+0x482c24,8)))==read_seq
 print('PASS: independent DF0/DF1 read counters; writes and other drives excluded')
 if '--rtc' in sys.argv:
  assert struct.unpack('<I',u.mem_read(sym['mem_banks']+0xdc*4,4))[0]==sym['clock_bank']
  getclock=next(k for k in sym if 'clock_bget' in k)
  def clockreg(n):return call(getclock,0xdc0001+n*4)&15
  expected=[0,0,0,0,2,1,8,2,0,1,6,12,3] if profile<2 else [0,0,0,0,2,1,3,8,2,0,1,6,2]
  assert [clockreg(n) for n in range(13)]==expected
  clock+=timer_divisor*2000000
  assert clockreg(0)==2,'RTC must advance with host monotonic time'
  print('PASS: mapped RTC date, weekday, 24-hour time and independent wall-clock advancement')
 if profile==3:
  idput=next(k for k in sym if 'profile_id_bput' in k)
  idget=next(k for k in sym if 'profile_id_bget' in k)
  lowget=next(k for k in sym if 'profile_io_bget' in k)
  call(idput,0xde1000,0)
  assert [call(idget,0xde1000) for _ in range(8)]==[128,128,0,128,0,0,0,0]
  if ide_image is None:
   assert call(lowget,0xda201c)==0xff and call(lowget,0xda9000)==0 and call(lowget,0xda8000)&0x40==0
  print('PASS: Gayle identity; empty-slot status checked when no IDE fixture attached')
 buttons='_Z23handle_joystick_buttonshh'
 assert call(buttons,0,0)==0xc0
 for kind,pressed in [(1,0x80),(2,0x40)]:
  call('zzuae_test_button',kind,1);assert call(buttons,0,0)==pressed
  call('zzuae_test_button',kind,0);assert call(buttons,0,0)==0xc0
 u.mem_write(sym['uae_input_mode'],struct.pack('<I',1))
 for frame,wanted in [(899,0xc0),(900,0x80),(910,0xc0)]:
  u.mem_write(sym['timeframes'],struct.pack('<I',frame))
  call('_Z17devices_vsync_prev');assert call(buttons,0,0)==wanted
 u.mem_write(sym['uae_input_mode'],struct.pack('<I',0))
 while call('_Z14keys_availablev'):call('_Z12get_next_keyv')
 call('zzuae_test_button',3,1);call('zzuae_test_button',3,0)
 assert call('_Z12get_next_keyv')==0x80 and call('_Z12get_next_keyv')==0x81
 print('PASS: guest mouse/fire active-low CIA bits; Space press/release keyboard queue')
 # Cross successive guest frames and 8-bit counter wrap, in both directions.
 for dx,dy in [(12,-7),(100,100),(100,100),(100,100),(-90,-90),(-90,-90),(-90,-90)]:
  before=call('_Z7JOY0DATv')
  call('zzuae_live_event',2,dx);call('zzuae_live_event',3,dy)
  call('_Z17devices_vsync_prev')
  after=call('_Z7JOY0DATv')
  assert ((after-before)&255)==(dx&255) and (((after>>8)-(before>>8))&255)==(dy&255),(dx,dy,hex(before),hex(after))
 print('PASS: mouse X/Y reach JOY0DAT across guest frames and counter wrap')
 call('zzuae_live_event',4,1);assert call(buttons,0,0)==0x80
 call('zzuae_live_event',7,0);assert call(buttons,0,0)==0xc0
 call('zzuae_live_event',6,4);assert call(buttons,0,0)==0x40
 call('zzuae_live_event',6,132);assert call(buttons,0,0)==0xc0
 # Button 2/3 reach real guest POTGOR pins, not just an input counter.
 for event,bit in [(5,0x4000),(6,0x1000)]:
  assert call('_Z6POTGORv')&bit
  call('zzuae_live_event',6,event);assert not(call('_Z6POTGORv')&bit)
  call('zzuae_live_event',6,event|128);assert call('_Z6POTGORv')&bit
 call('zzuae_live_event',6,5);call('zzuae_live_event',6,6)
 call('zzuae_live_event',7,0);assert call('_Z6POTGORv')&0x5000==0x5000
 joydir=next(v for k,v in sym.items() if k=='_ZL6joydir')
 for event,expected in [(0,2),(1,1),(2,4),(3,8)]:
  call('zzuae_live_event',6,event)
  assert struct.unpack('<I',u.mem_read(joydir+4,4))[0]==expected
  call('zzuae_live_event',6,event|128)
  assert struct.unpack('<I',u.mem_read(joydir+4,4))[0]==0
 print('PASS: three guest fire buttons, POTGOR pins, all directions and focus-loss release')
 # Backend write tests open a fresh image; release DF0 after the boot check
 # rather than allocating an unsupported third working disk on a 2 MiB guest.
 if df1_data is not None or media_test is not None:call('_Z10disk_ejecti',0)
 scratch=base+0x483000;u.mem_write(scratch,b'wb12.adf\0r+b\0ZZZZ')
 opener='_Z11zfile_fopenPKcS0_i'
 assert call(opener,scratch,scratch+9,0)==0,'read-only image accepted write mode'
 original=bytes(u.mem_read(base+0x560000,16))
 u.mem_write(sym['uae_volatile_write'],struct.pack('<I',1))
 f=call(opener,scratch,scratch+9,0);assert f
 assert call('_Z12zfile_fwritePKvjjP5zfile',scratch+13,1,4,f)==4
 # AAPCS aligns the 64-bit seek offset to r2/r3; SEEK_SET is on the stack.
 assert call('_Z11zfile_fseekP5zfilexi',f,0,0,0,0)==0
 assert call('_Z11zfile_freadPvjjP5zfile',scratch+32,1,4,f)==4
 assert bytes(u.mem_read(scratch+32,4))==b'ZZZZ'
 call('_Z12zfile_fcloseP5zfile',f)
 assert bytes(u.mem_read(base+0x560000,16))==original,'staged disk image changed'
 print('PASS: volatile image write/read; original staged ADF unchanged')
 if df1_data is not None:
  import zlib
  assert struct.unpack('>I',u.mem_read(base+0x482864,4))[0]==zlib.crc32(df1_data)
  assert bytes(u.mem_read(sym['zzuae_disk1_image'],901120))==df1_data
  u.mem_write(scratch,b'df1.adf\0r+b\0ONE!')
  f=call(opener,scratch,scratch+8,0);assert f
  assert call('_Z12zfile_fwritePKvjjP5zfile',scratch+12,1,4,f)==4
  assert call('_Z11zfile_fseekP5zfilexi',f,0,0,0,0)==0
  assert call('_Z11zfile_freadPvjjP5zfile',scratch+32,1,4,f)==4
  assert bytes(u.mem_read(scratch+32,4))==b'ONE!'
  call('_Z12zfile_fcloseP5zfile',f)
  assert bytes(u.mem_read(sym['zzuae_disk1_image'],901120))==df1_data
  assert bytes(u.mem_read(base+0x560000,16))==original,'DF1 write changed DF0'
  u.mem_write(sym['uae_disk1_present'],bytes(4));assert not call(opener,scratch,scratch+8,0)
  print('PASS: actual DF1 insertion/CRC, independent volatile writes and absent-drive rejection')
 if audio:
  u.mem_write(sym['dmacon'],struct.pack('<H',0));call('_Z11audio_resetv')
 call('_Z6INTREQt',0x80)
 call('_Z7AUDxPERit',0,124)
 call('_Z7AUDxDATit',0,0x1234)
 assert struct.unpack('<H',u.mem_read(sym['intreq'],2))[0]&0x80,'Paula audio interrupt missing'
 print('PASS: Paula manual audio word raises channel interrupt after resetting DMA state')
 if '--direct-test' in sys.argv:
  address=0x003ff000;nonce=0x56ab1987
  if not direct_live:u.mem_map(0x00300000,0x300000)
  p=base+0x482c00;table=(base+0x400000+16383)&~16383
  colors=[0xf800,0x07e0,0x001f,0xffff,0,0x1234,0x89ab,0x5a5a]
  src=b''.join(struct.pack('<8H',*(colors[(x+y)%8] for x in range(8)))*80 for y in range(256))
  u.mem_write(pixels,src)
  for width,height in [(640,512),(640,480),(552,414),(320,240),(320,256)]:
   pitch=width*4+64;span=(height-1)*pitch+width*4
   for fmt in [3,4]:
    for mode in range(4):
     u.mem_write(address,b'\x55'*(span+32))
     u.mem_write(address,struct.pack('>I',nonce));u.mem_write(address+span-4,struct.pack('>I',nonce^0x31415926))
     u.mem_write(p+76,struct.pack('>8I',address,pitch,fmt,nonce,mode,1,width,height))
     assert call('zzuae_direct_convert')==0
     assert bytes(u.mem_read(base+0x490000,640*256*2))==src,'snapshot does not match held source frame'
     for y in range(height):
      sy=y*256//height
      level=8 # reserved old scanline field must not dim pixels
      row=bytearray()
      for x in range(width):
       c=colors[(x*640//width+sy)%8]
       r,g,b=c>>11,(c>>5)&63,c&31;r=(r<<3)|(r>>2);g=(g<<2)|(g>>4);b=(b<<3)|(b>>2)
       row.extend(v*level//8 for v in ([b,g,r,255] if fmt==3 else [255,r,g,b]))
      assert bytes(u.mem_read(address+y*pitch,width*4))==row,(width,fmt,mode,y)
      if y<height-1:assert bytes(u.mem_read(address+y*pitch+width*4,64))==b'\x55'*64
     assert bytes(u.mem_read(address+span,32))==b'\x55'*32
     for section in range(address>>20,(address+span-1>>20)+1):
      assert u.mem_read(table+section*4,4)==b'\0'*4,'mapping left installed'
  before=bytes(u.mem_read(address,span))
  for width_bad,height_bad in [(640,256),(0,0),(644,483),(316,237)]:
   u.mem_write(p+100,struct.pack('>2I',width_bad,height_bad))
   assert call('zzuae_direct_convert')==6
   assert bytes(u.mem_read(address,span))==before
  u.mem_write(p+100,struct.pack('>2I',width,height))
  print('PASS: PAL low/HiRes and three 4:3 sizes, both pixel formats, no software scanlines, source snapshots, invalid dimensions and row guards')
  # A failed ownership challenge must not alter the destination or retain mappings.
  before=bytes(u.mem_read(address,span))
  assert call('zzuae_direct_convert')==7
  assert bytes(u.mem_read(address,span))==before
  u.mem_write(table+(address>>20)*4,struct.pack('<I',0x12345))
  assert call('zzuae_direct_convert')==6
  assert u.mem_read(table+(address>>20)*4,4)==struct.pack('<I',0x12345)
  u.mem_write(table+(address>>20)*4,b'\0'*4)
  u.mem_write(address,struct.pack('>I',nonce));u.mem_write(address+span-4,struct.pack('>I',nonce^0x31415926))
  before=bytes(u.mem_read(address,span))
  u.mem_write(base+0x480010,bytes.fromhex('0100a0e31eff2fe1'))
  u.mem_write(sym['uae_stop'],struct.pack('<I',base+0x480010))
  assert call('zzuae_direct_convert')==2
  assert bytes(u.mem_read(address,span))==before
  for section in range(address>>20,(address+span-1>>20)+1):
   assert u.mem_read(table+section*4,4)==b'\0'*4,'cancel left mapping installed'
  print('PASS: actual ARM RGB565 conversion to both P96 formats; row padding; bounds; nonce rejection; mapping collision; cancellation and unmap')
  if '--neon' in sys.argv:
   assert neon_calls,'NEON path not exercised'
   if '--require-neon-half' in sys.argv:assert neon_half_calls,'320-pixel NEON path not exercised'
   assert all(u.reg_read(UC_ARM_REG_D0+i)==(0x123456789abcdef0^i) for i in range(32))
   assert u.reg_read(UC_ARM_REG_FPSCR)==host_fpscr,(hex(u.reg_read(UC_ARM_REG_FPSCR)),hex(host_fpscr))
   print('PASS: NEON direct path exercised; all D registers and FPSCR preserved')
if len(sys.argv)==1:
 result=struct.unpack('<11I',u.mem_read(base+0x480200,44))
 assert result[0]==100000 and result[2]==1000010 and result[3]==0x60000000 and result[7]==0x108,result
 assert u.mem_read(pixels,320*256*2)==b'\x00\xf8'*(320*256), 'OCS color output mismatch'
 print('PASS: upstream 68000/custom/CIA/event/drawing path, exact red RGB565 frame')
