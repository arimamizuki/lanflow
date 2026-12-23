"""Generate Intel BSP's CPUID constants from the Git-blob-hash-checked Board
feature list+schema; never reads host CPUID. Leaves below the announced top
and absent in the fixed Board table are zero per CpuModel's contract."""
from pathlib import Path
import runpy,sys,io,contextlib,struct,json
root=Path(__file__).resolve().parents[1]; d=root/'reference/cpuid-audit-3237c149'
sys.argv=[str(d/'cpuid_board.py'),str(d/'snapshot')]
with contextlib.redirect_stdout(io.StringIO()):old=runpy.run_path(sys.argv[0])
schema,fs=old['schema'],old['features']; assert 'bmi1' in fs
z=[0]*4;tab={(6,0):[4,0,0,0],(7,0):[1,0,0,0],(7,1):z[:],(11,0):[0,1,0x100,0],(11,1):[8,1,0x201,0],(11,2):[0,0,2,0],(13,0):[0x2e7,0,2696,0],(13,1):[0,0,0x1800,0],(13,2):[256,576,0,0],(13,5):[64,1088,0,0],(13,6):[512,1152,0,0],(13,7):[1024,1664,0,0],(13,9):[8,2688,0,0],(13,11):[16,0,1,0],(13,12):[24,0,1,0],(21,0):[1,1,100000000,0],(22,0):[100,0,0,0],(0x80000007,0):[0,0,0,0x100],(0x80000008,0):[0x302e,0,0,0]}
b=b'Lean model of Sapphire Rapids'.ljust(48,b'\0')
for i in range(3):tab[0x80000002+i,0]=list(struct.unpack_from('<IIII',b,16*i))
for feat in fs:
 leaf,sub,r,bit=schema[feat]
 if (leaf,sub) in tab:tab[leaf,sub][['eax','ebx','ecx','edx'].index(r)]|=1<<bit
lf=['fn boardExtraCpuid(s:Cpu,leaf:UInt64)->Cpu {',' let ecx=s.r[1]&0xffffffff var t=s t.r[0]=0 t.r[1]=0 t.r[2]=0 t.r[3]=0']
for (a,b),values in sorted(tab.items()):
 cond=f'leaf=={hex(a)}'+(f' && ecx=={b}' if a in [7,11,13] else '')
 lf.append(' if '+cond+' {'+' '.join(f't.r[{reg}]={hex(v)}' for reg,v in zip([0,3,1,2],values)) )
 if a==7 and b==0:lf.append('  if (s.cr4&0x400000)!=0 {t.r[1]=t.r[1]|16}')
 if a==13 and b in (0,1):lf.append('  t.r[3]=576 // reset XCR0=1, IA32_XSS=0; XSETBV not implemented')
 lf.append('  return t}')
lf.extend([' if leaf<=0x16 || (leaf>=0x80000000 && leaf<=0x80000008) {return t}',' t.r[0]=100 return t // pinned native Intel out-of-range reply is highest basic leaf 0x16 (IA32_MISC_ENABLE[22] remains clear)','}'])
p=root/'model/machine.lf';s=p.read_text().split('// GENERATED BOARD CPUID')[0];s=s.replace('else {return stop(s,2,"unmodeled CPUID leaf="+hex64(leaf)+" subleaf="+hex64(s.r[1]&4294967295))}', 'else {return boardExtraCpuid(s,leaf)}');p.write_text(s+'\n// GENERATED BOARD CPUID\n'+'\n'.join(lf)+'\n')
(root/'logs/r2-cpuid.json').write_text(json.dumps({hex(a)+':'+str(b):[hex(v) for v in values] for (a,b),values in tab.items()},indent=2))

