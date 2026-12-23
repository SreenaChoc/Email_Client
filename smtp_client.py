import socket
import logging
import re
BUFFER_SIZE = 4096

class SMTPClient:
    def __init__(self, host, port, timeout=5):
        self.host = host
        self.port = port
        self.timeout = timeout

    def _sanitize(self, text):
        if not text:
            return ""
        return str(text).replace("\r", "").replace("\n", "").strip()

    def _validate_email(self, email):
        pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
        return bool(re.match(pattern, email))

    def _receive_response(self, sock):
        buffer = bytearray()
        while True:
            chunk = sock.recv(BUFFER_SIZE)
            if not chunk:
                break
            buffer.extend(chunk)
            lines = buffer.decode("utf-8", errors="replace").splitlines(keepends=True)
            if lines:
                last_line = lines[-1]
                if len(last_line) >= 4 and last_line[3] == " " and last_line[:3].isdigit():
                    break
                if len(lines) == 1 and len(last_line.strip()) >= 3 and last_line.strip()[:3].isdigit() and not last_line.strip().startswith("250-"):
                    break
        return buffer.decode("utf-8", errors="replace")

    def _send_cmd(self, sock, cmd):
        sanitized_cmd = self._sanitize(cmd)
        sock.sendall((sanitized_cmd + "\r\n").encode("utf-8"))
        return self._receive_response(sock)

    def send_email(self, sender, recipients_str, subject, body):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        try:
            recipients = [r.strip() for r in recipients_str.replace(";", ",").split(",") if r.strip()]
            if not recipients:
                return False, "At least one valid recipient is required."
            for r in recipients:
                if not self._validate_email(r):
                    return False, f"Invalid recipient email address format: {r}"

            sock.connect((self.host, self.port))
            greeting = self._receive_response(sock)
            if not greeting.startswith("220"):
                raise Exception(f"Server refused connection: {greeting.strip()}")

            res = self._send_cmd(sock, "EHLO localhost")
            if not res.startswith("250"):
                res = self._send_cmd(sock, "HELO localhost")
                if not res.startswith("250"):
                    raise Exception(f"HELO/EHLO failed: {res.strip()}")

            res = self._send_cmd(sock, f"MAIL FROM: <{self._sanitize(sender)}>")
            if not res.startswith("250"):
                raise Exception(f"MAIL FROM failed: {res.strip()}")

            for recipient in recipients:
                res = self._send_cmd(sock, f"RCPT TO: <{self._sanitize(recipient)}>")
                if not res.startswith("250"):
                    raise Exception(f"RCPT TO failed for {recipient}: {res.strip()}")

            res = self._send_cmd(sock, "DATA")
            if not res.startswith("354"):
                raise Exception(f"DATA initiation failed: {res.strip()}")

            processed_lines = []
            for line in body.splitlines():
                if line.startswith("."):
                    line = "." + line
                processed_lines.append(line)
            safe_body = "\r\n".join(processed_lines)
            clean_subject = self._sanitize(subject)
            clean_to_header = ", ".join(recipients)
            email_payload = f"From: {sender}\r\nTo: {clean_to_header}\r\nSubject: {clean_subject}\r\n\r\n{safe_body}\r\n.\r\n"

            sock.sendall(email_payload.encode("utf-8"))
            res = self._receive_response(sock)
            if not res.startswith("250"):
                raise Exception(f"Sending content failed: {res.strip()}")
            self._send_cmd(sock, "QUIT")
            return True, "Email sent successfully to all recipients!"
        except socket.timeout:
            logging.error("SMTP connection timed out.", exc_info=True)
            return False, "Connection timed out while communicating with SMTP server."
        except Exception as e:
            logging.error(f"SMTP error: {e}", exc_info=True)
            return False, str(e)
        finally:
            try:
                sock.close()
            except:
                pass
