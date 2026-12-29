/* Test: run the woven frame loop in the simulator and count cycles per frame. 'want' = 19656 minus the */
/* cycles the VIC steals (the simulator has no VIC, so stolen windows are simply absent). */
/* cyc2 PRG START FRAME N: run from START, print frames that are not 19656 minus stolen cycles, SID writes of some frames */
#include <stdio.h>
#include <stdlib.h>
#include "../proof/sim6502.c"
int main(int n,char**v){ FILE*f=fopen(v[1],"rb"); int a=fgetc(f); a|=fgetc(f)<<8; fread(M+a,1,65536-a,f); M[1]=0x35; uint16_t it=strtol(v[2],0,16); int NF=atoi(v[3]),want=atoi(v[4]);
 /* zero page values as the core would set them: stream pointers, sample page, sky and ripple */
 /* set up as the program does */ M[24]=M[25]=M[27]=M[32]=M[2]=M[28]=M[30]=0; M[3]=M[26]=0x40; M[29]=0x80; M[31]=0x98; int seq=strtol(v[5],0,16);
 for(int k=0;k<10;k++){M[4+2*k]=160; M[5+2*k]=M[seq+64*k];}
 PC=it; long last=0; int fr=0,badf=0; CY=0;
 while(fr<NF&&!BAD){ go(CY+1); if(PC==it){ if(CY-last!=want){badf++; if(badf<5)printf("frame %d: %ld\n",fr,CY-last);} last=CY; fr++;
   if(fr<4||fr%736==0) printf("f%d pos %d bar %d page %02x v2 %02x%02x %02x cut %02x v3 %02x%02x %02x sky %02x rip %02x\n",fr,M[24],M[25],M[3],IO[0x408],IO[0x407],IO[0x40b],IO[0x416],IO[0x40f],IO[0x40e],IO[0x412],M[29],M[31]);} }
 printf("frames %d, wrong length %d, bad opcode %d at %04x\n",fr,badf,BAD,PC); }
