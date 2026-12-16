"""Diagnostic only. Skip private Denise pixel packing on already deferred AGA frames."""
from prepare_copper_spans import once


def drawing(text):
    # Never advance the cadence or input clock just to make an early decision.
    marker = 'static bool zu_draw_decided,zu_draw_selected;'
    text = once(text, marker, marker + '\nbool zu_deferred_output;')
    marker = 'zu_draw_selected=zzuae_live_draw_frame();'
    text = once(text, marker, marker + '\n        zu_deferred_output=!zu_draw_selected;')
    return once(text, ' zu_draw_decided=false;', ' zu_draw_decided=false; zu_deferred_output=false;')


def custom(text):
    marker = 'STATIC_INLINE void toscr_1 (int nbits, int fm)\n{'
    return once(text, marker, marker + '''
#ifdef ZZUAE_EARLY_DRAW
  // AGA only. The host has declined this frame. The shifter and outword
  // feed only line_data, which is unobserved if playfield collisions are
  // disabled. Both private buffers are cleared by reset_decisions(). Keep
  // all fetches, data latches, pointer/modulo updates and output geometry.
  extern bool zu_deferred_output;
  if (zu_deferred_output && (currprefs.chipset_mask & CSMASK_AGA) &&
      currprefs.collision_level <= 1) {
      out_nbits += nbits;
      if (out_nbits == 32) {
          ++out_offs;
          out_nbits = 0;
      }
      return;
  }
#endif
''')
