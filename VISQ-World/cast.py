import voices
import os,sys,json,wave,subprocess,shutil,re
from pathlib import Path
from datetime import datetime
root=Path(__file__).resolve().parent
os.chdir(root)
def run(*args):
    subprocess.run(list(map(str,args)),check=True)
def main():
    job=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'story.json'
    rows=json.loads(job.read_text(encoding='utf-8-sig'))
    if not rows: raise ValueError('Empty story')
    lip=shutil.which('rhubarb') or next(Path('tools').rglob('rhubarb.exe'),None)
    if not lip: raise RuntimeError('Run SETUP first')
    out=job.parent/'output'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    out.mkdir(parents=True)
    time=0
    with wave.open(str(out/'dialogue.wav'),'wb') as mix:
        mix.setparams((1,2,48000,0,'NONE','NONE'))
        for i,row in enumerate(rows,1):
            raw=out/f'{i}.wav'
            if 'wav' in row: raw=job.parent/Path(row['wav'])
            else:
                voice=row['voice']
                if not re.fullmatch(r'[A-Za-z0-9_-]+',voice): raise ValueError(voice)
                voices.ensure(voice)
                run(sys.executable,'-m','piper','-m',Path('models')/(voice+'.onnx'),'-f',raw,'-s',str(int(row.get('speaker',0))),'--',row['text'])
            track=out/f'{i}-clean.wav'
            run('ffmpeg','-loglevel','error','-i',raw,'-ac','1','-ar','48000','-c:a','pcm_s16le',track)
            cues=out/f'{i}.json'
            run(lip,'-r','phonetic','-f','json','-o',cues,track)
            row['cues']=json.loads(cues.read_text(encoding='utf8'))['mouthCues']
            row['start']=time
            with wave.open(str(track),'rb') as src:
                n=src.getnframes()
                mix.writeframes(src.readframes(n)+bytes(24000))
                time+=n/48000
            row['end']=time
            time+=.25
    (out/'timeline.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
    print('Ready:',out.resolve())
    blend=job.parent/'cast.blend'

    b=shutil.which('blender') or next(Path(os.environ.get('ProgramFiles','C:/Program Files'),'Blender Foundation').glob('Blender */blender.exe'),None)
    if not b: raise RuntimeError('Blender missing. Audio and cues saved.')
    if not blend.exists():
        blend=out/'actors.blend'
        run(b,'--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python','ensemble.py','--',*dict.fromkeys(row['actor'] for row in rows),blend.resolve())
    run(b,'--background','--disable-autoexec',blend,'--python-exit-code','1','--python','animate.py','--',out.resolve())
if __name__=='__main__': main()
