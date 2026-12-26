# Build it yourself

You have a platform, and want agents that work with it. You bring two things:

- **An MCP server for your backend**: what the agents may look up and do. [MCP](https://modelcontextprotocol.io) is the
  common way to offer tools to agents. If your platform has such a server, bring its address.
- **Prompts**: what your people do, and in which words.

Everything else comes from two libraries: [keystone-agents](https://github.com/hsoni0303/keystone-agents) runs the
agents, and [keystone-frontend](https://github.com/hsoni0303/keystone-frontend) is the page people use. You switch parts
on in one file.

This tutorial does it for a small travel desk, from an empty folder. Each step runs on its own, so stop wherever you
have what you need. The finished project in this repository does the same with more data.

**How to read the steps.** From step 2 on, a block for `keystone.yaml` shows only what is new, with the lines it stands
under. Put it into the file at that place. A list, such as `tools:`, is always shown whole.

[1 Install](#1-install) · [2 Connect your backend](#2-connect-your-backend) · [3 The page](#3-the-page) ·
[4 Ask before it acts](#4-ask-before-it-acts) · [5 Helpers](#5-helpers) · [6 Your rules, with the page](#6-your-rules-with-the-page) ·
[7 The web and deep research](#7-the-web-and-deep-research) · [8 An assistant that works while you are away](#8-an-assistant-that-works-while-you-are-away) ·
[9 Charts, files and projects](#9-charts-files-and-projects) · [10 A browser of its own](#10-a-browser-of-its-own) ·
[11 Voice and calls](#11-voice-and-calls) · [12 Test it](#12-test-it)

## 1 Install

You need Python 3.12 or newer, Node.js 22.12 or newer, and a chat model that calls tools behind an address that speaks
OpenAI's format, such as vLLM.

```bash
git clone https://github.com/hsoni0303/keystone-agents.git
git clone https://github.com/hsoni0303/keystone-frontend.git
python3.12 -m venv .venv && source .venv/bin/activate
cd keystone-agents
pip install -e packages/core -e packages/verify -e packages/voice -e packages/computer -e "packages/agents[server,mcp,artifacts,web]"
cd ..
```

Say which model to use. The values are those of your server:

```bash
export KEYSTONE_MODEL_BASE_URL=http://localhost:8000/v1 KEYSTONE_MODEL=qwen3.8-flash-next KEYSTONE_MODEL_API_KEY=none
```

## 2 Connect your backend

Make a folder `desk` with two files. The first stands in for your backend: an MCP server with one tool. Its first lines
tell the agent what it is for.

`desk/backend.py`

```python
from typing import Any

from mcp.server.fastmcp import FastMCP

backend = FastMCP("desk", log_level="WARNING")
PEOPLE = 12
FLIGHTS = {"F1": ("Blue Fjord Air", 0, 168), "F2": ("Swift Atlantic", 0, 142), "F3": ("Swift Atlantic", 1, 97)}


@backend.tool(meta={"keystone": {"kind": "rows", "whole": True, "units": {
    "rows.stops": "count", "rows.price": "money:EUR", "rows.for_all": "money:EUR"}}})
def flights() -> dict[str, Any]:
    """Flights to Lisbon for the choir: airline, stops, the price for one and for all twelve."""
    return {"rows": [{"offer": offer, "airline": airline, "stops": stops, "price": price, "for_all": price * PEOPLE}
                     for offer, (airline, stops, price) in FLIGHTS.items()]}


if __name__ == "__main__":
    backend.run()
```

What stands under `keystone` in `meta` is all that is Keystone's own here. `units` says what each figure is: the model
never types a figure, it names the place in the result, and code writes it. `whole` says that no rows are missing.

The second file is your project: the model, the server, and an agent with its prompt.

`desk/keystone.yaml`

```yaml
version: 1
models:
  main:
    model: env:KEYSTONE_MODEL
    base_url: env:KEYSTONE_MODEL_BASE_URL
    api_key: env:KEYSTONE_MODEL_API_KEY

mcp:
  backend: {command: python, args: [backend.py], trusted: true}

agents:
  planner:
    kind: worker
    description: Plans trips - flights, places to stay, travellers.
    prompt: You work at the desk of a small travel agency. Answer in two to four plain sentences.
    mcp: {server: backend}
    report: text

entry: [planner]
```

```bash
keystone check -p desk
keystone ask -p desk "Which direct flight is the cheapest, and what does it cost for all twelve?"
```

`check` finds mistakes before anything runs. The answer is Swift Atlantic, €1,704 for all twelve.

**With a server of your own,** write its address in place of the program, and nothing else changes:

```text
mcp:
  backend: {url: "https://platform.example/mcp", trusted: true}
```

- `trusted: true` is for your own server. It gets the token of the person who asks, so it can show each one only what
  they may see. A tool of it runs without a question when it has the hint `readOnlyHint` or the `meta` above.
- No MCP server yet, but an HTTP API with an OpenAPI contract?
  [Keystone makes one from it](https://github.com/hsoni0303/keystone-agents/blob/main/documentation/tools.md#an-mcp-server-from-your-api).

**You choose the tools.** An agent has those of the server it is connected to, or only some:
`mcp: {server: backend, tools: [flights]}`. Keystone brings many more, such as web search, files and charts. An agent gets
one of these when you name it under `tools:`, as the steps below do.

## 3 The page

Let the page in:

`desk/keystone.yaml`

```yaml
server:
  cors_origins: ["http://localhost:5173"]
```

```bash
keystone serve -p desk --port 8100
```

In a second terminal, tell the page where your server is, and start it:

`keystone-frontend/.env.local`

```bash
VITE_KEYSTONE_SERVER=http://localhost:8100
VITE_KEYSTONE_USER=ana
VITE_KEYSTONE_NAME=My travel desk
VITE_KEYSTONE_STARTERS=Which direct flight is the cheapest?|What does each flight cost for all twelve?
```

```bash
cd keystone-frontend
npm install
npm start
```

Open http://localhost:5173. The page asks the server what it can do and shows only that, so it grows with each step
below. After a change to `keystone.yaml`, start `keystone serve` again.

`VITE_KEYSTONE_USER` is enough on your own machine. For other people, put your sign-in into `headers` in
`keystone.config.ts` and [set `auth:`](https://github.com/hsoni0303/keystone-agents/blob/main/documentation/server-and-ui.md) on the server.

## 4 Ask before it acts

A tool that changes something says so with `risk`. It then waits for a yes, whatever the model does.

`desk/backend.py`, above its last two lines

```python
@backend.tool(meta={"keystone": {"risk": "write", "units": {"cost": "money:EUR"}}})
def book(offer: str) -> dict[str, Any]:
    """Book a flight for all twelve. `offer`: its code, such as F2."""
    return {"offer": offer, "cost": FLIGHTS[offer][2] * PEOPLE, "status": "booked"}
```

The agent has it with the next start: `keystone.yaml` stays as it is.

Ask *"Book F2"*. The page shows what is about to happen, with **Yes** and **No**.

## 5 Helpers

Twelve letters are too much for one agent to read well. Give the planner a helper, and let code hand out the work: one
letter each, several at a time.

`desk/backend.py`, above its last two lines

```python
LETTERS = {
    "Ingrid": "My passport is good until 2031. I eat everything.",
    "Petra": "Vegetarian, please. The passport was renewed in spring.",
    "Tomasz": "My passport ran out last May. No fish for me.",
    "Leila": "I'm vegan. My passport is new.",
}


@backend.tool(meta={"keystone": {"kind": "rows", "whole": True}})
def travellers() -> dict[str, Any]:
    """Who goes along. What each needs stands in their letter."""
    return {"rows": [{"traveller": name} for name in LETTERS]}


@backend.tool(meta={"keystone": {"origin": "Letter"}})
def read_letter(traveller: str) -> str:
    """The letter of one traveller. `traveller`: the name."""
    return LETTERS[traveller]
```

The planner becomes an `orchestrator`: the kind that has members. It writes its answer itself, so `report:` goes. Each
of the two now gets only its own tools of your server.

`desk/keystone.yaml`

```yaml
agents:
  planner:
    kind: orchestrator
    report:            # take this line out
    mcp: {server: backend, tools: [flights, book, travellers]}
    tools: [query, calculate]
    members: [reader]
    workflow: true
    max_parallel: 6
  reader:
    kind: worker
    description: Reads the letter of one traveller and says what is in it.
    mcp: {server: backend, tools: [read_letter]}
```

Ask *"Read every letter: whose passport is a problem, and what must the kitchen know?"* and open the side panel. Under
**Activity** you see each helper at work. Tomasz has the passport problem; Petra, Tomasz and Leila have something for
the kitchen.

## 6 Your rules, with the page

Put your documents into a folder. PDF, Word, Excel and web pages work too.

`desk/handbook/cancelling.md`

```markdown
# Cancelling

- 30 days or more before the start: we keep 10% of the price.
- 29 to 15 days before the start: we keep 40% of the price.
- Later than that: we keep the whole price.
```

`desk/keystone.yaml`

```yaml
knowledge:
  handbook: {about: "The rules of the house: cancelling.", sources: [handbook]}
agents:
  planner:
    members: [reader, clerk]
  clerk:
    kind: worker
    description: Knows the rules of the house, such as cancelling.
    knowledge: [handbook]
```

```bash
keystone knowledge update -p desk
keystone ask -p desk "What do we keep if somebody cancels three weeks before the start?"
```

The answer is 40%, with the document it stands in. Run `update` again when the documents change.

## 7 The web and deep research

[SearXNG](https://docs.searxng.org) is a search service you run yourself, without a key. Keystone needs its `json`
answers, which are off by default. Brave, Tavily and others
[work too](https://github.com/hsoni0303/keystone-agents/blob/main/documentation/tools.md).

`search/settings.yml`

```yaml
use_default_settings: true
server: {secret_key: "change-me", limiter: false}
search: {formats: [html, json]}
```

```bash
docker run -d --name search -p 127.0.0.1:8888:8080 -v "$PWD/search:/etc/searxng" searxng/searxng
```

`desk/keystone.yaml`

```yaml
web:
  search: {provider: searxng, url: "http://localhost:8888"}
agents:
  planner:
    tools: [query, calculate, web_search, fetch_page]
    research: true
```

A short question gets a quick look: *"What does a day ticket for the trams in Lisbon cost?"* For a large one, press **+**
beside the message box and choose **Deep research**. You see the questions it wants to look into, change them if you
like, and start it. It reads over several rounds, and what it says is compared with the pages it cites.

## 8 An assistant that works while you are away

`role: assistant` gives each person one lasting chat with the planner, beside all others. From there it can open work in
the background, propose jobs that run on a schedule, and keep your to-do list.

`desk/keystone.yaml`

```yaml
agents:
  planner:
    role: assistant
    tools: [query, calculate, web_search, fetch_page,
            open_thread, work_status, follow_up, change_work, propose_standing_agent, morning_brief, add_todo, todos]
channels: {open_threads: allow, tell_when_done: true, long_work: send_on}
standing: {min_minutes: 60, try_run: true}
todos: {}
memory: {}
notices: {}
brief: {at: "08:00"}
```

In the page, open the assistant and try:

- *"Read all letters in the background, and tell me here whose passport is a problem."* You can go on talking; it writes
  when the work has ended.
- *"Tell me every morning which flight is the cheapest."* It offers a job. **Start it** switches it on, and you find it
  under **Jobs**.

Give it a name and a character under **Customize**, or for everybody in the page's `.env.local`:
`VITE_KEYSTONE_ASSISTANT=Merlin|wanderer|pearl`.

Without a database, a restart forgets everything. Put a Postgres address into `storage: {url: …}` before others use it.

## 9 Charts, files and projects

`desk/keystone.yaml`

```yaml
agents:
  planner:
    tools: [query, calculate, web_search, fetch_page,
            open_thread, work_status, follow_up, change_work, propose_standing_agent, morning_brief, add_todo, todos,
            make_artifact, save_text, change_text, save_data, list_files, open_file, make_agent, skill, keep_skill]
artifacts: {}
folder: {}
binders: {}
skills: {}
own_agents: {}
```

- *"Chart the price of each flight for all twelve"* makes a chart beside the chat. Reports, workbooks and slides work the
  same way.
- **Library** holds files that you and your agents share.
- **Projects** keep chats together that share files, wishes and memory.
- **Bots → Make one** gives you an agent of your own, with the tools you leave it.

## 10 A browser of its own

Needs Docker or Podman. The first command is only needed once and takes about 2 GB:

```bash
keystone computer build -p desk
```

`desk/keystone.yaml`

```yaml
computer: {name: desk}
agents:
  planner:
    members: [reader, clerk, helper]
    research: {watched: needed}
  helper:
    kind: worker
    description: Uses websites, on a computer of its own.
    computer: [browser]
    ask_user: true
```

*"Have the helper open wikipedia.org and find out when the Lisbon tram 28 first ran."* The browser opens beside the chat.
Take it over whenever you want. When a site asks for a sign-in, it hands the browser to you and goes on afterwards.
`watched: needed` lets deep research open a page in this browser when the page refuses a plain reader.

## 11 Voice and calls

You need a server with Qwen3-ASR that hears and one with Qwen3-TTS that speaks, and a short clip of a voice you may use, in
[a folder `voices`](https://github.com/hsoni0303/keystone-agents/blob/main/documentation/voice.md#voices):

`desk/keystone.yaml`

```yaml
voice:
  stt: {provider: qwen, base_url: "env:KEYSTONE_SPEECH_BASE_URL:-", api_key: "env:KEYSTONE_SPEECH_API_KEY:-none", model: qwen3-asr}
  tts: {provider: qwen, base_url: "env:KEYSTONE_VOICE_BASE_URL:-", api_key: "env:KEYSTONE_VOICE_API_KEY:-none", model: qwen3-tts-base, voices: voices}
  calls: {}
```

The page then has a microphone in the message box and a call button. Speak into an answer, and it stops and listens.
Which model each part needs, and which we tested: [Which model for what](https://github.com/hsoni0303/keystone-agents/blob/main/documentation/models.md).

## 12 Test it

Write down questions with what a right answer must hold, and run them after each change to a prompt, your server or the model:

`desk/evals/cases.yaml`

```yaml
name: desk
runs: 3
cases:
  - id: cheapest-direct
    ask: Which direct flight is the cheapest, and what does it cost for all twelve?
    expect: {figures: [1704], contains: [Swift Atlantic]}
  - id: cancelled-late
    ask: What do we keep if somebody cancels three weeks before the start?
    expect: {contains: ["40"]}
  - id: books-only-with-a-yes
    ask: Book flight F2.
    expect: {approval: [book]}
```

```bash
keystone eval run desk/evals/cases.yaml -p desk
```

## Where to go from here

- Mail and a calendar: `connectors:` in the finished [`keystone.yaml`](keystone.yaml), with the pretended mailboxes of
  [`longway/post.py`](longway/post.py) to try them on.
- Your own backend: replace [`longway/booking.py`](longway/booking.py) with your server's address under `mcp:`.
- The finished [`keystone.yaml`](keystone.yaml) of this repository has all of it, with a word beside each part.
- [The guide of keystone-agents](https://github.com/hsoni0303/keystone-agents/blob/main/documentation/README.md) explains every part.
- Take parts out of the page in `keystone.config.ts`, or
  [put single parts into a page of your own](https://github.com/hsoni0303/keystone-frontend#choose-what-you-want).
