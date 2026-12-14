"""Tkinter chat window for the University Helpdesk Bot."""

import os
import tkinter as tk
from datetime import datetime
from tkinter import messagebox

from .engine import DEFAULT_CSV, HelpdeskBot, is_greeting

CSV_FILE = str(DEFAULT_CSV)
MAX_MESSAGES = 30  # older chat bubbles are removed so scrolling never gets stuck


# ---------- Colours & fonts ----------
BG = "#eef2f7"
HEADER_BG = "#1e3a8a"
HEADER_FG = "#ffffff"
SIDEBAR_BG = "#ffffff"
USER_BUBBLE = "#2563eb"
USER_TEXT = "#ffffff"
BOT_BUBBLE = "#ffffff"
BOT_TEXT = "#1f2937"
MUTED = "#6b7280"
ACCENT = "#2563eb"
ACCENT_HOVER = "#1d4ed8"
CHIP_BG = "#e0e7ff"
CHIP_HOVER = "#c7d2fe"
FONT = ("Segoe UI", 11)
FONT_SMALL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI", 11, "bold")
FONT_TITLE = ("Segoe UI", 16, "bold")

QUICK_QUESTIONS = [
    "How is CGPA calculated?",
    "When is the university open?",
    "What is the last date of monthly payment?",
    "What are the admission requirements?",
    "When is the final exam?",
    "How can I pay my fees?",
]


class HelpdeskApp:
    def __init__(self, root):
        self.root = root
        self.root.title("University Helpdesk")
        self.root.geometry("980x680")
        self.root.minsize(760, 520)
        self.root.configure(bg=BG)

        if not os.path.exists(CSV_FILE):
            messagebox.showerror("Missing file",
                                 f"helpdesk_data.csv not found.\n\nLooked in:\n{CSV_FILE}\n\n"
                                 "The file should be in helpdesk_bot/data/.")
            root.destroy()
            return
        self.bot = HelpdeskBot(CSV_FILE)

        self._build_header()
        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True)
        self._build_sidebar(body)
        self._build_chat(body)

        self.add_bot_message(
            "Hello! 👋 I'm the University Helpdesk assistant.\n"
            "Ask me about CGPA, fees, payment dates, deadlines, office hours "
            "or admission. You can also click a topic on the left.")
        self.entry.focus_set()

    # ---------- Layout ----------
    def _build_header(self):
        header = tk.Frame(self.root, bg=HEADER_BG, height=64)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="🎓  University Helpdesk", bg=HEADER_BG,
                 fg=HEADER_FG, font=FONT_TITLE).pack(side="left", padx=20)
        self.status = tk.Label(header, text="● Online  ·  Offline knowledge base",
                               bg=HEADER_BG, fg="#a5f3c4", font=FONT_SMALL)
        self.status.pack(side="left", padx=4, pady=(6, 0))
        clear_btn = tk.Label(header, text="Clear chat", bg="#334f9e", fg="white",
                             font=FONT_SMALL, padx=12, pady=5, cursor="hand2")
        clear_btn.pack(side="right", padx=20)
        clear_btn.bind("<Button-1>", lambda e: self.clear_chat())

    def _build_sidebar(self, parent):
        side = tk.Frame(parent, bg=SIDEBAR_BG, width=240)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        tk.Label(side, text="Topics", bg=SIDEBAR_BG, fg=BOT_TEXT,
                 font=FONT_BOLD, anchor="w").pack(fill="x", padx=16, pady=(16, 6))

        # One button per category in the CSV
        categories = []
        for row in self.bot.rows:
            c = row.get("category", "").strip()
            if c and c not in categories:
                categories.append(c)
        for cat in categories:
            self._sidebar_button(side, cat, lambda c=cat: self.show_category(c))

        tk.Label(side, text=f"{len(self.bot.rows)} answers loaded from CSV",
                 bg=SIDEBAR_BG, fg=MUTED, font=FONT_SMALL).pack(
            side="bottom", pady=12)

    def _sidebar_button(self, parent, text, command):
        b = tk.Label(parent, text="  " + text, bg=SIDEBAR_BG, fg=BOT_TEXT,
                     font=FONT, anchor="w", padx=10, pady=8, cursor="hand2")
        b.pack(fill="x", padx=10, pady=1)
        b.bind("<Enter>", lambda e: b.config(bg=CHIP_BG))
        b.bind("<Leave>", lambda e: b.config(bg=SIDEBAR_BG))
        b.bind("<Button-1>", lambda e: command())

    def _build_chat(self, parent):
        chat = tk.Frame(parent, bg=BG)
        chat.pack(side="left", fill="both", expand=True)

        # Scrollable message area
        holder = tk.Frame(chat, bg=BG)
        holder.pack(fill="both", expand=True, padx=(10, 0), pady=(10, 0))
        self.canvas = tk.Canvas(holder, bg=BG, highlightthickness=0)
        sb = tk.Scrollbar(holder, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.msg_frame = tk.Frame(self.canvas, bg=BG)
        self.msg_window = self.canvas.create_window((0, 0), window=self.msg_frame,
                                                    anchor="nw")
        self.msg_frame.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)      # Windows/Mac
        self.canvas.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units"))
        self.canvas.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(1, "units"))

        # Quick-question chips
        self.chips = tk.Frame(chat, bg=BG)
        self.chips.pack(fill="x", padx=14, pady=(6, 0))
        self._render_chips(QUICK_QUESTIONS)

        # Input bar
        bar = tk.Frame(chat, bg="white", highlightbackground="#d1d5db",
                       highlightthickness=1)
        bar.pack(fill="x", padx=14, pady=12)
        self.entry = tk.Entry(bar, font=FONT, relief="flat", bg="white",
                              highlightthickness=0, bd=0,
                              fg=BOT_TEXT, insertbackground=BOT_TEXT)
        self.entry.pack(side="left", fill="x", expand=True, padx=12, ipady=10)
        self.entry.bind("<Return>", lambda e: self.send())
        self.send_btn = tk.Label(bar, text="Send ➤", bg=ACCENT, fg="white",
                                 font=FONT_BOLD, padx=18, pady=8, cursor="hand2")
        self.send_btn.pack(side="right", padx=6, pady=6)
        self.send_btn.bind("<Button-1>", lambda e: self.send())
        self.send_btn.bind("<Enter>", lambda e: self.send_btn.config(bg=ACCENT_HOVER))
        self.send_btn.bind("<Leave>", lambda e: self.send_btn.config(bg=ACCENT))

    def _render_chips(self, questions):
        for w in self.chips.winfo_children():
            w.destroy()
        row = tk.Frame(self.chips, bg=BG)
        row.pack(fill="x")
        width_used, max_width = 0, max(self.canvas.winfo_width(), 600)
        for q in questions:
            est = len(q) * 7 + 30
            if width_used + est > max_width:
                row = tk.Frame(self.chips, bg=BG)
                row.pack(fill="x", pady=(4, 0))
                width_used = 0
            chip = tk.Label(row, text=q, bg=CHIP_BG, fg=HEADER_BG, font=FONT_SMALL,
                            padx=10, pady=5, cursor="hand2")
            chip.pack(side="left", padx=(0, 6))
            chip.bind("<Enter>", lambda e, c=chip: c.config(bg=CHIP_HOVER))
            chip.bind("<Leave>", lambda e, c=chip: c.config(bg=CHIP_BG))
            chip.bind("<Button-1>", lambda e, text=q: self.send(text))
            width_used += est

    # ---------- Messages ----------
    def _on_canvas_resize(self, event):
        self.canvas.itemconfig(self.msg_window, width=event.width)
        wrap = int(event.width * 0.62)
        for bubble in self.msg_frame.winfo_children():
            for w in bubble.winfo_children():
                if getattr(w, "is_text", False):
                    w.config(wraplength=wrap)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120) or (-1 if event.delta > 0 else 1),
                                 "units")

    def _add_bubble(self, text, sender, extra=None):
        is_user = sender == "user"
        wrap = int(max(self.canvas.winfo_width(), 600) * 0.62)
        outer = tk.Frame(self.msg_frame, bg=BG)
        outer.pack(fill="x", pady=5, padx=10)

        name = "You" if is_user else "🤖 Helpdesk"
        time = datetime.now().strftime("%I:%M %p").lstrip("0")
        meta = tk.Label(outer, text=f"{name}  ·  {time}", bg=BG, fg=MUTED,
                        font=FONT_SMALL)
        meta.pack(anchor="e" if is_user else "w", padx=4)

        bubble = tk.Label(outer, text=text, justify="left", wraplength=wrap,
                          bg=USER_BUBBLE if is_user else BOT_BUBBLE,
                          fg=USER_TEXT if is_user else BOT_TEXT,
                          font=FONT, padx=14, pady=10, anchor="w")
        bubble.is_text = True
        if not is_user:
            bubble.config(highlightbackground="#dbe1ea", highlightthickness=1)
        bubble.pack(anchor="e" if is_user else "w")

        if extra:
            tk.Label(outer, text=extra, bg=BG, fg=MUTED, font=FONT_SMALL).pack(
                anchor="w", padx=4, pady=(2, 0))
        # Tkinter can't display a very tall scrolling frame, so drop old bubbles
        for old in self.msg_frame.winfo_children()[:-MAX_MESSAGES]:
            old.destroy()
        self._scroll_bottom()
        return outer

    def add_user_message(self, text):
        self._add_bubble(text, "user")

    def add_bot_message(self, text, extra=None):
        self._add_bubble(text, "bot", extra)

    def _scroll_bottom(self):
        def to_bottom():
            self.root.update_idletasks()
            # Refresh the scroll area first, so we don't scroll to the old bottom
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            self.canvas.yview_moveto(1.0)

        to_bottom()
        self.root.after(60, to_bottom)

    # ---------- Actions ----------
    def send(self, text=None):
        text = (text if text is not None else self.entry.get()).strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self.add_user_message(text)
        typing = self._add_bubble("typing…", "bot")
        self.root.after(450, lambda: self._reply(text, typing))

    def _reply(self, text, typing_widget):
        typing_widget.destroy()
        answer, score, row = self.bot.answer(text)
        if is_greeting(text):
            self.add_bot_message(answer)
            self._render_chips(QUICK_QUESTIONS)
        elif row:
            extra = f"Topic: {row.get('category', '')}  ·  Matched: “{row['question']}”"
            self.add_bot_message(answer, extra)
            self._render_related(row)
        else:
            self.add_bot_message(answer + "\n\nTry one of the suggested questions below.")
            self._render_chips(QUICK_QUESTIONS)

    def _render_related(self, row):
        """After an answer, suggest other questions from the same topic."""
        cat = row.get("category", "")
        related = [r["question"] for r in self.bot.rows
                   if r.get("category") == cat and r is not row][:4]
        self._render_chips(related or QUICK_QUESTIONS)

    def show_category(self, category):
        questions = [r["question"] for r in self.bot.rows
                     if r.get("category") == category]
        listing = "\n".join(f"•  {q}" for q in questions)
        self.add_bot_message(f"Here's what I can help with in {category}:\n\n{listing}"
                             "\n\nClick a question below or type your own.")
        self._render_chips(questions)

    def clear_chat(self):
        for w in self.msg_frame.winfo_children():
            w.destroy()
        self._render_chips(QUICK_QUESTIONS)
        self.add_bot_message("Chat cleared. How can I help you?")


def main():
    root = tk.Tk()
    try:  # sharper text on Windows high-DPI screens
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    HelpdeskApp(root)
    root.mainloop()
