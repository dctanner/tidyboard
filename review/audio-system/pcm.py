#!/usr/bin/env python3
"""Offline RAW conversion, no ALSA or hardware. Not certified protection; consumers can bypass it."""
import math,struct,sys
CAP_DBFS=-25  # 0.316 V peak sensitivity, NOT a physical supply-current limiter
CAP=math.floor(((1<<31)-1)*10**(CAP_DBFS/20))
def play(data):
    """Mono S16_LE/48k -> duplicate S32_LE/48k stereo, with -25 dBFS peak on every sample."""
    return b''.join(struct.pack('<ii',v,v) for (x,) in struct.iter_unpack('<h',data) for v in [round(x*CAP/32768)])
def capture(data):
    """Left-strapped mic: take upper 24 bits of left word; omit inactive and trailing tri-state bits."""
    return b''.join((l>>8).to_bytes(3,'little',signed=True) for l,_ in struct.iter_unpack('<ii',data))
def test():
    # Test extrema, signs, inactive-channel garbage and arbitrary undriven tail bits.
    out=play(struct.pack('<5h',-32768,-1,0,1,32767)); frames=list(struct.iter_unpack('<ii',out))
    assert CAP==120761879 and len(set(struct.iter_unpack('<ii',play(struct.pack('<8h',*([-32768,32767]*4))))))==2
    assert frames[0]==(-CAP,-CAP) and frames[2]==(0,0) and all(l==r and abs(l)<=CAP for l,r in frames)
    mic=b''.join(struct.pack('<ii',(x<<8)|253,0x12345678) for x in [-8388608,-1,0,1,8388607]); vals=capture(mic)
    assert [int.from_bytes(vals[n:n+3],'little',signed=True) for n in range(0,15,3)]==[-8388608,-1,0,1,8388607]
    print('offline PCM extrema/slot/sign/gain tests passed; no sound device opened')
if __name__=='__main__':
    if sys.argv[1:]==['test']: test()
    elif sys.argv[1:] in (['play'],['capture']):
        f,sz=(play,2) if sys.argv[1]=='play' else (capture,8)
        while data:=sys.stdin.buffer.read(8192*sz):
            if len(data)%sz: sys.exit('partial input frame')
            sys.stdout.buffer.write(f(data))
    else: sys.exit('usage: pcm.py test|play|capture; raw 48000 frames/s only')
