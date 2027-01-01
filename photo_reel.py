"""Run in a disposable Blender background session."""
import bpy, subprocess, shutil, tempfile, datetime, os
from pathlib import Path
root = Path(__file__).resolve().parent
os.chdir(root)
for tool in ('ffmpeg','ffprobe'):
    if not shutil.which(tool):
        raise RuntimeError('Install FFmpeg including ffprobe and add its bin folder to PATH.')
media = root/'media'
media.mkdir(exist_ok=True)
photos = sorted(p for p in media.iterdir() if p.suffix.lower() in ('.jpg','.jpeg','.png'))
voice = next((media/f'voice.{ext}' for ext in ('wav','mp3','m4a') if (media/f'voice.{ext}').is_file()), None)
def logo(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.samples=8
    scene.cycles.use_denoising=False
    scene.render.resolution_x,scene.render.resolution_y=1260,2240
    scene.render.resolution_percentage=100
    scene.world=bpy.data.worlds.new('Midnight')
    scene.world.color=(.005,.009,.024)
    bpy.ops.object.camera_add(location=(0,0,10))
    scene.camera=bpy.context.object
    scene.camera.data.type='ORTHO'
    scene.camera.data.ortho_scale=9
    gold=bpy.data.materials.new('Gold')
    gold.diffuse_color=(.9,.48,.12,1)
    gold.metallic=.65
    gold.roughness=.32
    for string,size,y in [('VISQ',1.32,0),('O R I G I N A L S',.23,-.91)]:
        bpy.ops.object.text_add(location=(0,y,0))
        obj=bpy.context.object
        obj.data.body=string
        obj.data.align_x=obj.data.align_y='CENTER'
        obj.data.size=size
        obj.data.extrude=.06
        obj.data.bevel_depth=size*.012
        obj.data.materials.append(gold)
    for r in (2.05,2.12):
        bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=.014,major_segments=160)
        bpy.context.object.data.materials.append(gold)
    for x,y,power in [(-2,2,520),(2,-1,300)]:
        bpy.ops.object.light_add(type='AREA',location=(x,y,3))
        lamp=bpy.context.object.data
        lamp.energy=power
        lamp.size=3
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
def encode(*args):
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-filter_threads','2',*map(str,args)],check=True)
out=root/'output'
out.mkdir(exist_ok=True)
dest=out/datetime.datetime.now().strftime('VISQ-%Y%m%d-%H%M%S-%f.mp4')
seconds=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(voice)])) if voice else 4*max(1,len(photos))
frames=round(seconds*30)
if frames<max(1,len(photos)):
    raise ValueError('Too many images for this voiceover.')
with tempfile.TemporaryDirectory() as folder:
    tmp=Path(folder)
    if not photos:
        photos=[tmp/'intro.png']
        logo(photos[0])
    count=len(photos)
    for i,path in enumerate(photos):
        n=(i+1)*frames//count-i*frames//count
        fraction=f'on/{max(1,n-1)}'
        zoom='1.08-0.08*'+fraction if i%2 else '1+0.08*'+fraction
        vf=f"scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,setsar=1,zoompan=z='{zoom}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={n}:s=1080x1920:fps=30,format=yuv420p"
        encode('-i',path,'-vf',vf,'-frames:v',n,'-c:v','libx264','-threads',4,'-preset','veryfast','-crf',17,tmp/f'{i}.mp4')
    manifest=tmp/'clips.txt'
    manifest.write_text(''.join(f"file '{i}.mp4'\n" for i in range(count)),encoding='ascii')
    sound=['-i',voice] if voice else ['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
    encode('-f','concat','-i',manifest,*sound,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-ar',48000,'-b:a','192k','-af','apad','-t',frames/30,'-movflags','+faststart',dest)
print('Saved',dest)
