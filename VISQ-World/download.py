import json,hashlib,subprocess,sys,shutil,os,struct,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
os.chdir(Path(__file__).resolve().parent)
data=json.loads(Path('catalog.json').read_text(encoding='utf-8-sig'));packs=data['packs']
base='https://raw.githubusercontent.com/Papyszoo/CC0-Public-Domain-Models/'+data['commit']+'/packs/'
def item(args):
 p,(k,size,sha)=args
 dest=Path('Geometry')/p/(k+'.glb'); tmp=dest.with_suffix('.partial')
 def ok(f):
  if not f.exists() or f.stat().st_size!=size:return False
  h=hashlib.sha1(('blob %d\0'%size).encode())
  with f.open('rb') as src:
   if src.read(4)!=b'glTF':return False
   src.seek(0)
   for block in iter(lambda:src.read(1048576),b''):h.update(block)
  return h.hexdigest()==sha
 if ok(dest):return True
 dest.parent.mkdir(exist_ok=True,parents=True)
 for ver in [base,base.replace(data['commit'],'main')]:
  c=subprocess.run(['curl','-fsL','--max-time','180','--connect-timeout','15',ver+p+'/models/'+k+'/'+k+'.glb','-o',str(tmp)])
  if not c.returncode and ok(tmp):tmp.replace(dest);return True
 return False
def run(jobs,n=4):
 failed=[];size=sum(v[1] for p,v in jobs if not (Path('Geometry')/p/(v[0]+'.glb')).exists())
 print('Up to %.2f GB'%(size/1e9),flush=True)
 if shutil.disk_usage('.').free<size+300000000:raise RuntimeError('Not enough free space')
 with ThreadPoolExecutor(n) as pool:
  for i,(a,good) in enumerate(zip(jobs,pool.map(item,jobs)),1):
   if not good:failed.append(a[0]+'/'+a[1][0])
   if i%10==0 or i==len(jobs):print(i,'/',len(jobs),'missing',len(failed),flush=True)
 Path('missing.txt').write_text('\n'.join(failed))
if __name__=='__main__':
 key=' '.join(sys.argv[1:]) or input('Pack or search keyword (ALL for entire catalog): ').strip().lower()
 jobs=[(p,v) for p in packs for v in packs[p] if key and (key.lower()=='all' or key.lower() in p+'/'+v[0])]
 print(len(jobs),'models, %.2f GB total'%(sum(v[1] for p,v in jobs)/1e9))
 if jobs and input('Type YES to download: ')=='YES':run(jobs)
