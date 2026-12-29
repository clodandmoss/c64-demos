"""Free flight in the simulator: stick moves, fire deletes a byte, space goes back to the story"""
# NOTE: drives the whole program in the simulator with fake joystick and
# keyboard. Needs build/sim6502.so and a built PRG and symbol file.
import sys; sys.argv=['x','build/address-space.prg','build/main.sym','0','0']
exec(open('t_fly.py').read().split("if __name__")[0])
K=(ctypes.c_uint8*8).in_dll(L,'K')
# go(n): n frames with joystick bits and optionally Space held
def go(n,joy=0,space=False):
    for _ in range(n):
        k=M[S['hudi']]+2
        for i in range(k): M[0xdc00]=255&~joy; K[7]=16 if space else 0; L.frame((19656-25*42)//k-30); assert not BAD.value,(hex(BAD.value),hex(PC.value))
st=lambda: 'bar %d x %.2f y %.2f a %d h %d free %d'%(M[S['bar']],M[S['cx']+2]+M[S['cx']+1]/256,M[S['cy']+2]+M[S['cy']+1]/256,M[S['ca']+1],M[S['cz']+1],M[S['free']])
go(300); print('tour    ',st()); go(2,1); print('stick up',st()); go(50,1); print('50 ahead',st()); go(50,8); print('50 right',st()); go(50,1); print('ahead   ',st()); go(30,2); print('back    ',st()); go(20,17); print('rise    ',st()); go(10,18); print('sink    ',st())
go(30); t=M[S['tgt']]|M[S['tgt']+1]<<8; v=M[t]; go(3,16); go(2); print('fire at %04x: %02x -> %02x'%(t,v,M[t]),'tset',M[S['tset']])
b0=M[S['bar']]; go(4,0,True); go(256); print('space   ',st()); go(300); print('later   ',st(),'kp',(M[S['kp']]|M[S['kp']+1]<<8)-S['path'])
