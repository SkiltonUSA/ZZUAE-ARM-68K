"""Bounded late-game timing probes. Only used by --combat-profile builds."""
from prepare_copper_spans import once

SCOPES = r'''
extern "C" volatile uint8_t *uae_shared;
#ifdef ZZUAE_PROFILE
#error Combat scopes require exclusive use of the diagnostic stage block
#endif
extern uae_u32 timeframes;
extern uint64_t combat_ticks[8];
extern uint32_t combat_calls[8], combat_aux[8];
static inline uint32_t combat_now() {
    asm volatile("" ::: "memory");
    uint32_t t=*(volatile uint32_t*)0xf8f00200u;
    asm volatile("" ::: "memory");
    return t;
}
static inline bool combat_choose(uint32_t &r, unsigned mask) {
    if(timeframes<4000)return false;
    r^=r<<13; r^=r>>17; r^=r<<5;
    return (r&mask)==0;
}
static inline void combat_end(unsigned stage, uint32_t start, uint32_t end) {
    combat_ticks[stage]+=(uint32_t)(end-start);
    ++combat_calls[stage];
}
struct CombatScope {
    unsigned id;
    bool enabled;
    uint32_t start;
    CombatScope(unsigned i,bool on):id(i),enabled(on),start(on?combat_now():0){}
    ~CombatScope(){if(enabled)combat_end(id,start,combat_now());}
};
'''

COUNTERS = r'''
uint64_t combat_ticks[8];
uint32_t combat_calls[8], combat_aux[8];
static uint32_t combat_last;
static uint64_t combat_elapsed;
static void combat_frame() {
    if(timeframes<4000)return;
    uint32_t now=combat_now();
    if(timeframes>4000)combat_elapsed+=(uint32_t)(now-combat_last);
    combat_last=now;
    if(timeframes!=6000)return;
    combat_aux[0]=combat_elapsed>>32;
    combat_aux[1]=(uint32_t)combat_elapsed;
    for(unsigned i=0;i<8;i++){
        volatile uint8_t *p=uae_shared+0x482900u+i*16;
        uint32_t words[4]={(uint32_t)(combat_ticks[i]>>32),(uint32_t)combat_ticks[i],combat_calls[i],combat_aux[i]};
        for(unsigned j=0;j<4;j++){
            uint32_t v=words[j];
            *p++=v>>24; *p++=v>>16; *p++=v>>8; *p++=v;
        }
    }
}
'''


def custom(text):
    marker = 'uae_u32 timeframes = 0;'
    text = once(text, marker, marker + '\n' + SCOPES + COUNTERS)
    text = once(text, '  timeframes++;', '  timeframes++; combat_frame();')
    for index, signature in enumerate(('static void hsync_handler (void)',
                                       'STATIC_INLINE void update_fetch (int until, int fm)',
                                       'static void update_copper (int until_hpos)'), 3):
        marker = signature + '\n{'
        text = once(text, marker, marker + f'''
    static uint32_t seed={index}1237;
    CombatScope probe({index},combat_choose(seed,63));''')
    # Count the modes and idle slots in the scalar loop only. Bulk fetch
    # bypasses this loop and must never be included as an additional saving.
    marker = 'without doing anything.  */\n\t\tint cycle_start = fetch_cycle & fetchstart_mask;'
    text = once(text, marker, marker + '''
        if(timeframes>=4000){
            ++combat_aux[2+fm];
            if(cycle_start>=fm_maxplane)++combat_aux[5+fm];
        }''')
    return text


def cpu(text):
    marker = 'extern "C" void zzuae_run_accelerated('
    text = once(text, marker, SCOPES + '\n' + marker)
    marker = '   if(!translate) {\n    regs.instruction_pc=m68k_getpc();regs.opcode=get_diword(0);'
    text = once(text, marker, '''   static uint32_t combat_rng=48271;
   bool timed=combat_choose(combat_rng,127);
   uint32_t stamp=timed?combat_now():0;
''' + marker)
    marker = '    do_cycles(cpu_cycles);\n    ZJ_MARK(ZJ_INTERPRETER);'
    text = once(text, marker, '''    if(timed){uint32_t t=combat_now();combat_end(0,stamp,t);stamp=t;}
    do_cycles(cpu_cycles);
    if(timed){uint32_t t=combat_now();combat_end(1,stamp,t);stamp=t;}
    ZJ_MARK(ZJ_INTERPRETER);''')
    return once(text, '   ZJ_MARK(ZJ_EVENTS);',
                '   if(timed)combat_end(2,stamp,combat_now());\n   ZJ_MARK(ZJ_EVENTS);')


def drawing(text):
    marker = 'STATIC_INLINE void do_flush_screen ()\n{'
    text = once(text, marker, SCOPES + '\n' + marker + '\n  CombatScope present(7,timeframes>=4000);')
    return once(text, ' ZU_PROFILE(0);\n\tint i;\n\tstruct vidbuffer *vb',
                ' CombatScope draw(6,timeframes>=4000);\n\tint i;\n\tstruct vidbuffer *vb')


def host(text):
    start = text.index('    syncio->pull(shared+0x482900u,96,NULL);')
    end = text.index('    syncio->pull(shared+ZJ_PROFILE_BASE', start)
    return text[:start] + r'''    syncio->pull(shared+0x482900u,128,NULL);
    for(unsigned i=0;i<8;i++){
        volatile uint8_t *p=shared+0x482900u+i*16;
        printf("COMBAT stage=%u hi=%u lo=%u calls=%u aux=%u\n",i,ad_get(p,0),ad_get(p,4),ad_get(p,8),ad_get(p,12));
    }
''' + text[end:]
