"""Package *data only*: upstream reset ROM, sparse board memory and optional real
Linux ELF. No instruction decoding, MMU translation, execution or transcript here.
Reads original Rattle Image.lean, verifying its Git object identity."""
import re,json,struct,hashlib,argparse
from pathlib import Path
R=Path(__file__).resolve().parents[1];D=R/'reference'
def rom():
    src=(D/'Image.lean').read_bytes();h=hashlib.sha1(b'blob '+str(len(src)).encode()+b'\0'+src).hexdigest()
    assert h==json.loads((D/'manifest.json').read_text())['Image.lean']['sha']
    s=src.decode().split('def firmware : List Byte :=',1)[1].split('def rom',1)[0]
    s=re.sub(r'--[^\n]*','',s)
    code=bytes(int(x.strip(),0) for x in s.split('[',1)[1].split(']',1)[0].split(',') if x.strip())
    pad=re.search(r'\.rightpad\s+(0x[0-9A-Fa-f]+)\s+0\s*\+\+\s*\[(.*?)\]',s);assert pad
    return code.ljust(int(pad[1],0),b'\0')+bytes(int(x.strip(),0) for x in pad[2].split(','))
def put(parts,a,*items):
    parts.append((a,b''.join(int(x).to_bytes(n,'little') for n,x in items)))
def elf(path):
    b=path.read_bytes();assert b[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<H',b,18)[0]==62
    entry,ph=struct.unpack_from('<QQ',b,24);psz,num=struct.unpack_from('<HH',b,54);parts=[];past=0
    for i in range(num):
        typ,flags,off,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,ph+i*psz)
        if typ==1:
            assert fs<=ms and off+fs<=len(b);parts.append((pa,b[off:off+fs]));past=max(past,pa+ms)
    return entry,parts,past
def packed(pieces):
    # Sorted not required; matching searches from last entry like loader overwrites.
    return ''.join(f'{a:016x}{len(b):08x}'+b.hex()+'\n' for a,b in pieces if b)
def table():
    def chk(s,p):s[p]=(-sum(s))&255;return s
    entries=struct.pack('<BBBB16x',0,0,0x14,3)+(0x303).to_bytes(6,'little')+b'\xff\x00'
    return chk(bytearray(b'_MP_'+struct.pack('<I',0x9fc10)+b'\x01\x04'+bytes(6)),10)+chk(bytearray(b'PCMP'+struct.pack('<HBB',44+len(entries),4,0)+b'x86-run x86-model   '+bytes(6)+struct.pack('<HII',2,0xfee00000,0)+entries),7)
def image(out,kernel=None,initrd=None,fixture=b'\xf4',gib_base=0,missing=False,rompatch=None):
    entry=0x100000;parts=[(entry,fixture)];past=entry+len(fixture)
    if kernel:entry,parts,past=elf(kernel)
    mem=64<<20; init=initrd.read_bytes() if initrd else b''
    at=(mem-len(init))&~4095
    assert past<=at and all(2**20<=p<=at-len(b) for p,b in parts)
    cmd=b'console=ttyS0 noapic reboot=t panic=-1 loglevel=6 retain_initrd thp_anon=2M:always kvm_intel.nested=0 kvm_amd.nested=0'
    parts+=[(at,init),(0x20000,cmd),(0x9fc00,table())]
    put(parts,0x413,(2,0x9fc00//1024));put(parts,0x500,(2,31),(6,0x500),(8,entry))
    put(parts,0x510,(8,0xAF9B000000FFFF),(8,0xCF93000000FFFF))
    put(parts,0x9000,(8,0 if missing else 0xa003));put(parts,0xa000,*[(8,(i<<30)|0x83|(gib_base if i==0 else 0)) for i in range(4)])
    put(parts,0x71f1,(13,0),(4,0xaa55),(4,int.from_bytes(b'HdrS','little')),(2,0x20f))
    put(parts,0x7210,(1,0xff));put(parts,0x7218,(4,at),(4,len(init)));put(parts,0x7228,(4,0x20000))
    put(parts,0x71e8,(1,2));put(parts,0x72d0,(8,0),(8,0x9fc00),(4,1),(8,1<<20),(8,mem-(1<<20)),(4,1))
    fw=rom();parts.append((0xffffff80,fw));parts+=[] if not rompatch else [rompatch]
    out.write_text(packed(parts),encoding='ascii',newline='\n')
    return dict(rom_sha256=hashlib.sha256(fw).hexdigest(),elf_sha256=hashlib.sha256(kernel.read_bytes()).hexdigest() if kernel else None,kernel_entry=hex(entry),board_mb=64,initrd=bool(initrd),sha256=hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--kernel',type=Path);p.add_argument('--initrd',type=Path);a=p.parse_args()
    print(json.dumps(image(a.out,a.kernel,a.initrd),indent=2))
