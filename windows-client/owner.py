import hashlib, tkinter as tk
from tkinter import ttk, messagebox
import webbrowser, urllib.request, json
from app import MAP, API, fetch_state

OWNER_CODE_HASH = hashlib.sha256(b"1234").hexdigest()  # Temporary starter code; change before public distribution.

def login():
    root=tk.Tk(); root.title("UA ALERT OWNER"); root.geometry("380x190")
    ttk.Label(root,text="UA ALERT — Панель власника",font=("Segoe UI",15,"bold")).pack(pady=16)
    ttk.Label(root,text="Введіть код власника").pack()
    entry=ttk.Entry(root,show="•",width=24); entry.pack(pady=8); entry.focus_set()
    def check():
        if hashlib.sha256(entry.get().encode()).hexdigest()!=OWNER_CODE_HASH:
            messagebox.showerror("Доступ заборонено","Неправильний код."); return
        root.destroy(); dashboard()
    ttk.Button(root,text="Увійти",command=check).pack()
    root.bind("<Return>",lambda e:check()); root.mainloop()

def dashboard():
    w=tk.Tk(); w.title("UA ALERT OWNER — керування"); w.geometry("500x300")
    ttk.Label(w,text="Панель власника UA ALERT",font=("Segoe UI",17,"bold")).pack(pady=18)
    state=tk.StringVar(value="Перевірка сервера…")
    ttk.Label(w,textvariable=state,wraplength=440).pack(pady=12)
    def check():
        try:
            p=fetch_state(); s=p.get("officialSource") or {}
            state.set("Сервер доступний. Офіційне джерело: "+str(s.get("status","невідомо"))+".\nАктивних позначок: "+str(sum(1 for x in (p.get("state",{}).get("regions") or {}).values() if x and x!="clear")))
        except Exception as e: state.set("Помилка підключення: "+str(e))
    row=ttk.Frame(w); row.pack(pady=12)
    ttk.Button(row,text="Відкрити карту для керування",command=lambda:webbrowser.open(MAP)).pack(side="left",padx=4)
    ttk.Button(row,text="Перевірити сервер",command=check).pack(side="left",padx=4)
    ttk.Label(w,text="Код 1234 — тимчасовий. Замініть його перед передачею програми іншим людям.\nКерування тривогами залишається в захищеній адмін-панелі карти.",foreground="#8a4b00").pack(pady=18)
    check(); w.mainloop()

if __name__=="__main__": login()
