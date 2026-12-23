from base import *
from core.ui.widgets.output import Output; from core.ui.widgets.chips import Chips,_style; from core.ui.chrome import *; from core.ui.screens.runs import Entry
from textual.widgets import Input
plant(30); shutil.rmtree(SC/'records/Demo/jets/02_pdf'); (SC/'cache').mkdir(exist_ok=True)
async def go():
    app=mk('runs'); toasts=[]; app.notify=lambda m,**k: toasts.append(m)
    async with app.run_test(size=(150,46)) as p:
        await rest(app,p); print('past title:',app.query_one('#past .title').said,'| past Runs on disk',len(app.found.entries), '| page rows',app.base('#p-runs').virtual_size.height)
        f=[e for e in app.query(Entry) if 'default' in e.facts.entry.aer][0]; print('failed Run acts:',[(g,[l for _,l in a]) for g,a in f.facts.acts])
        # ended run in Watch: keys, stop
        app.act(f.facts.entry,'watch'); await rest(app,p); await p.press('s'); await p.pause(); print('s on an ended Run ->',type(app.screen).__name__, getattr(app.screen,'question','')); shot(app,'stop_ended'); await p.press('escape'); await p.pause()
        app.open_command('clean'); await rest(app,p); pg=app.base('#p-records'); pg.form.run_it('run'); await rest(app,p,4); o=pg.query_one(Output); a=o.query_one('.answers',Chips)
        print('clean code',o.said.child.code,[(c.label,_style(c,False)) for c in a.all]); print('\n'.join(o.said.lines[:6])); shot(app,'clean_doit')
        n=0
        while app.focused is not a and n<30: await p.press('tab'); await p.pause(); n+=1
        print('focus at end; tabs to Do it',n,a.has_focus)
        # esc from line on run page then arrows
        app.go('run'); await rest(app,p); rp=app.base('#p-run'); await p.press('e'); await p.pause(); print('focus',type(app.focused).__name__); await p.press('escape'); await p.pause(); print('after esc',app.focused); await p.press('down','down'); await p.pause(); print('after arrows',app.focused); await p.press('tab'); await p.pause(); print('after tab',repr(app.focused)[:60])
        # selection copy
        app.go('records'); await rest(app,p); from textual.selection import SELECT_ALL
        t=[w for w in app.screen.query('Text') if w.display and w.region.width][0]; app.screen.selections={t:SELECT_ALL}; got=[]; app.copy_to_clipboard=got.append
        print('selected:',repr(app.screen.get_selected_text())[:80]); await p.press('ctrl+c'); await p.pause(); print('ctrl+c with a selection -> copied',got,'exit',app._exit)
asyncio.run(go())
async def tabs(pg,cmd=None):
    app=mk('run')
    async with app.run_test(size=(150,46)) as p:
        await rest(app,p); app.open_command(cmd) if cmd else app.go(pg); await rest(app,p); s=[];f0=app.focused
        for _ in range(30):
            s.append(type(app.focused).__name__+'.'+'.'.join(sorted(app.focused.classes)) if app.focused else 'None'); await p.press('tab'); await p.pause()
            if app.focused is f0: break
        print(cmd or pg,'tab stops',len(s),s)
for a in (('run',),('x','plot'),('x','show')): asyncio.run(tabs(*a))
