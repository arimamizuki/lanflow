"""Generate property-complete serialization of the single CPU + current board.
Unknown/variable-size future fields fail the generation, rather than vanish.
No x86 semantics flow into C; only generic opaque uint64 slots and byte blocks.
Snapshot bytes are private to this model build; runnable with empty stdin and
nonterminal CPU only. Source and input membership checked by segment controller.
"""
import re,hashlib
def instrument(text):
 data={k:[(n.strip(),t.strip()) for n,t in re.findall(r'(\w+)\s*:\s*([^,}]+)',body)] for k,body in re.findall(r'record\s+(\w+)\s*\{([^}]+)\}',text)}
 fields=[];checks=['s.stopped==0']; code=[]
 def tree(name,typ):
  if typ in data:
   return typ+'{'+','.join(n+':'+tree(name+'.'+n,t) for n,t in data[typ])+'}'
  if typ=='Array<UInt64>' and name=='s.vcs.words':
   checks.append('v9Valid(s.vcs,s.vmx)')
   return '['+','.join(tree(name+'['+str(i)+']','UInt64') for i in range(320))+']'
  if typ=='Array<UInt64>' and name=='s.r':
   checks.append('len(s.r)==16')
   return '['+','.join(tree('s.r['+str(i)+']','UInt64') for i in range(16))+']'
  if typ in ['Bytes','Text']:
   assert name in ['s.board.input','s.why'],(name,typ)
   checks.append('bytes_len(s.board.input)==0' if typ=='Bytes' else 's.why==""')
   return 'bytes_from_text("")' if typ=='Bytes' else '""'
  assert typ in ['UInt64','Int32','Bool'],(name,typ)
  idx=len(fields)+4;fields.append((idx,name,typ));v=f'hb_readslot({idx})'
  if typ=='Bool':
   code.append(f'if {name} {{hb_writeslot({idx},1)}} else {{hb_writeslot({idx},0)}}');return v+'!=0'
  code.append(f'hb_writeslot({idx},{name} as UInt64)');return v if typ=='UInt64' else '('+v+' as Int32)'
 expr=tree('s','Cpu')
 sig=int.from_bytes(hashlib.sha256(repr(fields).encode()).digest()[:8],'big')
 assert len(fields)+4<2048
 load='fn restoreCpu()->Cpu {return '+expr+'}'
 save='fn storeCpu(s:Cpu,ticks:Int32)->Bool { if !('+' && '.join(checks)+'){return false} hb_writeslot(0,'+hex(sig)+') hb_writeslot(1,ticks as UInt64) '+'\n'.join(code)+' return true }'
 decl='extern "C" fn hb_snap(mode:Int32)->Int32\nextern "C" fn hb_readslot(i:Int32)->UInt64\nextern "C" fn hb_writeslot(i:Int32,v:UInt64)->Unit\n'
 text=text.replace('fn main()->Int32',decl+load+'\n'+save+'\nfn main()->Int32')
 text=text.replace('var s=resetCpu() var ticks=0','var s=resetCpu() var ticks=0\n    let resume=hb_snap(0) if resume<0 {print("SNAP_READ_ERROR") return 66} if resume==1 {if hb_readslot(0)!='+hex(sig)+' || hb_readslot(1)>100000000 {print("SNAP_SCHEMA_ERROR") return 66} ticks=hb_readslot(1) as Int32 s=restoreCpu() if !v9Valid(s.vcs,s.vmx) {print("SNAP_VMX_STATE_ERROR") return 66}}')
 text=text.replace('if s.stopped==0 {s.stopped=4','if s.stopped==0 {if !storeCpu(s,ticks) || hb_snap(1)<0 {print("SNAP_WRITE_ERROR") return 67} s.stopped=4')
 return text

