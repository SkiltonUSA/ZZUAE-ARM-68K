"""UAE4ARM Copper and RGB565 rendering transforms. Never coalesce writes in guest-visible state."""


# Shared by the source build and the retained-object development players.
COPPER_SPANS = ('wait', 'dma', 'palette', 'spans', 'neon')


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f'Expected one UAE4ARM site: {old!r}')
    return s.replace(old, new)


def prepare_custom(s, options):
    if 'wait' in options:
        # With BFD set the blitter cannot end this wait. Masking the horizontal
        # comparator can only decrease it. Until hcmp, bus ownership therefore
        # cannot affect the result. Still visit every DMA and sprite slot.
        at = 'int ch_comp = c_hpos;'
        s = once(s, at, at + '''
                if (!currprefs.fast_copper && (cop_state.i2 & 0x8000)
                    && vp == cop_state.vcmp && c_hpos < cop_state.hcmp
                    && !(c_hpos & 1)) {
                    const int stop = zu_min_hpos(until_hpos,
                        zu_min_hpos(cop_state.hcmp - 2, maxhpos - 3));
                    while (c_hpos < stop) {
                        decide_line(c_hpos);
                        decide_fetch(c_hpos);
                        c_hpos += 2;
                    }
                    continue;
                }''')
        s = once(s, 'static void update_copper (int until_hpos)\n{',
                 'static inline int zu_min_hpos(int a, int b) { return a < b ? a : b; }\n'
                 'static void update_copper (int until_hpos)\n{')
    if 'dma' in options:
        # Copper cares only whether a slot is occupied. Preserve the original
        # plane number diagram for BPLxPT writes and CPU reads.
        decl = 'static int *curr_diagram;'
        s = once(s, decl, decl + '''
static uae_u32 zu_busy_slots[3][3][9], zu_busy;''')
        at = 'real_bitplane_number[fm][res][planes] = rplanes;'
        s = once(s, at, at + '''
        uae_u32 busy = 0;
        for (int k = 0; k < 32; ++k)
            if (cycle_diagram_table[fm][res][planes][k]) busy |= 1u << k;
        zu_busy_slots[fm][res][planes] = busy;''')
        at = 'curr_diagram = cycle_diagram_table[fetchmode][bplcon0_res][bplcon0_planes_limit];'
        s = once(s, at, at + '''
  zu_busy = zu_busy_slots[fetchmode][bplcon0_res][bplcon0_planes_limit];''')
        s = once(s, 'STATIC_INLINE int is_bitplane_dma (int hpos)',
                 'template<bool busy_only = false> STATIC_INLINE int is_bitplane_dma (int hpos)')
        s = once(s, 'return curr_diagram[(hpos - cycle_diagram_shift) & fetchstart_mask];',
                 '''const unsigned slot = (hpos - cycle_diagram_shift) & fetchstart_mask;
  if (busy_only) return (zu_busy >> slot) & 1u;
  return curr_diagram[slot];''')
        # Includes -1 as busy. The special end-of-line -1 return above is untouched.
        s = once(s, 'return is_bitplane_dma (hpos);', 'return is_bitplane_dma<true> (hpos);')
    if 'palette' in options:
        # Same COLOR_WRITE path, mask, copper_access flag and write cycle as
        # custom_wput_1. Keep Action Replay's register shadow on its usual path.
        s = once(s, 'v = custom_wput_1 (hpos, addr, value, noget);', '''
#if !defined(ACTION_REPLAY)
    if (addr >= 0x180 && addr < 0x1c0) {
        COLOR_WRITE(hpos, value & 0xfff, (addr & 0x3e) >> 1);
        v = 0;
    } else
#endif
        v = custom_wput_1 (hpos, addr, value, noget);''')
    return s


def prepare_drawing(s, options):
    if 'plain' in options:
        # Many playfield lines occupy the entire viewport. No events means
        # the original loop visits just its sentinel and calls this worker.
        # Leave partial lines and the separate HAM decoding pass alone.
        at = 'do_color_changes (pfield_do_fill_line, pfield_do_linetoscr);'
        if s.count(at) != 2:
            raise ValueError('Expected the main playfield and border sprite paths')
        s = s.replace(at, '''if (dip_for_drawing->first_color_change == dip_for_drawing->last_color_change
            && playfield_start == visible_left_border && playfield_end == visible_right_border
            && playfield_start < playfield_end)
            pfield_do_linetoscr(playfield_start, playfield_end);
        else
            ''' + at, 1)
    if 'spans' in options:
        # Only a pure border worker ignores COLOR01..255. Retain all colour
        # table updates, border blanking and register effects in program order.
        at = '// left border (hblank end to playfield start)'
        s = once(s, at, '''// Merge adjacent pieces of a uniform border before filling it.
    if (worker_pfield == pfield_do_fill_line && nextpos_in_range < endpos
        && i < dip_for_drawing->last_color_change
        && curr_color_changes[i].regno > 0 && curr_color_changes[i].regno < 256)
        nextpos_in_range = lastpos;

        ''' + at)
        at = 'int regno = curr_color_changes[i].regno;'
        s = once(s, at, at + '''
      // Two consecutive writes to one palette entry at the same beam
      // position have no pixels between them. Never cross a mode change,
      // the visible end, a line boundary or the border-control pseudo-write.
      if (regno >= 0 && regno < 256 && lastpos < endpos
          && i + 1 < dip_for_drawing->last_color_change
          && curr_color_changes[i+1].linepos == curr_color_changes[i].linepos
          && curr_color_changes[i+1].regno == regno
          && !(regno == 0 && ((curr_color_changes[i].value |
               curr_color_changes[i+1].value) & COLOR_CHANGE_BRDBLANK)))
          continue;''')
    if 'neon' in options:
        at = 'STATIC_INLINE void fill_line_16 (uae_u8 *buf, int start, int stop)'
        s = once(s, at, '''extern "C" unsigned zu_neon_available(void);
extern "C" void zu_fill32(void *, unsigned, unsigned);
static bool zu_fill_ready;
''' + at)
        s = once(s, 'static void init_drawing_frame (void)\n{',
                 'static void init_drawing_frame (void)\n{\n  zu_fill_ready = zu_neon_available();')
        at = 'for (i = start; i < stop; i += 2) {'
        s = once(s, at, '''if (stop - start >= 64 && zu_fill_ready) {
        unsigned blocks = (stop - start) >> 4;
        zu_fill32(&b[start], col, blocks);
        start += blocks << 4;
    }
    ''' + at)
    return s
