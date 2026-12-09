import json, os, sys, threading, time, urllib.request, urllib.error, webbrowser, tkinter as tk
from tkinter import ttk, messagebox
import winsound

API = "https://mlflfnbzmrmlyxtafbrr.supabase.co/functions/v1/ua-alert-api"
MAP = "https://ukraine-alert-map-pi.vercel.app/"
POLL_SECONDS = 20
OWNER = os.environ.get("UA_ALERT_OWNER_MODE") == "1"

def fetch_state():
    req = urllib.request.Request(API, headers={"Accept": "application/json", "User-Agent": "UA-ALERT-Windows/1.0"})
    with urllib.request.urlopen(req, timeout=12) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not payload.get("ok") or not isinstance(payload.get("state"), dict):
        raise RuntimeError("Сервер вернул некорректные данные")
    return payload

def speak(text):
    # Windows built-in Ukrainian/Russian voice if installed; fallback to a short system sound.
    safe = text.replace("'", " ").replace('"', " ").replace("\n", " ")[:220]
    script = "Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Speak('" + safe.replace("'", "''") + "')"
    try:
        import subprocess
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)

class UaAlertApp:
    def __init__(self, root):
        self.root = root
        self.root.title("UA ALERT — Windows")
        self.root.geometry("540x410")
        self.root.minsize(460, 340)
        self.previous = None
        self.busy = False
        self.enabled = tk.BooleanVar(value=True)
        self.status = tk.StringVar(value="Підключення до сервера…")
        self.summary = tk.StringVar(value="Очікування офіційних даних")
        self._build()
        self.root.after(500, self.refresh)

    def _build(self):
        outer = ttk.Frame(self.root, padding=16); outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="🇺🇦 UA ALERT", font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ttk.Label(outer, text="Сповіщення про повітряні тривоги та відбої", font=("Segoe UI", 10)).pack(anchor="w", pady=(0,12))
        ttk.Label(outer, textvariable=self.status, font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Label(outer, textvariable=self.summary, wraplength=490, justify="left").pack(anchor="w", pady=12)
        ttk.Checkbutton(outer, text="Звукові сповіщення та голос", variable=self.enabled).pack(anchor="w", pady=4)
        row=ttk.Frame(outer); row.pack(fill="x", pady=10)
        ttk.Button(row, text="Відкрити карту", command=lambda:webbrowser.open(MAP)).pack(side="left")
        ttk.Button(row, text="Перевірити зараз", command=self.refresh).pack(side="left", padx=8)
        ttk.Button(row, text="Вихід", command=self.root.destroy).pack(side="right")
        ttk.Separator(outer).pack(fill="x", pady=8)
        ttk.Label(outer, text="Дані надходять із сервера UA ALERT. Якщо джерело застаріло або недоступне, програма не оголошує відбій. Завжди звіряйтеся з офіційними сповіщеннями.", wraplength=490, foreground="#555").pack(anchor="w")
        self.root.protocol("WM_DELETE_WINDOW", self.root.withdraw)

    def refresh(self):
        if self.busy: return
        self.busy = True
        threading.Thread(target=self._poll, daemon=True).start()

    def _poll(self):
        try:
            payload=fetch_state()
            source=payload.get("officialSource") or {}
            connected=source.get("connected") is True
            state=payload["state"]
            regions=state.get("regions") or {}
            city_alerts=state.get("cityAlerts") or []
            active=[]
            for region, status in regions.items():
                if status and status != "clear":
                    active.append(str(region))
            for item in city_alerts:
                if isinstance(item,dict) and item.get("status") not in (None,"clear"):
                    active.append(str(item.get("city") or item.get("oblast") or "місто"))
            active=sorted(set(active))
            if connected:
                status_text="🟢 Офіційне джерело підключене"
                summary_text=("Активні позначки: " + ", ".join(active[:12])) if active else "За останнім офіційним знімком активних тривог не виявлено."
                snapshot={"connected":True,"active":active}
                if self.previous is not None and self.enabled.get():
                    old=set(self.previous.get("active",[])); new=set(active)
                    for name in sorted(new-old):
                        winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS)
                        speak("Увага. Повітряна тривога. " + name)
                        self.root.after(0, lambda n=name:self._popup("ПОВІТРЯНА ТРИВОГА", n))
                    for name in sorted(old-new):
                        winsound.PlaySound("SystemAsterisk", winsound.SND_ALIAS)
                        speak("Відбій повітряної тривоги. " + name)
                        self.root.after(0, lambda n=name:self._popup("ВІДБІЙ", n))
                self.previous=snapshot
            else:
                status_text="🟠 Офіційне джерело не підтверджене"
                note=source.get("note") or "Немає актуального офіційного знімка."
                summary_text=str(note) + " Попередні дані не трактуються як відбій."
            self.root.after(0, lambda:self._update_ui(status_text,summary_text))
        except Exception as exc:
            self.root.after(0, lambda:self._update_ui("🔴 Немає зв'язку із сервером", "Перевірте інтернет. Відсутність зв'язку не означає відбій. " + str(exc)))
        finally:
            self.busy=False
            self.root.after(POLL_SECONDS*1000, self.refresh)

    def _update_ui(self, status, summary):
        self.status.set(status); self.summary.set(summary)

    def _popup(self, title, text):
        if not self.root.winfo_viewable():
            self.root.deiconify()
        self.root.lift()
        messagebox.showinfo(title, text, parent=self.root)

def main():
    root=tk.Tk()
    app=UaAlertApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
