from base import *
plant()
def lum(c):
    v=[x/255 for x in c]; v=[x/12.92 if x<=.03928 else ((x+.055)/1.055)**2.4 for x in v]; return .2126*v[0]+.7152*v[1]+.0722*v[2]
def cr(a,b):
    a,b=sorted((lum(a),lum(b)),reverse=True); return (a+.05)/(b+.05)
from collections import defaultdict
async def go(th):
    seen=defaultdict(lambda:[0,set(),''])
    app=mk(theme=th)
    async with app.run_test(size=(150,46)) as p:
        await rest(app,p)
        for pg in commands.RAIL:
            app.go(pg); await rest(app,p,2)
            for y,r in enumerate(cells(app)):
                word=''
                for x,(c,fg,bg,b,u) in enumerate(r):
                    if c.strip() and c not in '─│╭╮╰╯━█▀▄┬├└▾●○▁▔▎▊':
                        s=seen[fg,bg]; s[0]+=1; s[1].add(pg)
                        if len(s[2])<24: s[2]+=c
    print('==',th)
    for (fg,bg),(n,pgs,ex) in sorted(seen.items(),key=lambda k:cr(*k[0])):
        k=cr(fg,bg)
        if k<7: print(f'{k:5.2f} #%02x%02x%02x on #%02x%02x%02x'%(*fg,*bg),n,ex,sorted(pgs)[:4])
for th in ('light','dark'): asyncio.run(go(th))
import tomllib
for t in tomllib.loads((REPO/'framework/schemas/style/ui_themes.toml').read_text())['theme']:
    h=lambda s: tuple(int(s[i:i+2],16) for i in (1,3,5))
    print(t['name'])
    for f in ('primary','success','warning','error','foreground'):
        print('  ',f,{b:round(cr(h(t[f]),h(t[b])),2) for b in ('background','surface','panel','boost')})
    print('   muted',{b:round(cr(h(t['variables']['muted']),h(t[b])),2) for b in ('background','surface','panel','boost')},'panel/surface border',round(cr(h(t['panel']),h(t['surface'])),2))
    print('   running vs done',round(cr(h(t['primary']),h(t['success'])),2))
