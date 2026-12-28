# What's for Dinner? – Dinner Memory Agent

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/liat-l/dinner-memory-langgraph-v2/blob/main/Dinner_Memory.ipynb)

A dinner assistant that remembers the family. Rina tells it once that Adam is allergic to nuts and that Tom can't stand
mushrooms. From then on it suggests dinners from her own recipe list, in the time she has, without repeating what the
family ate in the last week.

Homework in the **AI Agents** course: long-term memory and tools. By Liat Lahiani.

> This is a separate, second version of the exercise. It has its own repository and its own database schema,
> `dinner_homework_v2`. The lecturer's name, `dinner_homework`, already holds the first version's data, and running the
> tests there would have deleted it.

## Requirements of the exercise

- A LangGraph chatbot with tools, in a Google Colab notebook.
- Long-term memory in `PostgresStore`, conversations in `PostgresSaver`, both on Supabase. Memory survives a restart.
- Recipes are filtered with plain Python. Nothing outside `recipes.json` is suggested.
- No dish that was eaten less than 7 days ago.
- The family and the date come from the runtime context, never from the model.
- No RAG, no embeddings and no vector search.

**Technologies:** Python, LangGraph, LangChain, OpenAI (`gpt-4o-mini`), Supabase PostgreSQL, psycopg, Google Colab.

## Architecture

```mermaid
graph TD;
    START([start]) --> load_profile
    load_profile --> chatbot
    chatbot -. tool calls .-> save_memory
    save_memory --> read_memory
    read_memory --> load_profile
    chatbot -. answer .-> check_answer
    check_answer -. rejected .-> chatbot
    check_answer -.-> END([end])
```

| Node | Role |
|---|---|
| `load_profile` | Stops a thread that belongs to another family. Reads allergies and preferences. |
| `chatbot` | The model answers, or asks for tools. |
| `save_memory` | Runs the writing tools, one after another. |
| `read_memory` | Runs the reading tools, after every write is finished. |
| `check_answer` | Rejects an answer that names a recipe no tool returned. |

A message such as "Adam is no longer allergic to nuts, what can I make?" both changes the memory and depends on it.
Separate nodes make sure that the search never runs on old memory.

## Memory

| Kind | Namespace | Key | Rule |
|---|---|---|---|
| Allergy | `(family_id, "allergies")` | `adam:nuts` | Removed only after a reported medical clearance |
| Preference | `(family_id, "preferences")` | `tom:mushrooms` | A new opinion replaces the old one |
| Dinner | `(family_id, "dinners")` | `2027-03-01:tomato pasta` | Only what was really eaten |

Guests, available time, moods and suggestions are not saved. See [memory-design.md](memory-design.md).

## Files

```text
Dinner_Memory.ipynb   the notebook: code, graph and tests
dinner_agent.py       the same code as a module, for the automated tests
memory-design.md      the design, written before the code
prompt.md             the prompts
reflection.md         the reflection
discussion.md         notes for the class discussion
starter.py            the lecturer's file, unchanged
recipes.json          the lecturer's file, unchanged
screenshots/          the Supabase table after T8
tests/                automated tests
```

## Run it in Colab

1. Open the notebook with the button above and choose **File → Save a copy in Drive**.
2. Click the key icon and add two secrets, with **Notebook access** on:
   - `OPENAI_API_KEY`
   - `SUPABASE_DB_URI`: in Supabase, *Connect* → *Session pooler*, with your database password in place of the placeholder
3. Run sections 2–15, then **Part A** (T1–T5), one cell at a time.
4. Choose **Runtime → Restart session**. Run sections 2–15 again, but not Part A.
5. Run **Part B** (T6–T8), and then the bonus.

Do not use *Run all*. The first cell of Part B stops if the session was not restarted.

## Run the automated tests

```bash
pip install -r requirements.txt
pytest
```

Tests that need PostgreSQL run when `TEST_DB_URI` is set, and tests that call the model when `OPENAI_API_KEY` is set too.

## Test results

<!-- results -->
**The official tests T1–T8 have not been run yet.**

| Automated tests | Result |
|---|---|
| Recipe filter, memory, tools and graph (scripted model) | passed |
| Persistence and isolation on a local PostgreSQL | passed |
| Real model with Supabase | not run yet |
<!-- /results -->

## Bonus

"What do you know about us?" shows everything that is saved about the family. "Forget that Tom dislikes mushrooms"
deletes that one memory and shows what was deleted. Allergies keep their own, stricter rule.

## Known limitations

- The agent records what the family reports. It is not a medical system and does not verify it.
- `check_answer` recognizes the names of the 12 recipes. A dish invented by the model under a new name is prevented by
  the prompt, not by code.
- If an allergen does not appear in `recipes.json` (for example sesame), the agent suggests nothing, because the file
  cannot show which dishes are safe.
- The code that checks the user's own words understands English only.
- `family_id` is trusted. A real product needs a login.
- Deleting a memory does not delete the conversation in which it was mentioned.
