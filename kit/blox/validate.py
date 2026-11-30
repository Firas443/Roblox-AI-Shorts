"""Missing-asset check: does the kit have everything this video's timed.json asks for?
python validate.py PROJECTDIR  -> PROJECTDIR/missing.json + a printed list (no Blender needed, runs in a second)

Finds: poses (anim/animAt) and faces (face/faceAt) the rig doesn't know, places that don't exist, props/things a place
or a hold/moveThings uses that aren't in the catalogue, library or the story's own things, and picturable things the
script names that nothing in the video can show. Each item gets the closest existing substitute, so Claude can ask the
user: build the missing one for this video, or use the substitute.
"""
import ast, json, os, re, sys, difflib

HERE = os.path.dirname(os.path.abspath(__file__)); KIT = os.path.dirname(HERE)


def _assigned(path, name):
    """Literal value (or the string keys of a dict) assigned to `name` at module level in a .py file."""
    tree = ast.parse(open(path, encoding='utf8').read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            v = node.value
            try: return ast.literal_eval(v)
            except Exception: pass
            if isinstance(v, ast.Dict): return [k.value for k in v.keys if isinstance(k, ast.Constant)]
            if isinstance(v, ast.Call) and v.args:   # set('''...'''.split())
                try: return ast.literal_eval(v.args[0].func.value).split()
                except Exception: pass
    return []


def kit_inventory():
    anims = set(_assigned(os.path.join(HERE, 'chars.py'), 'ANIMS')) | {'idle', 'talk', 'walk', 'run', 'sneak', 'flee'}
    faces = set(_assigned(os.path.join(HERE, 'chars.py'), 'EXPRS'))
    catalog = set(_assigned(os.path.join(HERE, 'places.py'), 'CATALOG'))
    presets = set(_assigned(os.path.join(HERE, 'places.py'), 'PRESETS'))
    built = set(_assigned(os.path.join(HERE, 'places_built.py'), 'BUILT')) | set(_assigned(os.path.join(HERE, 'sets.py'), '_BUILDERS'))
    built |= {'Street', 'Kitchen', 'Gym', 'MusicRow', 'TownPool'}
    lib_p = os.path.join(KIT, 'things', 'library.json')
    library = set(json.load(open(lib_p, encoding='utf8'))) if os.path.exists(lib_p) else set()
    visual = set(_assigned(os.path.join(HERE, 'compile.py'), 'VISUAL'))
    syn = _assigned(os.path.join(HERE, 'compile.py'), 'SYN'); syn = syn if isinstance(syn, dict) else {}
    return dict(anims=anims, faces=faces, catalog=catalog, places=presets | built, library=library, visual=visual, syn=syn)


def norm(w):
    w = re.sub(r"[^a-z']", '', w.lower()); w = re.sub(r"'s$|'$", '', w).replace("'", '')
    if len(w) > 4 and w.endswith('ies'): return w[:-3] + 'y'
    if len(w) > 4 and re.search(r'(s|x|ch|sh)es$', w): return w[:-2]
    if len(w) > 3 and w.endswith('s') and not w.endswith('ss'): return w[:-1]
    return w


def closest(x, pool):
    m = difflib.get_close_matches(x, sorted(pool), n=1, cutoff=0.72); return m[0] if m else None


def main(d):
    sp = json.load(open(os.path.join(d, 'timed.json'), encoding='utf8')); inv = kit_inventory()
    things = set(sp.get('things', {})); places = sp.get('places', {}) or {}
    props_ok = inv['catalog'] | inv['library'] | things
    miss = []
    def add(kind, name, where, sub=None, why=''):
        if not any(m['kind'] == kind and m['name'] == name for m in miss):
            miss.append(dict(kind=kind, name=name, where=where, substitute=sub, why=why))
    # places and their props
    for nm, spec in places.items():
        base = (spec or {}).get('base')
        if base and base not in inv['places']: add('place', base, f'place {nm} (base)', closest(base, inv['places']))
        for pr in (spec or {}).get('props', []):
            if pr[0] not in props_ok: add('thing', pr[0], f'place {nm} props', closest(pr[0], props_ok))
    set_props = {nm: {(pr[4].get('name') if len(pr) > 4 and isinstance(pr[4], dict) and pr[4].get('name') else pr[0])
                      for pr in (spec or {}).get('props', [])} for nm, spec in places.items()}
    for i, s in enumerate(sp['shots']):
        where = f'shot {i} "{s["text"][:40]}"'
        if s['set'] not in places and s['set'] not in inv['places']:
            add('place', s['set'], where, closest(s['set'], inv['places']))
        for a in s['actors']:
            for an in [a.get('anim', 'idle')] + [v for _, v in (a.get('animAt') or [])] + ([a['arrive']] if a.get('arrive') else []):
                if an and an not in inv['anims']: add('pose', an, where, closest(an, inv['anims']))
            for fc in [a.get('face', 'neutral')] + [v for _, v in (a.get('faceAt') or [])]:
                if fc and fc not in inv['faces']: add('face', fc, where, closest(fc, inv['faces']))
            for h in [a.get('hold')] + [v for _, v in (a.get('holdAt') or [])]:
                if h and h not in set_props.get(s['set'], set()):
                    add('prop-in-place', h, where, None, f'add it to the props of place {s["set"]}' + ('' if h in props_ok else ' (and build it: no such thing yet)'))
        for m in s.get('moveThings', []):
            if m[0] not in set_props.get(s['set'], set()):
                add('prop-in-place', m[0], where, None, f'add it to the props of place {s["set"]}' + ('' if m[0] in props_ok else ' (and build it)'))
    # picturable words in the script that nothing can show
    shown = {norm(x) for x in props_ok | inv['places']} | {norm(x) for nm in sp['cast'] for x in re.findall(r'[A-Z]?[a-z]+', nm) + [nm]}
    shown |= {norm(x) for spec in places.values() for pr in (spec or {}).get('props', []) for x in
              ([pr[4].get('name', '')] + list(pr[4].get('tags', [])) if len(pr) > 4 and isinstance(pr[4], dict) else [])}
    shown |= {'cloud', 'rain', 'storm', 'lightning', 'thunder', 'smoke', 'sky', 'house', 'home', 'room', 'street', 'school', 'kitchen'}
    for i, s in enumerate(sp['shots']):
        unseen = {norm(x) for x in s.get('unseen', [])}
        for w in re.sub(r'\([^)]*\)|\[[^\]]*\]', '', s['text']).split():
            n = norm(w)
            alts = {n} | set(inv['syn'].get(n, ()))
            if n in inv['visual'] and n not in unseen and not any(a_ == x or (len(a_) > 3 and (x.endswith(a_) or a_.endswith(x)))
                                                                for a_ in alts for x in shown if len(x) > 2):
                add('thing', n, f'shot {i} "{s["text"][:40]}"', closest(n, props_ok), 'the script names it but nothing can show it')
    # characters: unknown presets, and looks that repeat the last few videos
    roster_p = os.path.join(KIT, 'cast', 'roster.json')
    roster = json.load(open(roster_p, encoding='utf8')) if os.path.exists(roster_p) else {}
    for nm, c in sp['cast'].items():
        if c.get('preset') and c['preset'] not in roster: add('character', c['preset'], f'cast {nm}', closest(c['preset'], roster))
        elif not c.get('preset'):   # a hand-made look: offer to add it to the roster (or use a roster one)
            add('new-character', nm, f'cast {nm}', None, 'not in the roster: add this look to kit/cast/roster.json, or use a roster character')
    # non-human characters (animals, monsters, robots...) the script names: a cast member, story thing or library thing must play them
    CREATURES = {'dog', 'puppy', 'cat', 'kitten', 'bird', 'parrot', 'fish', 'horse', 'cow', 'pig', 'sheep', 'chicken', 'duck',
                 'rabbit', 'bunny', 'bear', 'wolf', 'fox', 'mouse', 'rat', 'frog', 'snake', 'spider', 'shark', 'monkey', 'lion',
                 'tiger', 'elephant', 'dinosaur', 'dragon', 'unicorn', 'monster', 'robot', 'alien', 'ghost', 'zombie', 'vampire',
                 'giant', 'creature', 'beast', 'pet', 'slime', 'goblin', 'troll', 'fairy', 'mermaid', 'witch', 'wizard', 'skeleton'}
    players = {norm(x) for x in list(things) + list(inv['library']) for x in [x] + x.split('_')}
    players |= {norm(x) for nm, c in sp['cast'].items() for x in re.findall(r'[A-Za-z]+', nm) + [str(c.get('preset', '')), str(c.get('role', ''))]}
    for i, s in enumerate(sp['shots']):
        for w in re.sub(r'\([^)]*\)|\[[^\]]*\]', '', s['text']).split():
            n = norm(w)
            if n in CREATURES and n not in players and n not in {norm(x) for x in s.get('unseen', [])}:
                add('new-character', n, f'shot {i} "{s["text"][:40]}"', None,
                    'a non-human character: build it as a blocky creature thing (it can hop/walk/wag), or a costumed cast member')
    def look(c):
        c = {**{k: v for k, v in roster.get(c.get('preset'), {}).items()}, **c}
        sh = tuple(round(x * 4) for x in c.get('shirt', [0, 0, 0])); return (c.get('hair'), sh, c.get('hat'))
    projs = sorted((os.path.join(KIT, 'projects', x) for x in os.listdir(os.path.join(KIT, 'projects'))
                    if os.path.isfile(os.path.join(KIT, 'projects', x, 'timed.json')) and os.path.abspath(os.path.join(KIT, 'projects', x)) != os.path.abspath(d)
                    and x not in ('gallery', 'roster_lineup')), key=lambda q: -os.path.getmtime(os.path.join(q, 'timed.json')))[:4]
    recent = {}
    for q in projs:
        for nm2, c2 in json.load(open(os.path.join(q, 'timed.json'), encoding='utf8'))['cast'].items():
            if not nm2.startswith('Crowd'): recent.setdefault(look(c2), f'{nm2} in {os.path.basename(q)}')
    repeats = [(nm, recent[look(c)]) for nm, c in sp['cast'].items() if not nm.startswith('Crowd') and look(c) in recent]
    used = {c.get('preset') for q in projs for c in json.load(open(os.path.join(q, 'timed.json'), encoding='utf8'))['cast'].values()}
    fresh = [k for k in roster if k not in used and k not in {c.get('preset') for c in sp['cast'].values()}]
    json.dump(miss, open(os.path.join(d, 'missing.json'), 'w', encoding='utf8'), indent=1)
    for nm, where in repeats:
        print(f'  REPEAT LOOK: {nm} looks like {where} (same hair, shirt colour and hat): pick another roster character')
    if repeats: print('  fresh roster characters: ' + ', '.join(fresh[:14]))
    if not miss: print('assets: everything this video needs is in the kit'); return
    print(f'MISSING ASSETS: {len(miss)} (ask the user: build each one for this video, or use the substitute)')
    for m in miss:
        print(f"  - {m['kind']} '{m['name']}' in {m['where']}" + (f" -> closest: {m['substitute']}" if m['substitute'] else '') + (f" ({m['why']})" if m['why'] else ''))


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(os.path.abspath(sys.argv[1]))
