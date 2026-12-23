"""Run genuine fetch/decode steps in successive processes, with opaque complete
ordinary physical RAM + all representable CPU/board stores restored (no code
special case and no fast-forward). Each process starts from exact model state
and an immutable matching ELF/initial image. No external stdin. Fails closed
on any model, watchguard or snapshot transport error."""
from pathlib import Path
import os,sys,struct,json,subprocess as sp,re,hashlib,time,psutil
R=Path(__file__).resolve().parents[1];L=R/'logs';IM=R/'images'
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(tag,limits,guard=740,keep=False):
 limits=list(limits);assert limits==sorted(set(limits)) and min(limits)>0 and max(limits)<=100000000
 out=L/tag;out.mkdir(exist_ok=True);pc=out/'all-steps.bin';pc.write_bytes(b'');reports=[]
 exe=R/'bin/boot_raw.exe';dig=digest(exe);saved=None
 for j,limit in enumerate(limits):
  base='seg-%03d'%j;end=out/(base+'.snap' if keep else 'rolling-%d.snap'%(j%2));text=out/(base+'.txt');tiny=out/'this-steps.bin'
  assert end!=saved
  env={k:v for k,v in os.environ.items() if not k.startswith('LANFLOW_')}
  env.update(LANFLOW_RAM_BLOB=str(IM/'kernel.raw'),LANFLOW_PC_TRACE=str(tiny),LANFLOW_SNAP_WRITE=str(end),LANFLOW_RAM_SAVE=str(out/'ring.bin'),LANFLOW_RAM_START='0xb2d340',LANFLOW_RAM_SIZE='0x8cb8')
  if saved is not None:env['LANFLOW_SNAP_READ']=str(saved)
  assert digest(exe)==dig
  clock=time.monotonic();peak=0;rr='normal'
  with text.open('wb') as f:p=sp.Popen([str(exe),str(IM/'kernel.map'),'quiet',str(limit)],stdout=f,stderr=sp.STDOUT,env=env)
  proc=psutil.Process(p.pid)
  while p.poll() is None:
   try:
    m=proc.memory_info();peak=max(peak,getattr(m,'peak_pagefile',m.rss))
   except psutil.NoSuchProcess:break
   if peak>guard*2**20 or time.monotonic()-clock>55:rr='memory_or_time_guard';p.kill();break
   time.sleep(.01)
  rc=p.wait();lines=text.read_text().splitlines();last=next((x for x in reversed(lines) if x.startswith('stop=')),'')
  r=dict(segment=j,limit=limit,last=last,rc=rc,process_outcome=rr,sampled_private_peak=peak,wall_s=time.monotonic()-clock);reports.append(r)
  if tiny.exists():
   with pc.open('ab') as f,tiny.open('rb') as t:
    import shutil;shutil.copyfileobj(t,f)
   tiny.unlink()
  if rr!='normal' or rc not in (0,2) or not last: break
  if not last.startswith('stop=4 ') or 'explicit safety step budget' not in last:break
  assert end.exists() and end.stat().st_size>2048
  saved=end
 result=dict(executable_sha256=dig,limits=limits,segments=reports,trace_sha256=digest(pc),end_snapshot_sha256=digest(saved) if saved else None,observed_ram_sha256=digest(out/'ring.bin') if (out/'ring.bin').exists() else None,terminal=reports[-1]['last'])
 (out/'run.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
 if sys.argv[1]=='verify':
  target=int(sys.argv[2]);seg=[int(v) for v in sys.argv[3:]]+[target];a=run('seg-eq-direct',[target],890);b=run('seg-eq-split',seg)
  for k in ['terminal','trace_sha256','end_snapshot_sha256','observed_ram_sha256']:assert a[k]==b[k],(k,a[k],b[k])
  assert a['terminal'].startswith(f'stop=4 retired={target} ')
  print('verified identical terminal, every PC/RSP, observed bytes and whole physical RAM+all state snapshot',target,b['trace_sha256'],b['end_snapshot_sha256'])
 else:
  tag=sys.argv[1];chunk=int(sys.argv[2]);mx=int(sys.argv[3]);r=run(tag,list(range(chunk,mx,chunk))+[mx]);print(r['terminal']);print('segments',len(r['segments']),'max observed',max(v['sampled_private_peak'] for v in r['segments']))

