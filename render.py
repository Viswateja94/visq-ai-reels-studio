import subprocess as sp, tempfile, datetime, os, json, sys, shutil
from pathlib import Path
from titles import title
os.chdir(Path(__file__).resolve().parent)
def info(file):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(file)]))
def audio(p):
    return any(s['codec_type']=='audio' for s in info(p)['streams'])
def run(cfg):
    if not all(shutil.which(t) for t in ['ffmpeg','ffprobe']): raise RuntimeError('Install FFmpeg and reopen app.')
    w,h=map(int,cfg['size'].lower().split('x'))
    if min(w,h)<360 or max(w,h)>4096 or w%2 or h%2: raise ValueError('Use even pixel sizes 360 to 4096')
    src=Path(cfg['video']).resolve()
    source_duration=float(info(src)['format']['duration'])
    d=float(cfg.get('duration',source_duration))
    if d<=0 or d>source_duration+.1: raise ValueError('Requested duration exceeds source video.')
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-i',str(src)]
    graph=[]
    n=0
    def add(path,opts=()):
        nonlocal n
        n+=1
        cmd.extend([*opts,'-i',str(path)])
        return n
    with tempfile.TemporaryDirectory() as tmp:
        base=f'[0:v]tpad=stop_mode=clone:stop_duration={max(0,d-source_duration)},fps=30,setsar=1'
        fill=f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}'
        if cfg.get('fit')=='crop':
            graph.append(base+','+fill+'[v0]')
        else:
            graph.append(base+f',split[b][f];[b]scale={w//4}:{h//4}:force_original_aspect_ratio=increase,crop={w//4}:{h//4},boxblur=14:2,eq=brightness=-0.17,scale={w}:{h},setsar=1[bg];[f]scale={w}:{h}:force_original_aspect_ratio=decrease,setsar=1[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1[v0]')
        tracks=[]
        voice_label=None
        bgm_label=None
        def track(i,fx):
            label='a'+str(len(tracks))
            graph.append(f'[{i}:a:0]aresample=48000,{fx}[{label}]')
            tracks.append('['+label+']')
            return label
        if cfg.get('voice'):
            if float(info(cfg['voice'])['format']['duration'])>d+.1: raise ValueError('Voice exceeds video duration. Extend the edit first.')
            voice_label=track(add(cfg['voice']),'volume=1')
        elif cfg.get('source_audio') and audio(src):
            voice_label=track(0,'volume=1')
        if cfg.get('bgm'):
            level=float(cfg.get('gain',-17))
            bgm_label=track(add(cfg['bgm'],['-stream_loop','-1']),f'atrim=duration={d},volume={level}dB,afade=t=out:st={max(0,d-.65)}:d=0.65')
        last='v0'
        for j,row in enumerate(cfg['titles']):
            start,end,pos,line,sub=row
            a,b=float(start),float(end)
            if not 0<=a<b<=d+.05: raise ValueError(f'Title {j+1} outside video ({d:.2f}s)')
            pic=Path(tmp)/f'{j}.png'
            title(line,sub,w,h,pic,cfg['font'])
            i=add(pic,['-loop','1','-framerate','30','-t',str(b-a+.1)])
            y={'top':.23,'middle':.5,'bottom':.74}[pos]
            t=min(.22,(b-a)/3)
            graph.append(f'[{i}:v]format=rgba,fade=t=in:d={t}:alpha=1,fade=t=out:st={b-a-t}:d={t}:alpha=1,setpts=PTS+{a}/TB[p{j}]')
            graph.append(f"[{last}][p{j}]overlay=x=(W-w)/2:y='H*{y}-h/2+{min(w,h)*.04}*pow(max(0,1-(t-{a})/{t}),2)':enable='between(t,{a},{b})':eof_action=pass[v{j+1}]")
            last=f'v{j+1}'
            if cfg.get('effects') and 'fx_cues' not in cfg:
                for fx,offset,gain in [('whoosh',-.28,-10),('hit',.09,-12)]:
                    idx=add(cfg.get(fx) or 'assets/'+fx+'.wav')
                    track(idx,f'volume={gain}dB,adelay={int(max(0,a+offset)*1000)}:all=1')
        if cfg.get('effects'):
            for cue in cfg.get('fx_cues',[]):
                fx=cue['effect']
                if fx not in ('whoosh','hit'): raise ValueError(f'Unsupported effect: {fx}')
                at=float(cue['time'])
                if not 0<=at<d: raise ValueError(f'Sound effect time outside video: {at}')
                idx=add(cfg.get(fx) or 'assets/'+fx+'.wav')
                gain=float(cue.get('gain_db',-12))
                track(idx,f'volume={gain}dB,adelay={int(at*1000)}:all=1')
        if not tracks:
            track(add('anullsrc=r=48000:cl=stereo',['-f','lavfi']),'anull')
        if voice_label and bgm_label:
            graph.append(f'[{voice_label}]asplit=2[voice_mix][voice_key]')
            graph.append(f'[{bgm_label}][voice_key]sidechaincompress=threshold=0.035:ratio=5:attack=20:release=300[ducked]')
            tracks[tracks.index(f'[{voice_label}]')]='[voice_mix]'
            tracks[tracks.index(f'[{bgm_label}]')]='[ducked]'
        graph.append(''.join(tracks)+f'amix=inputs={len(tracks)}:duration=longest:normalize=0,alimiter=limit=0.94,apad,atrim=duration={d}[mix]')
        out=Path(cfg['output']) if cfg.get('output') else Path('output')/datetime.datetime.now().strftime(f'VISQ-{w}x{h}-%Y%m%d-%H%M%S-%f.mp4')
        out.parent.mkdir(parents=True,exist_ok=True)
        sp.run(cmd+['-filter_complex_threads','3','-filter_complex',';'.join(graph),'-map',f'[{last}]','-map','[mix]','-t',str(d),'-c:v','libx264','-threads','5','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-ac','2','-ar','48000','-b:a','192k','-movflags','+faststart',str(out)],check=True)
        return out.resolve()
if __name__=='__main__': print(run(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))))
