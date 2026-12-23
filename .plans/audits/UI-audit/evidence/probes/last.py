from base import *
from core.ui.widgets.output import Output; from core.ui.widgets.chips import Chips,_style; from core.ui.chrome import *; from core.ui.screens.runs import Entry
plant(); shutil.rmtree(SC/'records/Demo/jets/02_pdf')
async def fin(o,p):
    for _ in range(80):
        await p.pause(.1)
        if o.said.child and o.said.child.code is not None: break
    await p.pause()
async def plan(size):
    app=mk('run')
    async with app.run_test(size=size) as p:
        await rest(app,p); l=commands.parse(app.known['context'],'heimdall utils context')
        app.push_screen(PlanScreen(lambda o,t:o.start(l),'--plan')); await p.pause(); o=app.screen.query_one(Output); await fin(o,p); L=o.query_one('.lines'); shot(app,f'planlong_{size[0]}')
        a=(L.scroll_y,L.max_scroll_y); await p.press('home','pageup','up'); await p.pause(.3); b=L.scroll_y; n=0
        while app.focused is not L and n<8: await p.press('tab'); n+=1
        await p.press('home'); await p.pause(.4); print(size,'plan: scroll/max',a,'after home/pageup/up',b,'tabs',n,'then home',L.scroll_y,'visible rows',L.size.height)
async def doit():
    app=mk('run')
    async with app.run_test(size=(150,46)) as p:
        await rest(app,p)
        for c in ('prune','adopt','build','archive'):
            app.open_command(c,['Demo'] if c=='archive' else ['Demo/jets/01_single'] if c=='adopt' else []); await rest(app,p); pg=app.base('#p-'+next(k for k,v in commands.PAGES.items() if c in v).replace(' ','-')); o=pg.query_one(Output); pg.form.run_it('run'); await fin(o,p); await rest(app,p,1)
            a=o.query_one('.answers',Chips); n=0; shot(app,'doit_'+c)
            print(c,'code',o.said.child.code,[(x.label,_style(x,False)) for x in a.all],'|',' / '.join(o.said.lines[2:5])[:160])
            if a.all:
                while app.focused is not a and n<20: await p.press('tab'); await p.pause(); n+=1
                print('  tabs to Do it',n)
async def about80():
    app=mk('results')
    async with app.run_test(size=(80,24)) as p:
        await rest(app,p); pg=app.base('#p-results'); o=pg.query_one(Output); a=o.view; await p.press('i'); await rest(app,p); print('80x24 i: view',a,'->',o.view); await p.press('escape'); await p.pause(); await p.press('i'); await p.pause(); print('  esc, i again ->',o.view)
async def runline():
    app=mk('run')
    async with app.run_test(size=(150,46)) as p:
        await rest(app,p); await p.press('e'); kb=app.base(KeyBar)
        for k in ('r','p'):
            s=[a for a,b,q in kb.places if q==k][0]; await p.click(KeyBar,offset=(s+3,0)); await p.pause()
        print('Run: click RUN and plan in key bar while the line has focus ->',app.base('#p-run').form.text)
async def dens():
    for size in ((80,24),(150,46)):
        app=mk('runs')
        async with app.run_test(size=size) as p:
            await rest(app,p)
            for pg in ('run','runs','watch','results'):
                app.go(pg); await rest(app,p,1); g=cells(app); blank=sum(1 for r in g if not ''.join(c[0] for c in r)[17:].strip(' │─╭╮╰╯▁▔▎▊┃')); print(size,pg,'blank rows',blank,'of',len(g))
            print('  past Runs whole in view:',sum(1 for e in app.query(Entry)))
async def go():
    await plan((80,24)); await plan((150,46)); await about80(); await runline(); await dens(); await doit()
asyncio.run(go())
