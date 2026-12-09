"""Generate an original green artwork/repair icon using only the standard library."""
import math
import struct
import zlib
from pathlib import Path

def png(size):
    def chunk(kind, data):
        return struct.pack(">I",len(data)) + kind + data + struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            a,b = (x+.5)*64/size,(y+.5)*64/size
            dx,dy=max(abs(a-32)-19,0),max(abs(b-32)-19,0)
            color = (22,194,94,255) if dx*dx+dy*dy<=11*11 else (0,0,0,0)
            if 14<a<50 and 14<b<50:
                edge = min(a-14,50-a,b-14,50-b)
                mountain = (20<a<44 and 32<b<45 and (b>43-abs(a-29)*.9 or b>39-abs(a-39)*.8))
                sun = (a-24)**2+(b-24)**2<15
                if edge<2.5 or mountain or sun:
                    color=(17,29,23,255)
            row.extend(color)
        rows.append(row)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(rows)))+chunk(b"IEND",b"")

def main():
    sizes=(16,32,48,64,128,256)
    images=[png(n) for n in sizes]
    header=struct.pack("<HHH",0,1,len(images))
    offset=6+16*len(images)
    for n,data in zip(sizes,images):
        header+=struct.pack("<BBBBHHII",n%256,n%256,0,0,1,32,len(data),offset)
        offset+=len(data)
    target=Path(__file__).resolve().parents[1]/"assets/installer.ico"
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(header+b"".join(images))

if __name__=="__main__":
    main()
