import json
import logging
import os
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from smtp_client import SMTPClient
from pop3_client import POP3Client
from storage import MailStorage


class MailClientApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Mail Client")
        self.root.geometry("1300x780")
        self.root.minsize(1000, 600)

        self.PRIMARY_GREEN = "#00795c"
        self.GREEN_HOVER = "#00634a"
        self.BG_APP = "#ffffff"
        self.BG_SIDEBAR = "#ffffff"
        self.BG_LIST_HOVER = "#e8f4f1"
        self.BG_SECTION = "#f8f9fa"
        self.TEXT_MAIN = "#1f2937"
        self.TEXT_SECOND = "#6b7280"
        self.BORDER = "#e5e7eb"

        self.config = self.load_config()
        log_file = self.config.get("log_file", "client.log")
        if not os.path.isabs(log_file):
            log_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), log_file)
        self.setup_logger(log_file)

        mailbox_dir = self.config.get("mailbox_dir", "local_mailbox")
        if not os.path.isabs(mailbox_dir):
            mailbox_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), mailbox_dir)
        self.storage = MailStorage(mailbox_dir)
        self.smtp = SMTPClient(self.config["mail_server"], self.config["smtp_port"])
        self.pop3 = POP3Client(self.config["mail_server"], self.config["pop3_port"])

        self.is_busy = False
        self.current_mails = []
        self.compose_window = None
        self.apply_theme()
        self.build_layout()
        self.refresh_inbox_view()

    def load_config(self):
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            messagebox.showerror("Configuration Error", f"Failed to load config.json:\n{e}")
            return {
                "mail_server": "127.0.0.1",
                "smtp_port": 1025,
                "pop3_port": 1110,
                "username": "alice@example.com",
                "password": "password123",
                "mailbox_dir": "local_mailbox",
                "log_file": "client.log"
            }

    def setup_logger(self, log_file):
        logging.basicConfig(
            filename=log_file,
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(message)s"
        )

    def apply_theme(self):
        self.root.configure(bg=self.BG_APP)
        style = ttk.Style(self.root)
        style.theme_use("clam")

        FONT_NORMAL = ("Segoe UI", 10)
        FONT_BOLD = ("Segoe UI", 10, "bold")
        FONT_TITLE = ("Segoe UI", 13, "bold")

        style.configure("TFrame", background=self.BG_APP)
        style.configure("Side.TFrame", background=self.BG_SIDEBAR)
        style.configure("PaneBg.TFrame", background=self.BG_SECTION)

        style.configure("TLabel", background=self.BG_APP, foreground=self.TEXT_MAIN, font=FONT_NORMAL)
        style.configure("Title.TLabel", background=self.BG_APP, foreground=self.TEXT_MAIN, font=FONT_TITLE)
        style.configure("Sub.TLabel", background=self.BG_APP, foreground=self.TEXT_SECOND, font=("Segoe UI",9))

        style.configure("Folder.TButton", font=FONT_NORMAL, padding=(10, 10),
                        background=self.BG_SIDEBAR, foreground=self.TEXT_MAIN, borderwidth=0)
        style.map("Folder.TButton",
                  background=[("selected", self.PRIMARY_GREEN), ("active", self.BG_LIST_HOVER)],
                  foreground=[("selected", "#ffffff")])

        style.configure("Primary.TButton", font=FONT_NORMAL, padding=(16, 8),
                        background=self.PRIMARY_GREEN, foreground="#ffffff", borderwidth=0)
        style.map("Primary.TButton", background=[("active", self.GREEN_HOVER)])

        style.configure("Ghost.TButton", font=FONT_NORMAL, padding=(16,8),
                        background="#ffffff", foreground=self.TEXT_MAIN, bordercolor=self.BORDER)
        style.map("Ghost.TButton", background=[("active", self.BG_LIST_HOVER)])

        style.configure("Treeview", background="#ffffff", fieldbackground="#ffffff",
                        foreground=self.TEXT_MAIN, rowheight=42, borderwidth=0, font=FONT_NORMAL)
        style.configure("Treeview.Heading", background=self.BG_SECTION, foreground=self.TEXT_MAIN,
                        font=FONT_BOLD, padding=6)
        style.map("Treeview", background=[("selected", self.BG_LIST_HOVER)], foreground=[("selected", self.TEXT_MAIN)])

        style.configure("TEntry", fieldbackground="#ffffff", bordercolor=self.BORDER, padding=7, font=FONT_NORMAL)

    def build_layout(self):
        header = ttk.Frame(self.root, padding=(20,14))
        header.pack(fill=tk.X)
        ttk.Label(header, text="Mail Client", style="Title.TLabel").pack(side=tk.LEFT)

        main_pane = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=14, pady=0)

        frame_sidebar = ttk.Frame(main_pane, style="Side.TFrame", width=180)
        frame_sidebar.pack_propagate(False)

        self.btn_inbox_folder = ttk.Button(frame_sidebar, text="Inbox", style="Folder.TButton", command=lambda:self.switch_folder("inbox"))
        self.btn_inbox_folder.pack(fill=tk.X)
        self.btn_inbox_folder.state(["selected"])

        ttk.Button(frame_sidebar, text="Sent", style="Folder.TButton", command=lambda:self.switch_folder("sent")).pack(fill=tk.X)
        ttk.Button(frame_sidebar, text="Local Mailbox", style="Folder.TButton", command=lambda:self.switch_folder("local")).pack(fill=tk.X)

        self.sidebar_count_label = ttk.Label(frame_sidebar, text="0 messages", style="Sub.TLabel")
        self.sidebar_count_label.pack(anchor=tk.W, padx=10, pady=(20,0))
        main_pane.add(frame_sidebar, weight=1)

        frame_emaillist = ttk.Frame(main_pane)
        traffic = ttk.Frame(frame_emaillist)
        traffic.pack(fill=tk.X, padx=10, pady=8)
        for color in ["#ff5f57", "#ffbd2e", "#28c840"]:
            dot = tk.Canvas(traffic, width=12, height=12, bg=color, highlightthickness=0)
            dot.pack(side=tk.LEFT, padx=2)

        self.tree = ttk.Treeview(frame_emaillist, columns=("subject", "sender"), show="headings", selectmode="browse")
        self.tree.heading("subject", text="Subject")
        self.tree.heading("sender", text="From")
        self.tree.column("subject", width=300, stretch=True)
        self.tree.column("sender", width=160, stretch=False)
        self.tree.bind("<<TreeviewSelect>>", self.on_message_select)

        scroll_mid = ttk.Scrollbar(frame_emaillist, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_mid.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(8,0), pady=4)
        scroll_mid.pack(side=tk.RIGHT, fill=tk.Y)
        main_pane.add(frame_emaillist, weight=2)

        frame_read = ttk.Frame(main_pane)
        header_right = ttk.Frame(frame_read)
        header_right.pack(fill=tk.X, padx=10, pady=8)
        ttk.Label(header_right, text="Mailbox", font=("Segoe UI",10)).pack(side=tk.LEFT)

        self.text_viewer = tk.Text(frame_read, wrap=tk.WORD, state=tk.DISABLED,
                                   font=("Segoe UI", 10), bg="#ffffff", fg=self.TEXT_MAIN,
                                   relief=tk.FLAT, padx=16, pady=16)
        scroll_right = ttk.Scrollbar(frame_read, orient=tk.VERTICAL, command=self.text_viewer.yview)
        self.text_viewer.configure(yscrollcommand=scroll_right.set)
        self.text_viewer.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8, pady=4)
        scroll_right.pack(side=tk.RIGHT, fill=tk.Y)

        btn_bar = ttk.Frame(frame_read)
        btn_bar.pack(fill=tk.X, padx=14, pady=14)
        self.btn_new_email = ttk.Button(btn_bar, text="New Email", style="Primary.TButton", command=self.open_compose_form)
        self.btn_refresh = ttk.Button(btn_bar, text="Refresh", style="Ghost.TButton", command=self.fetch_inbox_background)
        self.btn_new_email.pack(side=tk.RIGHT, padx=4)
        self.btn_refresh.pack(side=tk.RIGHT, padx=4)
        main_pane.add(frame_read, weight=3)

    def switch_folder(self, folder):
        self.refresh_inbox_view()

    def refresh_inbox_view(self):
        self.tree.delete(*self.tree.get_children())
        self.current_mails = self.storage.load_local_emails()
        for mail in self.current_mails:
            title = mail.get("subject", "No Subject")
            sender = mail.get("from", "Unknown")
            self.tree.insert("", tk.END, values=(title, sender))
        count = len(self.current_mails)
        self.sidebar_count_label.config(text=f"{count} message{'s' if count !=1 else ''}")
        self.set_status(f"Loaded {count} messages")

    def on_message_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        iid = selected[0]
        idx = self.tree.index(iid)
        if 0 <= idx < len(self.current_mails):
            mail = self.current_mails[idx]
            content = (
                f"From: {mail.get('from', '-')}\n"
                f"To: {mail.get('to', '-')}\n"
                f"Date: {mail.get('date', '-')}\n"
                f"Subject: {mail.get('subject', '-')}\n\n"
                f"{mail.get('body', '')}"
            )
            self.text_viewer.config(state=tk.NORMAL)
            self.text_viewer.delete("1.0", tk.END)
            self.text_viewer.insert(tk.END, content)
            self.text_viewer.config(state=tk.DISABLED)

    def open_compose_form(self):
        if self.compose_window is not None and self.compose_window.winfo_exists():
            self.compose_window.lift()
            return
        win = tk.Toplevel(self.root)
        win.title("New Email")
        win.geometry("620x460")
        win.configure(bg="#ffffff")
        self.compose_window = win

        form = ttk.Frame(win, padding=16)
        form.pack(fill=tk.BOTH, expand=True)

        ttk.Label(form, text="To:").grid(row=0, column=0, sticky=tk.W, pady=6)
        entry_to = ttk.Entry(form)
        entry_to.grid(row=0, column=1, sticky=tk.EW, padx=(10,0), pady=6)

        ttk.Label(form, text="Subject:").grid(row=1, column=0, sticky=tk.W, pady=6)
        entry_subj = ttk.Entry(form)
        entry_subj.grid(row=1, column=1, sticky=tk.EW, padx=(10,0), pady=6)

        ttk.Label(form, text="Body:").grid(row=2, column=0, sticky=tk.NW, pady=6)
        body_text = tk.Text(form, wrap=tk.WORD, font=("Segoe UI",10))
        body_text.grid(row=2, column=1, sticky=tk.NSEW, padx=(10,0), pady=6)

        def submit():
            to_raw = entry_to.get().strip()
            subj = entry_subj.get().strip()
            body = body_text.get("1.0", tk.END).strip()
            if not to_raw or not body:
                messagebox.showwarning("Validation", "Recipient and body required")
                return
            success, msg = self.smtp.send_email(self.config["username"], to_raw, subj, body)
            if success:
                messagebox.showinfo("Result", msg)
            else:
                messagebox.showerror("Error", msg)
            win.destroy()
        ttk.Button(form, text="Send", style="Primary.TButton", command=submit).grid(row=3, column=1, sticky=tk.E, pady=10)
        form.columnconfigure(1, weight=1)
        form.rowconfigure(2, weight=1)

    def fetch_inbox_background(self):
        if self.is_busy:
            return
        self.set_busy(True)
        self.set_status("Fetching messages...")
        def worker():
            existing_uids = self.storage.get_existing_uids()
            success, result = self.pop3.fetch_emails(self.config["username"], self.config["password"], existing_uids)
            self.root.after(0, lambda: self._fetch_done(success, result))
        threading.Thread(target=worker, daemon=True).start()

    def _fetch_done(self, success, result):
        self.set_busy(False)
        if success:
            saved = self.storage.save_emails(result)
            messagebox.showinfo("Fetch Complete", f"Saved {saved} new messages")
            self.refresh_inbox_view()
        else:
            messagebox.showerror("Fetch Error", str(result))

    def set_status(self, text):
        self.root.after(0, lambda: self.root.title(f"Mail Client | {text}"))

    def set_busy(self, busy):
        self.is_busy = busy
        state = tk.DISABLED if busy else tk.NORMAL
        self.root.after(0, lambda: self.btn_refresh.config(state=state))


def main():
    root = tk.Tk()
    app = MailClientApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
