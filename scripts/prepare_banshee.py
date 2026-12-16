"""Test-only Banshee input on guest vertical sync, independent of display skips."""


def gameplay_platform(text):
    original = ('if(uae_input_mode && (timeframes==900 || timeframes==910))\n'
                '  zzuae_test_button(uae_input_mode,timeframes==900);')
    if text.count(original) != 1:
        raise ValueError('Guest input hook changed')
    scripted = """if(uae_input_mode){
  const unsigned clicks[]={1800,2800};
  const unsigned fires[]={3200,4000,4800};
  for(unsigned f:clicks)if(timeframes==f || timeframes==f+10)zzuae_live_event(4,timeframes==f);
  for(unsigned f:fires)if(timeframes==f || timeframes==f+10)zzuae_live_event(6,4|(timeframes==f?0:128));
  if(timeframes==3400 || timeframes==3450)zzuae_live_event(6,timeframes==3400?0:128);
  if(timeframes==3600 || timeframes==3650)zzuae_live_event(6,timeframes==3600?1:129);
 }"""
    declaration = 'extern "C" void zzuae_live_event(unsigned,int);\n'
    return declaration + text.replace(original, scripted)
