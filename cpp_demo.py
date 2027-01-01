"""Render four specific C++ studies to MP4 with a local C++17 compiler."""
import sys, subprocess as sp, tempfile, shutil, os, datetime
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
src=Path('packs/petergpt/skills/code-to-video-cpp/library/source/01').resolve()
compiler=shutil.which('g++') or shutil.which('clang++')
if not compiler or not shutil.which('ffmpeg'): raise SystemExit('Install g++ or clang++ and FFmpeg first.')
choice={'1':'1','32':'2','42':'3','55':'4'}.get(sys.argv[1] if len(sys.argv)>1 else '1','')
if choice not in ('1','2','3','4'): raise SystemExit('Choose gallery ID 1, 32, 42 or 55')
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/('film.exe' if os.name=='nt' else 'film')
    entry=Path(tmp)/'entry.cpp'
    entry.write_text('''#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#include <cstdio>
struct PipeMode{PipeMode(){_setmode(_fileno(stdout),_O_BINARY);}};
static PipeMode binaryOutput;
#endif
#include "main.cpp"
''')
    sp.run([compiler,'-std=c++17','-O2','-I',str(src),str(entry),'-o',str(exe)],check=True)
    out=Path('output')/datetime.datetime.now().strftime('Study'+choice+'-%Y%m%d-%H%M%S.mp4')
    out.parent.mkdir(exist_ok=True)
    with sp.Popen([str(exe),'abcd'[int(choice)-1],'640','360','0','144'],stdout=sp.PIPE) as film:
        try:
            sp.run(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','640x360','-r','24','-i','pipe:0','-c:v','libx264','-crf','17','-pix_fmt','yuv420p',str(out)],stdin=film.stdout,check=True)
        finally: film.stdout.close()
        if film.wait(): raise RuntimeError('Renderer failed')
    print(out)
