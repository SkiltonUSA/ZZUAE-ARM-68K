#include <assert.h>
#include "layout.h"
int main(void){char path[512];
assert(zz_relative(path,sizeof path,"Games/Next/Shared Drive.img")&&!strcmp(path,"Games/Next/Shared Drive.img"));
assert(zz_relative(path,sizeof path,"ZZC64-next.cfg")&&!strcmp(path,"Support/Config/ZZC64-next.cfg"));
assert(zz_relative(path,sizeof path,"Audio.cfg")&&!strcmp(path,"Support/Config/Audio.cfg"));
assert(zz_relative(path,sizeof path,"Players/ZZNext")&&!strcmp(path,"Support/Runtime/Players/ZZNext"));
assert(zz_relative(path,sizeof path,"Last-Run.log")&&!strcmp(path,"Support/Logs/Last-Run.log"));
assert(zz_relative(path,sizeof path,"ROMs/Kick13.rom")&&!strcmp(path,"ROMs/Kick13.rom"));
assert(zz_relative(path,sizeof path,"My-game.bin")&&!strcmp(path,"My-game.bin"));
assert(!zz_relative(path,4,"Audio.cfg"));
return 0;}
