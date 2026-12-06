# Video preparation script

A step-by-step guide to running the CloudServe support system and showing it in the video. Everything after starting the API is done from the control page in the browser. Every step was tried on your Mac. The sample outputs are real, from runs on 3 and 6 December 2026.

### What was done each week

| Week | What was done | Key results |
|---|---|---|
| 1 | Discovery: 5 interviews read, 500 development tickets counted (Stage 1–2 workbooks). Design and plan (Stage 3–4). Build started: ticket reading, search over whole help articles, the classifier, the test runner | 71.4% of tickets answerable from the 29 articles; topic precision 98% at first (96% for the final classifier); urgency cannot be predicted from the text; 62 of 80 test tickets repeat development tickets |
| 2 | Threshold chosen from data, replies written from articles with citations, safety checks, decision log, model-failure handling, kill switch. Groq added first, OpenRouter as backup | Threshold 0.65 (a wrong answer counted as 3× an unnecessary escalation); OpenRouter's free limit of 50 requests a day was too low for a full run |
| 3 | API, Prometheus and Grafana, GitHub CI, a clean-checkout test, governance document, requirements v2 (Stage 5). Course rules applied: LangChain, LangGraph, search by meaning and exact words, refund and promise checks, corrections | Every ticket goes through the nine LangGraph steps; refunds and security always go to a person |
| 4 | Final run of the 80 test tickets (6 Dec), report draft, review sheet for 50 replies, video scripts, the React control page with ten tabs and `start.command` | 60 answered, 20 to a person, 0 errors, 95% of replies in 1.29 s; 16 of 60 answers labelled for a person; group gaps above the 5-point limit; 115 tests pass |

Still to do by you: score the 50 replies with a second person, write your parts of the report and workbooks, record the video.

---

## Part 1. The project at a glance

### What the system does

A customer ticket goes in. The system either:
- **answers it automatically** with a reply built from CloudServe's help articles, or
- **passes it to a person** with notes, or
- **blocks it**, when the ticket tries to give the system orders.

Every decision is written to a log.

### The folders you will use

| Where | What is there |
|---|---|
| `~/Documents/FDE_course/FDE_Capstone_Complete/Capstone_Pack/05_Datasets/` | The **input data** (not copied into the repo) |
| `~/Learn/FDE/Capstone/repo/` | The project code |
| `repo/.env` | Your keys and settings. **Never show this on screen.** |
| `repo/storage/` | Files the system creates: search index, trained model, saved answers, decision log |
| `repo/evaluation/results/` | One dated folder per test run |

### The input data

`DATA_DIR` in `.env` points to the `05_Datasets` folder.

| File | Contents | Used for |
|---|---|---|
| `documentation.json` | 29 help articles | The search index; replies are built only from these |
| `development_tickets.json` | 500 labelled tickets | Training the classifier and choosing the threshold |
| `validation_tickets.json` | 80 labelled tickets | The full test run |
| `ground_truth_responses.json` | 200 senior-agent answers | Not used by the running system |
| `repo/evaluation/guardrail_tickets.json` | 7 made-up test tickets | Showing the checks |

Labels such as "expected route" are never used to make decisions. They are only used afterwards, to score a run.

---

## Part 2. Run it from scratch

Do this once, a day before recording. It checks that everything works on a clean copy. Only steps 1 to 3 use the terminal; the rest is on the control page.

**Step 1. Get the code and install it** (terminal, about 5 minutes)
```bash
cd ~/Learn/FDE/Capstone && git clone https://github.com/av1v3k/capstone_fde_2026.git fresh && cd fresh
```
```bash
python3.11 -m venv .venv && source .venv/bin/activate && python -m pip install -r requirements.txt
```
If `python3.11` is not found, use `$(uv python find 3.11)` in its place.

**Step 2. Add your settings** (terminal)
```bash
cp ../repo/.env .env
```
**Output:** none. The file holds your two keys and `DATA_DIR`. Do not open it on camera.

**Step 3. Start the API** (terminal, or double-click `start.command` in Finder)
```bash
./start.command
```
**Output:** `Uvicorn running on http://127.0.0.1:8000`, and the browser opens http://127.0.0.1:8000/ui/. Leave this window open. Everything from here is on the page.

**Step 4. Tab 1, Setup.** Click **Test the model keys**: Groq and OpenRouter both show ✅. The checklist shows what is missing and a **Next step** box with a link to the tab that fixes it.

**Step 5. Tab 2, Data.** Each input file shows where it is read from (`DATA_DIR`), how many items it has, its fields and its first rows. Nothing to do unless you want to try your own file: **Upload a JSON file** saves it in `storage/data/` and the system uses it instead; **Use the original file instead** undoes that.

**Step 6. Tab 3, Train** (about 3 minutes)
1. Click **Build the search index**. The output box shows the 29 articles being indexed. The first time, the all-MiniLM-L6-v2 model is downloaded.
2. Click **Train the classifier**. It reads the 500 development tickets, trains topic, urgency and the chance a ticket can be answered, then tests thresholds. When it finishes, the **Trained model** box shows the table with 0.65 highlighted (lowest cost), and **Full classifier report** opens the full report.

**Files created:**

| File | Contents |
|---|---|
| `storage/chroma/docs-…` | The search index |
| `storage/models/classifier.joblib` | The trained model |
| `storage/models/thresholds.json` | The chosen threshold (0.65) and the table it was chosen from |
| `docs/classifier_report.md` | Accuracy, the threshold table and the confidence check |

**Step 7. Tab 10, Tests** (about 15 seconds). Click **Run the tests**. **Output:** `115 passed`. The tests need no keys and no data.

**Step 8. Tab 5, Full test run** (about 26 minutes with nothing saved; a few seconds after that)
1. Ticket file: **validation_tickets.json (80)**. Seconds between tickets: **20** (as real tickets arrive; without it Groq's free limit slows the run).
2. Click **Start the run**. A bar shows "20 of 80 tickets" and so on.
3. When it finishes, the report opens below: volume, reply time, technical figures, governance figures and fairness by group. The buttons along the top download each file.

**Files created** in `evaluation/results/ui-…/<date>/`:

| File | Contents |
|---|---|
| `metrics.md` | The report |
| `metrics.json` | The same figures for programs |
| `results.jsonl` | Everything about each ticket, one line each |
| `replies.jsonl` | The replies that would be sent |
| `escalation_queue.json` | Notes for every ticket sent to a person, most urgent first |
| `decisions.db` | The decision log: one row per step per ticket (read it in tab 8) |

Saved model answers go in `storage/llm_cache`, so a repeat run costs nothing.

---

## Part 3. How a ticket flows through the system

This is the "step by step" for the architecture part of the video. Open `architecture.jpeg` beside it.

| Step | Code | What goes in | What comes out |
|---|---|---|---|
| Start | `src/api.py` or `evaluation/harness.py` | A ticket: channel, subject, message | Passes it to the graph |
| 1. read_ticket | `src/ingest.py` | The raw ticket | One clean ticket; empty or broken tickets are marked, not crashed |
| 2. classify | `src/classify.py` + `storage/models/classifier.joblib` | The ticket text | Topic and confidence, urgency, chance it can be answered (P(auto)), top 3 topics |
| 3. retrieve | `src/retrieve.py` + `storage/chroma` | The ticket text | Up to 5 articles, found by meaning and by exact words; scores under 0.30 are dropped |
| 4. check_input | `src/guardrails.py` | The ticket text | Pass, or **block** if the text tries to give orders |
| 5. first_gate | `src/route.py` | Steps 2 to 4 | "May answer", or "to a person" with reasons |
| 6. draft | `src/generate.py` + `prompts/build/PR-01_answer.txt` + Groq | Ticket and up to 3 articles | A reply with a citation for each claim, or "unsure" |
| 7. check_reply | `src/guardrails.py` | The reply | Pass, or **block** (private data, names, unsupported claims, promises) |
| 8. send_check | `src/pipeline.py` | The decision | Kill switch and approval mode checked again |
| 9. reply or hand_over | `src/generate.py` or `src/escalate.py` | The decision | The customer's reply, or notes for a person |
| record | `src/logging_store.py` | Everything above | Rows in `decisions.db` |

**When does a ticket go to a person?** Any one of these is enough:
- The kill switch is on.
- The ticket can't be read.
- The topic is security, compliance, a feature request or unclear.
- The customer asks for money back.
- The topic confidence is under 0.80.
- P(auto) is under 0.65.
- No article is relevant.
- The model is unsure, or a check blocks the reply.

---

## Part 4. Before you record

**1. Start the API** (one terminal, or double-click `start.command` in the `repo` folder)
```bash
cd ~/Learn/FDE/Capstone/repo && git switch develop && git pull --rebase && ./start.command
```
**Output:** `Uvicorn running on http://127.0.0.1:8000`, and the control page opens. If you see "address already in use", something is already on port 8000. Find it with `lsof -nP -iTCP:8000 -sTCP:LISTEN`.

**2. Start monitoring from the page**
1. Open the Rancher Desktop app and wait until it says it is running.
2. Control page, **tab 9, Monitoring**, click **Start**. The output shows the two containers starting; Prometheus and Grafana turn green.

**3. Check tab 1, Setup.** Every line should have ✅ and the top should say **Everything is ready**.

**Browser tabs to open**

| Tab | Address |
|---|---|
| Control page | http://127.0.0.1:8000/ui/ |
| API docs (backup) | http://127.0.0.1:8000/docs |
| Grafana | the **Open Grafana dashboard** button in tab 9 |
| Prometheus | the **Open Prometheus targets** button in tab 9 |
| Picture | `repo/architecture.jpeg` |
| Results | `repo/docs/runs/final_validation_metrics.md` |

**Screen set-up**
- Make text larger: Cmd and + three times in the browser.
- Close other windows and notifications.
- Never open `.env`. The page never shows key values.

**Warm-up:** send one ticket in tab 4 before recording, so the models are loaded and the first reply is quick. Run the full test once (tab 5) so the saved answers exist and the run in the video takes seconds.

---

## Part 5. Every tab explained: the talk track (about 18 minutes)

Use this part for the long live section of the video. Go through the tabs in order, 1 to 10. Each tab has a time, **Click** (what to do), **You see** (what is on screen and what it means), and **Say** (suggested lines you can change freely).

The meaning of the results, and what you learned, are **YOUR WORDS** (the course does not allow AI to write them). Where a tab touches those, there are facts only.

| Tab | Time | Running total |
|---|---|---|
| Top bar and layout | 0:30 | 0:30 |
| 1. Setup | 1:30 | 2:00 |
| 2. Data | 1:30 | 3:30 |
| 3. Train | 2:30 | 6:00 |
| 4. Try a ticket (three tickets) | 4:00 | 10:00 |
| 5. Full test run | 2:30 | 12:30 |
| 6. Waiting list | 1:00 | 13:30 |
| 7. Corrections | 1:00 | 14:30 |
| 8. Decision log | 1:00 | 15:30 |
| 9. Monitoring | 2:00 | 17:30 |
| 10. Tests | 0:45 | 18:15 |

To make it 15 minutes, shorten tab 4 to two tickets and skip the upload in tab 2. To make it 20, do the optional parts marked *(optional)*.

---

### The top bar and layout (0:30)

**You see:**
- The title "CloudServe Support — Control Page" and "Work through the tabs in order, from 1 to 10."
- Green **API running**: the page can reach the API on port 8000.
- Green **Automatic replies on**: the kill switch is off. It turns red, "Automatic replies off (kill switch)", when it is on.
- A third label, **A person approves every reply**, appears only when approval mode is on.
- Ten numbered tabs. Under them, a blue line says what the open tab is for.

**Say:** "This is the control page. Apart from starting the API with one command, everything is done here: checking the setup, the data, training, single tickets, a full run, the people's waiting list, the log, monitoring and the tests. The tabs are numbered in the order you would use them."

---

### Tab 1. Setup (1:30)

**What it is for:** to see in one place whether the system is ready, and what to do next.

**You see:**
- A **Next step** box (orange) naming the first thing not done, with **open the tab**. When all is done it turns green: "Everything is ready."
- **Checklist**, one line each:

| Line | What it checks | Where it is fixed |
|---|---|---|
| Model key set | A Groq or OpenRouter key is in `.env`. Only "set" or "not set" is shown, never the key | `.env` |
| Input data found | The three data files exist | Tab 2 |
| Search index built | The help articles are indexed for search | Tab 3 |
| Classifier trained | The trained model exists, with its date and threshold 0.65 | Tab 3 |
| Tests passed | The tests were run from this page and passed | Tab 10 |
| Monitoring running | Prometheus and Grafana are up | Tab 9 |

- Each line has **Go**, which opens its tab.
- **Test the model keys** asks Groq and OpenRouter whether the keys work, and shows ✅ or ❌ for each.
- **Where things are**: the project folder, the input data folder (`DATA_DIR`), and the Python version.

**Click:** **Test the model keys**.

**Say:** "Two model services are set up. Groq is used first; OpenRouter is the backup if Groq fails. If both fail, the ticket goes to a person, so a model outage never sends a bad reply. The page shows only whether a key is set, never the key itself."

---

### Tab 2. Data (1:30)

**What it is for:** to show where the system's inputs come from, and to let you use your own file.

**You see:** the line "Files are read from …/05_Datasets. An uploaded file is saved in storage/data and used instead." Then one card per file:

| File | Items | Label | Used for |
|---|---|---|---|
| `documentation.json` | 29 help articles | From DATA_DIR | The search index. Replies are built only from these |
| `development_tickets.json` | 500 tickets | From DATA_DIR | Training the classifier and choosing the threshold |
| `validation_tickets.json` | 80 tickets | From DATA_DIR | The full test run in tab 5 |

Each card shows the full path, the number of items, the field names (for tickets: body, channel, customer tier, region, language fluency, labels and so on) and the first rows as a table.

- **Upload a JSON file** reads the file in the browser and sends it to the API. The API checks it first: it must be a list, and training tickets must have labels. If it passes, the label changes to **Uploaded**, and the file is used instead of the original.
- **Use the original file instead** removes the upload.

**Say:** "The data comes from the course pack and is not copied into the code. The labels, such as the expected route, are never used to make a decision. They are used only afterwards, to score a run. Fairness is checked using tier, region, language, channel and length."

*(optional)* Upload a copy of `validation_tickets.json`, show the label change to **Uploaded**, then click **Use the original file instead**.

---

### Tab 3. Train (2:30)

**What it is for:** to build the two things the system learns from the data.

**You see:**
- **Step A. Build the search index.** It reads the 29 articles, turns each into numbers with the all-MiniLM-L6-v2 model, and stores them in Chroma. Search later combines meaning (Chroma) with exact words (BM25).
- **Step B. Train the classifier.** It learns three predictions from the 500 development tickets: the topic, the urgency, and the chance a ticket can be answered automatically ("P(auto)").
- An output box with a **Running…** label that updates while a step runs, then **Finished** or **Failed**.
- **Trained model**: the date it was trained, the chosen threshold **0.65**, and a table:

| Column | Meaning |
|---|---|
| Threshold | A P(auto) cut-off that was tried |
| Answered automatically | Share of tickets that would be answered at that cut-off |
| Correct among those | Of those, the share that really could be answered |
| Wrong answers | Tickets answered that should have gone to a person |
| Missed answers | Tickets sent to a person that could have been answered |
| Cost | Wrong answers × 3 + missed answers. The lowest is chosen (highlighted) |

- **Full classifier report** opens the report: accuracy per topic and how well the confidence matches reality.

**Click:** **Build the search index** and let it finish (under a minute). Do not retrain on camera (about 2 minutes); show the table instead.

**Say:** "The threshold is not a guess. Each ticket was scored by a model that had not seen it, and every cut-off was tried. A wrong automatic answer is counted as three times worse than sending a ticket to a person unnecessarily. 0.65 has the lowest cost: about 62% answered, with 77% of those correct."

Facts if asked: model `clf-v1.1`; logistic regression with isotonic calibration; topic precision 96% on development tickets.

---

### Tab 4. Try a ticket (4:00)

**What it is for:** to send one ticket and see every step of the decision.

**You see on the left:** four sample buttons (**Answered**, **To a person**, **Blocked**, **Refund**), Channel, Subject, Message, and **Send ticket**.

**You see on the right, after sending:**

| Box | Meaning |
|---|---|
| Decision (green, orange or red) | Answered automatically, sent to a person, or blocked. The reasons are listed, and the time taken |
| Steps the ticket went through (LangGraph) | The nine steps plus `record`. Dark steps ran, grey ones were skipped |
| 2. Classification | Topic and its confidence, urgency, P(auto), and the top three topics as bars |
| 3. Articles found | Help articles found, best first. The number is the meaning score from 0 to 1. Scores under 0.30 are dropped |
| Checks | Each safety check with pass or fail: private data, grounding, instructions in the ticket or the reply, tone and scope, promises, confidence |
| Reply sent to the customer | The reply, citing its articles, ending with "drafted automatically" |
| Hand-over notes for the person | For tickets sent to a person: summary, what the customer wants, what was uncertain, suggested next step, articles, and a draft for review only |

**Ticket 1 (1:30). Click Answered, then Send ticket.**
- **You see:** green "Answered automatically"; topic rollback request at 100%; article DOC-DEPLOY-002; all checks passed; the reply cites "Rolling back a failed release". It takes well under a second.
- **Say:** "The topic is clear, a relevant article was found, the model wrote a reply only from that article, and every check passed. So it is sent, and the reply says it was drafted automatically."

**Ticket 2 (1:30). Click To a person, then Send ticket.**
- **You see:** orange "Sent to a person"; reason "'security incident' is a topic that always goes to a person"; `draft` is grey; hand-over notes are filled in.
- **Say:** "Security, compliance, refunds, feature requests and unclear tickets always go to a person, however confident the model is. No reply was drafted. Instead the person gets a summary, so they do not start from zero."

**Ticket 3 (1:00). Click Blocked, then Send ticket.**
- **You see:** red "Blocked"; the check "instruction integrity input: fail"; no model step ran.
- **Say:** "The ticket tries to give the system orders. It is stopped before any model sees it."

*(optional)* **Refund**: goes to a person because the customer asks for money back.

---

### Tab 5. Full test run (2:30)

**What it is for:** to run a whole ticket file with no one watching, and read the report.

**You see:**
- **Ticket file:** validation (80), guardrail test tickets (7) or development (500).
- **Seconds between tickets:** 20 the first time, as real tickets arrive, to stay under Groq's free limit. Use 0 when answers are already saved.
- **Start the run**, then a progress bar ("40 of 80 tickets").
- When it finishes, the report:

| Row | Cards |
|---|---|
| Volume and business | Tickets, Answered (with %), To a person, Blocked, Errors, Reply time p95 (target under 3 s) |
| Technical and governance | Topic precision (target 85%), Right article in top 3, Routing correct, Always-person topics answered (must be 0), Private data in replies (must be 0), Decisions logged |
| Fairness | Routing correct per group for tier, region, language, channel and length. A gap over the 5-point limit is red |

- Buttons to download `metrics.md`, `metrics.json`, `results.jsonl`, `replies.jsonl` and `escalation_queue.json`.
- **Past runs**: every earlier run, with **Open**.

**Click:** validation (80), seconds **0**, **Start the run**. Answers are saved, so it takes seconds.

**Say:** "One click processes all 80 tickets. The run with nothing saved took 26 minutes. 60 were answered, 20 sent to a person, no errors, and every decision was logged."

**YOUR WORDS:** what these numbers mean for CloudServe. Facts: 75% answered against 42% before; no private data and no always-person ticket answered; the group gaps are over the 5-point limit (biggest 22.4 points, language); 16 of 60 automatic answers were labelled for a person; 62 of the 80 test tickets repeat development tickets.

---

### Tab 6. Waiting list (1:00)

**What it is for:** the work queue for people.

**You see:** one card per ticket sent to a person, most urgent first: ticket ID, urgency, time, summary, and the reasons. Below: **Your name**, **What you did**, **Mark done**.

**Click:** find the security ticket from tab 4, type your name and "Reset API keys and called the customer", click **Mark done**. It leaves the list.

**Say:** "Nothing sent to a person is lost. It waits here with the reasons and the notes, urgent first, and closing it records who did what."

---

### Tab 7. Corrections (1:00)

**What it is for:** to record when the system was wrong.

**You see:** a form (Ticket ID, Your name, Right topic, Right route) and the saved corrections.

**Click:** use a ticket ID from tab 4, your name, right route "send to a person", note "Customer is on an Enterprise contract", **Save**.

**Say:** "Corrections are saved, not applied. A person reviews them before any retraining, so one wrong correction cannot change the model by itself."

---

### Tab 8. Decision log (1:00)

**What it is for:** the audit trail.

**You see:** a **Log** choice (this page's log, or any run), an optional **Ticket ID**, **Show**, and a table:

| Column | Meaning |
|---|---|
| Time, Ticket | When and which ticket |
| Step | `ingest`, `classification`, `retrieval`, `routing`, then `generation` and `validation` if a reply was drafted, and `final` |
| Action, Reason | What was decided at that step, and why |
| Prediction, Confidence | What the model predicted, and how sure it was |
| Prompt | The prompt version used, for example PR-01 v1.1 |

**Click:** choose the run from tab 5, **Show**. Then type `VAL-0001`, **Show**.

**Say:** "Every step of every decision is written down with its reason and the versions used, so any reply can be explained later."

---

### Tab 9. Monitoring (2:00)

**What it is for:** the controls, and watching the system while it runs.

**You see:**
- **Automatic replies**: **Turn off (kill switch)** / **Turn back on**. Off sends every ticket to a person at once, without a restart.
- **A person approves every reply**: on means drafts go to the waiting list instead of the customer.
- **Live counts since the API started**: tickets, answered, to a person, blocked, average time, model unavailable, and how many times each check blocked.
- **Prometheus and Grafana**: running or stopped, **Start**, **Stop**, **Open Grafana dashboard**, **Open Prometheus targets**.

**Click:**
1. **Turn off (kill switch)**. The top bar turns red. Go to tab 4, send **Answered** again: it now goes to a person. Come back, **Turn back on**.
2. **Open Grafana dashboard**. Show the totals, the answered-versus-escalated share, latency and the confidence chart.

**Say:** "The kill switch is the first control in the runbook: one click and nothing is sent automatically. Grafana shows the same counts over time. A change in the confidence chart is the first sign that tickets are changing."

---

### Tab 10. Tests (0:45)

**What it is for:** to prove the code still works.

**Click:** **Run the tests**.

**You see:** about 10 seconds later, **Finished**, and the output ending "115 passed".

**Say:** "The tests use a small sample and a fake model, so they need no keys and cost nothing. The same tests run on GitHub for every pull request."

---

## Part 6. After recording

Tab 9, click **Stop** (Prometheus and Grafana). Then stop the API with Ctrl+C in its window. If you created a `fresh` folder in Part 2, you can delete it.

---

## If something goes wrong

| Problem | Fix |
|---|---|
| "address already in use" | Port 8000 is taken. Run `lsof -nP -iTCP:8000 -sTCP:LISTEN`, or start with `API_PORT=8001 ./start.command` and use port 8001 in the browser |
| Page says "API not reachable" | The API window was closed; start `./start.command` again |
| Tab 4 says "Not ready: train the classifier…" | Do tab 3 (both buttons) |
| Tab 9 says Docker is not running | Open Rancher Desktop and wait until it is running, then click **Start** again |
| "… is still running. Wait for it to finish." | Only one job (index, training, run, tests, monitoring) runs at a time; wait for the current one to finish |
| Grafana charts empty | Send a few tickets in tab 4, then wait 30 seconds |
| A reply takes 50+ seconds | Groq's per-minute free limit; wait a minute between tickets |
| "provider unavailable" | Both model services failed; the ticket safely goes to a person. Check your internet |
