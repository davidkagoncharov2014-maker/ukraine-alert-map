import json,urllib.request,urllib.error,tkinter as tk
from tkinter import ttk,messagebox,simpledialog
API="https://mlflfnbzmrmlyxtafbrr.supabase.co/functions/v1/ua-alert-api"
PIN="1234" # Temporary local unlock code; change before sharing the owner app.
def get():
 with urllib.request.urlopen(API,timeout=12) as r:return json.loads(r.read().decode())
def save(token,cfg):
 q=urllib.request.Request(API,data=json.dumps(cfg).encode(),method="POST",headers={"Content-Type":"application/json","x-owner-token":token})
 with urllib.request.urlopen(q,timeout=12) as r:return json.loads(r.read().decode())
def login():
 w=tk.Tk();w.title("UA ALERT — Пульт");w.geometry("370x180")
 ttk.Label(w,text="UA ALERT — ПУЛЬТ ВЛАДЕЛЬЦА",font=("Segoe UI",14,"bold")).pack(pady=18)
 ttk.Label(w,text="Локальный код").pack();e=ttk.Entry(w,show="•");e.pack(pady=8);e.focus_set()
 def go():
  if e.get()!=PIN:messagebox.showerror("Ошибка","Неверный код");return
  k=simpledialog.askstring("Ключ пульта","Ключ владельца сервера (вводится здесь, не на сайте):",show="•",parent=w)
  if not k:return
  w.destroy();panel(k)
 ttk.Button(w,text="Войти",command=go).pack();w.bind("<Return>",lambda x:go());w.mainloop()
def panel(token):
 w=tk.Tk();w.title("UA ALERT — Удалённый пульт");w.geometry("500x460")
 ttk.Label(w,text="Удалённое управление UA ALERT",font=("Segoe UI",16,"bold")).pack(pady=18)
 f=ttk.Frame(w,padding=18);f.pack(fill="both",expand=True)
 en=tk.BooleanVar(value=True);snd=tk.BooleanVar(value=True);vox=tk.BooleanVar(value=True);poll=tk.IntVar(value=20);msg=tk.StringVar()
 ttk.Checkbutton(f,text="Разрешить работу пользовательских EXE",variable=en).pack(anchor="w",pady=6)
 ttk.Checkbutton(f,text="Звуковые сигналы",variable=snd).pack(anchor="w",pady=6)
 ttk.Checkbutton(f,text="Голосовые объявления",variable=vox).pack(anchor="w",pady=6)
 ttk.Label(f,text="Проверка сервера, секунд (10–120)").pack(anchor="w",pady=(12,2));ttk.Spinbox(f,from_=10,to=120,textvariable=poll,width=8).pack(anchor="w")
 ttk.Label(f,text="Сообщение всем пользователям").pack(anchor="w",pady=(12,2));ttk.Entry(f,textvariable=msg).pack(fill="x")
 status=tk.StringVar(value="Загружаю настройки…")
 def load():
  try:
   c=get().get("desktop") or {};en.set(c.get("enabled",True));snd.set(c.get("sound_enabled",True));vox.set(c.get("voice_enabled",True));poll.set(c.get("poll_seconds",20));msg.set(c.get("banner",""));status.set("🟢 Сервер подключён")
  except Exception as x:status.set("🔴 "+str(x))
 def apply():
  try:
   c={"enabled":en.get(),"sound_enabled":snd.get(),"voice_enabled":vox.get(),"poll_seconds":int(poll.get()),"banner":msg.get()}
   z=save(token,c)
   if not z.get("ok"):raise RuntimeError(z.get("error","Ошибка сохранения"))
   status.set("🟢 Сохранено. Пользовательские EXE получат команды при следующей синхронизации.")
  except urllib.error.HTTPError as x:status.set("🔴 Ошибка авторизации/сервера: "+str(x.code))
  except Exception as x:status.set("🔴 "+str(x))
 row=ttk.Frame(f);row.pack(fill="x",pady=16)
 ttk.Button(row,text="Применить",command=apply).pack(side="left");ttk.Button(row,text="Обновить",command=load).pack(side="left",padx=8)
 ttk.Label(f,textvariable=status,wraplength=450).pack(anchor="w",pady=10)
 ttk.Separator(f).pack(fill="x",pady=8)
 ttk.Label(f,text="Пульт управляет всеми пользовательскими UA ALERT EXE. Не передавайте ключ владельца другим людям. Код 1234 временный.",wraplength=450,foreground="#555").pack(anchor="w")
 load();w.mainloop()
if __name__=="__main__":login()
