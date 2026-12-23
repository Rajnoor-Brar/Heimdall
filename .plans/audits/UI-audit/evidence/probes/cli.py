from base import *
import subprocess
plant(20)
def h(*a,**k):
    env=dict(os.environ,COLUMNS='80',NO_COLOR='1'); t=time.time()
    r=subprocess.run([sys.executable,'-X','utf8',str(REPO/'framework/bin/run'),*a],capture_output=True,text=True,env=env,cwd=SC/'work',stdin=subprocess.DEVNULL,timeout=60)
    print(f"\n$ heimdall {' '.join(a)}   [exit {r.returncode}, {time.time()-t:.2f}s]"); o=(r.stdout+r.stderr).splitlines(); print('\n'.join(o[:k.get('n',40)])); print(f'  ({len(o)} lines, widest {max(map(len,o),default=0)})')
h(); h('--help',n=90); h('runs'); h('rnu'); h('run','Demo/jet','--plan'); h('run','Demo/jets/01_single','--plan',n=60); h('show','Demo/jets/01_singel'); h('u-res'); h('plot'); h('runs','--help',n=60); h('version'); h('where')
