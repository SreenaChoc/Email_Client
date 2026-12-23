import sys
import json
import logging
from smtp_client import SMTPClient
from pop3_client import POP3Client
from storage import MailStorage

def setup_logger(log_file):
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s"
    )

def load_config():
    try:
        with open("config.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[ERROR] Failed to load config.json: {e}")
        sys.exit(1)

def run_cli():
    config = load_config()
    setup_logger(config.get("log_file", "client.log"))
    storage = MailStorage(config.get("mailbox_dir", "local_mailbox"))
    smtp = SMTPClient(config["mail_server"], config["smtp_port"])
    pop3 = POP3Client(config["mail_server"], config["pop3_port"])
    while True:
        print("\n=== Lightweight Email Client (CLI Mode) ===")
        print("1. Check Inbox (Fetch new messages)")
        print("2. Read Local Message")
        print("3. Compose and Send Email")
        print("4. View Local Messages Summary")
        print("5. Launch GUI Mode")
        print("6. Exit")
        
        choice = input("Select an option (1-6): ").strip()
        if choice == "1":
            print("Connecting to POP3 server...")
            existing_uids = storage.get_existing_uids()
            success, result = pop3.fetch_emails(config["username"], config["password"], existing_uids)
            if success:
                saved = storage.save_emails(result)
                print(f"[OK] Fetched and saved {saved} new email(s) locally.")
                logging.info(f"Fetched {saved} emails successfully via CLI.")
            else:
                print(f"[ERROR] Failed to fetch emails: {result}")
                logging.error(f"POP3 fetch failed via CLI: {result}")
        elif choice == "2":
            emails = storage.load_local_emails()
            if not emails:
                print("No local messages found.")
                continue
            for idx, mail in enumerate(emails, 1):
                subj = mail.get("subject", "No Subject")
                frm = mail.get("from", "Unknown")
                dt = mail.get("date", "N/A")
                print(f"{idx}. Subject: {subj} | From: {frm} | Date: {dt}")
            sel = input("Enter email number to read: ").strip()
            if sel.isdigit() and 1 <= int(sel) <= len(emails):
                m = emails[int(sel) - 1]
                print(f"\n--- {m.get('subject','No Subject')} ---")
                print(f"From: {m.get('from','Unknown')}\nTo: {m.get('to','Unknown')}\nDate: {m.get('date','N/A')}\n")
                print(m.get('body',''))
            else:
                print("Invalid selection.")
        elif choice == "3":
            recipient = input("To (comma‑separated for multiple): ").strip()
            subject = input("Subject: ").strip()
            print("Body (enter lines, type END on a new line to finish):")
            body_lines = []
            while True:
                line = input()
                if line == "END":
                    break
                body_lines.append(line)
            body = "\n".join(body_lines)
            success, msg = smtp.send_email(config["username"], recipient, subject, body)
            if success:
                print(f"[OK] {msg}")
                logging.info(f"Sent email to {recipient}")
            else:
                print(f"[ERROR] {msg}")
                logging.error(f"Failed sending to {recipient}: {msg}")
        elif choice == "4":
            emails = storage.load_local_emails()
            print(f"\nTotal Local Messages: {len(emails)}")
            for idx, mail in enumerate(emails, 1):
                subj = mail.get("subject", "No Subject")
                frm = mail.get("from", "Unknown")
                dt = mail.get("date", "N/A")
                print(f"[{idx}] {subj} (From: {frm}, Date: {dt})")
        elif choice == "5":
            try:
                import gui
                import tkinter as tk
                root = tk.Tk()
                app = gui.MailClientApp(root)
                root.mainloop()
            except Exception as e:
                print(f"[ERROR] Could not start GUI: {e}")
        elif choice == "6":
            print("Exiting application.")
            break
        else:
            print("Invalid input, please try again.")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--gui":
        import gui
        import tkinter as tk
        root = tk.Tk()
        app = gui.MailClientApp(root)
        root.mainloop()
    else:
        run_cli()
