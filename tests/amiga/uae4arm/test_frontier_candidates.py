#!/usr/bin/env python3
"""Native differential checks for opt-in division and zero-Blitter transforms."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(repo / 'scripts'))
from prepare_frontier_candidates import division_tail, zero_blit

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--source', type=Path, required=True)
a = p.parse_args()
source = (a.source / 'newcpu_common.cpp').read_text()
start = source.index('int getDivs68kCycles (')
end = source.index('\n}', start) + 2
division = source[start:end]
source = (a.source / 'include/newcpu.h').read_text()
start = source.index('STATIC_INLINE int bitset_count16(')
end = source.index('\n}', start) + 2
popcount = source[start:end].replace('STATIC_INLINE', 'static inline')
source = (a.source / 'blitfunc.cpp').read_text()
start = source.index('void blitdofast_0 (')
end = source.index('void blitdofast_a (', start)
blit = source[start:end]
code = r'''
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <cassert>
#include <cstdio>
using uae_u8=uint8_t;using uae_u16=uint16_t;using uae_u32=uint32_t;
using uae_s16=int16_t;using uae_s32=int32_t;using uaecptr=uint32_t;
struct bltinfo { int vblitsize,hblitsize,bltdmod,blitzero; };
struct { unsigned allocated_size; unsigned char *baseaddr; } chipmem_bank;
unsigned chipmem_full_mask=65535;
void chipmem_agnus_wput(unsigned a,unsigned v){a&=chipmem_full_mask;assert(a+1<chipmem_bank.allocated_size);chipmem_bank.baseaddr[a]=v>>8;chipmem_bank.baseaddr[a+1]=v;}
'''
code += popcount + division.replace('getDivs68kCycles', 'reference_divs')
code += division_tail(division).replace('getDivs68kCycles', 'candidate_divs')
code += blit.replace('blitdofast', 'reference_blitdofast')
code += zero_blit(blit)
code += r'''
unsigned rng=0x12345678;
unsigned next(){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng;}
int main(){
 for(unsigned lo=0;lo<65536;lo++)for(unsigned hi: {0u,0x12340000u,0x80000000u,0xffff0000u}){
  unsigned q=hi|lo;int old=0;for(unsigned i=0;i<15;i++){old+=!(q&0x8000);q<<=1;}
  assert(old==15-bitset_count16((((hi|lo)>>1)&0x7fff)));
 }
 for(unsigned i=0;i<1000000;i++){
  int32_t n=(int32_t)next();int16_t d=(int16_t)next();
  if(n==INT32_MIN)continue; // legacy helper's abs(INT_MIN) is outside this tail change
  assert(reference_divs(n,d)==candidate_divs(n,d));
 }
 for(int32_t n: {-2147483647,-65536,-32768,-1,0,1,32767,65535,2147483647})
  for(int16_t d: {-32768,-1,0,1,32767})assert(reference_divs(n,d)==candidate_divs(n,d));
 unsigned char ref[65536],cand[65536];unsigned accepted=0,fallback=0;
 for(unsigned i=0;i<12000;i++){
  unsigned addr=next()&0x1fffe;bool desc=next()&1;
  bltinfo a={(int)(next()%8),(int)(next()%65),(int)(next()%9)*2-8,(int)(next()&1)},b=a;
  if(i%3==0)a.bltdmod=b.bltdmod=0;
  memset(ref,0xa5,sizeof(ref));memset(cand,0xa5,sizeof(cand));
  chipmem_bank={sizeof(ref),ref};
  if(desc)reference_blitdofast_desc_0(nullptr,nullptr,nullptr,addr,&a);
  else reference_blitdofast_0(nullptr,nullptr,nullptr,addr,&a);
  chipmem_bank.baseaddr=cand;
  if(zu_contiguous_zero(addr,&b,desc))accepted++;else fallback++;
  memset(cand,0xa5,sizeof(cand));
  if(desc)blitdofast_desc_0(nullptr,nullptr,nullptr,addr,&b);
  else blitdofast_0(nullptr,nullptr,nullptr,addr,&b);
  assert(!memcmp(ref,cand,sizeof(ref)));assert(a.blitzero==b.blitzero);
 }
 assert(accepted&&fallback);
 printf("PASS division: exhaustive tail and 1000000 full-helper comparisons\nPASS clear: 12000 ascending/descending differential cases (%u fast, %u fallback)\n",accepted,fallback);
}
'''
code = '#include <initializer_list>\n' + code
with tempfile.TemporaryDirectory() as tmp:
    f = Path(tmp) / 'test.cpp'
    f.write_text(code)
    exe = Path(tmp) / 'test'
    subprocess.run(['clang++', '-std=c++11', '-O2', '-fsanitize=address,undefined', str(f), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
