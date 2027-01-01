"""Blender background only. Requires a selected mesh name with a jawOpen shape key."""
import bpy,sys,subprocess,array,math
from pathlib import Path
obj,voice,destination=sys.argv[sys.argv.index('--')+1:]
if Path(destination).exists() or not destination.endswith('.blend'): raise ValueError('Use a NEW .blend path')
sc=bpy.context.scene
key=bpy.data.objects[obj].data.shape_keys.key_blocks['jawOpen']
raw=subprocess.check_output(['ffmpeg','-loglevel','error','-i',voice,'-ac','1','-ar','16000','-f','s16le','-'])
samples=array.array('h',raw)
step=16000*sc.render.fps_base/sc.render.fps
levels=[]
for i in range(math.ceil(len(samples)/step)):
    block=samples[round(i*step):round((i+1)*step)]
    levels.append(math.sqrt(sum(x*x for x in block)/max(1,len(block))))
peak=max(100,sorted(levels)[int(.95*len(levels))])
value=0
for i,v in enumerate(levels+[0,0,0]):
    value=.35*value+.65*max(0,min(.8,v/peak-.07))
    key.value=value
    key.keyframe_insert(data_path='value',frame=sc.frame_start+i)
sc.frame_end=max(sc.frame_end,sc.frame_start+len(levels))
bpy.ops.wm.save_as_mainfile(filepath=str(Path(destination).resolve()))
