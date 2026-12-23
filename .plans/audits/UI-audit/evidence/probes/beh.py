from base import *
from core.ui.widgets.output import Output; from core.ui.widgets.picker import Picker; from core.ui.widgets.rows import Rows
from core.ui.widgets.chips import Chips, Chip
from core.ui.screens.runs import Entry; from core.ui.chrome import *; from core.ui.screens.logs import TaskLogScreen
from textual.widgets import Input
plant(); R={}
async def t(name,do,page='run',size=(150,46),**k):
    try:
        app=mk(page,**k); toasts=[]; app_notify=app.notify
        def n(m,**kw): toasts.append((m,kw.get('severity','information')))
        app.notify=n; app.toasts=toasts
        async with app.run_test(size=size) as p:
            await rest(app,p); r=await asyncio.wait_for(do(app,p),40)
        print(f'## {name}: {r}',flush=True)
    except Exception as e: print(f'## {name}: EXC {type(e).__name__} {str(e)[:300]}',flush=True)
async def cold_r(app,p):
    got=[]; app.launch=lambda l: got.append(commands.compose(l)); await p.press('r'); await rest(app,p); return got, type(app.screen).__name__
async def bar_click(app,p):
    app.open_command('show'); await rest(app,p); pg=app.base('#p-records'); pg.action_line(); await p.pause()
    kb=app.base(KeyBar); s=[(a,b,k) for a,b,k in kb.places if k=='x'][0]
    before=pg.form.text; await p.click(KeyBar,offset=(s[0]+2+1,0)); await rest(app,p); return before,pg.form.text
async def dkey(app,p):
    await p.press('d'); await p.pause(); return 'running' if app._exit is False else 'app exited, no question'
async def logq(app,p):
    app.push_screen(TaskLogScreen(SC/'records/Demo/jets/02_pdf',1,'pa')); await p.pause(); a=type(app.screen).__name__; await p.press('q'); await p.pause(); return a,'exited' if app._exit else 'still open'
async def keysq(app,p):
    await p.press('question_mark'); await p.pause(); a=type(app.screen).__name__; await p.press('q'); await p.pause(); return a,'exited' if app._exit else 'still open: '+type(app.screen).__name__
async def copy_empty(app,p):
    app.open_command('plot'); await rest(app,p); got=[]; app.copy_to_clipboard=got.append; await p.press('y'); await p.pause(); return got,app.toasts
async def copy_run(app,p):
    got=[]; app.copy_to_clipboard=got.append; await p.press('y'); await p.pause(); return got,app.toasts
async def dbl_enter(app,p):
    sent=[]; app.send=lambda *a: sent.append(a[2]); e=[e for e in app.query(Entry) if e.is_open][0]; e.focus(); await p.pause()
    c=e.query_one(Chips); c.focus(); c.cursor=[x.key for x in c.all].index('ask:stop'); await p.press('enter','enter'); await p.pause(); return sent
async def jump(app,p):
    es=list(app.query(Entry)); es[1].focus(); await rest(app,p); out=[]
    for _ in range(3):
        ys={e.facts.entry.aer[-12:]:(e.region.y,e.region.height) for e in app.query(Entry)}; out.append(ys); await p.press('down'); await rest(app,p)
    return out
async def again(app,p):
    e=[e.facts.entry for e in app.query(Entry) if e.facts.entry.aer.endswith('01_single')][0]; app.act(e,'run'); await rest(app,p); pg=app.base('#p-run'); shot(app,'run_again'); return pg.form.text, pg.form.note, [c.label for c in pg.form.query('.args')[0].all]
async def esc2(app,p):
    app.open_command('show'); await rest(app,p); pg=app.base('#p-records'); pg.action_line(); await p.press('escape'); await p.pause(); a=app.focused; await p.press('escape'); await p.pause(); b=app.focused; await p.press('down'); await p.pause(); return repr(a)[:40],repr(b)[:40],'after down: '+repr(app.focused)[:40]
async def find_runs(app,p):
    f=app.focused; await p.press('slash'); await p.pause(); return repr(f)[:30],repr(app.focused)[:30],app.screen.__class__.__name__
async def dens_runs(app,p):
    a=text(app); d=app.density; await p.press('plus'); await rest(app,p); return a==text(app),d,app.density,app.toasts
async def sel(app,p):
    app.go('watch'); await rest(app,p); await app.watch_page.watch_record(SC/'records/Demo/jets/02_pdf'); await rest(app,p)
    from textual.selection import Selection
    rows=app.watch_page.query(Rows).first(); return type(rows).__name__, rows.get_selection(Selection(None,None))
async def watch_switch(app,p):
    e=[e.facts.entry for e in app.query(Entry) if e.facts.entry.aer.endswith('01_single')][0]; app.act(e,'watch'); await rest(app,p)
    app.go('runs'); await rest(app,p); app.go('watch'); await rest(app,p); return str(app.watch_page.record)[-20:], app.watch_page.query_one(Picker).display, [b.key+':'+b.action for b in app.watch_page.BINDINGS]
async def palette(app,p):
    await p.press('ctrl+p'); await p.pause(.5); shot(app,'palette'); await p.press(*'diff'); await p.pause(.8); shot(app,'palette_diff'); return type(app.screen).__name__
async def plusmouse(app,p):
    return KeyBar.PRESSES
J=[('cold r on Run',cold_r,'run',(80,24)),('keybar x click while editing',bar_click,'run',(150,46)),('d',dkey,'runs',(150,46)),('q in task log',logq,'runs',(150,46)),('q in keys',keysq,'run',(80,24)),('y before running',copy_empty,'run',(150,46)),('y on Run page',copy_run,'run',(150,46)),('enter enter on Stop',dbl_enter,'runs',(150,46)),('arrow jump',jump,'runs',(150,46)),('run again',again,'runs',(150,46)),('esc esc',esc2,'run',(150,46)),('/ on Runs',find_runs,'runs',(150,46)),('+ on Runs',dens_runs,'runs',(150,46)),('select text',sel,'runs',(150,46)),('watch switch',watch_switch,'runs',(150,46)),('palette',palette,'run',(150,46))]
only=sys.argv[1:] 
for n,(a,b,c,d) in enumerate(J): asyncio.run(t(a,b,c,d))
