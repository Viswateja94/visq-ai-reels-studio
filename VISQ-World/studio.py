import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import json,os,sys,subprocess
from pathlib import Path
from datetime import datetime
root=tk.Tk();root.title('VISQ   /   World');root.geometry('975x620')
w=ttk.Frame(root,padding=20);w.pack(fill='both',expand=True)
ttk.Label(w,text='VISQ     /     Dialogue studio',font=('Segoe UI',18)).pack(anchor='w')
ttk.Label(w,text='Use your original recorded WAV lines. Add each recording, then build.').pack(anchor='w',pady=8)
bar=ttk.Frame(w);bar.pack(fill='x')
def box(values,default,width):
 c=ttk.Combobox(bar,values=values,state='readonly',width=width);c.set(default);c.pack(side='left',padx=4);return c
actor=box(list(json.loads(Path('presets.json').read_text(encoding='utf-8-sig'))),'Village-003',17)
motion=box(['Talk','Nod','Idle','Walk','Sit','March','Stroll','Run','ShakeHead'],'Talk',9)
buttons=ttk.Frame(w);buttons.pack(fill='x')
rows=[]
listing=tk.Listbox(w,font=('Nirmala UI',11));listing.pack(fill='both',expand=True,pady=10)
def refresh():
 listing.delete(0,'end')
 for r in rows:listing.insert('end',f"{r['actor']}  /  {r['emotion']}   /   {r['motion']}   /   WAV     {r['wav']}")
def add():
 r=dict(actor=actor.get(),motion=motion.get())
 p=filedialog.askopenfilename(filetypes=[('WAV recording','*.wav')])
 if not p:return
 r['wav']=p
 r['emotion']=emotion.get();rows.append(r);refresh()
def remove():
 if listing.curselection():rows.pop(listing.curselection()[0]);refresh()
def build():
 if len(set(r['actor'] for r in rows))>10:return messagebox.showinfo('VISQ','Use up to ten actors per scene.')
 if not rows:return messagebox.showinfo('VISQ','Add an original WAV recording first.')
 folder=Path('projects')/datetime.now().strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True)
 job=folder/'story.json';job.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
 if physics.get():(folder/'physics.on').touch()
 root.withdraw()
 try:
  subprocess.run([sys.executable,'cast.py',str(job)],check=True)
  os.startfile(str(next((folder/'output').iterdir()).resolve()))
 except Exception:messagebox.showerror('VISQ','Check terminal. Script saved in '+str(folder))
 finally:root.deiconify()
for t,fn in [('Add recorded line',add),('Remove selected',remove),('Clear',lambda:(rows.clear(),refresh()))]:
 ttk.Button(buttons,text=t,command=fn).pack(side='left',padx=3)
facebar=ttk.Frame(w);facebar.pack(fill='x')
ttk.Label(facebar,text='Expression for the next line').pack(side='left')
emotion=ttk.Combobox(facebar,values=['Neutral','Smile','Surprise','Sad','Frown','Squint','Snarl'],state='readonly');emotion.set('Neutral');emotion.pack(side='left')
physics=tk.BooleanVar()
ttk.Checkbutton(w,text='Simulate scarf and hair strip (experimental, slower)',variable=physics).pack(anchor='w')
ttk.Button(w,text='Build from original recordings   /   WAV + timeline + Blender scene',command=build).pack(fill='x',ipady=6)
root.mainloop()
