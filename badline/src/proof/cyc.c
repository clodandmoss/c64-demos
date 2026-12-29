/* Measures the loop in the simulator: cycles per frame and distance between sample writes. */
/* cyc PRG ITADDR: cycles of each frame of the loop, and the gaps between the writes of $01 to a control register */
#include <stdio.h>
#include <stdlib.h>
#include "sim6502.c"
int main(int n,char**v){ FILE*f=fopen(v[1],"rb"); int a=fgetc(f); a|=fgetc(f)<<8; fread(M+a,1,65536-a,f); M[1]=0x35;
 uint16_t it=strtol(v[2],0,16); PC=it; X=0; long last=0,gmin=1<<30,gmax=0,lw[2]={-1,-1}; int fr=0;
 while(fr<30){ uint8_t o4=IO[0x404],ob=IO[0x40b]; IO[0x404]|=2; IO[0x40b]|=2; go(CY+1); 
  for(int k=0;k<2;k++){int r=k?0x40b:0x404; if(IO[r]==1){ if(lw[k]>=0){long g=CY-lw[k]; if(g<gmin)gmin=g; if(g>gmax)gmax=g;} lw[k]=CY; } }
  (void)o4;(void)ob;
  if(PC==it&&X==0){ if(fr<3||CY-last!=19656) printf("frame %d: %ld cycles, page %02x\n",fr,CY-last,M[it+2]); last=CY; fr++; } }
 printf("gap between samples of one voice: %ld to %ld cycles, bad opcode %d\n",gmin,gmax,BAD); }
