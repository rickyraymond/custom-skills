"""Generate versioned, offline interface studies from a private screen brief."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys
from theme import read

def comparisons(d):
    a, b = d['subjects']
    rows = ''.join(f'<tr><th>{k}</th><td>{l}</td><td>{r}</td></tr>' for k, l, r in d['traits'])
    matrix = f"""<article><h3>Inherited traits</h3><table><thead><tr><th>Trait</th><th>{a}</th>
    <th>{b}</th></tr></thead><tbody>{rows}</tbody></table></article>"""
    stats = ''.join(f'<div><small>{k}</small><strong>{v}</strong></div>' for k, v in d['forecast'])
    prediction = f"""<article class="results"><h3>Offspring forecast</h3>
    <div class="stats">{stats}</div><p>{d['note']}</p></article>"""
    conditions = f"""<aside><h3>Growing conditions</h3><p>{d['conditions']}</p></aside>"""

    def record(i, title):
        content = ''.join(f'<li><span>{item[0]}</span><b>{item[i]}</b></li>' for item in d['traits'])
        return f'<article><h3>Parent 0{i}</h3><h2>{title}</h2><ul>{content}</ul></article>'

    pages = [f'{matrix}<div>{prediction}{conditions}</div>',
             f'{record(1,a)}{record(2,b)}<div>{prediction}{conditions}</div>',
             f'{prediction}<div>{matrix}{conditions}</div>']
    return ('Instrument table', 'Field notebook', 'Forecast first'), pages


def panels(d):
    items = ''.join(f'<li><span>{k}</span><b>{v}</b></li>' for k, v in d['rows'])
    info = f"""<article><h3>{d['section']}</h3><ul>{items}</ul></article>"""
    choices = ''.join(f'<li>{title}</li>' for title in d['choices'])
    menu = f"""<article class="choices"><ul>{choices}</ul></article>"""
    intro = f"""<aside><h2>{d['summary']}</h2><p>{d['note']}</p></aside>"""
    return ('Left navigation', 'Overview', 'Action panel'), [
        f'{menu}<div>{info}{intro}</div>', f'{intro}{info}{menu}', f'{info}<div>{menu}{intro}</div>']


def render(data, tokens):
    def safe(x):
        if isinstance(x, list):
            return [safe(i) for i in x]
        return escape(str(x))

    d = {k: safe(v) for k, v in data.items()}
    props = ''.join(f'--{k}:#{v};' for k, v in tokens.items() if isinstance(v, str))
    directions, pages = panels(d) if d.get('kind') == 'panel' else comparisons(d)
    cards = ''
    for i, body in enumerate(pages):
        cards += f"""<section id="v{i}" class="v{i}">
        <header><small>{d['location']}</small><small>0{i+1} &nbsp; / &nbsp; {directions[i]}</small></header>
        <div class="heading"><h1>{d['title']}</h1><em>{d['status']}</em></div>
        <main>{body}</main><footer><b>{d['goal']}</b><span>{d['action']} &nbsp; →</span></footer>
        </section>"""
    nav = ''.join(f'<a href="#v{i}">{i+1} · {title}</a>' for i, title in enumerate(directions))
    css = Path(__file__).with_name('concepts.css').read_text(encoding='utf8')
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>{d['title']} • concept review</title><style>:root{{{props}}}{css}</style>
    <body><nav><b>Concept review</b>{nav}</nav>{cards}</body></html>"""


def concepts(root, name):
    if not re.fullmatch('[a-z][a-z0-9_-]{0,49}', name):
        raise ValueError('Invalid screen id')
    ui = Path(root) / 'UI'
    data = json.loads((ui / 'screens' / (name+'.json')).read_text(encoding='utf8'))
    page = render(data, read(ui / 'theme.json')).encode('utf8')
    path = ui / 'reviews' / name / (sha256(page).hexdigest()[:12] + '.html')
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open('xb') as out:
            out.write(page)
    elif path.read_bytes() != page:
        raise ValueError('Existing review has hand edits. Preserve it and create a new revision.')
    return path


if __name__ == '__main__':
    print(concepts(Path.cwd(), sys.argv[1]))
