import json
from pathlib import Path
import sys,gzip,random,colorsys
root=Path(__file__).resolve().parent
import os
os.chdir(root/'data')
dest=Path(sys.argv[-1]).resolve() if '--' in sys.argv else root/'Ensemble.blend'
spec=json.loads((root/'presets.json').read_text(encoding='utf-8-sig'))
chosen=sys.argv[sys.argv.index('--')+1:-1] if '--' in sys.argv else ['Village-001','Office-002','Child-001','Royal-002']
assert 1<=len(chosen)<=10 and len(set(chosen))==len(chosen) and not dest.exists()
import bpy as b,json,math as m,os
from mathutils import Vector,Quaternion
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.render.fps=30
rig=json.load(open('rig.game_engine.json'));weights=json.load(open('weights.game_engine.json'))['weights']
groups={};v=[];f=[]
for l in open('base.obj'):
 if l.startswith('v '):
  x,z,y=map(float,l.split()[1:]);v.append((x*.1,-y*.1,z*.1))
 if l.startswith('g '):group=l.split()[1]
 if l.startswith('f '):groups.setdefault(group,set()).update(int(t.split('/')[0])-1 for t in l.split()[1:])
 if l.startswith('f ') and group=='body':f.append([int(t.split('/')[0])-1 for t in l.split()[1:]])
def mat(n,c):
 a=b.data.materials.new(n);a.diffuse_color=(*c,1);return a
dark=mat('Espresso',(.026,.012,.009));white=mat('Ivory',(.84,.78,.67));gold=mat('Ochre',(.95,.47,.06))
def mesh(n,vs,fs,ma,parent):
 d=b.data.meshes.new(n);d.from_pydata(vs,[],fs);d.update();o=b.data.objects.new(n,d);s.collection.objects.link(o);o.parent=parent
 d.materials.append(ma)
 for p in d.polygons:p.use_smooth=True
 return o
def bind(o,r,bone):
 g=o.vertex_groups.new(name=bone);g.add(list(range(len(o.data.vertices))),1,'REPLACE');o.modifiers.new('Follow','ARMATURE').object=r
def ball(n,loc,scale,ma):
 b.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=loc)
 o=b.context.object;o.name=n;o.scale=scale;b.ops.object.transform_apply(location=True,rotation=True,scale=True)
 o.parent=r;o.data.materials.append(ma);bind(o,r,'head')
 for p in o.data.polygons:p.use_smooth=True
def fabric(n,w,y,z,h,bone,ma):
 vs=[];fs=[]
 for j in range(15):
  for i in range(9):
   vs.append(((i-4)*w/8,y+.003*m.sin(i*2)+.003*j,z-j*h/14))
   a=j*9+i
   if i*j:fs.append((a-10,a-9,a,a-1))
 o=mesh(n,vs,fs,ma,r);bind(o,r,bone)
 o.vertex_groups.new(name='Pins').add(list(range(18)),1,'REPLACE')
 mod=o.modifiers.new('Enable for simulation','CLOTH');mod.settings.vertex_group_mass='Pins';mod.settings.quality=5
 mod.show_viewport=False;mod.show_render=False
 o.modifiers.new('Thickness','SOLIDIFY').thickness=.002
orig=v
def delta(k):
 with gzip.open(k+'.target.gz','rt') as h:
  for l in h:
   if l.startswith('#') or not l.strip():continue
   i,x,z,y=map(float,l.split());yield int(i),Vector((x,-y,z))*.1
def center(group):
 return sum((v[i] for i in groups[group]),Vector())/len(groups[group])
for ix,name in enumerate(chosen):
 cfg=spec[name];age=cfg['age'];role=name.split('-')[0];rnd=random.Random(name)
 v=list(map(Vector,orig))
 for k,strength in cfg['morphs'].items():
  for i,offset in delta(k):v[i]+=offset*strength
 for t in rig.values():
  for part in ('head','tail'):
   h=t[part]
   if 'cube_name' in h:h['default_position']=center(h['cube_name'])

 a=b.data.armatures.new(name);r=b.data.objects.new(name+'_Rig',a);s.collection.objects.link(r);b.context.view_layer.objects.active=r;r.select_set(True)
 b.ops.object.mode_set(mode='EDIT')
 for k,t in rig.items():
  e=a.edit_bones.new(k);e.head=t['head']['default_position'];e.tail=t['tail']['default_position'];e.roll=t['roll']
 for k,t in rig.items():
  if t['parent']:a.edit_bones[k].parent=a.edit_bones[t['parent']]
 b.ops.object.mode_set(mode='OBJECT')
 skin=mat(name+' Skin',cfg['skin']);shirt=mat(name+' garment',cfg['shirt'])
 hair=mat(name+' Hair',(.36,.33,.31) if age=='old' else (.028,.012,.008))
 o=mesh(name,v[:13380],f,skin,r)
 for ma in [shirt,mat(name+' trousers',(.022,.04,.09)),gold,hair]:o.data.materials.append(ma)
 for p in o.data.polygons:
  x,y,z=sum((Vector(orig[i]) for i in p.vertices),Vector())/len(p.vertices);x=abs(x)
  if z<.595 and x<.39 and z>-.015:p.material_index=1
  if z<-.015 and x<.30:p.material_index=2
  if -.026<z<-.007 and x<.26:p.material_index=3
  if z>.785+.34*(y+.15) or (z>.65 and y>-.026):p.material_index=4
 for k,arr in weights.items():
  g=o.vertex_groups.new(name=k)
  for idx,w in arr:
   if idx<13380:g.add([idx],w,'REPLACE')
 o.modifiers.new('Body','ARMATURE').object=r
 o.modifiers.new('Collision','COLLISION')
 o.shape_key_add(name='Basis')
 units=['eye-left-closure', 'eye-left-opened-up', 'eye-left-slit', 'eye-right-closure', 'eye-right-opened-up', 'eye-right-slit', 'eyebrows-left-down', 'eyebrows-left-extern-up', 'eyebrows-left-inner-up', 'eyebrows-left-up', 'eyebrows-right-down', 'eyebrows-right-extern-up', 'eyebrows-right-inner-up', 'eyebrows-right-up', 'mouth-compression', 'mouth-corner-puller', 'mouth-depression-retraction', 'mouth-depression', 'mouth-elevation', 'mouth-eversion', 'mouth-open', 'mouth-parling', 'mouth-part-later', 'mouth-protusion', 'mouth-pursing', 'mouth-retraction', 'mouth-upward-retraction', 'neck-platysma', 'nose-compression', 'nose-depression', 'nose-left-dilatation', 'nose-left-elevation', 'nose-right-dilatation', 'nose-right-elevation']
 expressions={'Smile':{'mouth-corner-puller':.85,'mouth-upward-retraction':.25},'Blink':{'eye-left-closure':1,'eye-right-closure':1},
 'Surprise':{'mouth-open':.75,'eye-left-opened-up':.5,'eye-right-opened-up':.5,'eyebrows-left-up':.65,'eyebrows-right-up':.65},
 'Frown':{'eyebrows-left-down':.8,'eyebrows-right-down':.8,'mouth-depression':.5},
 'Sad':{'mouth-depression':.6,'eyebrows-left-inner-up':.7,'eyebrows-right-inner-up':.7},
 'Squint':{'eye-left-slit':.75,'eye-right-slit':.75},
 'Snarl':{'nose-left-elevation':.7,'nose-right-elevation':.65,'mouth-elevation':.5}}
 for letter,key in zip('ABCDEFGH',['compression','part-later','open','open','protusion','pursing','retraction','eversion']):
  expressions['VISQ_'+letter]={'mouth-'+key:.4 if letter=='C' else .82}
 for label,parts in [*[(u,{u:1}) for u in units],*expressions.items()]:
  key=o.shape_key_add(name=label)
  for u,amount in parts.items():
   for i,offset in delta(u):
    if i<13380:key.data[i].co+=offset*amount
 for side in ['l','r']:
  eye=center('joint-'+side+'-eye')
  scale=(center('helper-'+side+'-eye')-eye).length
  ball('Eye',eye,(.014,.014,.014),white);ball('Iris',eye+Vector((0,-.013,0)),(.006,.002,.006),dark)
 top=max(q.z for q in v[:13380]);eyez=eye.z
 h=top-eyez
 back=max(q.y for q in v[:13380] if q.z>eyez)
 front=min(q.y for q in v[:13380] if q.z>eyez)
 cy=(back+front)/2
 def hat(n,z,w,depth,height,color):ball(n,(0,cy,top+z),(w,depth,height),color)
 hat('Hair',-.034,.084,(back-front)*.51,.046,hair)
 if cfg['gender']=='female':ball('Bun',(0,back,eyez+.035),(.046,.045,.046),hair)
 if role in ('Royal','Fantasy','Devotional'): 
  hat('Diadem',-.015,.095,.117,.029,gold)
  hat('Crest',.027,.061,.076,.056,gold)
  hat('Finial',.085,.016,.017,.025,gold)
 elif role=='Uniform':
  hat('Cap',-.006,.098,.125,.043,shirt)
  ball('Visor',(0,front,top-.038),(.083,.065,.008),dark)
 elif role=='Village':hat('Head wrap',-.01,.096,.117,.036,shirt)
 elif role=='Office':
  for side in ['l','r']:
   c=center('joint-'+side+'-eye');ball('Lens',c+Vector((0,-.033,0)),(.025,.003,.017),dark)
 elif role=='Horror':
  for side in ['l','r']:
   ball('Glow',center('joint-'+side+'-eye')+Vector((0,-.016,0)),(.005,.003,.006),mat('Ember',(.94,.04,.01)))
 elif role=='Saint':
  ball('Beard',(0,front+.045,eyez-.12),(.057,.035,.086),hair)
 fabric(name+' Hair lock',.055,back+.01,eyez,.14,'head',hair)
 fabric(name+' Scarf',.14,back+.055,eyez-.20,.30,'spine_03',gold)
 r.location=((ix-(len(chosen)-1)/2)*1.04,0,-min(q.z for q in v[:13380]))
 for side,sg in [('l',1),('r',-1)]:
  p=r.pose.bones['upperarm_'+side];p.rotation_quaternion=Quaternion(p.bone.matrix_local.to_3x3().inverted()@Vector((0,1,0)),sg*.62)
 if ix:continue
 for motion in ['Talk','Walk','Sit','Nod','Idle','Stroll','March','Run','ShakeHead']:
  act=b.data.actions.new(motion);act.use_fake_user=True;act.asset_mark();r.animation_data_create().action=act
  for j in range(17):
   t=j/16;u=m.sin(t*m.tau);bent=min(1,t*2);fr=1+3*j
   def turn(k,ang,axis=(1,0,0)):
    p=r.pose.bones[k];p.rotation_mode='QUATERNION';p.rotation_quaternion=Quaternion(p.bone.matrix_local.to_3x3().inverted()@Vector(axis),ang);p.keyframe_insert('rotation_quaternion',frame=fr)
   turn('head',.17*u if motion=='Nod' else .044*u)
   turn('spine_03',.025*u)
   if motion=='ShakeHead':turn('head',.34*u,(0,0,1))
   for side,sg in [('l',1),('r',-1)]:
    turn('upperarm_'+side,sg*.62,(0,1,0))
    turn('lowerarm_'+side,-.82-.25*u if motion=='Talk' and sg==1 else -.16)
    turn('thigh_'+side,(-{'Walk':.45,'Run':.78,'Stroll':.28,'March':.59}[motion]*sg*u if motion in ('Walk','Run','Stroll','March') else -1.45*bent if motion=='Sit' else 0))
    turn('calf_'+side,(.95 if motion=='Run' else .54)*max(0,sg*u) if motion in ('Walk','Run','Stroll','March') else 1.45*bent if motion=='Sit' else 0)
   p=r.pose.bones['pelvis'];p.location=p.bone.matrix_local.to_3x3().inverted()@Vector((0,.34*bent,-.36*bent)) if motion=='Sit' else Vector();p.keyframe_insert('location',frame=fr)
  r.animation_data_clear()
  for p in r.pose.bones:p.matrix_basis.identity()
 for side,sg in [('l',1),('r',-1)]:
  p=r.pose.bones['upperarm_'+side];p.rotation_quaternion=Quaternion(p.bone.matrix_local.to_3x3().inverted()@Vector((0,1,0)),sg*.62)
b.ops.object.camera_add(location=(0,-max(4.7,len(chosen)*1.65),1.21));cam=b.context.object;cam.rotation_euler=(Vector((0,0,.855))-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
b.ops.object.light_add(type='AREA',location=(-1,-3,3));lamp=b.context.object;lamp.data.energy=260;lamp.data.size=3;lamp.rotation_euler=(Vector((0,0,1))-lamp.location).to_track_quat('-Z','Y').to_euler()
s.world=b.data.worlds.new('Studio');s.world.color=(.15,.16,.2)
s.render.resolution_x=1920;s.render.resolution_y=1080
b.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
