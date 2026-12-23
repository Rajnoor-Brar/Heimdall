"""`build --clean`: what the first press, which only says what it would do, really does."""
from base import *
import subprocess
from core.ui.commands import parse as read, first_step
known=cliapp.commands_of(parse.parser()); w=SC/'work'
b=w/'build'; b.mkdir(exist_ok=True); (b/'made_by_hours_of_building').write_text('x'); (b/'plugins').mkdir(exist_ok=True); (b/'plugins/R.so').write_text('x')
say,do=first_step(read(known['build'],'utils build --clean')); before=sorted(str(p.relative_to(b)) for p in b.rglob('*'))
r=subprocess.run([sys.executable,'-X','utf8',str(REPO/'framework/bin/run'),*say.argv()],cwd=w,capture_output=True,text=True,stdin=subprocess.DEVNULL,timeout=60)
print('first press:',' '.join(say.argv()),'exit',r.returncode); print('build/ before',before,'\n       after ',sorted(str(p.relative_to(b)) for p in b.rglob('*')) if b.exists() else 'gone'); print((r.stdout+r.stderr)[:400])
