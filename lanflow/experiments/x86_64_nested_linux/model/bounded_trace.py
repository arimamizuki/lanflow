from pathlib import Path
import os,sys,time,subprocess as sp,psutil,json
R=Path(__file__).resolve().parents[1]
tag=sys.argv[1];memcap=int(sys.argv[2]) if len(sys.argv)>2 else 1024
secs=int(sys.argv[3]) if len(sys.argv)>3 else 100
with (R/f'logs/{tag}.txt').open('wb') as out:
    raw=os.environ.get('LANFLOW_RAW_MODE')=='1'; env=dict(os.environ,LANFLOW_RAM_BLOB=str(R/'images/kernel.raw'))
    clock=time.monotonic();p=sp.Popen([str(R/('bin/boot_raw.exe' if raw else 'bin/boot.exe')),str(R/('images/kernel.map' if raw else 'images/kernel.hex')),*(sys.argv[4:])],env=env,stdout=out,stderr=sp.STDOUT)
    proc=psutil.Process(p.pid);peak=0;stop='program_exit'
    while p.poll() is None:
        try:
            mem=proc.memory_info();peak=max(peak,getattr(mem,'peak_pagefile',getattr(mem,'private',mem.rss)))
        except psutil.NoSuchProcess:break
        if peak>memcap*(1<<20) or time.monotonic()-clock>secs:
            stop='private_memory_guard' if peak>memcap*(1<<20) else 'elapsed_time_guard';p.kill();break
        time.sleep(.045)
    status=p.wait()
record=dict(pid=p.pid,reason=stop,status=status,elapsed_s=time.monotonic()-clock,peak_private=peak,cap_MiB=memcap,time_limit_s=secs)
(R/f'logs/{tag}-process.json').write_text(json.dumps(record,indent=2));print(record)
lines=(R/f'logs/{tag}.txt').read_text(errors='replace').splitlines()
print('\n'.join(lines[-2:]))

