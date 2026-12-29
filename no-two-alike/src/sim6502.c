// sim6502.c : a small 6502 (legal opcodes only) for testing code on the PC.
// M = 64 KB, K = keyboard matrix. run(addr) calls a routine and returns the
// cycles; frame(n) takes one IRQ through $fffe and then runs n cycles. No VIC,
// no SID, no CIA: tests fake what they need by writing M. Writes by read-
// modify-write and indexed stores ignore page crossing penalties.
/* Small NMOS 6502 core, legal opcodes, cycle count without page penalties on writes */
#include <stdint.h>
#include <string.h>
uint8_t M[65536]; uint8_t A,X,Y,S=0xff,P=0x24; uint16_t PC; long CY; int BAD;  /* registers, P flags, cycle counter, BAD = first unknown opcode */
#define N 0x80
#define V 0x40
#define D 0x08
#define I 0x04
#define Z 0x02
#define C 0x01
static uint8_t nz(uint8_t v){P=(P&~(N|Z))|(v&N)|(v?0:Z);return v;}  /* set N and Z */
uint8_t K[8]; static void kbd(){uint8_t r=255;for(int i=0;i<8;i++)if(!(M[0xdc00]>>i&1))r&=~K[i];M[0xdc01]=r;}  /* keyboard: a write to $dc00 updates $dc01 from K */
static uint8_t f(){return M[PC++];}
static uint16_t f2(){uint16_t l=f();return l|f()<<8;}
static void push(uint8_t v){M[0x100+S--]=v;}
static uint8_t pop(){return M[0x100+ ++S];}
static void adc(uint8_t v){int r=A+v+(P&C);P=(P&~(C|V))|(r>255?C:0)|((~(A^v)&(A^r)&0x80)?V:0);A=nz(r);}
static void cmp(uint8_t a,uint8_t v){P=(P&~C)|(a>=v?C:0);nz(a-v);}
static uint16_t pg(uint16_t b,uint8_t i,int w){uint16_t a=b+i;if(!w&&((a^b)&0xff00))CY++;return a;}  /* indexed address, +1 cycle on page crossing for reads */
static void br(int c){int8_t o=f();if(c){uint16_t n=PC+o;CY+=1+(((n^PC)&0xff00)?1:0);PC=n;}}  /* branch: +1 if taken, +1 more across a page */
static long go(long max);
long run(uint16_t pc,long max){ /* call pc as subroutine, return cycles */
 PC=pc;CY=0;BAD=0;uint8_t s0=S;push(0xff);push(0xfe);long r=go(max);S=s0;return r;}  /* fake return address $ffff ends the run */
/* one picture: interrupt through $fffe when allowed, then run on; badlines and sprites are taken off by the caller */
long IRQC; long frame(long cyc){ CY=0;BAD=0; if(!(P&I)){push(PC>>8);push(PC);push(P&~0x10);P|=I;PC=M[0xfffe]|M[0xffff]<<8;uint16_t sp=S;while(S<=sp&&!BAD&&CY<60000)go(CY+1);IRQC=CY;} else IRQC=0; return go(cyc);}  /* IRQC = cycles spent in the interrupt handler */
static long go(long max){
 while(CY<max){ if(PC==0xffff)break; uint8_t o=f();int w=0;uint16_t a=0;  /* go(max): fetch/execute until the cycle budget or PC = $ffff */
  int c=o&3,b=(o>>2)&7,g=o>>5;
  switch(o){  /* single opcodes first: jumps, stack, branches, flags, transfers, shifts */
   case 0x20:a=f2();push((PC-1)>>8);push(PC-1);PC=a;CY+=6;continue;
   case 0x60:PC=pop();PC|=pop()<<8;PC++;CY+=6;continue;
   case 0x4c:PC=f2();CY+=3;continue; case 0x6c:a=f2();PC=M[a]|M[(a&0xff00)|((a+1)&0xff)]<<8;CY+=5;continue;
   case 0x48:push(A);CY+=3;continue; case 0x68:A=nz(pop());CY+=4;continue; case 0x08:push(P|0x30);CY+=3;continue; case 0x28:P=pop();CY+=4;continue;
   case 0x40:P=pop();PC=pop();PC|=pop()<<8;CY+=6;continue;
   case 0x10:CY+=2;br(!(P&N));continue; case 0x30:CY+=2;br(P&N);continue; case 0x50:CY+=2;br(!(P&V));continue; case 0x70:CY+=2;br(P&V);continue;
   case 0x90:CY+=2;br(!(P&C));continue; case 0xb0:CY+=2;br(P&C);continue; case 0xd0:CY+=2;br(!(P&Z));continue; case 0xf0:CY+=2;br(P&Z);continue;
   case 0x18:P&=~C;CY+=2;continue; case 0x38:P|=C;CY+=2;continue; case 0x58:P&=~I;CY+=2;continue; case 0x78:P|=I;CY+=2;continue; case 0xb8:P&=~V;CY+=2;continue; case 0xd8:P&=~D;CY+=2;continue; case 0xf8:P|=D;CY+=2;continue;
   case 0xaa:X=nz(A);CY+=2;continue; case 0x8a:A=nz(X);CY+=2;continue; case 0xa8:Y=nz(A);CY+=2;continue; case 0x98:A=nz(Y);CY+=2;continue; case 0xba:X=nz(S);CY+=2;continue; case 0x9a:S=X;CY+=2;continue;
   case 0xe8:nz(++X);CY+=2;continue; case 0xca:nz(--X);CY+=2;continue; case 0xc8:nz(++Y);CY+=2;continue; case 0x88:nz(--Y);CY+=2;continue; case 0xea:CY+=2;continue;
   case 0x0a:P=(P&~C)|(A>>7);A=nz(A<<1);CY+=2;continue; case 0x4a:P=(P&~C)|(A&1);A=nz(A>>1);CY+=2;continue;
   case 0x2a:{int r=A<<1|(P&C);P=(P&~C)|(A>>7);A=nz(r);CY+=2;continue;} case 0x6a:{int r=A>>1|(P&C)<<7;P=(P&~C)|(A&1);A=nz(r);CY+=2;continue;}
  }
  if(c==1){ w=(g==4);  /* group "01": ORA AND EOR ADC STA LDA CMP SBC, all addressing modes */
   switch(b){case 0:a=f()+X&0xff;a=M[a]|M[(a+1)&0xff]<<8;CY+=6;break;case 1:a=f();CY+=3;break;case 2:a=PC++;CY+=2;break;case 3:a=f2();CY+=4;break;
    case 4:a=f();a=M[a]|M[(a+1)&0xff]<<8;CY+=5+w;a=pg(a,Y,w);break;case 5:a=(f()+X)&0xff;CY+=4;break;case 6:a=f2();CY+=4+w;a=pg(a,Y,w);break;default:a=f2();CY+=4+w;a=pg(a,X,w);}
   switch(g){case 0:A=nz(A|M[a]);break;case 1:A=nz(A&M[a]);break;case 2:A=nz(A^M[a]);break;case 3:adc(M[a]);break;case 4:M[a]=A;if(a==0xdc00)kbd();break;case 5:A=nz(M[a]);break;case 6:cmp(A,M[a]);break;default:adc(~M[a]);}
   continue;}
  if(c==2&&(b&1)){ int yy=(g==4||g==5); int st=(g==4),ld=(g==5);  /* group "10": shifts, LDX/STX, INC/DEC on memory */
   switch(b){case 1:a=f();CY+=ld||st?3:5;break;case 3:a=f2();CY+=ld||st?4:6;break;case 5:a=(f()+(yy?Y:X))&0xff;CY+=ld||st?4:6;break;default:a=f2();CY+=ld?4:7;a=pg(a,yy?Y:X,!ld);}
   uint8_t v=M[a];int r;
   switch(g){case 0:P=(P&~C)|(v>>7);M[a]=nz(v<<1);break;case 1:r=v<<1|(P&C);P=(P&~C)|(v>>7);M[a]=nz(r);break;case 2:P=(P&~C)|(v&1);M[a]=nz(v>>1);break;case 3:r=v>>1|(P&C)<<7;P=(P&~C)|(v&1);M[a]=nz(r);break;
    case 4:M[a]=X;break;case 5:X=nz(v);break;case 6:M[a]=nz(v-1);break;default:M[a]=nz(v+1);}
   continue;}
  if(o==0xa2){X=nz(f());CY+=2;continue;}
  if(c==0){ switch(b){case 0:a=PC++;CY+=2;break;case 1:a=f();CY+=3;break;case 3:a=f2();CY+=4;break;case 5:a=(f()+X)&0xff;CY+=4;break;case 7:a=f2();CY+=4;a=pg(a,X,0);break;default:BAD=o;return -1;}  /* group "00": BIT STY LDY CPY CPX */
   switch(g){case 1:P=(P&~(N|V|Z))|(M[a]&0xc0)|((M[a]&A)?0:Z);break;case 4:M[a]=Y;break;case 5:Y=nz(M[a]);break;case 6:cmp(Y,M[a]);break;case 7:cmp(X,M[a]);break;default:BAD=o;return -1;}
   continue;}
  BAD=o;return -1; }
 return CY; }
