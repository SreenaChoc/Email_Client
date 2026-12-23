# Lightweight Email Client

A Python-based desktop email client built using raw TCP sockets supporting SMTP and POP3 protocols, complete with a graphical user interface (GUI) and local mailbox persistence.

## Features

* **SMTP Sending:** Compose and send plain-text emails to one or multiple recipients using raw sockets.
* **POP3 Receiving:** Connect, authenticate, and retrieve messages from a POP3 server.
* **Local Mailbox:** Save downloaded messages locally as JSON files so they persist across sessions.
* **Graphical User Interface:** Built with Python's Tkinter for checking the inbox, reading messages, and composing mail.
* **Mock Server:** Includes a built-in mock POP3 server script for offline testing and development.


## Project Structure

```text
Email_Client/
│
└── source/
    ├── gui.py            # Tkinter-based graphical user interface
    ├── main.py           # Application entry point
    ├── smtp_client.py    # SMTP protocol implementation over raw sockets
    ├── pop3_client.py    # POP3 protocol implementation over raw sockets
    ├── mock_pop3.py      # Mock POP3 server for testing
    ├── storage.py        # Local JSON-based mail storage management
    ├── config.json       # Configuration settings (server, port, credentials)
    └── local_mailbox/    # Directory storing downloaded email messages
```

---

## Prerequisites & Installation

* **Python 3.8** installed.

## Running the Application

1. Open a terminal and navigate to the `source/` directory:
   ```bash
   cd Email_Client/source
   ```

2. Start the mock POP3 server for local testing:
   ```bash
   python mock_pop3.py
   ```

3. Launch the main application GUI:
   ```bash
   python main.py
   ```