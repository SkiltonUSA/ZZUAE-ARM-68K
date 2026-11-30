/* GPL-3.0-or-later. Editable 64-pixel media artwork, drawn on an integer grid. */
#ifndef ZZ_FOLDER_ART_H
#define ZZ_FOLDER_ART_H
#include <string.h>
static unsigned char zz_icon_pixels[64*64];
static const unsigned char zz_icon_palette[][3]={
 {0,0,0},{31,31,31},{85,85,85},{136,136,136},{184,184,184},
 {232,232,224},{255,255,255},{79,11,11},{166,22,22},{222,39,39},
 {17,39,67},{35,82,132},{76,143,203},{230,185,73},{66,121,64},{113,180,95}
};
static void zz_icon_box(int x,int y,int w,int h,unsigned c){
 for(int row=y;row<y+h;row++)for(int col=x;col<x+w;col++)
  if(row>=0&&row<64&&col>=0&&col<64)zz_icon_pixels[row*64+col]=c;
}
static void zz_icon_bevel(int x,int y,int w,int h,unsigned face){
 zz_icon_box(x,y,w,h,1);zz_icon_box(x+1,y+1,w-2,h-2,5);
 zz_icon_box(x+2,y+2,w-3,h-3,2);zz_icon_box(x+2,y+2,w-4,h-4,face);
}
/* Three-column capitals keep even the longest product name legible at 64px. */
static unsigned zz_icon_glyph(char c){
 static const unsigned short letters[]={
  0x2bed,0x6bae,0x3923,0x6b6e,0x79a7,0x79a4,0x396b,0x5bed,0x7497,
  0x126a,0x5bad,0x4927,0x5fed,0x5f6d,0x2b6a,0x6ba4,0x2b7b,0x6bad,
  0x388e,0x7492,0x5b6f,0x5b6a,0x5bfd,0x5aad,0x5a92,0x72a7
 };
 if(c>='A'&&c<='Z')return letters[c-'A'];
 if(c=='8')return 0x2aaa;if(c=='-')return 0x01c0;return 0;
}
static void zz_icon_text(const char*s,int y,int scale,unsigned pen){
 int x=(64-((int)strlen(s)*4-1)*scale)/2;
 for(;*s;s++,x+=4*scale){unsigned bits=zz_icon_glyph(*s);
  for(int row=0;row<5;row++)for(int col=0;col<3;col++)
   if(bits&(1u<<(14-row*3-col)))zz_icon_box(x+col*scale,y+row*scale,scale,scale,pen);
 }
}
static void zz_icon_art(const char*brand,const char*role){
 memset(zz_icon_pixels,0,sizeof zz_icon_pixels);
 if(!strcmp(role,"ROMS")){
  zz_icon_bevel(6,3,52,58,4);zz_icon_box(10,8,44,31,7);
  zz_icon_box(10,8,44,2,9);zz_icon_box(10,10,2,29,8);zz_icon_box(52,10,2,29,8);
  zz_icon_text(brand,13,1,6);zz_icon_text(role,23,2,9);
  for(int y=45;y<=53;y+=4){zz_icon_box(13,y,38,1,2);zz_icon_box(13,y+1,38,1,5);}
 }else if(!strcmp(role,"DISK")||!strcmp(role,"DRIVE")){
  zz_icon_bevel(7,3,50,58,11);zz_icon_box(15,4,31,17,4);
  zz_icon_box(35,6,7,12,1);zz_icon_box(12,25,40,30,5);
  zz_icon_text(brand,29,1,1);zz_icon_text(role,39,2,11);
  zz_icon_box(11,57,5,2,1);zz_icon_box(48,57,5,2,1);
 }else{
  zz_icon_bevel(5,10,25,10,13);zz_icon_bevel(5,17,54,44,13);
  zz_icon_box(9,22,46,22,10);zz_icon_text(brand,25,1,5);zz_icon_text(role,33,1,6);
  if(!strcmp(role,"SHARE")){
   zz_icon_box(15,48,27,2,11);zz_icon_box(40,46,2,6,11);zz_icon_box(42,47,2,4,11);zz_icon_box(44,48,2,2,11);
   zz_icon_box(22,55,27,2,11);zz_icon_box(20,53,2,6,11);zz_icon_box(18,54,2,4,11);zz_icon_box(16,55,2,2,11);
  }else if(!strcmp(role,"MUSIC")){
   zz_icon_box(28,47,3,9,1);zz_icon_box(31,47,10,2,1);zz_icon_box(38,48,3,8,1);
   zz_icon_box(24,54,7,4,1);zz_icon_box(34,54,7,4,1);
  }else if(!strcmp(role,"SNAP")||!strcmp(role,"ART")){
   zz_icon_box(23,47,18,11,1);zz_icon_box(25,49,14,7,5);zz_icon_box(27,51,4,5,14);zz_icon_box(31,53,5,3,15);zz_icon_box(35,50,2,2,13);
  }else{
   zz_icon_box(22,48,20,10,2);zz_icon_box(25,50,2,6,5);zz_icon_box(23,52,6,2,5);zz_icon_box(35,51,3,3,9);
  }
 }
}
#endif
