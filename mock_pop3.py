import socket


def run_mock_pop3_server(host="127.0.0.1", port=1110):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen(1)
    print(f"[*] Mock POP3 Server running on {host}:{port}...")

    valid_user = "sri@example.com"
    valid_pass = "password123"

    sample_email = (
        "From: alice@example.com\r\n"
        "To: sri@example.com\r\n"
        "Subject: Welcome Test Email\r\n"
        "Date: Fri, 10 Oct 2026 08:00:00 +0000\r\n"
        "\r\n"
        "Hello! This is a test email fetched over a standard socket POP3 connection.\r\n"
        ".\r\n"
    )

    while True:
        conn, addr = server.accept()
        print(f"[+] Connection from {addr}")
        conn.sendall(b"+OK Mock POP3 Server Ready\r\n")

        received_user = None
        authenticated = False

        while True:
            data = conn.recv(1024)
            if not data:
                break

            raw = data.decode("utf-8", errors="replace")
            for cmd_line in raw.splitlines():
                cmd = cmd_line.strip()
                if not cmd:
                    continue

                cmd_upper = cmd.upper()
                print(f"<- Received: {cmd_upper}")

                if cmd_upper.startswith("USER"):
                    parts = cmd.split(maxsplit=1)
                    if len(parts) >= 2:
                        received_user = parts[1].strip()
                    conn.sendall(b"+OK User accepted\r\n")

                elif cmd_upper.startswith("PASS"):
                    parts = cmd.split(maxsplit=1)
                    given_pass = parts[1].strip() if len(parts) >= 2 else ""
                    if received_user == valid_user and given_pass == valid_pass:
                        authenticated = True
                        conn.sendall(b"+OK Password accepted\r\n")
                    else:
                        conn.sendall(b"-ERR Authentication failed, wrong user or password\r\n")
                        conn.close()
                        raise SystemExit

                elif cmd_upper.startswith("STAT"):
                    if not authenticated:
                        conn.sendall(b"-ERR Must authenticate first\r\n")
                        continue
                    conn.sendall(b"+OK 1 120\r\n")

                elif cmd_upper.startswith("UIDL"):
                    if not authenticated:
                        conn.sendall(b"-ERR Must authenticate first\r\n")
                        continue
                    conn.sendall(b"+OK Unique-ID listing follows\r\n1 uniq_msg_001\r\n.\r\n")

                elif cmd_upper.startswith("LIST"):
                    if not authenticated:
                        conn.sendall(b"-ERR Must authenticate first\r\n")
                        continue
                    conn.sendall(b"+OK 1 messages\r\n1 120\r\n.\r\n")

                elif cmd_upper.startswith("RETR"):
                    if not authenticated:
                        conn.sendall(b"-ERR Must authenticate first\r\n")
                        continue
                    conn.sendall(b"+OK 120 octets\r\n" + sample_email.encode("utf-8"))
                    conn.sendall(b"\r\n.\r\n")

                elif cmd_upper.startswith("QUIT"):
                    conn.sendall(b"+OK Logging off\r\n")
                    conn.close()
                    break

                else:
                    conn.sendall(b"-ERR Unknown command\r\n")

            if cmd_upper.startswith("QUIT"):
                break

        conn.close()


if __name__ == "__main__":
    run_mock_pop3_server()
