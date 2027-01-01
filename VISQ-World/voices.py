import json,hashlib,subprocess,sys,zipfile,shutil
from pathlib import Path
D=json.loads(Path('voices.json').read_text(encoding='utf-8-sig'))
def get(url,p,size,digest):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    def ok(q):
        if not q.exists() or (size and q.stat().st_size!=size): return False
        with q.open('rb') as f:return hashlib.file_digest(f,'sha256' if len(digest)==64 else 'md5').hexdigest()==digest
    if ok(p):return
    tmp=p.with_name(p.name+'.partial')
    print('Getting',p,flush=True)
    subprocess.run(['curl','-fsSL','--retry','2','--max-time','600',url,'-o',str(tmp)],check=True)
    if not ok(tmp):raise ValueError('Download mismatch. Check upstream '+url)
    tmp.replace(p)
def ensure(k):
    if k not in D:raise ValueError('Unknown voice. See VOICES.tsv: '+k)
    for path,m in D[k]['files'].items():
        dest='models/'+(k+'.txt' if path.endswith('MODEL_CARD') else path.split('/')[-1])
        get('https://huggingface.co/rhasspy/piper-voices/resolve/main/'+path,dest,m['size_bytes'],m['md5_digest'])
def setup():
    get('https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-Windows.zip','tools/r.zip',0,'62fa416a8d5e382a3828ee4bef358ce520d0b4cabdeaea75a7ac266d098d1fe3')
    with zipfile.ZipFile('tools/r.zip') as z:z.extractall('tools')
    ensure('te_IN-padmavathi-medium')
    ensure('te_IN-venkatesh-medium')
    print('Setup complete. Run OPEN.bat')
if __name__=='__main__':
    if sys.argv[1]=='setup':setup()
    else:
        chosen={}
        for k,v in D.items():
            lang=v['language']['family']
            if lang not in chosen or (v['quality']=='medium' and D[chosen[lang]]['quality']!='medium'):chosen[lang]=k
        def pack(keys):
            print('Approx MB',sum(m['size_bytes'] for k in keys for m in D[k]['files'].values())//1000000)
            if input('Download once? Type YES: ')!='YES':return
            errors=[]
            for k in keys:
                try:ensure(k)
                except Exception as e:print(e);errors.append(k)
            print('Missing:',errors)
        if sys.argv[1]=='world':pack(list(chosen.values()))
        else:pack([k for k in D if '_IN-' in k or k in ['en_US-lessac-medium','ur_PK-fasih-medium','ne_NP-chitwan-medium']])
