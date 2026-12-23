"""The app's own reading of a line against the CLI's: the same line, given to argparse as typed and as the app would send it."""
from base import *
import argparse, contextlib, io, random, shlex
from core.ui.commands import parse as read, first_step, compose, TWO_STEPS
PART=int(sys.argv[1]) if len(sys.argv)>1 else 0            # of 4: `python parsex.py 0` … `3`
top=parse.parser(); known=cliapp.commands_of(top)
from core.cli import groups
def ns(argv):
    e=io.StringIO()
    with contextlib.redirect_stderr(e),contextlib.redirect_stdout(e):
        try: return vars(parse.parse(argv)) if hasattr(parse,'parse') else None
        except SystemExit: return 'refused'
        except Exception as x: return 'refused'
print('entry',[n for n in dir(parse) if 'parse' in n])
import collections; KEYS=collections.Counter()
random.seed(7+PART); bad={}; total=refused=0
for at,(name,c) in enumerate(known.items()):
    if at%4!=PART: continue
    if name in ('cd','refresh','quit','help','bifrost','stack','image','site'): continue
    for _ in range(40):
        words=[]; 
        for a in c.positionals:
            if a.required or random.random()<.5: words+=[[random.choice(a.choices) if a.choices else 'A/b/c'] for _ in range(random.choice((1,2)) if a.many else 1)]
        for a in random.sample(c.options,min(len(c.options),random.choice((0,1,2,3)))):
            flag=random.choice(a.names); v=random.choice(a.choices) if a.choices else random.choice(('3','x','a=1','-1')) 
            if a.takes and not (a.bare and random.random()<.5): words.append(random.choice(([flag,v],[f'{flag}={v}'] if flag.startswith('--') else [flag+v])))
            else: words.append([flag])
        random.shuffle(words); argv=[*c.words,*(w for g in words for w in g)]; total+=1
        want=ns(argv)
        if want=='refused': refused+=1; continue
        got=ns(read(c,shlex.join(argv)).argv())
        if isinstance(got,dict): keys=sorted(k for k in want if k!='argv' and got.get(k)!=want[k])   # argv: the text itself
        else: keys=['refused as sent']
        KEYS.update([(name,tuple(keys))] if keys else [])
        if keys: bad.setdefault(name,[]).append((shlex.join(argv),shlex.join(read(c,shlex.join(argv)).argv())))
print(total,'lines,',refused,'refused by the CLI itself; read differently:',{k:len(v) for k,v in bad.items()})
print('  what differs:',dict(KEYS))
for k,v in bad.items():
    v.sort(key=lambda t:len(t[0])); print('  ',v[0])
for name,t in () if PART else (('prune','u-lib prune --ye'),('adopt','u-lib adopt A/b/c --y'),('archive','u-lib archive Demo --ye'),('reinstate','u-lib reinstate x.tar.gz --ye'),('clean','u-rec clean --ye'),('clean','u-rec clean --rec')):
    say,_=first_step(read(known[name],t)); n=ns(say.argv()); print('first press of',t,'-> yes is',n if n=='refused' else {k:n.get(k) for k in ('yes','plan','records')})
