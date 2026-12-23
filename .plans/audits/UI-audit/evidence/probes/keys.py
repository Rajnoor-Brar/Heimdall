"""What cannot be reached: help, About and Sites in a low window; and an abbreviated --yes."""
from base import *
from core.ui.commands import parse, first_step
from core.ui.widgets.output import Output
plant()
async def main():
    app=mk('watch')
    for size in ((80,24),(60,20)):
        app=mk('watch',record=SC/'records/Demo/jets/02_pdf')
        async with app.run_test(size=size) as p:
            await rest(app,p); await p.press('question_mark'); await rest(app,p); t=text(app)
            from textual.containers import VerticalScroll
            v=app.screen.query_one(VerticalScroll); m=v.max_scroll_y
            for _ in range(10): await p.press('down')
            await p.press('pagedown','end'); await rest(app,p)
            print(size,'? on Watch: hidden rows',m,'| after down, PageDown, End scrolled',v.scroll_y,'| focus',app.screen.focused)
    for name,page in (('plot','results'),('build','work dir')):
        app=mk('run')
        async with app.run_test(size=(80,24)) as p:
            await rest(app,p); app.open_command(name); await rest(app,p); pg=app.base('#p-'+page.replace(' ','-'))
            await p.press('i','escape','i'); await rest(app,p); o=pg.query_one(Output); v=o.query_one('.about'); m=v.max_scroll_y
            o.query_one('Rows').focus(); await p.pause()
            for _ in range(4): await p.press('pagedown')
            await p.press('end'); await rest(app,p); print(f'About of {name} at 80x24: hidden rows {m}, after PageDown x4 and End at {v.scroll_y}')
    for size in ((80,24),(150,46)):
        app=mk('sites')
        async with app.run_test(size=size) as p:
            await rest(app,p); app.go('sites'); await rest(app,p); shot(app,f'sites-{size[0]}x{size[1]}'); pg=app.base('#p-sites'); f=pg.query_one('.line')
            print('Sites, none yet, at',size,': the line is on screen',f.region.y<size[1] and f.region.height>0, f.region,'| RUN on screen','RUN' in text(app).rsplit('\n',2)[0])
    app=mk('library')
    async with app.run_test(size=(150,46)) as p:
        await rest(app,p)
        for cmd,t in (('prune','heimdall u-lib prune --ye'),('archive','heimdall u-lib archive Demo --ye'),('prune','heimdall u-lib prune --yes')):
            say,do=first_step(parse(app.known[cmd],t)); print('first press of `%s` runs: %s'%(t,' '.join(say.argv())))
asyncio.run(main())
