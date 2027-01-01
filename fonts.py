from pathlib import Path
from fontTools.ttLib import TTFont
from functools import lru_cache
TELUGU=['SreeKrushnadevaraya','Ramabhadra','Gidugu','Suravaram','Ramaraja','Ponnala']
@lru_cache(None)
def chars(file):
    with TTFont(file) as f: return set(f.getBestCmap())
def pick(text,main,face):
    letters={ord(c) for c in text if ord(c)>127 and c not in '\u200c\u200d\u200e\u200f'}
    options=[]
    if any(0xc00<=v<=0xc7f for v in letters):
        options.append(Path('assets', (face if main else 'Ramabhadra')+'.ttf'))
    options.extend(sorted(Path('assets').glob('Noto*Bold.ttf'),key=lambda f: (not f.name.startswith('NotoSerif' if main else 'NotoSans'),len(f.name))))
    options.extend(Path('assets').glob('*.ttf'))
    for f in options:
        if f.is_file() and letters<=chars(str(f)): return str(f)
    raise ValueError('Missing font. Use one script per line or add matching TTF in assets: '+text)
