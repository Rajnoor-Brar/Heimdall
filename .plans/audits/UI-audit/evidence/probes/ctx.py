"""The Run page: an errand that runs every configuration, options that outlive their errand, late answers, files changed meanwhile."""
from base import *
from core.ui import errand_facts
from core.ui.commands import parse
from core.ui.widgets.text import Text
from core.cli import groups
plant()
def variant(name,change):
    import re
    t=(SC/'work/configs/Demo/jets.toml').read_text(); (SC/f'work/configs/Demo/{name}.toml').write_text(change(t))
import re as _re
(SC/'work/configs/Demo/brand_new.toml').unlink(missing_ok=True)
variant('every_one',lambda t:_re.sub(r'(?m)^\[errand\]\s*$','[errand]\nsweep_runs = true',_re.sub(r'(?m)^configuration\s*=.*\n','',t),count=1))
async def main():
    app=mk('run')
    async with app.run_test(size=(150,46)) as p:
        await rest(app,p); page=app.base('#p-run'); L=lambda t: parse(page.command,t)
        import re
        note=lambda: re.sub(r'\[[^\]]*\]','',page.form.note)
        facts=errand_facts.read('Demo/jets'); keys=[c[0] for c in facts.configurations]; pass
        for name,*_ in page.names:
            f=errand_facts.read(name); n=sum(c[2] for c in f.configurations)
            if n>1:
                page.form.set_line(L(f'heimdall run {name}')); await rest(app,p)
                print(f'1 `heimdall run {name}` runs {n} configurations; the page says |',note(),'| card |',page.query_one('#options .title',Text).content); shot(app,'sweep')
        page.form.set_line(L('heimdall run Demo/jets --overwrite --rerun -D errand.events=5')); await rest(app,p); page.choose('Decay/decay'); await rest(app,p)
        print('2 another errand chosen after --overwrite --rerun:',page.form.text)
        toml=SC/'work/configs/Demo/jets.toml'; page.form.set_line(L('heimdall run Demo/jets')); await rest(app,p); was=[x.value for x in page.facts.settings if x.name=='events']; old=toml.read_text()
        import re as _r; toml.write_text(_r.sub(r'(?m)^events\s*=.*$','events = 777',old,count=1)); app.go('results'); await rest(app,p); app.go('run'); await rest(app,p)
        print('4 the errand file edited, back on Run: events',was,'->',[x.value for x in page.facts.settings if x.name=='events'],'| read afresh it is',[x.value for x in errand_facts.read('Demo/jets').settings if x.name=='events']); toml.write_text(old)
        n=len(page.names); (SC/'work/configs/Demo/brand_new.toml').write_text((SC/'work/configs/Demo/jets.toml').read_text())
        app.go('results'); await rest(app,p); app.go('run'); app.look(); await rest(app,p)
        print('3 a new errand file: listed before',n,'after',len(page.names),'| on Run\'s keys:',[b.key for b in page.BINDINGS])
asyncio.run(main())
