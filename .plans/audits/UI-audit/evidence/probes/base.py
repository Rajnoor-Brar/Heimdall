import os, sys, asyncio, json, shutil, time
from pathlib import Path
REPO=Path(os.environ['HEIMDALL_CHECKOUT']); S=Path(os.environ['PROBE_SCRATCH'])
sys.path[:]=[p for p in sys.path if not p.rstrip('/').endswith('/framework')]
sys.path[:0]=[str(REPO/'framework'),str(REPO/'tests'),str(REPO/'tests/core/watcher'),str(REPO/'tests/core/ui'),str(REPO/'tests/core/execution')]
os.environ.pop('NO_COLOR',None); os.environ['COLORTERM']='truecolor'; os.environ['TERM']='xterm-256color'
from conftest_roots import set_roots
SC=S/'roots'; SC.mkdir(exist_ok=True)
set_roots(REPO, Path(os.environ['HIMINBJORG_REAL']), S/'forge', SC)
os.environ['HOME']=str(SC/'home'); (SC/'home').mkdir(exist_ok=True)
os.environ['PY3']=sys.executable; os.environ['PYTHONDONTWRITEBYTECODE']='1'
from core.cli import app as cliapp, parse
from core.ui import settings, commands
from core.ui import formatting as fmt
from core.ui.app import HeimdallApp
FIX=REPO/'tests/core/watcher/fixtures'
OUT=S/'out'; OUT.mkdir(exist_ok=True)
def attempts(record, begin_at="2026-12-22T10:00:00+00:00", **end):
    lines=[{"format":1,"kind":"begin","attempt":1,"at":begin_at,"scheduler":"direct","host":"h"}]
    if end: lines.append({"format":1,"kind":"end","attempt":1,"at":"2026-12-22T11:00:00+00:00","elapsed_s":60.0,**end})
    (record/'logs').mkdir(parents=True,exist_ok=True)
    (record/'logs'/'attempts.jsonl').write_text(''.join(json.dumps(l)+'\n' for l in lines))
def plant(extra=0):
    rec=SC/'records'
    if rec.exists(): shutil.rmtree(rec)
    done={"verdict":"done","points":{"complete":3,"failed":0}}
    for case,aer,end in (("direct","Demo/jets/02_pdf",{}),("finished","Demo/jets/01_single",done),
        ("finished","Demo/seed_sweep/01_default",{"verdict":"failed","cause":"2 points failed: rivet exit 1","points":{"complete":1,"failed":2}}),
        ("finished","Demo/jets/03_a_rather_long_configuration_name_for_a_sweep",{"verdict":"stopped","points":{"complete":2,"failed":0}})):
        shutil.copytree(FIX/case, rec/aer); attempts(rec/aer,**end)
    for i in range(extra):
        shutil.copytree(FIX/'finished', rec/f"Demo/jets/{i+10:02d}_x{i}"); attempts(rec/f"Demo/jets/{i+10:02d}_x{i}",**done)
    return rec
def mk(page='run',theme='light',live=False,density='normal',**k):
    g=settings.defaults()|{'theme':theme,'density':density}
    return HeimdallApp(cliapp.commands_of(parse.parser()),page=page,candidates=cliapp.candidates,given=g,live=live,**k)
async def rest(app,pilot,n=3):
    for _ in range(n):
        await pilot.pause(); 
        try: await asyncio.wait_for(app.workers.wait_for_complete(),20)
        except asyncio.TimeoutError: print('worker timeout')
    await pilot.pause()
def shot(app,name): (OUT/f'{name}.svg').write_text(app.export_screenshot(title='heimdall'))
from PIL import Image, ImageDraw, ImageFont
from rich.color import ColorTriplet
_F={}
def font(b,s):
    if (b,s) not in _F: _F[b,s]=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono%s.ttf'%('-Bold' if b else ''),s)
    return _F[b,s]
def cells(app):
    """rows of (char, fg, bg, bold, underline)"""
    from textual.filter import ANSIToTruecolor
    out=[]
    for strip in app.screen._compositor.render_strips():
        row=[]
        for seg in strip:
            st=seg.style
            fg=st.color.get_truecolor() if st and st.color else ColorTriplet(0,0,0)
            bg=st.bgcolor.get_truecolor() if st and st.bgcolor else ColorTriplet(255,255,255)
            if st and st.reverse: fg,bg=bg,fg
            for ch in seg.text: row.append((ch,tuple(fg),tuple(bg),bool(st and st.bold),bool(st and st.underline)))
        out.append(row)
    return out
def shot(app,name,px=13):
    g=cells(app); w=max(len(r) for r in g); f=font(False,px); cw=int(round(f.getlength('M'))); chh=int(px*1.32)
    im=Image.new('RGB',(w*cw,len(g)*chh)); d=ImageDraw.Draw(im)
    for y,r in enumerate(g):
        for x,(c,fg,bg,b,u) in enumerate(r):
            d.rectangle((x*cw,y*chh,x*cw+cw,y*chh+chh),fill=bg)
        for x,(c,fg,bg,b,u) in enumerate(r):
            if c!=' ': d.text((x*cw,y*chh),c,font=font(b,px),fill=fg)
            if u: d.line((x*cw,y*chh+chh-1,x*cw+cw,y*chh+chh-1),fill=fg)
    im.save(OUT/f'{name}.png')
def text(app): return '\n'.join(''.join(c[0] for c in r).rstrip() for r in cells(app))
def sheet(names,out,cols=2,pad=8):
    ims=[Image.open(OUT/f'{n}.png') for n in names]; w=max(i.width for i in ims); h=max(i.height for i in ims)
    rows=-(-len(ims)//cols); s=Image.new('RGB',(cols*(w+pad),rows*(h+pad)),(255,0,255))
    for n,i in enumerate(ims): s.paste(i,((n%cols)*(w+pad),(n//cols)*(h+pad)))
    s.save(OUT/f'{out}.png')
