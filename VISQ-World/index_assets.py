from pathlib import Path
from urllib.parse import quote
base = Path(__file__).resolve().parent / 'MyAssets'
exts = set('png jpg jpeg webp tiff tif exr hdr glb gltf blend obj mtl bin fbx dae abc usd usda usdc usdz ply stl bvh vrm'.split())
lines = ['# VISQ personal assets', '', 'Only files added by the owner are listed here.', '']
large = []
for p in sorted(base.rglob('*')):
    if not p.is_file() or not p.resolve().is_relative_to(base.resolve()) or p.suffix[1:].lower() not in exts:
        continue
    name = p.relative_to(base).as_posix()
    size = p.stat().st_size
    if size >= 100*1024**2:
        large.append(name)
    lines.append('- ['+quote(name, safe="/ ._-")+']('+quote(name)+f') · {size/1048576:.2f} MiB')
(base/'INDEX.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Indexed',len(lines)-4,'files')
for name in large:
    print('Keep out of normal Git commits. Configure Git LFS first:',name)
