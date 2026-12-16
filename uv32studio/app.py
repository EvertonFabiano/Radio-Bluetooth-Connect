import asyncio
import json
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from datetime import datetime, timezone
from . import __version__, channels
from .protocol import Session, RANGES, BLOCKS, TOTAL, digest

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f'UV-32 Studio {__version__} — experimental')
        self.geometry('1040x680'); self.minsize(760, 530)
        self.events = queue.Queue(); self.devices = []; self.busy = False
        self.rows = []
        root = ttk.Frame(self, padding=15); root.pack(fill='both', expand=True)
        ttk.Label(root,text='UV-32 Studio',font=('Segoe UI',22,'bold')).pack(anchor='w')
        ttk.Label(root,text='Bluetooth BLE • identificação e backup • edição CSV local').pack(anchor='w',pady=(0,12))
        tabs = ttk.Notebook(root); tabs.pack(fill='both',expand=True)
        radio = ttk.Frame(tabs,padding=12); tabs.add(radio,text='Rádio / Backup')
        ttk.Label(radio,text='Ligue o rádio, ative o Bluetooth e feche outros aplicativos de programação.').pack(anchor='w')
        line=ttk.Frame(radio);line.pack(fill='x',pady=10)
        self.scan_btn=ttk.Button(line,text='Buscar BLE',command=self.scan);self.scan_btn.pack(side='left')
        self.combo=ttk.Combobox(line,state='readonly');self.combo.pack(side='left',fill='x',expand=True,padx=8)
        self.ident_btn=ttk.Button(line,text='Identificar',command=lambda:self.radio(False));self.ident_btn.pack(side='left')
        self.back_btn=ttk.Button(line,text='Ler backup',command=lambda:self.radio(True));self.back_btn.pack(side='left',padx=5)
        self.progress=ttk.Progressbar(radio,maximum=len(BLOCKS));self.progress.pack(fill='x',pady=5)
        ttk.Label(radio,text='Modo somente leitura. Nenhum comando de gravação de memória está disponível.').pack(anchor='w')
        self.log=tk.Text(radio,height=16,wrap='word',state='disabled');self.log.pack(fill='both',expand=True,pady=8)
        editor=ttk.Frame(tabs,padding=12);tabs.add(editor,text='Plano de canais CSV')
        ttk.Label(editor,text='Edição offline; não altera o rádio. TX em branco significa somente RX no plano.').pack(anchor='w')
        bar=ttk.Frame(editor);bar.pack(fill='x',pady=8)
        for label,fn in [('Importar CSV',self.import_csv),('Exportar CSV',self.export_csv),('Adicionar',lambda:self.edit(None)),('Editar',self.edit_selected),('Excluir',self.delete)]:
            ttk.Button(bar,text=label,command=fn).pack(side='left',padx=3)
        table_frame=ttk.Frame(editor);table_frame.pack(fill='both',expand=True)
        self.table=ttk.Treeview(table_frame,columns=channels.FIELDS,show='headings',selectmode='browse')
        for key in channels.FIELDS:
            self.table.heading(key,text=key);self.table.column(key,width=105 if key!='Nome' else 175,anchor='center')
        sb=ttk.Scrollbar(table_frame,orient='vertical',command=self.table.yview);self.table.configure(yscrollcommand=sb.set);sb.pack(side='right',fill='y');self.table.pack(fill='both',expand=True)
        self.table.bind('<Double-1>',lambda e:self.edit_selected())
        self.status=tk.StringVar(value='Pronto');ttk.Label(root,textvariable=self.status).pack(anchor='w',pady=5)
        self.after(100,self.poll);self.protocol('WM_DELETE_WINDOW',self.close)

    def close(self):
        if self.busy:
            messagebox.showinfo('Operação em andamento','Aguarde o término ou o timeout antes de fechar.');return
        self.destroy()
    def write_log(self,msg):
        self.log.configure(state='normal');self.log.insert('end',str(msg)+'\n');self.log.see('end');self.log.configure(state='disabled')
    def start(self,work):
        if self.busy:return
        self.busy=True;self.progress['value']=0;self.status.set('Em andamento...')
        for w in (self.scan_btn,self.ident_btn,self.back_btn):w.configure(state='disabled')
        self.combo.configure(state='disabled')
        def worker():
            try:asyncio.run(work())
            except Exception as exc:self.events.put(('error',str(exc)))
            finally:self.events.put(('done',None))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            while True:
                kind,data=self.events.get_nowait()
                if kind=='devices':
                    self.devices=data;self.combo['values']=[f'{d.name or "Sem nome"} — {d.address}' for d in data]
                    if data:self.combo.current(0)
                    else:self.combo.set('')
                    self.write_log(f'{len(data)} dispositivo(s) BLE encontrado(s). Selecione seu rádio.')
                elif kind=='log':self.write_log(data)
                elif kind=='progress':self.progress['value']=data;self.status.set(f'Bloco {data}/{len(BLOCKS)}')
                elif kind=='error':self.write_log('ERRO: '+data);messagebox.showerror('Operação interrompida',data)
                elif kind=='done':
                    self.busy=False;self.status.set('Pronto — consulte o registro')
                    for w in (self.scan_btn,self.ident_btn,self.back_btn):w.configure(state='normal')
                    self.combo.configure(state='readonly')
        except queue.Empty:pass
        self.after(100,self.poll)
    def scan(self):
        async def work():
            from bleak import BleakScanner
            devices=await BleakScanner.discover(timeout=8.0)
            self.events.put(('devices',devices))
        self.start(work)
    def radio(self,backup):
        i=self.combo.current()
        if not 0<=i<len(self.devices):messagebox.showinfo('Bluetooth','Busque e selecione seu rádio.');return
        device=self.devices[i]
        folder=None
        if backup:
            folder=filedialog.askdirectory(title='Escolha a pasta para salvar o backup')
            if not folder:return
        async def work():
            from bleak import BleakClient
            async with BleakClient(device,timeout=20) as client:
                if not client.services.get_characteristic('0000ff31-0000-1000-8000-00805f9b34fb') or not client.services.get_characteristic('0000ffe1-0000-1000-8000-00805f9b34fb'):
                    raise RuntimeError('Características BLE do UV-32 não encontradas')
                session=Session(client)
                model,info=await session.identify();self.events.put(('log',f'Modelo: {model} | F: {info}'))
                if backup:
                    raw=await session.backup(lambda n,total:self.events.put(('progress',n)))
                    stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
                    path=Path(folder)/f'UV32_{stamp}';path.mkdir()
                    (path/'memory.bin').write_bytes(raw)
                    metadata={'model':model,'size':len(raw),'sha256':digest(raw),'blocks':len(BLOCKS),'ranges':[{'start':s,'size':n} for s,n in RANGES],'date':datetime.now(timezone.utc).isoformat(),'format':'raw concatenated ranges; not a CHIRP image'}
                    (path/'metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
                    self.events.put(('log',f'Backup verificado: {len(raw)} bytes\nSHA-256: {digest(raw)}\n{path}'))
            self.events.put(('log','Desconectado.'))
        self.start(work)
    def refresh(self):
        self.table.delete(*self.table.get_children())
        for r in self.rows:self.table.insert('', 'end',iid=r['Canal'],values=[r[k] for k in channels.FIELDS])
    def import_csv(self):
        path=filedialog.askopenfilename(filetypes=[('CSV','*.csv')]);
        if not path:return
        try:self.rows=channels.load(path);self.refresh()
        except Exception as e:messagebox.showerror('CSV',str(e))
    def export_csv(self):
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')]);
        if not path:return
        try:channels.save(path,self.rows)
        except Exception as e:messagebox.showerror('CSV',str(e))
    def edit_selected(self):
        s=self.table.selection()
        if s:self.edit(s[0])
    def delete(self):
        s=self.table.selection()
        if s:self.rows=[r for r in self.rows if r['Canal']!=s[0]];self.refresh()
    def edit(self,number):
        r=next((r for r in self.rows if r['Canal']==number),{'Modo':'NFM'})
        win=tk.Toplevel(self);win.title('Canal — plano offline');win.transient(self);win.grab_set();fields={}
        for i,key in enumerate(channels.FIELDS):
            ttk.Label(win,text=key).grid(row=i,column=0,padx=10,pady=5,sticky='w');v=tk.StringVar(value=r.get(key,''));fields[key]=v;ttk.Entry(win,textvariable=v,width=25).grid(row=i,column=1,padx=10,pady=5)
        def commit():
            try:self.rows=channels.validate([x for x in self.rows if x['Canal']!=number]+[{k:v.get() for k,v in fields.items()}]);self.refresh();win.destroy()
            except Exception as e:messagebox.showerror('Canal',str(e),parent=win)
        ttk.Button(win,text='Salvar no plano',command=commit).grid(row=len(fields),columnspan=2,pady=12)

def main():
    App().mainloop()
