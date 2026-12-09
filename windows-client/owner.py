import json,urllib.request,urllib.error,tkinter as tk
from tkinter import ttk,messagebox,simpledialog

API="https://mlflfnbzmrmlyxtafbrr.supabase.co/functions/v1/ua-alert-api"
PIN="1234"  # Local convenience PIN only; server owner key remains the real authorization.

def request(data=None, token=None):
    headers={"Accept":"application/json"}
    if data is not None:
        headers["Content-Type"]="application/json"
    if token:
        headers["x-owner-token"]=token
    req=urllib.request.Request(API,data=json.dumps(data).encode() if data is not None else None,headers=headers,method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req,timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))

def login():
    root=tk.Tk()
    root.title("UA ALERT — Пульт владельца")
    root.geometry("390x210")
    root.resizable(False,False)
    ttk.Label(root,text="🇺🇦 UA ALERT — ПУЛЬТ",font=("Segoe UI",16,"bold")).pack(pady=(18,10))
    ttk.Label(root,text="Локальный код").pack()
    pin=ttk.Entry(root,show="•",width=28)
    pin.pack(pady=6);pin.focus_set()
    def go():
        if pin.get()!=PIN:
            messagebox.showerror("Ошибка","Неверный локальный код",parent=root);return
        key=simpledialog.askstring("Авторизация владельца","Вставь ключ владельца сервера:",show="•",parent=root)
        if not key:return
        try:
            request(token=key)
        except Exception as exc:
            messagebox.showerror("Нет доступа","Не удалось проверить ключ или подключиться к серверу:\n"+str(exc),parent=root);return
        root.destroy()
        panel(key)
    ttk.Button(root,text="Войти",command=go).pack(pady=10)
    root.bind("<Return>",lambda _event:go())
    root.mainloop()

def panel(token):
    root=tk.Tk()
    root.title("UA ALERT — Удалённый пульт")
    root.geometry("570x700")
    root.minsize(520,620)
    frame=ttk.Frame(root,padding=18);frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Удалённое управление UA ALERT",font=("Segoe UI",17,"bold")).pack(anchor="w",pady=(0,12))

    enabled=tk.BooleanVar(value=True)
    sound=tk.BooleanVar(value=True)
    voice=tk.BooleanVar(value=True)
    telegram_enabled=tk.BooleanVar(value=False)
    interval=tk.IntVar(value=20)
    banner=tk.StringVar()
    channel=tk.StringVar()
    bot_token=tk.StringVar()
    bot_name=tk.StringVar(value="Бот не привязан")
    status=tk.StringVar(value="Подключаюсь…")

    ttk.Checkbutton(frame,text="Разрешить работу пользовательских EXE",variable=enabled).pack(anchor="w",pady=4)
    ttk.Checkbutton(frame,text="Звуковые сигналы",variable=sound).pack(anchor="w",pady=4)
    ttk.Checkbutton(frame,text="Голосовые объявления",variable=voice).pack(anchor="w",pady=4)
    ttk.Label(frame,text="Интервал синхронизации (10–120 секунд)").pack(anchor="w",pady=(12,2))
    ttk.Spinbox(frame,from_=10,to=120,textvariable=interval,width=9).pack(anchor="w")
    ttk.Label(frame,text="Объявление для всех пользователей").pack(anchor="w",pady=(12,2))
    ttk.Entry(frame,textvariable=banner).pack(fill="x")

    ttk.Separator(frame).pack(fill="x",pady=15)
    ttk.Label(frame,text="Telegram — публикация тревог в канал",font=("Segoe UI",13,"bold")).pack(anchor="w")
    ttk.Checkbutton(frame,text="Включить публикации в Telegram",variable=telegram_enabled).pack(anchor="w",pady=6)
    ttk.Label(frame,text="Токен бота (вводится только здесь; не показывается обратно)").pack(anchor="w")
    ttk.Entry(frame,textvariable=bot_token,show="•").pack(fill="x",pady=(3,8))
    ttk.Label(frame,text="Канал: @username или числовой chat_id").pack(anchor="w")
    ttk.Entry(frame,textvariable=channel).pack(fill="x",pady=(3,8))
    ttk.Label(frame,textvariable=bot_name).pack(anchor="w",pady=(0,8))
    ttk.Label(frame,text="Бот должен быть добавлен в канал администратором с правом публикации. Токен хранится на сервере и не передаётся пользовательским EXE.",wraplength=520,foreground="#555").pack(anchor="w")

    def load():
        try:
            cfg=request(token=token).get("desktop") or {}
            enabled.set(cfg.get("enabled",True))
            sound.set(cfg.get("sound_enabled",True))
            voice.set(cfg.get("voice_enabled",True))
            interval.set(int(cfg.get("poll_seconds",20)))
            banner.set(cfg.get("banner",""))
            tg=cfg.get("telegram") or {}
            telegram_enabled.set(tg.get("enabled") is True)
            channel.set(tg.get("channel",""))
            bot_name.set(("Подключён: @"+tg.get("bot_username","")) if tg.get("configured") else "Бот ещё не привязан")
            status.set("🟢 Сервер подключён")
        except Exception as exc:
            status.set("🔴 "+str(exc))

    def apply():
        try:
            seconds=int(interval.get())
            if seconds<10 or seconds>120: raise ValueError("Интервал должен быть от 10 до 120 секунд.")
            cfg={
                "enabled":enabled.get(),
                "sound_enabled":sound.get(),
                "voice_enabled":voice.get(),
                "poll_seconds":seconds,
                "banner":banner.get(),
                "telegram":{
                    "enabled":telegram_enabled.get(),
                    "channel":channel.get().strip(),
                    "bot_token":bot_token.get().strip()
                }
            }
            result=request(cfg,token)
            if not result.get("ok"): raise RuntimeError(result.get("error","Не удалось сохранить настройки"))
            bot_token.set("")
            tg=result.get("config",{}).get("telegram",{})
            bot_name.set(("Подключён: @"+tg.get("bot_username","")) if tg.get("bot_username") else ("Публикации выключены" if not telegram_enabled.get() else "Telegram подключён"))
            status.set("🟢 Сохранено. Telegram проверен; команды получат EXE при следующей синхронизации.")
        except urllib.error.HTTPError as exc:
            try: detail=exc.read().decode("utf-8")
            except Exception: detail=str(exc)
            status.set("🔴 Ошибка сервера: "+detail[:300])
        except Exception as exc:
            status.set("🔴 "+str(exc))

    buttons=ttk.Frame(frame);buttons.pack(fill="x",pady=15)
    ttk.Button(buttons,text="Сохранить и проверить Telegram",command=apply).pack(side="left")
    ttk.Button(buttons,text="Обновить",command=load).pack(side="left",padx=8)
    ttk.Label(frame,textvariable=status,wraplength=520).pack(anchor="w",pady=5)
    ttk.Separator(frame).pack(fill="x",pady=10)
    ttk.Label(frame,text="Пульт управляет настройками всех пользовательских UA ALERT EXE. Не передавай ключ владельца. Локальный код 1234 — временная защита от случайного открытия.",wraplength=520,foreground="#555").pack(anchor="w")
    load()
    root.mainloop()

if __name__=="__main__":
    login()
