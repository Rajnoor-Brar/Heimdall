"""Whether tab makes the unreachable text reachable; and the staff log, by keyboard."""
from base import *
from textual.containers import VerticalScroll
from core.ui.widgets.output import Output
from core.ui.widgets.rows import Rows
rec=plant(); R=rec/'Demo/jets/02_pdf'
from core.logging.stream import Stream
s=Stream(R/'logs/001/staff/overseer.1.avro',staff='overseer',level=5,flush_every=.01)
for i in range(120): s.log(2,'tool.line',tool='x',line=f'warning {i}')
s.close(); pt=R/'logs/001/points/p0001'; pt.mkdir(parents=True); (pt/'pythia.1.log').write_text('\n'.join(f'row {i}' for i in range(5000)))
from core.logging import catalogue; print('flush_every',catalogue.defaults()['flush_every'],'s; at once from',catalogue.CRITICALITY[3])
async def tabs(app,p,v,n=6):
    for i in range(n):
        await p.press('tab'); await p.press('pagedown'); await p.pause()
        if v.scroll_y>0: return f'after {i+1} tab(s)'
    return 'never'
async def main():
    app=mk('watch',record=R)
    async with app.run_test(size=(80,24)) as p:
        await rest(app,p); await p.press('question_mark'); await rest(app,p); print('? scrolls',await tabs(app,p,app.screen.query_one(VerticalScroll))); await p.press('escape')
        from core.ui.screens.logs import TaskLogScreen
        app.push_screen(TaskLogScreen(R,1,'p0001/s01')); await rest(app,p); print('task log scrolls',await tabs(app,p,app.screen.query_one('#task-logs-scroll'))); print('  title:',app.screen.query_one('#task-logs-title').render() if hasattr(app.screen.query_one('#task-logs-title'),'render') else '')
        await p.press('escape'); await rest(app,p); await p.press('g'); await rest(app,p); v=app.watch_page.query_one('#v-log'); print('staff log: hidden rows',v.max_scroll_y,'| scrolls',await tabs(app,p,v))
    app=mk('run')
    async with app.run_test(size=(80,24)) as p:
        await rest(app,p); app.open_command('plot'); await rest(app,p); await p.press('i','escape','i'); await rest(app,p); o=app.base('#p-results').query_one(Output); v=o.query_one('.about'); r=o.query_one(Rows)
        print('About of plot: lines',len(r.lines),'choosable',[r.owners.index(i) for i in r.items],'| hidden',v.max_scroll_y,'| scrolls',await tabs(app,p,v,8))
    app=mk('sites')
    async with app.run_test(size=(80,24)) as p:
        await rest(app,p); app.go('sites'); await rest(app,p); pg=app.base('#p-sites'); seen=set()
        for _ in range(12):
            await p.press('tab'); await p.pause(); f=app.focused
            if f is not None: seen.add((type(f).__name__,' '.join(sorted(f.classes)),f.region.y, f.region.y<23))
        print('Sites at 80x24, focus goes to',sorted(seen,key=lambda t:t[2])); 
asyncio.run(main())
