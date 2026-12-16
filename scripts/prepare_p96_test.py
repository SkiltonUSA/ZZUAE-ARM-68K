"""Isolate guest-timed input and host blit timers from normal players."""
from prepare_banshee import gameplay_platform


def instrument_host(text):
    replacements = [
        ('static void live_paint(void) {',
         'static ULONG draw_submit,draw_wait,draw_other,draw_count;\n'
         'static void live_paint(void) {\n    ULONG st=us(),b,w;'),
        ('WaitBlit();live_border();',
         'b=us();WaitBlit();w=us();live_border();draw_submit+=b-st;'
         'draw_wait+=w-b;draw_other+=us()-w;draw_count++;'),
        ('live_frames++;live_ready=1;',
         'live_frames++;live_ready=1;\n'
         '        if(live_frames%500==0){printf("BLIT n=%u submit=%u wait=%u other=%u total=%u\\n",'
         'draw_count,draw_submit,draw_wait,draw_other,live_draw_us);}')
    ]
    for anchor, replacement in replacements:
        if text.count(anchor) != 1:
            raise ValueError('P96 host changed at ' + anchor)
        text = text.replace(anchor, replacement)
    return text


def prepare(src, out, objects, flags, burst, run, sha):
    """Reproduce both retained objects before changing input or stores."""
    common = ['arm-none-eabi-g++', '-I' + str(src), *flags,
              '-DZZUAE_SILENT_CADENCE', '-DZZUAE_DISK_SWAP', '-DZZUAE_PCMCIA']
    inputs = {}
    for name, source in [('model-platform.o', 'machine_platform.cpp'), ('live.o', 'live_arm.cpp')]:
        index, = [i for i, obj in enumerate(objects) if obj.name == name]
        target = out / name
        run([*common, '-c', src / source, '-o', target])
        if sha(target) != sha(objects[index]):
            raise ValueError('Retained object no longer reproduces: ' + name)
        if name == 'model-platform.o':
            script = out / 'gameplay-platform.cpp'
            script.write_text(gameplay_platform((src / source).read_text()))
            inputs[script.name] = sha(script)
            run([*common, '-c', script, '-o', target])
        elif burst:
            run([*common, '-DZZUAE_NEON_P96_STORE', '-c', src / source, '-o', target])
        objects[index] = target
        inputs[source] = sha(src / source)
    host = out / 'live_host.h'
    host.write_text(instrument_host((src / host.name).read_text()))
    inputs[host.name] = sha(host)
    return inputs
