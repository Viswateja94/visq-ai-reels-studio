import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import json,os,sys,subprocess
from pathlib import Path
from datetime import datetime
from voices import D
root=tk.Tk();root.title('VISQ   /   World');root.geometry('975x620')
w=ttk.Frame(root,padding=20);w.pack(fill='both',expand=True)
ttk.Label(w,text='VISQ     /     Dialogue studio',font=('Segoe UI',18)).pack(anchor='w')
ttk.Label(w,text='Select a voice and write one line in its language. Add each line, then build.').pack(anchor='w',pady=8)
bar=ttk.Frame(w);bar.pack(fill='x')
def box(values,default,width):
 c=ttk.Combobox(bar,values=values,state='readonly',width=width);c.set(default);c.pack(side='left',padx=4);return c
actor=box(list(json.loads(Path('presets.json').read_text(encoding='utf-8-sig'))),'Village-003',17)
motion=box(['Talk','Nod','Idle','Walk','Sit','March','Stroll','Run','ShakeHead'],'Talk',9)
lang=box(sorted(set(v['language']['name_english'] for v in D.values())),'Telugu',16)
voice=box([],'te_IN-padmavathi-medium',34)
def change(e=None):
 ids=[k for k,v in D.items() if v['language']['name_english']==lang.get()]
 voice['values']=ids;voice.set(ids[0])
change();voice.set('te_IN-padmavathi-medium');lang.bind('<<ComboboxSelected>>',change)
line=tk.Text(w,height=3,font=('Nirmala UI',13));line.pack(fill='x',pady=10)
buttons=ttk.Frame(w);buttons.pack(fill='x')
rows=[]
listing=tk.Listbox(w,font=('Nirmala UI',11));listing.pack(fill='both',expand=True,pady=10)
def refresh():
 listing.delete(0,'end')
 for r in rows:listing.insert('end',f"{r['actor']}  /  {r['emotion']}   /   {r['motion']}   /   {r.get('voice','WAV')}     {r.get('text',r.get('wav'))}")
def add(wav=False):
 r=dict(actor=actor.get(),motion=motion.get())
 if wav:
  p=filedialog.askopenfilename(filetypes=[('Audio','*.wav')])
  if not p:return
  r['wav']=p
 else:
  t=line.get('1.0','end').strip()
  if not t:return
  r.update(voice=voice.get(),text=t);line.delete('1.0','end')
 r['emotion']=emotion.get();rows.append(r);refresh()
def remove():
 if listing.curselection():rows.pop(listing.curselection()[0]);refresh()
def build():
 if line.get('1.0','end').strip():add()
 if len(set(r['actor'] for r in rows))>10:return messagebox.showinfo('VISQ','Use up to ten actors per scene.')
 if not rows:return messagebox.showinfo('VISQ','Add a line first.')
 folder=Path('projects')/datetime.now().strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True)
 job=folder/'story.json';job.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
 if physics.get():(folder/'physics.on').touch()
 root.withdraw()
 try:
  subprocess.run([sys.executable,'cast.py',str(job)],check=True)
  os.startfile(str(next((folder/'output').iterdir()).resolve()))
 except Exception:messagebox.showerror('VISQ','Check terminal. Script saved in '+str(folder))
 finally:root.deiconify()
for t,fn in [('Add line',add),('Use WAV',lambda:add(True)),('Remove selected',remove),('Clear',lambda:(rows.clear(),refresh())),('Voice terms',lambda:os.startfile('https://huggingface.co/rhasspy/piper-voices/blob/main/'+next(x for x in D[voice.get()]['files'] if x.endswith('MODEL_CARD'))))]:
 ttk.Button(buttons,text=t,command=fn).pack(side='left',padx=3)
facebar=ttk.Frame(w);facebar.pack(fill='x')
ttk.Label(facebar,text='Expression for the next line').pack(side='left')
emotion=ttk.Combobox(facebar,values=['Neutral','Smile','Surprise','Sad','Frown','Squint','Snarl'],state='readonly');emotion.set('Neutral');emotion.pack(side='left')
physics=tk.BooleanVar()
ttk.Checkbutton(w,text='Simulate scarf and hair strip (experimental, slower)',variable=physics).pack(anchor='w')
ttk.Button(w,text='Build new project   /   WAV + timeline + Blender scene',command=build).pack(fill='x',ipady=6)
root.mainloop()
