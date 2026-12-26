"""The world around the agents: the agency's booking system and its mailboxes, until Ctrl-C."""

import time
from threading import Thread

from longway.booking import HOST, PORT, system
from longway.post import PORT as MAIL
from longway.post import post_office

with post_office().open(MAIL) as office:
    Thread(target=system.run, args=["streamable-http"], daemon=True).start()
    print(f"The booking system: http://{HOST}:{PORT}/mcp\nMailboxes:",
          *(f"  {who}  password: {one.password}" for who, one in office.accounts.items()), sep="\n")
    seen = 0
    while True:
        for _, people, sent in office.sent[seen:]:
            print(f"\nSent to {', '.join(people)}: {sent['subject']}\n{sent.get_body(('plain',)).get_content()}")
        seen = len(office.sent)
        time.sleep(1)
