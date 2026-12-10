import json, threading, urllib.request, subprocess, winsound, queue
import tkinter as tk
from tkinter import ttk, messagebox

API="https://mlflfnbzmrmlyxtafbrr.supabase.co/functions/v1/ua-alert-api"
MAP="https://ukraine-alert-map-pi.vercel.app/"

def fetch():
    request=urllib.request.Request(API,headers={"Accept":"application/json","Cache-Control":"no-cache"})
    with urllib.request.urlopen(request,timeout=12) as response:
        payload=json.loads(response.read().decode("utf-8"))
    if not payload.get("ok") or not isinstance(payload.get("state"),dict):
        raise RuntimeError("Сервер вернул некорректный ответ")
    return payload

def speak(text):
    safe=text.replace("'"," ").replace('"'," ")[:200]
    command="Add-Type -AssemblyName System.Speech; $v=New-Object System.Speech.Synthesis.SpeechSynthesizer; $v.Speak('"+safe+"')"
    subprocess.Popen(["powershell","-NoProfile","-WindowStyle","Hidden","-Command",command],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def active_regions(state):
    result=set()
    regions=state.get("regions") or {}
    if isinstance(regions,dict):
        for name,value in regions.items():
            if value not in (None,False,"clear","inactive") and not (isinstance(value,dict) and value.get("status")=="clear"):
                result.add(str(name))
    for item in state.get("cityAlerts") or state.get("city_alerts") or []:
        if isinstance(item,dict) and item.get("status") not in (None,"clear","inactive",False):
            result.add(str(item.get("city") or item.get("oblast") or item.get("name") or "Населений пункт"))
    return sorted(result)

class App:
    def __init__(self,root):
        self.root=root
        root.title("UA ALERT")
        root.geometry("590x440")
        root.minsize(490,380)
        self.events=queue.Queue()
        self.busy=False
        self.previous=None
        self.poll_seconds=20
        self.map_window=None
        self.map_open=False
        self.pulse_on=False
        self.status=tk.StringVar(value="Подключение к серверу…")
        self.info=tk.StringVar(value="Ожидание подтверждённого официального снимка")
        self.banner=tk.StringVar(value="")
        frame=ttk.Frame(root,padding=18);frame.pack(fill="both",expand=True)
        ttk.Label(frame,text="🇺🇦 UA ALERT",font=("Segoe UI",23,"bold")).pack(anchor="w")
        ttk.Label(frame,text="Отдельная программа Windows",font=("Segoe UI",10)).pack(anchor="w",pady=(0,14))
        status_row=ttk.Frame(frame);status_row.pack(anchor="w",fill="x")
        self.pulse_label=ttk.Label(status_row,text="●",font=("Segoe UI",13,"bold"),foreground="#18a558")
        self.pulse_label.pack(side="left",padx=(0,7))
        ttk.Label(status_row,textvariable=self.status,font=("Segoe UI",11,"bold")).pack(side="left")
        ttk.Label(frame,textvariable=self.info,wraplength=540,justify="left").pack(anchor="w",pady=14)
        ttk.Label(frame,textvariable=self.banner,wraplength=540,foreground="#9a5900").pack(anchor="w")
        row=ttk.Frame(frame);row.pack(fill="x",pady=14)
        ttk.Button(row,text="Открыть карту в программе",command=self.open_map).pack(side="left")
        ttk.Button(row,text="Проверить сейчас",command=self.poll).pack(side="left",padx=8)
        ttk.Button(row,text="Свернуть",command=root.withdraw).pack(side="right")
        ttk.Separator(frame).pack(fill="x",pady=8)
        ttk.Label(frame,text="Если сервер недоступен или официальный снимок устарел, приложение не объявляет отбой. Всегда сверяйтесь с официальными оповещениями.",wraplength=540,foreground="#555").pack(anchor="w")
        root.protocol("WM_DELETE_WINDOW",root.withdraw)
        root.after(300,self.poll)
        root.after(500,self.animate_status)
        root.after(150,self.drain_events)

    def animate_status(self):
        self.pulse_on=not self.pulse_on
        self.pulse_label.configure(foreground="#18a558" if self.pulse_on else "#79c99b")
        self.root.after(500,self.animate_status)

    def open_map(self):
        if self.map_open:
            return
        try:
            import webview
        except ImportError:
            messagebox.showerror("Карта недоступна","Встроенный компонент карты не установлен. Переустанови последнюю версию UA ALERT.",parent=self.root)
            return
        try:
            self.map_window=webview.create_window("UA ALERT — Карта тривог",MAP,width=1280,height=820,min_size=(900,600))
            self.map_window.events.closed += self.map_closed
            self.map_open=True
            threading.Thread(target=lambda:webview.start(gui="edgechromium",debug=False),daemon=True).start()
        except Exception as error:
            self.map_open=False
            messagebox.showerror("Не удалось открыть карту",str(error),parent=self.root)

    def map_closed(self):
        self.map_open=False
        self.map_window=None

    def poll(self):
        if self.busy:return
        self.busy=True
        threading.Thread(target=self.worker,daemon=True).start()

    def worker(self):
        try:
            payload=fetch()
            config=payload.get("desktop") or {}
            source=payload.get("officialSource") or {}
            if config.get("enabled") is False:
                result=("paused","Программа приостановлена владельцем.",config,None)
            elif source.get("connected") is not True:
                result=("unverified",str(source.get("note") or "Нет свежего полного официального снимка. Это не означает отбой."),config,None)
            else:
                names=active_regions(payload["state"])
                result=("verified",names,config,names)
        except Exception as error:
            result=("error",str(error),{},None)
        self.events.put(result)

    def drain_events(self):
        try:
            while True:
                kind,data,config,names=self.events.get_nowait()
                self.busy=False
                if kind=="paused":
                    self.status.set("⏸ Программа приостановлена владельцем")
                    self.info.set(data)
                    self.previous=None
                elif kind=="unverified":
                    self.status.set("🟠 Официальные данные не подтверждены")
                    self.info.set(data)
                elif kind=="error":
                    self.status.set("🔴 Нет связи с сервером")
                    self.info.set("Отсутствие связи не означает отбой. "+data)
                else:
                    self.status.set("🟢 Официальный снимок актуален")
                    self.info.set("Активные тревоги: "+(", ".join(names[:20]) if names else "по последнему полному снимку активных тревог нет."))
                    if self.previous is None:
                        for name in names:self.notify(name,True,config)
                    else:
                        for name in sorted(set(names)-set(self.previous)):self.notify(name,True,config)
                        for name in sorted(set(self.previous)-set(names)):self.notify(name,False,config)
                    self.previous=names
                if config:
                    self.poll_seconds=max(10,min(120,int(config.get("poll_seconds",20))))
                    self.banner.set(str(config.get("banner") or ""))
        except queue.Empty:
            pass
        self.root.after(150,self.drain_events)
        if not self.busy:
            self.root.after(self.poll_seconds*1000,self.poll)

    def notify(self,name,is_alarm,config):
        try:
            if config.get("sound_enabled",True):
                winsound.PlaySound("SystemExclamation" if is_alarm else "SystemAsterisk",winsound.SND_ALIAS|winsound.SND_ASYNC)
        except Exception:
            pass
        if config.get("voice_enabled",True):
            try:speak(("Повітряна тривога. " if is_alarm else "Відбій повітряної тривоги. ")+name)
            except Exception:pass
        title="ПОВІТРЯНА ТРИВОГА" if is_alarm else "ВІДБІЙ"
        self.root.deiconify()
        self.root.lift()
        messagebox.showinfo(title,name,parent=self.root)

if __name__=="__main__":
    root=tk.Tk()
    App(root)
    root.mainloop()
