import os,re,json,zipfile,hashlib,subprocess,io,shutil
from pathlib import Path
from collections import Counter
from PIL import Image,ImageOps,ImageFilter,ImageFont,ImageDraw,features
def run(*args,**kw):
    subprocess.run(args,check=True,**kw)
def fetch(url,path):
    run('curl','-fsSL','--retry','3','--max-time','300',url,'-o',path)
out=Path('visq-out')
out.mkdir(exist_ok=True)
repo=os.environ.get('GITHUB_REPOSITORY','Viswateja94/visq-ai-reels-studio')
if not Path('release.json').exists() or os.getenv('GITHUB_ACTIONS'):
    fetch(f'https://api.github.com/repos/{repo}/releases/tags/assets-v1.0','release.json')
packs={a['name']:a for a in json.load(open('release.json'))['assets'] if a['name'].lower().endswith('.zip')}
def archive(name):
    a=packs[name]
    path=Path('pack-'+str(a['id'])+'.zip')
    if not path.exists(): fetch(a['browser_download_url'],path)
    with path.open('rb') as f:
        if a.get('digest')!='sha256:'+hashlib.file_digest(f,'sha256').hexdigest():
            raise ValueError('Digest mismatch '+name)
    return zipfile.ZipFile(path)
if os.getenv('MODE')=='inventory':
    index={}
    for name in packs:
        with archive(name) as z:
            entries=[i.filename for i in z.infolist() if not i.is_dir()]
            index[name]=dict(formats=dict(Counter(Path(p).suffix.lower() for p in entries)),files=entries)
    (out/'inventory.json').write_text(json.dumps(index,ensure_ascii=False,indent=2))
    raise SystemExit(0)
if os.getenv('MODE')!='render':
    raise ValueError('Choose MODE=inventory or MODE=render.')
aliases={'చెట్ట':'trees','అడవి':'forests','గ్రామ':'village','ఊరు':'village','పల్లె':'village','గుడి':'temples','ఆలయ':'temples','పక్ష':'birds','పువ్వ':'flowers','పూల':'flowers','దేవుడ':'god','అమ్మ':'female','తల్లి':'female','బాల':'childrens','పిల్ల':'childrens','భోజన':'food','అన్నం':'food','ఇల్లు':'houses','నగర':'city','రోడ్డు':'road','రైలు':'trains','పోలీస':'police','జంతు':'animals','వంట':'kitchen'}
def words(s):
    return {w.rstrip('s') for w in re.findall('[a-z]{3,}',s.lower())}
def scene(line):
    hint,sep,s=line.partition('::')
    s=s.strip()
    keys=words(hint) if sep else words(s+' '+' '.join(v for k,v in aliases.items() if k in s))
    if not s or len(s)>90: raise ValueError('Use 1 to 90 characters per caption')
    safe=[p for p in packs if 'political' not in p.lower()]
    p=max(safe,key=lambda x:(len(keys & words(x)),-len(x)))
    if not keys & words(p): raise ValueError('Add a pack keyword e.g. trees :: '+s)
    return p,keys,s
scenes=[scene(x) for x in os.environ['STORY'].split('|') if x.strip()]
if not 1<=len(scenes)<=12: raise ValueError('Use 1 to 12 scenes')
voice=Path(os.environ.get('VOICE_FILE','')).expanduser()
if not voice.is_file(): raise FileNotFoundError('Set VOICE_FILE to an original recording on this local runner.')
voice=voice.resolve()
if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): raise RuntimeError('Install FFmpeg and ffprobe.')
duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(voice)]))
if duration<=0: raise ValueError('Original voice recording has no usable duration.')
frame_count=round(duration*30)
weights=[max(1,len(re.findall(r'[^\W_]+',caption,re.UNICODE))) for _,_,caption in scenes]
if len(scenes)>frame_count: raise ValueError('There are more scenes than available voice-over frames.')
if not features.check('raqm'): raise RuntimeError('Telugu shaping requires RAQM')
used=set()
log=[]
weighted=0
start_frame=0
for n,(p,keys,s) in enumerate(scenes):
    with archive(p) as z:
        def rank(i):
            w=words(i.filename)
            return (i.filename not in used,len(keys&w)-len(w&{'logo','icon','set','collection','sheet','pattern','sprite'}),min(i.file_size,1000000))
        for i in sorted(z.infolist(),key=rank,reverse=True):
            if not i.filename.lower().endswith(('.jpg','.jpeg','.webp','.png')) or i.file_size>20000000: continue
            try:
                im=Image.open(io.BytesIO(z.read(i)),formats=['JPEG','PNG','WEBP'])
                if im.width*im.height>20000000: continue
                im=ImageOps.exif_transpose(im).convert('RGBA')
                break
            except (OSError,ValueError,Image.DecompressionBombError): continue
        else: raise ValueError('No usable raster image in '+p)
    used.add(i.filename)
    log.append(dict(pack=p,image=i.filename,caption=s))
    bg=Image.new('RGB',im.size,'#faf5e9')
    bg.paste(im,mask=im.getchannel('A'))
    frame=ImageOps.fit(bg,(1080,1920)).filter(ImageFilter.GaussianBlur(50))
    frame=Image.blend(frame,Image.new('RGB',frame.size,'#09152a'),.73)
    pic=ImageOps.contain(bg,(1000,1160))
    frame.paste(pic,((1080-pic.width)//2,780-pic.height//2))
    draw=ImageDraw.Draw(frame)
    for size in range(82,39,-2):
        font=ImageFont.truetype('assets/Ramabhadra.ttf',size)
        lines=['']
        for word in s.split():
            line=(lines[-1]+' '+word).strip()
            if draw.textlength(line,font=font)>960: lines.append(word)
            else: lines[-1]=line
        if len(lines)<=3 and max(draw.textlength(x,font=font) for x in lines)<=960: break
    else: raise ValueError('Shorten caption '+s)
    draw.rounded_rectangle((483,1410,597,1417),3,fill='#ffcb71')
    for j,x in enumerate(lines):
        draw.text((540,1510+j*115),x,font=font,anchor='mm',fill='white',stroke_width=2,stroke_fill='#132035')
    frame.save('frame.png')
    weighted+=weights[n]
    end_frame=frame_count if n==len(scenes)-1 else round(frame_count*weighted/sum(weights))
    scene_frames=end_frame-start_frame
    if scene_frames<1: raise ValueError('Scene timing is shorter than one video frame.')
    motion=n%4
    horizontal=(-1 if motion in (0,2) else 1)*0.025
    vertical=(-1 if motion<2 else 1)*0.02
    zoom=f"1+0.06*on/{scene_frames}"
    x=f"iw/2-iw/zoom/2+{horizontal}*iw*on/{scene_frames}"
    y=f"ih/2-ih/zoom/2+{vertical}*ih*on/{scene_frames}"
    run('ffmpeg','-loglevel','error','-y','-loop','1','-framerate','30','-i','frame.png',
        '-vf',f"zoompan=z='{zoom}':x='{x}':y='{y}':d=1:s=1080x1920:fps=30,eq=contrast=1.06:saturation=1.08,format=yuv420p",
        '-frames:v',str(scene_frames),'-an','-c:v','libx264','-preset','veryfast',
        '-pix_fmt','yuv420p',f'part{n}.mp4')
    start_frame=end_frame
Path('parts.txt').write_text(''.join(f'file part{n}.mp4\n' for n in range(len(log))))
run('ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i','parts.txt',
    '-i',str(voice),'-map','0:v:0','-map','1:a:0','-t',str(frame_count/30),
    '-r','30','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p',
    '-c:a','aac','-ar','48000','-movflags','+faststart',out/'VISQ.mp4')
(out/'selection.json').write_text(json.dumps(log,ensure_ascii=False,indent=2))
