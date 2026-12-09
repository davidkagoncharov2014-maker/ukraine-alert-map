import json,threading,urllib.request,webbrowser,tkinter as tk,subprocess,winsound
from tkinter import ttk,messagebox
API="https://mlflfnbzmrmlyxtafbrr.supabase.co/functions/v1/ua-alert-api"
MAP="https://ukraine-alert-map-pi.vercel.app/"
def fetch():
 r=urllib.request.urlopen(urllib.request.Request(API,headers={"Accept":"application/json"}),timeout=12)
 p=json.loads(r.read().decode())
 if not p.get("ok") or not isinstance(p.get("state"),dict):raise RuntimeError("Некорректный ответ сервера")
 return p
def voice(t):
 s="Add-Type -AssemblyName System.Speech; $v=New-Object System.Speech.Synthesis.SpeechSynthesizer; $v.Speak('"+t.replace("'"," ").replace('"'," ")[:200]+"')"
 subprocess.Popen(["powershell","-NoProfile","-WindowStyle","Hidden","-Command",s],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
class App:
 def __init__(self,r):
  self.r=r;r.title("UA ALERT");r.geometry("580x420");r.minsize(480,360);self.prev=None;self.busy=False;self.cfg={}
  self.status=tk.StringVar(value="Подключение…");self.info=tk.StringVar(value="Ожидание официальных данных");self.banner=tk.StringVar()
  f=ttk.Frame(r,padding=18);f.pack(fill="both",expand=True)
  ttk.Label(f,text="🇺🇦 UA ALERT",font=("Segoe UI",23,"bold")).pack(anchor="w")
  ttk.Label(f,text="Отдельная программа Windows",font=("Segoe UI",10)).pack(anchor="w",pady=(0,14))
  ttk.Label(f,textvariable=self.status,font=("Segoe UI",11,"bold")).pack(anchor="w")
  ttk.Label(f,textvariable=self.info,wraplength=520,justify="left").pack(anchor="w",pady=14)
  ttk.Label(f,textvariable=self.banner,wraplength=520,foreground="#9a5900").pack(anchor="w")
  row=ttk.Frame(f);row.pack(fill="x",pady=14)
  ttk.Button(row,text="Открыть карту",command=lambda:webbrowser.open(MAP)).pack(side="left")
  ttk.Button(row,text="Проверить сейчас",command=self.poll).pack(side="left",padx=8)
  ttk.Button(row,text="Свернуть",command=r.withdraw).pack(side="right")
  ttk.Separator(f).pack(fill="x",pady=8)
  ttk.Label(f,text="Если сервер недоступен или официальный снимок устарел, программа не объявляет отбой. Всегда сверяйтесь с официальными оповещениями.",wraplength=520,foreground="#555").pack(anchor="w")
  r.protocol("WM_DELETE_WINDOW",r.withdraw);r.after(500,self.poll)
 def poll(self):
  if self.busy:return
  self.busy=True;threading.Thread(target=self.worker,daemon=True).start()
 def worker(self):
  delay=20
  try:
   p=fetch();self.cfg=p.get("desktop") or {};delay=max(10,min(120,int(self.cfg.get("poll_seconds",20))))
   if not self.cfg.get("enabled",True):
    self.prev=None;self.r.after(0,lambda:self.show("⏸ Программа приостановлена владельцем","Ожидание удалённого включения."))
   else:
    src=p.get("officialSource") or {}
    if src.get("connected") is not True:self.r.after(0,lambda:self.show("🟠 Официальный источник не подтверждён",str(src.get("note") or "Нет актуального официального снимка. Это не означает отбой.")))
    else:
     st=p["state"];active=[]
     for n,v in (st.get("regions") or {}).items():
      if v and v!="clear" and not(isinstance(v,dict) and v.get("status")=="clear"):active.append(str(n))
     for x in st.get("cityAlerts") or []:
      if isinstance(x,dict) and x.get("status") not in (None,"clear"):active.append(str(x.get("city") or x.get("oblast") or "місто"))
     active=sorted(set(active));self.r.after(0,lambda:self.show("🟢 Официальный снимок актуален","Активные отметки: "+(", ".join(active[:15]) if active else "активных тревог не обнаружено.")))
     if self.prev is not None:
      for n in sorted(set(active)-set(self.prev)):self.notify(n,True)
      for n in sorted(set(self.prev)-set(active)):self.notify(n,False)
     self.prev=active
   self.r.after(0,lambda:self.banner.set(str(self.cfg.get("banner") or "")))
  except Exception as e:self.r.after(0,lambda:self.show("🔴 Нет связи с сервером","Отсутствие связи не означает отбой. "+str(e)))
  finally:self.busy=False;self.r.after(delay*1000,self.poll)
 def show(self,a,b):self.status.set(a);self.info.set(b)
 def notify(self,n,alarm):
  if self.cfg.get("sound_enabled",True):winsound.PlaySound("SystemExclamation" if alarm else "SystemAsterisk",winsound.SND_ALIAS)
  if self.cfg.get("voice_enabled",True):
   try:voice(("Повітряна тривога. " if alarm else "Відбій повітряної тривоги. ")+n)
   except:pass
  self.r.after(0,lambda: self.popup("ТРЕВОГА" if alarm else "ОТБОЙ",n))
 def popup(self,t,n):
  self.r.deiconify();self.r.lift();messagebox.showinfo(t,n,parent=self.r)
if __name__=="__main__":
 r=tk.Tk();App(r);r.mainloop()
