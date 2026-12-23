import os
import json
import datetime
from email.header import decode_header
from email.utils import parsedate_to_datetime


class MailStorage:
    def __init__(self, storage_dir="local_mailbox"):
        self.storage_dir = storage_dir
        if not os.path.exists(self.storage_dir):
            os.makedirs(self.storage_dir)

    def _decode_str(self, s):
        if not s:
            return ""
        decoded_chunks = decode_header(s)
        result = ""
        for chunk, encoding in decoded_chunks:
            if isinstance(chunk, bytes):
                if encoding:
                    try:
                        result += chunk.decode(encoding, errors="replace")
                    except:
                        result += chunk.decode("utf-8", errors="replace")
                else:
                    result += chunk.decode("utf-8", errors="replace")
            else:
                result += str(chunk)
        return result

    def parse_raw_message(self, raw_str):
        headers = {}
        body = ""
        lines = raw_str.splitlines()
        in_body = False
        current_header_key = None

        for line in lines:
            if line.startswith("+OK"):
                continue
            if line == ".":
                break
            if not in_body:
                if line == "":
                    in_body = True
                elif line.startswith(" ") or line.startswith("\t"):
                    if current_header_key and current_header_key in headers:
                        headers[current_header_key] += " " + line.strip()
                elif ":" in line:
                    key, val = line.split(":", 1)
                    current_header_key = key.strip().lower()
                    headers[current_header_key] = val.strip()
            else:
                body += line + "\n"

        raw_date = headers.get("date", "")
        formatted_date = ""
        if raw_date:
            try:
                dt = parsedate_to_datetime(raw_date)
                formatted_date = dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                formatted_date = raw_date
        if not formatted_date:
            formatted_date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return {
            "from": self._decode_str(headers.get("from", "Unknown")),
            "to": self._decode_str(headers.get("to", "Unknown")),
            "subject": self._decode_str(headers.get("subject", "No Subject")),
            "date": formatted_date,
            "body": body.strip(),
            "uid": headers.get("message-id", datetime.datetime.now().isoformat())
        }

    def save_emails(self, fetched_items):
        count = 0
        for item in fetched_items:
            raw = item["raw"]
            uid = item["uid"]
            parsed = self.parse_raw_message(raw)
            parsed["uid"] = uid
            filename = os.path.join(self.storage_dir, f"mail_{int(datetime.datetime.now().timestamp())}_{count}.json")
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(parsed, f, indent=4, ensure_ascii=False)
            count += 1
        return count

    def load_local_emails(self):
        emails = []
        if not os.path.exists(self.storage_dir):
            return emails
        for fname in sorted(os.listdir(self.storage_dir)):
            if fname.endswith(".json"):
                filepath = os.path.join(self.storage_dir, fname)
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        emails.append(json.load(f))
                except:
                    pass
        return emails

    def get_existing_uids(self):
        return {m.get("uid") for m in self.load_local_emails() if m.get("uid")}
