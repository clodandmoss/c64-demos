// sim6502.c - a small 6502 simulator for testing on the PC, not part of the C64
// program. Compiled as a shared library (build/sim6502.so, not by mk.sh) and
// driven from Python (see.py, t_time.py) through ctypes. It runs legal opcodes
// and counts cycles; badlines and sprite cycle theft are not modelled.

/* Small NMOS 6502 core, legal opcodes, cycle count without page penalties on writes */
#include <stdint.h>
#include <string.h>
// 64 KB of RAM and 4 KB of I/O. at(): $d000-$dfff goes to IO when bits 0-1 of
// the CPU port $01 are set.
uint8_t M[65536], IO[4096];
static inline uint8_t *at(uint16_t a){return (a>>12)==13&&(M[1]&3)?IO+(a&4095):M+a;}
#define MM(a) (*at(a))
// CPU registers, cycle counter CY, BAD = first unknown opcode.
 uint8_t A,X,Y,S=0xff,P=0x24; uint16_t PC; long CY; int BAD;
#define N 0x80
#define V 0x40
#define D 0x08
#define I 0x04
#define Z 0x02
#define C 0x01
static uint8_t nz(uint8_t v){P=(P&~(N|Z))|(v&N)|(v?0:Z);return v;}
// kbd: C64 keyboard matrix: rows selected through $dc00, columns read at $dc01.
uint8_t K[8]; static void kbd(){uint8_t r=255;for(int i=0;i<8;i++)if(!(IO[0xc00]>>i&1))r&=~K[i];IO[0xc01]=r;}
long T0; static uint8_t f(){return M[PC++];}
static uint16_t f2(){uint16_t l=f();return l|f()<<8;}
static void push(uint8_t v){M[0x100+S--]=v;}
static uint8_t pop(){return M[0x100+ ++S];}
static void adc(uint8_t v){int r=A+v+(P&C);P=(P&~(C|V))|(r>255?C:0)|((~(A^v)&(A^r)&0x80)?V:0);A=nz(r);}
static void cmp(uint8_t a,uint8_t v){P=(P&~C)|(a>=v?C:0);nz(a-v);}
// pg: indexed address, +1 cycle on a page crossing for reads.
// br: relative branch, +1 if taken, +1 more if it crosses a page.
static uint16_t pg(uint16_t b,uint8_t i,int w){uint16_t a=b+i;if(!w&&((a^b)&0xff00))CY++;return a;}
static void br(int c){int8_t o=f();if(c){uint16_t n=PC+o;CY+=1+(((n^PC)&0xff00)?1:0);PC=n;}}
static long go(long max);
// run: call a routine as a subroutine and return the cycles it took.
long run(uint16_t pc,long max){ /* call pc as subroutine, return cycles */
 PC=pc;CY=0;BAD=0;uint8_t s0=S;push(0xff);push(0xfe);long r=go(max);S=s0;return r;}
// frame: deliver one IRQ through $fffe (if interrupts are allowed), run the
// handler, then let the main program run for "cyc" cycles.
/* one picture: interrupt through $fffe when allowed, then run on; badlines and sprites are taken off by the caller */
long IRQC; long frame(long cyc){ CY=0;BAD=0; if(!(P&I)){push(PC>>8);push(PC);push(P&~0x10);P|=I;PC=M[0xfffe]|M[0xffff]<<8;uint16_t sp=S;while(S<=sp&&!BAD&&CY<60000)go(CY+1);IRQC=CY;} else IRQC=0; return go(cyc);}
// go: the interpreter loop. It also fakes the raster registers $d011/$d012 and a
// CIA timer from the cycle count. Special opcodes first, then the regular groups
// decoded by the bit fields of the opcode (c = low 2 bits, b = address mode,
// g = operation).
static long go(long max){
 while(CY<max){ if(PC==0xffff)break; {int ln=CY/63%312;IO[0x12]=ln;IO[0x11]=(IO[0x11]&0x7f)|(ln>>8&1)<<7;IO[0xc04]=(uint8_t)(251-CY*7+T0);} uint8_t o=f();int w=0;uint16_t a=0;
  int c=o&3,b=(o>>2)&7,g=o>>5;
  switch(o){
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
  if(c==1){ w=(g==4);
   switch(b){case 0:a=f()+X&0xff;a=M[a]|M[(a+1)&0xff]<<8;CY+=6;break;case 1:a=f();CY+=3;break;case 2:a=PC++;CY+=2;break;case 3:a=f2();CY+=4;break;
    case 4:a=f();a=M[a]|M[(a+1)&0xff]<<8;CY+=5+w;a=pg(a,Y,w);break;case 5:a=(f()+X)&0xff;CY+=4;break;case 6:a=f2();CY+=4+w;a=pg(a,Y,w);break;default:a=f2();CY+=4+w;a=pg(a,X,w);}
   switch(g){case 0:A=nz(A|MM(a));break;case 1:A=nz(A&MM(a));break;case 2:A=nz(A^MM(a));break;case 3:adc(MM(a));break;case 4:MM(a)=A;if(a==0xdc00)kbd();break;case 5:A=nz(MM(a));break;case 6:cmp(A,MM(a));break;default:adc(~MM(a));}
   continue;}
  if(c==2&&(b&1)){ int yy=(g==4||g==5); int st=(g==4),ld=(g==5);
   switch(b){case 1:a=f();CY+=ld||st?3:5;break;case 3:a=f2();CY+=ld||st?4:6;break;case 5:a=(f()+(yy?Y:X))&0xff;CY+=ld||st?4:6;break;default:a=f2();CY+=ld?4:7;a=pg(a,yy?Y:X,!ld);}
   uint8_t v=MM(a);int r;
   switch(g){case 0:P=(P&~C)|(v>>7);MM(a)=nz(v<<1);break;case 1:r=v<<1|(P&C);P=(P&~C)|(v>>7);MM(a)=nz(r);break;case 2:P=(P&~C)|(v&1);MM(a)=nz(v>>1);break;case 3:r=v>>1|(P&C)<<7;P=(P&~C)|(v&1);MM(a)=nz(r);break;
    case 4:MM(a)=X;break;case 5:X=nz(v);break;case 6:MM(a)=nz(v-1);break;default:MM(a)=nz(v+1);}
   continue;}
  if(o==0xa2){X=nz(f());CY+=2;continue;}
  if(c==0){ switch(b){case 0:a=PC++;CY+=2;break;case 1:a=f();CY+=3;break;case 3:a=f2();CY+=4;break;case 5:a=(f()+X)&0xff;CY+=4;break;case 7:a=f2();CY+=4;a=pg(a,X,0);break;default:BAD=o;return -1;}
   switch(g){case 1:P=(P&~(N|V|Z))|(MM(a)&0xc0)|((MM(a)&A)?0:Z);break;case 4:MM(a)=Y;break;case 5:Y=nz(MM(a));break;case 6:cmp(Y,MM(a));break;case 7:cmp(X,MM(a));break;default:BAD=o;return -1;}
   continue;}
  BAD=o;return -1; }
 return CY; }
// until: run with an interrupt every 18200 cycles until PC reaches a given
// address.
/* run with an interrupt every 18200 cycles until the program stands at pc; cycles used, -1 = not reached */
static long left = 18200;
long until(uint16_t pc, long max) { long used = 0; BAD = 0; do { long at = CY = 0; if (left <= 0) { left += 18200; if (!(P & I)) { push(PC >> 8); push(PC); push(P & ~0x10); P |= I; PC = M[0xfffe] | M[0xffff] << 8; uint16_t sp = S; while (S <= sp && !BAD && CY < 60000) go(CY + 1); CY = 0; } } go(1); used += CY; left -= CY; (void)at; if (BAD) return -1; } while (PC != pc && used < max); return PC == pc ? used : -1; }
