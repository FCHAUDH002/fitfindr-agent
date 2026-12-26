# FitFindr

FitFindr is an AI agent that helps with thrifting. You type a request like "vintage graphic tee under $30", and it searches a set of listings, picks the best match, suggests an outfit using clothes you already own, and writes a short caption for the find.

**Built with:** Python, Gemini API, Model Context Protocol (MCP), Flask

## Example

```
$ python app.py ask 'vintage graphic tee under $30'

Found:    Y2K Baby Tee, Butterfly Print, $18.0 on depop

Outfit:   Pair the Y2K baby tee with your baggy straight-leg jeans and chunky
          white sneakers for an effortless, nostalgic streetwear look...

Fit card: Found the ultimate Y2K butterfly baby tee and I'm literally obsessed.
          Picked it up on Depop for just $18...
```

If nothing matches, the agent stops early and tells you what to change, such as raising the price or dropping the size.

## How it works

1. **Parse:** Regex pulls the size and price limit out of the request.
2. **Search:** `search_listings` runs through an MCP server and ranks listings by keyword overlap.
3. **Branch:** If the search is empty, the agent stops here with a helpful message.
4. **Outfit:** `suggest_outfit` asks Gemini to style the item with the user's wardrobe.
5. **Caption:** `create_fit_card` asks Gemini to write the post.

The order of the steps is set in code. The model writes the outfit and caption, but it does not choose which tool runs.

| File | What it does |
|---|---|
| `agent.py` | Planning loop, query parsing, and session state |
| `tools.py` | The three tools |
| `mcp_server.py` | Exposes the search tool over MCP |
| `serve.py` | Flask API with request logging |

## Run it

You need Python 3.11 to 3.13 and a free Gemini API key from [Google AI Studio](https://aistudio.google.com).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # paste your key into .env
python app.py ask 'vintage graphic tee under $30'
```

To run it as a web service:

```bash
PORT=5001 python serve.py
curl -X POST http://localhost:5001/ask \
  -H 'Content-Type: application/json' \
  -d '{"query": "vintage graphic tee under $30"}'
```

## Results

**Agent tests:** All 30 test runs passed. They covered matching searches, impossible searches, and an empty wardrobe.

**Web service tests:** Each request is logged with its time, result, duration, and token use. I ran every check three times.

| Check | Before | After |
|---|---|---|
| Every valid request is logged | 10/10 | 10/10 |
| Badly formatted requests get a 400 and a log entry | 1/3 | 3/3 |
| At least 9 of 10 runs use 700 tokens or less | Met | Met |
| 10 requests in a row each finish in under 5 seconds | 9/10 | 8/10 to 9/10 |
| A bad API key is logged differently from an empty search | No | No |

A run uses about 603 tokens on average. Most finish in 2 to 4 seconds.

**The bug I fixed:** A request body like `[1,2]` is valid JSON but not an object, so the server crashed before it could write a log entry. It now returns a 400 error and logs the request.

## Known limits

- The data is 40 sample listings, not a live marketplace.
- Search matches words, not meaning. It does not know that "old band shirt" and "vintage graphic tee" are similar.
- A bad API key and an empty search are both logged as `stopped_early`.
- The free Gemini tier allows 15 calls a minute, so a burst of requests has to wait.
- It runs locally and is not hosted online.

## What I built

This project started from CodePath's AI 201 starter code, which provided the sample data, the Gemini client, the MCP client, and the basic Flask server. I wrote the three tools, the planning loop, and the MCP tool. I also added the request logging and the bug fix. I used AI tools for help with debugging and test design.

My full test logs and course write-up are in [`docs/course_report.md`](docs/course_report.md).
