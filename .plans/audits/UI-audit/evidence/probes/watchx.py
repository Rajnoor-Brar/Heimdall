"""Watch: late log records, another attempt, a Run whose files go, long lines, many Runs, methods in a low window."""
from base import *
from core.logging.stream import Stream
from core.ui.widgets.rows import Rows
from core.ui.widgets.picker import Picker
rec=plant()
import core.logging.catalogue as cat
def write(path,rows,staff):
    s=Stream(path,staff=staff,level=5,flush_every=.01)
    for r in rows: s.log(cat.CRITICALITY.index('warning'),'tool.line',tool='x',line=r)
    s.close()
def logs_of(w): return [l.text for l in w.lines]
async def main():
    R=rec/'Demo/jets/02_pdf'; staff=R/'logs/001/staff'; staff.mkdir(parents=True,exist_ok=True)
    late=SC/'late.avro'; write(late,['LATE one, written first'],'foreman.f01'); time.sleep(.05)
    write(staff/'overseer.1.avro',['early to arrive, written second','L'*400+' THE END'],'overseer')
    app=mk('watch',record=R)
    async with app.run_test(size=(150,46)) as p:
        await rest(app,p); w=app.watch_page; await w.action_view('log'); await rest(app,p)
        print('1 log:',[t[:32] for t in logs_of(w)]); 
        print('  a 408-character line: its end on screen','THE END' in text(app))
        rows=w.query_one('#log',Rows); print('  log rows the arrows can move among:',len(rows.items))
        shutil.copy(late,staff/'foreman.f01.avro'); await w.tick(); await rest(app,p)
        print('2 a second file arrives with an earlier stamp: shown',any('LATE' in t for t in logs_of(w)))
        w.lines=[]; await w.tick(); print('  after choosing the level again:',any('LATE' in t for t in logs_of(w)))
        write(R/'logs/001/x.avro',['x'],'x')
        lines=(R/'logs/attempts.jsonl').read_text(); 
        import core.watcher.view as V; real=V.watch
        import dataclasses
        V.watch=lambda *a,**k: dataclasses.replace(real(*a,**k),attempt=2)
        await w.tick(); print('3 attempt 2 begins, with no log yet: log still holds',len(w.lines),'lines of attempt 1'); V.watch=lambda *a,**k: None
        await w.tick(); await p.pause(); t=text(app)
        print('4 its state files gone: still says RUNNING','RUNNING' in t,'| says anything is wrong',any(x in t.lower() for x in ('gone','not read','stale','unheard'))); V.watch=real
    app=mk('watch',record=R)
    async with app.run_test(size=(80,24)) as p:
        await rest(app,p); a=text(app); await p.press('m'); await rest(app,p); print('5 m at 80x24 changes the screen:',text(app)!=a)
        from textual.containers import VerticalScroll
    n=40
    for i in range(n):
        shutil.copytree(FIX/'finished',rec/f'Demo/jets/{i+10:02d}_x{i}'); attempts(rec/f'Demo/jets/{i+10:02d}_x{i}',verdict='done',points={'complete':3,'failed':0})
    app=mk('watch')
    async with app.run_test(size=(150,46)) as p:
        await rest(app,p); await app.watch_page.watch_record(None); app.watch_page.offer(); await rest(app,p)
        items=[c for c in app.watch_page.query_one(Picker).choices] if hasattr(app.watch_page.query_one(Picker),'choices') else app.watch_page.query_one(Picker).rows.items
        print('6 a live Run under 41 later ones: offered by Watch',any('02_pdf' in str(getattr(c,'value',c)) for c in items),'of',len(items))
    # the cost of a tick on the app's own thread
    big=R/'logs/001/staff'; [f.unlink() for f in big.glob('*.avro')]
    for k in range(8): write(big/f'foreman.f{k:02d}.avro',[f'line {i} '+'y'*80 for i in range(5000)],f'f{k}')
    app=mk('watch',record=R)
    async with app.run_test(size=(150,46)) as p:
        w=app.watch_page; await rest(app,p); ts=[]
        for _ in range(3): t0=time.time(); await w.tick(); ts.append(time.time()-t0)
        print('7 8 staff files of 5,000 warnings each: each tick holds the app',[f'{t:.2f} s' for t in ts],'with nothing new')
        pt=R/'logs/001/points/p0001'; pt.mkdir(parents=True); (pt/'pythia.1.log').write_text('\n'.join(f'row {i}' for i in range(5000)))
        from core.ui.screens.logs import TaskLogScreen
        app.push_screen(TaskLogScreen(R,1,'p0001/s01')); await rest(app,p); s=app.screen; t=text(app)
        print('8 a task log of 5,000 rows: title',t.splitlines()[0].strip(),'| rows drawn',min(len(s.lines),2000),'| says it is cut','2000' in t or '2,000' in t,'| focus',s.focused)
        (pt/'pythia.1.log').open('a').write('\nNEWEST'); await asyncio.sleep(1.5); print('  a new line shows by itself','NEWEST' in s.text())
        y=s.query_one('#task-logs-scroll'); a=y.scroll_y; await p.press('pagedown'); await p.press('down'); await rest(app,p); print('  PageDown, down: moved',y.scroll_y!=a)
        a=s.min_crit; await p.press('+'); await p.pause(); print('  +: level',a,'->',s.min_crit)
asyncio.run(main())
