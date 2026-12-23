import socket
import logging

BUFFER_SIZE = 4096

class POP3Client:
    def __init__(self, host, port, timeout=5):
        self.host = host
        self.port = port
        self.timeout = timeout

    def _receive_line(self, sock):
        buffer = bytearray()
        while True:
            chunk = sock.recv(1)
            if not chunk:
                break
            buffer.extend(chunk)
            if buffer.endswith(b"\r\n"):
                break
        return buffer.decode("utf-8", errors="replace")

    def _receive_until(self, sock, delimiter=b"\r\n.\r\n"):
        buffer = bytearray()
        while True:
            chunk = sock.recv(BUFFER_SIZE)
            if not chunk:
                break
            buffer.extend(chunk)
            if delimiter in buffer:
                break
        return buffer.decode("utf-8", errors="replace")

    def fetch_emails(self, username, password, existing_uids=None):
        if existing_uids is None:
            existing_uids = set()

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        new_messages = []

        try:
            sock.connect((self.host, self.port))
            greeting = self._receive_line(sock)
            if not greeting.startswith("+OK"):
                raise Exception(f"POP3 connection failed: {greeting.strip()}")

            sock.sendall(f"USER {username}\r\n".encode("utf-8"))
            res = self._receive_line(sock)
            if not res.startswith("+OK"):
                err_msg = res.split(" ", 1)[1].strip() if " " in res else "Invalid username"
                raise Exception(err_msg)

            sock.sendall(f"PASS {password}\r\n".encode("utf-8"))
            res = self._receive_line(sock)
            if not res.startswith("+OK"):
                err_msg = res.split(" ", 1)[1].strip() if " " in res else "Authentication failed (wrong password)"
                raise Exception(err_msg)

            # Get message UIDLs for deduplication
            sock.sendall(b"UIDL\r\n")
            uidl_res = self._receive_until(sock)
            uid_map = {} # msg_num -> uid
            if uidl_res.startswith("+OK"):
                for line in uidl_res.splitlines():
                    parts = line.strip().split()
                    if len(parts) == 2 and parts[0].isdigit():
                        uid_map[int(parts[0])] = parts[1]

            # Get total message count via STAT
            sock.sendall(b"STAT\r\n")
            stat_res = self._receive_line(sock)
            parts = stat_res.split()
            count = int(parts[1]) if len(parts) >= 2 else 0

            for i in range(1, count + 1):
                uid = uid_map.get(i, f"msg_{i}")
                if uid in existing_uids:
                    continue  # Skip already downloaded message

                sock.sendall(f"RETR {i}\r\n".encode("utf-8"))
                raw_data = self._receive_until(sock)
                if raw_data.startswith("+OK"):
                    new_messages.append({"uid": uid, "raw": raw_data})
                else:
                    logging.warning(f"Failed to retrieve message {i}: {raw_data.strip()}")

            sock.sendall(b"QUIT\r\n")
            self._receive_line(sock) # Read final +OK logout reply
            return True, new_messages

        except socket.timeout:
            logging.error("POP3 connection timed out.", exc_info=True)
            return False, "Connection timed out while communicating with POP3 server."
        except Exception as e:
            logging.error(f"POP3 error: {e}", exc_info=True)
            return False, str(e)
        finally:
            try:
                sock.close()
            except:
                pass