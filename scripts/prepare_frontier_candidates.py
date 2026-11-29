"""Opt-in Frontier experiments; never modify prepared or released inputs."""


def division_tail(source):
    old = '''\tfor( i = 0; i < 15; i++) {
\t\tif((uae_s16)aquot >= 0)
\t\t\tmcycles++;
\t\taquot <<= 1;
\t}'''
    assert source.count(old) == 1
    return source.replace(old, '\tmcycles += 15 - bitset_count16((aquot >> 1) & 0x7fff);')


def multiply_groups(source):
    # Existing operand and constant-cycle gates still apply. DIV, memory and
    # branch instructions remain excluded. Never learn variable guest timing.
    marker = ' case i_MOVE:case i_MOVEA:'
    assert source.count(marker) == 1
    return source.replace(marker, ' case i_MULU:case i_MULS:return true;\n' + marker)


def direct_memory(source, emitter):
    # Re-evaluate the conservative bank-checked emitter on the current core.
    # ABI spill stays intact: callbacks may need synchronised guest registers.
    marker = 'MIDFUNC(3,jnf_MEM_READMEMBANK,'
    assert source.count(marker) == 1 and 'zz_direct_memory' not in source
    source = source.replace(marker, emitter + '\n' + marker)
    old = '  LDR_rRI(REG_WORK3, REG_WORK3, offset);'
    assert source.count(old) == 2
    source = source.replace(old, '  uae_u32 *direct_done = zz_direct_memory(offset);\n' + old)
    old = '  compemu_raw_call_r(REG_WORK3);'
    assert source.count(old) == 2
    return source.replace(old, old + '\n  if(direct_done)write_jmp_target(direct_done,(uintptr)get_target());')


def zero_blit(source):
    marker = 'void blitdofast_0 ('
    assert source.count(marker) == 1
    helper = '''// Only the already-selected zero-minterm, non-fill fast path uses this.
// Scheduling, DMA accounting, busy/zero flags and interrupts stay upstream.
static bool zu_contiguous_zero(uaecptr ptd, struct bltinfo *b, bool descending) {
 if(!ptd || (ptd&1) || b->bltdmod || b->hblitsize<=0 || b->vblitsize<=0)return false;
 const unsigned words=(unsigned)b->hblitsize;
 const unsigned rows=(unsigned)b->vblitsize;
 if(words>chipmem_bank.allocated_size/2/rows)return false;
 const unsigned bytes=words*rows*2;
 if(descending && ptd<=bytes-2)return false; // preserve upstream address-zero sentinel
 if(!descending && ptd>0xffffffffu-(bytes-1))return false;
 const uaecptr first=descending?ptd-(bytes-2):ptd;
 const unsigned offset=first&chipmem_full_mask;
 if(offset>chipmem_bank.allocated_size || bytes>chipmem_bank.allocated_size-offset)return false;
 if(bytes-1>chipmem_full_mask-offset)return false; // never cross an Agnus mirror
 memset(chipmem_bank.baseaddr+offset,0,bytes);
 return true;
}

'''
    source = source.replace(marker, helper + marker)
    for name, direction in [('blitdofast_0', 'false'), ('blitdofast_desc_0', 'true')]:
        start = source.index('void ' + name + ' (')
        brace = source.index('{', start)
        source = source[:brace + 1] + '\nif(zu_contiguous_zero(ptd,b,' + direction + '))return;\n' + source[brace + 1:]
    return source
