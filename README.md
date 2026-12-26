# Longway Travel

The desk of a small, made-up travel agency, run with [keystone-agents](https://github.com/hsoni0303/keystone-agents)
and used through [keystone-frontend](https://github.com/hsoni0303/keystone-frontend). A choir wants to go to Lisbon, a
family to Kyoto, and two people by train through Norway. The agents compare flights and stays, watch budgets, read the
travellers' forms, know the rules of the house, search the web, book after a yes, and keep working while you are away.

It shows what a company with a platform of its own has to bring: **an MCP server for its backend, and prompts for its
work**. There is no other code for the agents or the page here. All of that comes from the two libraries and is switched
on in [`keystone.yaml`](keystone.yaml).

![The film: a team of agents at work, a swarm, bots that work together, scheduled work, and the rest](docs/film.webp)

Filmed in the running demo; only the waits are cut. [The same with sound](https://github.com/hsoni0303/keystone-travel-demo/raw/main/docs/film.mp4) (3:53, 10 MB to download).

![The travel desk: an answer in the chat, and the table behind it on the board](docs/chat.png)

**Want to build this yourself?** [The tutorial](TUTORIAL.md) starts from an empty folder and adds one thing at a time.

All people, prices and houses here are invented, and booking only marks an offer as booked in memory.

## Start

You need Python 3.12, Node.js 22.12, and a chat model that calls tools behind an address that speaks OpenAI's format,
such as vLLM. It was built and tried with an open model, `qwen3.8-flash-next`.

**1. The agents**

```bash
git clone https://github.com/hsoni0303/keystone-agents.git
git clone https://github.com/hsoni0303/keystone-frontend.git
git clone https://github.com/hsoni0303/keystone-travel-demo.git
python3.12 -m venv .venv && source .venv/bin/activate
cd keystone-agents
pip install -e packages/core -e packages/verify -e packages/voice -e packages/computer -e "packages/agents[all]"
cd ../keystone-travel-demo
cp .env.example .env          # the address and name of your model
python -m longway             # the agency's backend: leave it open, and go on in a second terminal
```

In the second terminal, in the same folder:

```bash
source ../.venv/bin/activate
set -a; source .env; set +a
keystone serve --port 8100
```

**2. The page**, in a third terminal, where you cloned the three:

```bash
cd keystone-frontend
cp ../keystone-travel-demo/frontend.env .env.local
npm install
npm start                     # http://localhost:5173
```

**3. More, when you want it**

| For | Do this |
|---|---|
| Web search and deep research | `docker run -d -p 127.0.0.1:8888:8080 -v "$PWD/search:/etc/searxng" searxng/searxng` in this folder |
| The agents' own browser and terminal | Docker, and once `keystone computer build` |
| Mail and a calendar | `python -m longway` pretends the mailboxes too. Open **Settings → Accounts**, with `ana@longway.example` and `ana-pretended` for both |
| Speaking and calls | a server with Qwen3-ASR, one with Qwen3-TTS and a clip of a voice: the lines for voice in `.env` |
| Everything kept after a restart | Postgres, and `KEYSTONE_DATABASE_URL` in `.env` |

## What to try

| Ask or do | What it shows |
|---|---|
| "Is the choir ready for Lisbon? Read the twelve forms for passport problems, look up our house rule on them, and let the helper look on Wikivoyage which train goes from the airport into town." | A team at work: the lead gives each part to the agent who knows it. Click the steps under the answer, then **Play it again** |
| "Read all twelve traveller forms: whose passport is a problem, and what must the kitchen know?" | A swarm: one helper for each form, side by side. Watch them in the panel on the right |
| **Bots → +** | Bots of your own. Six are filled in already, such as one that watches fares |
| Make the bots Researcher and Letter writer, then tell the second: "Ask the Researcher which stay in Lisbon is the cheapest for the choir, then write them two friendly lines about it." | Bots that work together: one asks the other, and goes on with the answer |
| "Every weekday at half past eight, tell me the lowest fare to Lisbon." | A job that runs by itself. It starts with your yes |
| **Jobs** | All that runs by itself. Try a job out before its time |
| In the assistant's chat: "Work out in the background which trip has the tightest budget." | It opens a chat of its own for the work, and comes back with the result |
| "Which flights and stays fit the choir's Lisbon budget?" | A table whose figures code has checked. Click the steps under the answer to see who did what |
| "What do we keep if the choir cancels three weeks before?" | The rules of the house, with the page they stand on |
| "Book flight LIS-F2 for the choir." | Nothing is booked before your yes |
| "Leila wrote about the choir's flights. Draft her an answer." | It reads the mail, looks the prices up and writes. Only you can press Send. (Needs mail) |
| "When am I free for an hour tomorrow?" | It reads your calendar. (Needs the calendar) |
| "Design an A3 poster: Harbour Choir in Lisbon, 14 February at 7 pm, free entry. In warm colours." | A design that opens on the Board, where you can ask for changes |
| "An Excel file with the flights and stays for Lisbon, please." | A file you can look at before you download it |
| "Chart the lowest Lisbon fare of the last two weeks." | A chart in the chat, as you asked for it. What only backs an answer goes to the Board beside it |
| **Library → Notes** | Notes in colour. The agents can read them, and write one when you ask |
| **+ → Deep research**, then "What must a visitor to Lisbon know about public transport tickets?" | Several rounds over the web, with a link to each source |
| "Use the browser: open Wikipedia, look up Alfama, and tell me what the name comes from." | The browser opens beside the chat. Take it over at any time |
| "Rename my chat about Kyoto to “Kyoto money” and pin it." | The assistant tidies your chats |
| "Draft a request for 400 euros more for the Lisbon trip: the choir wants a boat tour." | A manager decides. Start a second page with `VITE_KEYSTONE_USER=mira` and `VITE_KEYSTONE_ROLES=manager` to approve it |
| **Projects → New project**, with "Always answer in French" as its instructions | Chats that share instructions, files and memory |
| "Keep this as a skill called Offers: always as a table, the cheapest first." | It is followed from the next question on |
| The telephone, in the assistant's chat | A call that you can interrupt (needs the voice servers) |
| ⌘K or Ctrl K | Finds chats, pages and settings |
| **Settings** | Captchas and sites under Browser, what needs a yes under Permissions, what your questions used under Usage, and what is remembered of you |

What is sent from these mailboxes goes nowhere: it is printed in the terminal of `python -m longway`. For your own mailbox, see
[connectors](https://github.com/hsoni0303/keystone-agents/blob/main/documentation/connectors.md); for Telegram,
[chat apps](https://github.com/hsoni0303/keystone-agents/blob/main/documentation/chat-apps.md).

## How it is made

| File | What it holds |
|---|---|
| [`keystone.yaml`](keystone.yaml) | The whole team and everything that is switched on, with a word on each |
| [`longway/booking.py`](longway/booking.py) | The agency's backend, as an MCP server over made-up data. In your project, this is your platform |
| [`longway/post.py`](longway/post.py) | The pretended mailboxes, to try mail and the calendar on |
| [`handbook/`](handbook) | The rules of the house, three short pages |
| [`pack/`](pack/requests.yaml) | The request a manager approves |
| [`evals/cases.yaml`](evals/cases.yaml) | Questions with answers that are known: `keystone eval run evals/cases.yaml` |
