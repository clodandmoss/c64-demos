/* Test: execute the real 6502 unpacker (address of 'unpack' from core.lbl) in the simulator and compare */
/* the unpacked memory with what the assembler produced for that part. */
/* unp ALL.prg UNPACK SEGADDR PART.seg: run the unpacker, compare memory with the part's segments */
#include <stdio.h>
#include <stdlib.h>
#include "../proof/sim6502.c"
/* zero page 49/50 = 'seg' pointer */
int main(int c,char**v){ FILE*f=fopen(v[1],"rb"); int a=fgetc(f); a|=fgetc(f)<<8; fread(M+a,1,65536-a,f); M[1]=0x35; if(c>5) for(int i=0;i<0xf00;i++) M[0x8100+i]=M[0xd100+i]; int sg=strtol(v[3],0,16); M[49]=sg; M[50]=sg>>8;
 long t=run(strtol(v[2],0,16),20000000); printf("unpacked in %.2f s, bad opcode %d\n",t/985248.,BAD);
 f=fopen(v[4],"rb"); int bad=0,n=0; for(;;){ int l=fgetc(f); l|=fgetc(f)<<8; if(l<=0)break; int p=fgetc(f); p|=fgetc(f)<<8; for(int i=0;i<l;i++){int x=fgetc(f); n++; if(M[p+i]!=x&&bad++<8)printf("$%04x is %02x, should be %02x\n",p+i,M[p+i],x);} }
 printf("%d bytes compared, %d wrong\n",n,bad); return bad>0; }
