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

def enable_paste(widget):
    """Add keyboard and right-click clipboard support to an Entry."""
    menu=tk.Menu(widget,tearoff=0)
    menu.add_command(label="Вставить",command=lambda: widget.event_generate("<<Paste>>"))
    menu.add_command(label="Копировать",command=lambda: widget.event_generate("<<Copy>>"))
    menu.add_command(label="Вырезать",command=lambda: widget.event_generate("<<Cut>>"))
    def popup(event):
        widget.focus_set()
        try:
            menu.tk_popup(event.x_root,event.y_root)
        finally:
            menu.grab_release()
    widget.bind("<Button-3>",popup)
    widget.bind("<Control-v>",lambda e:(widget.event_generate("<<Paste>>"),"break")[1])
    widget.bind("<Control-V>",lambda e:(widget.event_generate("<<Paste>>"),"break")[1])
    widget.bind("<Shift-Insert>",lambda e:(widget.event_generate("<<Paste>>"),"break")[1])

def login():
    root=tk.Tk()
    root.title("UA ALERT — Пульт владельца")
    root.geometry("390x210")
    root.resizable(False,False)
    ttk.Label(root,text="🇺🇦 UA ALERT — ПУЛЬТ",font=("Segoe UI",16,"bold")).pack(pady=(18,10))
    ttk.Label(root,text="Локальный код").pack()
    pin=ttk.Entry(root,show="•",width=28)
    pin.pack(pady=6);pin.focus_set()
    enable_paste(pin)
    ttk.Button(root,text="Вставить из буфера",command=lambda:pin.event_generate("<<Paste>>")).pack()
    def go():
        if pin.get()!=PIN:
            messagebox.showerror("Ошибка","Неверный локальный код",parent=root);return
        key_window=tk.Toplevel(root)
        key_window.title("Ключ владельца")
        key_window.transient(root)
        key_window.grab_set()
        key_window.resizable(False,False)
        ttk.Label(key_window,text="Вставь ключ владельца сервера:").pack(padx=16,pady=(14,4))
        key_entry=ttk.Entry(key_window,width=48,show="•")
        key_entry.pack(padx=16,pady=6)
        enable_paste(key_entry)
        key_result={"value":None}
        def accept_key():
            key_result["value"]=key_entry.get().strip()
            key_window.destroy()
        key_buttons=ttk.Frame(key_window)
        key_buttons.pack(pady=(4,14))
        ttk.Button(key_buttons,text="Вставить",command=lambda:key_entry.event_generate("<<Paste>>")).pack(side="left",padx=4)
        ttk.Button(key_buttons,text="Продолжить",command=accept_key).pack(side="left",padx=4)
        key_entry.bind("<Return>",lambda _e:accept_key())
        key_entry.focus_set()
        root.wait_window(key_window)
        key=key_result["value"]
        if not key:return
        try:
            request({"action":"verify"},token=key)
        except Exception as exc:
            messagebox.showerror("Нет доступа","Не удалось проверить ключ или подключиться к серверу:\n"+str(exc),parent=root);return
        root.destroy()
        panel(key)
    ttk.Button(root,text="Войти",command=go).pack(pady=10)
    root.bind("<Return>",lambda _event:go())
    root.mainloop()

def panel(token):
    from datetime import datetime
    from tkinter import filedialog
    root=tk.Tk()
    root.title("UA ALERT — Центр управления владельца")
    root.geometry("980x780")
    root.minsize(820,650)
    style=ttk.Style(root)
    try: style.theme_use("clam")
    except Exception: pass
    style.configure("Title.TLabel",font=("Segoe UI",18,"bold"))
    style.configure("Card.TLabelframe",padding=12)
    style.configure("CardValue.TLabel",font=("Segoe UI",17,"bold"))
    outer=ttk.Frame(root,padding=16);outer.pack(fill="both",expand=True)
    header=ttk.Frame(outer);header.pack(fill="x",pady=(0,12))
    ttk.Label(header,text="🇺🇦 UA ALERT",style="Title.TLabel").pack(side="left")
    ttk.Label(header,text="OWNER CONTROL CENTER  •  24/7",foreground="#16a085").pack(side="left",padx=14,pady=7)
    connection=tk.StringVar(value="Подключение…")
    ttk.Label(header,textvariable=connection).pack(side="right")
    tabs=ttk.Notebook(outer);tabs.pack(fill="both",expand=True)
    overview=ttk.Frame(tabs,padding=14);controls=ttk.Frame(tabs,padding=14)
    telegram=ttk.Frame(tabs,padding=14);events=ttk.Frame(tabs,padding=14)
    system=ttk.Frame(tabs,padding=14);users=ttk.Frame(tabs,padding=14)
    for page,name in [(overview,"Обзор"),(controls,"Управление"),(telegram,"Telegram"),(events,"Журнал и статистика"),(system,"Сервер и API"),(users,"Пользователи и безопасность")]:
        tabs.add(page,text=name)

    enabled=tk.BooleanVar(value=True);sound=tk.BooleanVar(value=True);voice=tk.BooleanVar(value=True)
    telegram_enabled=tk.BooleanVar(value=False);interval=tk.IntVar(value=20)
    banner=tk.StringVar();channel=tk.StringVar(value="@jsjsjsjdjdjsjjsjjssj")
    bot_token=tk.StringVar();bot_name=tk.StringVar(value="Бот не привязан")
    source_status=tk.StringVar(value="Проверка…");source_note=tk.StringVar(value="")
    snapshot_time=tk.StringVar(value="—");retry_after=tk.StringVar(value="—")
    active_count=tk.StringVar(value="—");event_count=tk.StringVar(value="—")
    region_count=tk.StringVar(value="—");last_updated=tk.StringVar(value="—")
    audit_tree=None;event_tree=None
    cached={}

    def card(parent,title,var):
        box=ttk.LabelFrame(parent,text=title,style="Card.TLabelframe")
        ttk.Label(box,textvariable=var,style="CardValue.TLabel").pack(anchor="w")
        return box

    cards=ttk.Frame(overview);cards.pack(fill="x",pady=(0,12))
    for title,var in [("АКТИВНЫЕ ОБЛАСТИ",active_count),("ОБЛАСТЕЙ В СНИМКЕ",region_count),("СОБЫТИЙ В ИСТОРИИ",event_count),("ПОСЛЕДНЕЕ ОБНОВЛЕНИЕ",last_updated)]:
        card(cards,title,var).pack(side="left",fill="both",expand=True,padx=4)
    ttk.Label(overview,text="Состояние официального источника",font=("Segoe UI",12,"bold")).pack(anchor="w",pady=(8,4))
    ttk.Label(overview,textvariable=source_status,font=("Segoe UI",13,"bold")).pack(anchor="w")
    ttk.Label(overview,textvariable=source_note,wraplength=870).pack(anchor="w",pady=4)
    overview_buttons=ttk.Frame(overview);overview_buttons.pack(anchor="w",pady=10)

    ttk.Label(controls,text="Общие настройки пользовательских программ",font=("Segoe UI",13,"bold")).pack(anchor="w",pady=(0,10))
    ttk.Checkbutton(controls,text="Разрешить работу пользовательских EXE",variable=enabled).pack(anchor="w",pady=4)
    ttk.Checkbutton(controls,text="Звуковые сигналы",variable=sound).pack(anchor="w",pady=4)
    ttk.Checkbutton(controls,text="Голосовые объявления",variable=voice).pack(anchor="w",pady=4)
    ttk.Label(controls,text="Интервал получения настроек пользовательскими EXE (10–120 секунд)").pack(anchor="w",pady=(14,3))
    ttk.Spinbox(controls,from_=10,to=120,textvariable=interval,width=10).pack(anchor="w")
    ttk.Label(controls,text="Объявление для всех пользователей").pack(anchor="w",pady=(14,3))
    ttk.Entry(controls,textvariable=banner).pack(fill="x")
    ttk.Label(controls,text="Настройки применяются после следующей синхронизации клиентской программы. Этот интервал не меняет частоту запросов к официальному источнику.",wraplength=850,foreground="#666").pack(anchor="w",pady=8)

    ttk.Label(telegram,text="Публикации подтверждённых изменений в Telegram",font=("Segoe UI",13,"bold")).pack(anchor="w",pady=(0,10))
    ttk.Checkbutton(telegram,text="Разрешить публикации в Telegram",variable=telegram_enabled).pack(anchor="w",pady=5)
    ttk.Label(telegram,text="Токен бота (нужен только при первой привязке)").pack(anchor="w",pady=(10,3))
    token_entry=ttk.Entry(telegram,textvariable=bot_token,show="•");token_entry.pack(fill="x");enable_paste(token_entry)
    ttk.Label(telegram,text="Канал: @username или числовой chat_id").pack(anchor="w",pady=(10,3))
    channel_entry=ttk.Entry(telegram,textvariable=channel);channel_entry.pack(fill="x");enable_paste(channel_entry)
    ttk.Label(telegram,textvariable=bot_name).pack(anchor="w",pady=8)
    ttk.Label(telegram,text="Добавь бота в канал администратором с правом публикации. Токен хранится на сервере и не возвращается клиентам.",wraplength=850,foreground="#666").pack(anchor="w")
    tg_buttons=ttk.Frame(telegram);tg_buttons.pack(anchor="w",pady=14)

    ttk.Label(events,text="Журнал действий владельца",font=("Segoe UI",12,"bold")).pack(anchor="w")
    audit_tree=ttk.Treeview(events,columns=("time","action","detail"),show="headings",height=8)
    for col,label,width in [("time","Время",170),("action","Действие",180),("detail","Описание",470)]:
        audit_tree.heading(col,text=label);audit_tree.column(col,width=width,anchor="w")
    audit_tree.pack(fill="both",expand=True,pady=(4,12))
    ttk.Label(events,text="События тревог из последнего состояния карты",font=("Segoe UI",12,"bold")).pack(anchor="w")
    event_tree=ttk.Treeview(events,columns=("time","type","region"),show="headings",height=7)
    for col,label,width in [("time","Время",190),("type","Тип события",180),("region","Регион / описание",450)]:
        event_tree.heading(col,text=label);event_tree.column(col,width=width,anchor="w")
    event_tree.pack(fill="both",expand=True,pady=4)

    ttk.Label(system,text="Диагностика API и официального источника",font=("Segoe UI",13,"bold")).pack(anchor="w",pady=(0,10))
    for title,var in [("Статус источника",source_status),("Последний полный снимок",snapshot_time),("Следующая попытка после ограничения",retry_after),("Примечание",source_note)]:
        row=ttk.Frame(system);row.pack(fill="x",pady=5)
        ttk.Label(row,text=title+":",width=36).pack(side="left",anchor="n")
        ttk.Label(row,textvariable=var,wraplength=650).pack(side="left",fill="x",expand=True)
    ttk.Label(system,text="429 означает ограничение частоты со стороны официального сервиса. Пульт не должен заменять отсутствие данных фиктивным отбоем.",wraplength=850,foreground="#9a5b00").pack(anchor="w",pady=12)

    ttk.Label(users,text="Подключённые пользовательские EXE",font=("Segoe UI",13,"bold")).pack(anchor="w",pady=(0,8))
    ttk.Label(users,text="Сейчас сервер хранит общие настройки, но клиентские EXE не отправляют heartbeat с уникальным ID устройства. Поэтому достоверное количество онлайн-пользователей и отключение отдельного устройства пока недоступны — не показываем выдуманные цифры.",wraplength=850).pack(anchor="w")
    ttk.Separator(users).pack(fill="x",pady=14)
    ttk.Label(users,text="Безопасность владельца",font=("Segoe UI",12,"bold")).pack(anchor="w")
    ttk.Label(users,text="Ключ владельца проверяется сервером. Не отправляй его в Telegram и не вставляй в публичные каналы. Локальный PIN 1234 — только защита от случайного открытия программы.",wraplength=850).pack(anchor="w",pady=5)
    ttk.Button(users,text="Экспортировать резервную копию настроек (без токена)",command=lambda:export_backup()).pack(anchor="w",pady=10)

    footer=tk.StringVar(value="Готово")
    ttk.Separator(outer).pack(fill="x",pady=(10,6))
    ttk.Label(outer,textvariable=footer,wraplength=900).pack(anchor="w")

    def safe_time(value):
        if not value:return "—"
        try:return datetime.fromisoformat(str(value).replace("Z","+00:00")).astimezone().strftime("%d.%m.%Y %H:%M:%S")
        except Exception:return str(value)

    def export_backup():
        cfg=cached.get("desktop",{}).copy()
        cfg.pop("telegram",None)
        cfg.pop("audit_log",None)
        path=filedialog.asksaveasfilename(parent=root,defaultextension=".json",filetypes=[("JSON","*.json")],initialfile="ua-alert-settings-backup.json")
        if not path:return
        try:
            with open(path,"w",encoding="utf-8") as file:json.dump(cfg,file,ensure_ascii=False,indent=2)
            messagebox.showinfo("Резервная копия","Настройки экспортированы. Telegram-токен в файл не включён.",parent=root)
        except Exception as exc:messagebox.showerror("Ошибка экспорта",str(exc),parent=root)

    def refresh():
        try:
            data=request(token=token)
            cached.update(data)
            cfg=data.get("desktop") or {};state=data.get("state") or {}
            enabled.set(cfg.get("enabled",True));sound.set(cfg.get("sound_enabled",True));voice.set(cfg.get("voice_enabled",True))
            interval.set(int(cfg.get("poll_seconds",20)));banner.set(cfg.get("banner",""))
            tg=cfg.get("telegram") or {}
            telegram_enabled.set(tg.get("enabled") is True);channel.set(tg.get("channel") or channel.get())
            bot_name.set(("Бот: @"+tg.get("bot_username","")) if tg.get("bot_username") else ("Токен уже сохранён на сервере" if tg.get("configured") else "Требуется первичная привязка токена"))
            bot_token.set("")
            active=state.get("regions") or {}
            active_count.set(str(sum(1 for v in active.values() if v not in ("clear",None,False))))
            region_count.set(str(len(active)))
            ev=state.get("events") or []
            event_count.set(str(len(ev) if isinstance(ev,list) else 0))
            last_updated.set(safe_time(data.get("updated_at")))
            official=data.get("officialSource") or {}
            status=official.get("status","unknown")
            labels={"connected":"🟢 Источник подключён","stale_snapshot":"🟠 Снимок устарел","rate_limited":"🟠 Ограничение 429","partial_webhook":"🟠 Частичные данные","awaiting_official_api_snapshot":"🔴 Нет полного официального снимка"}
            source_status.set(labels.get(status,"⚪ "+str(status)))
            source_note.set(official.get("note") or "")
            snapshot_time.set(safe_time(official.get("fetchedAt")))
            retry_after.set(safe_time(official.get("retryAfter")))
            for tree in (audit_tree,event_tree):
                for item in tree.get_children():tree.delete(item)
            for item in (cfg.get("audit_log") or [])[-100:]:
                audit_tree.insert("", "end",values=(safe_time(item.get("at")),item.get("action",""),item.get("detail","")))
            for item in (ev if isinstance(ev,list) else [])[-100:]:
                if isinstance(item,dict):
                    event_tree.insert("", "end",values=(safe_time(item.get("at") or item.get("timestamp") or item.get("time")),item.get("type") or item.get("event") or "event",item.get("region") or item.get("name") or item.get("message") or ""))
            connection.set("🟢 Сервер подключён")
            footer.set("Данные обновлены: "+datetime.now().strftime("%H:%M:%S"))
        except urllib.error.HTTPError as exc:
            try:detail=exc.read().decode("utf-8")
            except Exception:detail=str(exc)
            connection.set("🔴 Ошибка сервера")
            footer.set("Ошибка загрузки: "+detail[:250])
        except Exception as exc:
            connection.set("🔴 Нет соединения")
            footer.set("Ошибка подключения: "+str(exc)[:250])

    def save():
        try:
            seconds=int(interval.get())
            if not 10<=seconds<=120:raise ValueError("Интервал должен быть от 10 до 120 секунд.")
            selected=channel.get().strip()
            if telegram_enabled.get() and not selected:raise ValueError("Укажи Telegram-канал.")
            if telegram_enabled.get() and not (cached.get("desktop",{}).get("telegram",{}).get("configured") or bot_token.get().strip()):
                raise ValueError("Для первой привязки нужен токен из BotFather.")
            body={"enabled":enabled.get(),"sound_enabled":sound.get(),"voice_enabled":voice.get(),"poll_seconds":seconds,"banner":banner.get(),"telegram":{"enabled":telegram_enabled.get(),"channel":selected,"bot_token":bot_token.get().strip()}}
            result=request(body,token)
            if not result.get("ok"):raise RuntimeError(result.get("error","Не удалось сохранить"))
            bot_token.set("")
            footer.set("🟢 Настройки сохранены. Клиенты получат их при следующей синхронизации.")
            refresh()
        except urllib.error.HTTPError as exc:
            try:detail=exc.read().decode("utf-8")
            except Exception:detail=str(exc)
            footer.set("🔴 Ошибка сохранения: "+detail[:300])
        except Exception as exc:footer.set("🔴 "+str(exc))

    def test_telegram():
        try:
            result=request({"action":"test_telegram","channel":channel.get().strip()},token)
            if not result.get("ok"):raise RuntimeError(result.get("error","Тест не прошёл"))
            messagebox.showinfo("Telegram","Тестовое сообщение отправлено в "+channel.get().strip(),parent=root)
            footer.set("🟢 Telegram: тестовое сообщение отправлено.")
        except urllib.error.HTTPError as exc:
            try:detail=exc.read().decode("utf-8")
            except Exception:detail=str(exc)
            footer.set("🔴 Ошибка Telegram: "+detail[:300])
        except Exception as exc:footer.set("🔴 "+str(exc))

    def check_api():
        try:
            req=urllib.request.Request(API+"/health",headers={"Accept":"application/json"})
            with urllib.request.urlopen(req,timeout=12) as response:health=json.loads(response.read().decode("utf-8"))
            messagebox.showinfo("Проверка API","API отвечает.\nОфициальный источник: "+str(health.get("officialSourceStatus"))+"\n"+str(health.get("message","")),parent=root)
        except Exception as exc:messagebox.showerror("Проверка API",str(exc),parent=root)

    ttk.Button(overview_buttons,text="Обновить всё",command=refresh).pack(side="left",padx=(0,8))
    ttk.Button(overview_buttons,text="Проверить API",command=check_api).pack(side="left")
    ttk.Button(controls,text="Сохранить настройки",command=save).pack(anchor="w",pady=14)
    ttk.Button(tg_buttons,text="Сохранить настройки",command=save).pack(side="left",padx=(0,8))
    ttk.Button(tg_buttons,text="Отправить тест в канал",command=test_telegram).pack(side="left",padx=(0,8))
    ttk.Button(tg_buttons,text="Обновить",command=refresh).pack(side="left")
    ttk.Button(system,text="Проверить API сейчас",command=check_api).pack(anchor="w",pady=8)
    ttk.Button(system,text="Обновить данные",command=refresh).pack(anchor="w")
    ttk.Button(events,text="Обновить журнал",command=refresh).pack(anchor="w",pady=8)
    ttk.Button(overview_buttons,text="Журнал событий",command=lambda:tabs.select(events)).pack(side="left",padx=8)
    refresh()
    root.mainloop()

if __name__=="__main__":
    login()
