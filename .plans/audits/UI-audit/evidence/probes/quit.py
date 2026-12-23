"""A real app process left with `q` while a command whose output is out of view is at work: what becomes of the command."""
from base import *
import subprocess
if len(sys.argv)<2:
    plant()
    for mode in ('hidden','shown'):
        beat=SC/f'beats_{mode}'; beat.unlink(missing_ok=True)
        r=subprocess.run([sys.executable,'quit.py',mode],capture_output=True,text=True,timeout=40); print(mode,'exit',r.returncode,(r.stderr or r.stdout)[-300:].strip())
        a=beat.stat().st_size; time.sleep(1); b=beat.stat().st_size; print('  command goes on after the app is gone:',b>a,a,b)
else:
    import core.ui.child as ch
    beat=SC/f'beats_{sys.argv[1]}'
    ch.heimdall=lambda a:[sys.executable,'-u','-c',f"import time\nfor i in range(60):\n  open({str(beat)!r},'a').write('.')\n  time.sleep(.1)"]
    async def pilot(p):
        app=p.app; await p.pause(1); app.open_command('rank',['Demo/jets/01_single']); await p.pause(.3); page=app.base('#p-results'); page.form.run_it('run'); await p.pause(1)
        if sys.argv[1]=='hidden': page.open('stats'); await p.pause(.3)
        await p.press('q'); await p.pause(.3)
        if type(app.screen).__name__=='AskScreen': print('asked'); await p.press('enter'); await p.pause(.3)
    mk('run').run(headless=True,auto_pilot=pilot)
