"""Commands at work: Stop, quitting, two at once, whose work dir, a big output. `heimdall` is replaced by a slow stand-in."""
from base import *
import core.ui.child as ch
from core.ui.widgets.output import Output
from core.ui.widgets.chips import Chips
from core.ui.commands import Line, parse
plant()
MARK=SC/'beats'
def fake(argv):
    if argv[:1]==['BIG']: return [sys.executable,'-c',"for i in range(100000): print('row',i,'x'*60)"]
    return [sys.executable,'-u','-c',f"import time\nprint('begun',flush=True)\nfor i in range(80):\n  open({str(MARK)!r},'a').write('.')\n  time.sleep(.1)"]
ch.heimdall=fake
beats=lambda: MARK.stat().st_size if MARK.exists() else 0
async def start(app,p,name,words):
    app.open_command(name,words); await p.pause(); page=app.base(f'#p-{app.page.replace(" ","-")}')
    page.form.run_it('run'); await asyncio.sleep(1.0); await p.pause(); return page
def answers(page): return [c.label for _,cs in page.query_one(Output).query_one('.answers',Chips).groups for c in cs] if hasattr(page.query_one(Output).query_one('.answers',Chips),'groups') else None
async def main():
    app=mk('run')
    async with app.run_test(size=(150,46)) as p:
        await rest(app,p)
        page=await start(app,p,'rank',['Demo/jets/01_single']); o=page.query_one(Output)
        a=o.query_one('.answers'); t=text(app)
        print('1 at work: going',o.going,'| Stop shown',a.display and 'Stop it' in t,'| "at work" shown','at work' in t)
        page.query_one(Output).draw(); await p.pause(); print('  after a redraw: Stop shown','Stop it' in text(app))
        page.open('stats',['Demo/jets/01_single']); await p.pause()
        page.form.run_it('run'); await asyncio.sleep(.6); await p.pause()
        going=[n for n,k in page.kept.items() if k.said.child and k.said.child.going]
        print('2 two at work from one page:',going)
        page.open('report'); await p.pause()
        n0=beats(); await p.press('q'); await p.pause(); await asyncio.sleep(.3)
        print('3 q with both at work, a third in view: asked',type(app.screen).__name__,'| app left',app._exit)
        kids=[k.said.child for k in page.kept.values() if k.said.child]
    await asyncio.sleep(.8); n1=beats(); await asyncio.sleep(.6); n2=beats()
    alive=[k.process.returncode for k in kids]
    print('  the two after the app left: still beating',n2>n1,'return codes',alive)
    for k in kids:
        try: os.killpg(k.process.pid,9)
        except Exception: pass
    app=mk('results')
    async with app.run_test(size=(150,46)) as p:
        await rest(app,p)
        other=SC/'other'; (other/'records').mkdir(parents=True,exist_ok=True); shutil.copy(SC/'work/heimdall.toml',other/'heimdall.toml')
        app.open_command('rank',['Demo/jets/02_pdf'],other); await p.pause(); page=app.base('#p-results')
        page.form.set_line(parse(page.known['rank'],'heimdall u-res rank Demo/jets/01_single')); await p.pause()
        seen=[]; page.query_one(Output).carry_out=lambda line,work,said=None,done=None: seen.append((' '.join(line.argv()),str(work.name)))
        page.form.run_it('run'); await p.pause()
        head=text(app).splitlines()[:3]
        print('4 a Run of this work dir typed after one of another: ran',seen,'| header says',[h[-30:].strip() for h in head][:2],'| "other" on screen','other' in text(app))
    app=mk('results')
    async with app.run_test(size=(150,46)) as p:
        await rest(app,p); o=app.base('#p-results').query_one(Output); page=app.base('#p-results')
        ch.heimdall=lambda a: fake(['BIG'])
        t0=time.time(); o.start(Line(page.known['rank'],['x'])); gap=0; last=time.time()
        await asyncio.sleep(.1)
        while o.said.child.code is None and time.time()-t0<40:
            await asyncio.sleep(.01); now=time.time(); gap=max(gap,now-last); last=now
        print(f'5 100,000 lines: {time.time()-t0:.1f} s, longest freeze {gap:.2f} s, kept {len(o.said.lines)} lines')
        t0=time.time(); o.show(o.said); print(f'  shown again: {time.time()-t0:.2f} s frozen')
asyncio.run(main())
