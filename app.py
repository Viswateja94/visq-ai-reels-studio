import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import os,threading,queue
from fonts import TELUGU
from render import run,info
root=tk.Tk()
root.title('VISQ  /  Reel Studio  •  03')
root.geometry('805x675')
box=ttk.Frame(root,padding=18)
box.pack(fill='both',expand=True)
box.columnconfigure(1,weight=1)
ttk.Label(box,text='VISQ    /    REEL STUDIO',font=('Segoe UI',18,'bold')).grid(row=0,column=0,columnspan=3,sticky='w',pady=6)
fields={}
def field(n,key,label,default='',values=None):
    var=fields[key]=tk.StringVar(value=default)
    ttk.Label(box,text=label).grid(row=n,column=0,sticky='w',pady=5,padx=4)
    if values:
        widget=ttk.Combobox(box,textvariable=var,values=values,state='normal' if key=='size' else 'readonly')
    else:
        widget=ttk.Entry(box,textvariable=var)
        def choose():
            p=filedialog.askopenfilename()
            if p:
                var.set(p)
                if key=='video':
                    try: duration.set('%.2f s'%float(info(p)['format']['duration']))
                    except Exception: duration.set('Check FFmpeg')
        ttk.Button(box,text='Browse',command=choose).grid(row=n,column=2,padx=4)
    widget.grid(row=n,column=1,sticky='ew')
duration=tk.StringVar()
field(1,'video','Video • MP4')
field(2,'voice','Voice • optional')
field(3,'bgm','BGM • clear for silence','assets/bgm.wav')
field(4,'gain','BGM level (dB)','-17',['-25','-20','-17','-12','-8','-5','0'])
field(5,'size','Output • or type WxH','1080x1920',['1080x1920','1920x1080','1080x1350','1080x1080','1280x720','720x1280'])
field(6,'fit','Framing','preserve',['preserve','crop'])
field(7,'font','Telugu • other scripts auto',TELUGU[0],TELUGU)
ttk.Label(box,textvariable=duration).grid(row=5,column=2)
sfx=tk.BooleanVar(value=True)
source=tk.BooleanVar()
ttk.Checkbutton(box,text='Whoosh + impact',variable=sfx).grid(row=8,column=0,sticky='w')
ttk.Checkbutton(box,text='Keep video sound when voice is empty',variable=source).grid(row=8,column=1,sticky='w')
ttk.Label(box,text='Titles   •   start seconds | end seconds | top / middle / bottom | headline | subtitle').grid(row=9,column=0,columnspan=3,sticky='w',pady=8)
editor=tk.Text(box,height=6,width=60,font=('Nirmala UI',12))
editor.grid(row=10,column=0,columnspan=3,sticky='ew')
editor.insert('1.0','0.4 | 3.5 | bottom | విజయ పతాకం | చరిత్రలో ఓ క్షణం')
status=tk.StringVar(value='Paste your own language. Delete all lines to skip titles.')
ttk.Label(box,textvariable=status,wraplength=710).grid(row=11,column=0,columnspan=3,sticky='w',pady=10)
results=queue.Queue()
def worker(cfg):
    try: results.put((True,str(run(cfg))))
    except Exception as e: results.put((False,str(e)[:350]))
def poll():
    if results.empty(): root.after(300,poll);return
    ok,msg=results.get()
    button.config(state='normal')
    status.set(msg)
    if ok: os.startfile(str(os.path.dirname(msg)))
    else: messagebox.showerror('Render failed',msg)
def submit():
    try:
        cfg={k:v.get().strip() for k,v in fields.items()}
        if not cfg['video']: raise ValueError('Choose your input video first.')
        rows=[]
        for row in editor.get('1.0','end').splitlines():
            if row.strip():
                a,b,pos,line,sub=[s.strip() for s in row.split('|')]
                rows.append([float(a),float(b),pos,line,sub])
        cfg.update(titles=rows,effects=sfx.get(),source_audio=source.get())
    except Exception as e:
        messagebox.showerror('Check title rows',str(e));return
    button.config(state='disabled')
    status.set('Rendering locally… Keep this window open.')
    threading.Thread(target=worker,args=(cfg,)).start()
    root.after(300,poll)
button=ttk.Button(box,text='EXPORT MP4',command=submit)
button.grid(row=12,column=0,columnspan=3,sticky='ew',ipady=8)
root.mainloop()
