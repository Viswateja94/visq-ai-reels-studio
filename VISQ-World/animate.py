import bpy,sys,json,math
from pathlib import Path
out=Path(sys.argv[-1])
rows=json.loads((out/'timeline.json').read_text(encoding='utf8'))
s=bpy.context.scene
s.render.fps=30
s.render.fps_base=1
s.frame_start=1
s.frame_end=math.ceil((rows[-1]['end']+.25)*30)
def frame(t): return 1+round(t*30)
for rig in [x for x in s.objects if x.type=='ARMATURE']:
    idle=bpy.data.actions.get('Idle')
    if idle:
        base=rig.animation_data_create().nla_tracks.new().strips.new('Rest',1,idle)
        base.frame_end=max(2,s.frame_end)
        base.extrapolation='NOTHING'
for row in rows:
    name=row['actor']
    ob=bpy.data.objects.get(name)
    if not ob or ob.type!='MESH' or not ob.data.shape_keys: raise ValueError('Missing face mesh with shape keys: '+name)
    keys=ob.data.shape_keys.key_blocks
    def pose(label,f):
        for letter in 'ABCDEFGH':
            k=keys['VISQ_'+letter]
            k.value=float(letter==label)
            k.keyframe_insert(data_path='value',frame=f)
    pose('X',1)
    pose('X',max(1,frame(row['start'])-1))
    for cue in row['cues']:
        a=frame(row['start']+cue['start'])
        z=frame(row['start']+cue['end'])
        pose(cue['value'],a)
        if z>a+2: pose(cue['value'],z-2)
    pose('X',frame(row['end']))
    if row.get('motion'):
        rig=bpy.data.objects.get(name+'_Rig')
        action=bpy.data.actions.get(row['motion'])
        if rig and action:
            track=rig.animation_data_create().nla_tracks.new()
            strip=track.strips.new(action.name,frame(row['start']),action)
            strip.frame_end=frame(row['end'])
            strip.extrapolation='NOTHING'
        else: print('Motion skipped:',name,row['motion'])
    for feature in [row.get('emotion','Neutral'),'Blink']:
        if feature in keys:
            k=keys[feature]
            for fraction,val in ([(0,0),(.35,.5),(.92,0)] if feature!='Blink' else [(.4,0),(.44,1),(.49,0)]):
                k.value=val;k.keyframe_insert(data_path='value',frame=frame(row['start']+fraction*(row['end']-row['start'])))
for obj in s.objects:
    for mod in obj.modifiers:
        if mod.type=='CLOTH':
            mod.point_cache.frame_end=s.frame_end
            mod.show_viewport=mod.show_render=(out.parent.parent/'physics.on').is_file()
seq=s.sequence_editor_create()
strips=seq.strips if hasattr(seq,'strips') else seq.sequences
strips.new_sound('VISQ dialogue',str(out/'dialogue.wav'),1,1)
s.render.use_sequencer=False
s.frame_set(1)
s.render.use_file_extension=True
bpy.ops.wm.save_as_mainfile(filepath=str(out/'speech.blend'),compress=True)
