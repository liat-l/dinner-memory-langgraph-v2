# Memory design – Dinner Memory Agent

This document was written before the code. The implementation follows it; differences that
appeared during development are listed in the last section.

## 1. Principles

1. **Who is speaking and what day it is are never guessed.** `family_id` and `today` arrive in the
   LangGraph runtime `Context` on every call. No tool has a `family_id` parameter.
2. **The model understands language; Python applies the rules.** The model decides that a sentence
   reports an allergy. Python chooses the namespace and key, computes dates and filters recipes.
3. **A key is a decision.** Facts that can only have one current value get a key that repeats, so a
   second save replaces the first. Events get a key that contains their date, so they accumulate.
4. **Different mistakes have different prices.** Forgetting that Tom dislikes mushrooms is
   annoying. Forgetting Adam's allergy is dangerous. The two are saved, read and deleted differently.

| Memory | Namespace | Key | A second save |
|---|---|---|---|
| Allergy | `(family_id, "allergies")` | `adam:nuts` | replaces the same fact |
| Preference | `(family_id, "preferences")` | `tom:mushrooms` | replaces the old opinion |
| Dinner | `(family_id, "dinners")` | `2027-03-01:tomato pasta` | replaces the same report, adds a new date |
| Conversation | PostgresSaver, by `thread_id` | – | appended to the thread |

## 2. Allergies

| Question | Decision |
|---|---|
| What is it? | A lasting safety constraint of one family member. |
| Example from the story | "My son Adam is allergic to nuts." |
| Namespace | `(family_id, "allergies")`, for example `("rina", "allergies")` |
| Key | `person:allergen`, normalized: `adam:nuts` |
| Value | `person`, `allergen`, `updated_at` |
| When is it saved? | When the user states that a family member has an allergy. A guest's allergy is refused. |
| Who decides? | The model, by calling `save_allergy`. Python normalizes and builds the key. |
| When is it read? | On every turn, and again inside every recipe search. |
| Node or tool? | Both. The `load_profile` node shows it to the model; `find_recipes` reads it from the Store by itself, so the model cannot forget to pass it. |
| What if it changes? | `remove_allergy` deletes it, only when the current message says that a medical professional cleared it. A question, a "maybe", a request for pesto or silence changes nothing. |
| What happens to the old value? | A repeated report overwrites it. A clearance deletes that one key. Other allergies stay. |
| Why this structure? | One key per person and allergen prevents duplicates and lets one allergy be removed exactly. |

The agent records what the family reports. It does not verify medical information.

If an allergen is not one of the ingredients recorded in `recipes.json` (for example sesame), the
file cannot show which dishes are safe. `find_recipes` then returns nothing and says why.

## 3. Preferences

| Question | Decision |
|---|---|
| What is it? | A lasting food opinion that a family member stated. |
| Example from the story | "My husband Tom can't stand mushrooms." |
| Namespace | `(family_id, "preferences")` |
| Key | `person:food`, normalized: `tom:mushrooms` |
| Value | `person`, `food`, `preference` (`like` or `dislike`), `updated_at` |
| When is it saved? | When the opinion is stated explicitly. |
| Who decides? | The model, by calling `save_preference`. Python refuses to turn praise for one meal into a preference. |
| When is it read? | On every turn, and inside every recipe search. |
| Node or tool? | Both, as with allergies. |
| What if it changes? | Saving the opposite opinion replaces it. "Forget it" deletes it with `delete_memory`. |
| What happens to the old value? | Overwritten or deleted. No history of opinions is kept. |
| Why this structure? | See below. |

The first draft used `tom:dislike:mushrooms`. With that key, "Tom likes mushrooms now" would create
`tom:like:mushrooms` **next to** the old dislike and the Store would contradict itself. The opinion
therefore lives in the value, and the key names only the person and the food.

A dislike removes a recipe. A like only moves it up the list.

## 4. Dinners

| Question | Decision |
|---|---|
| What is it? | An event: a dinner that the family really ate. |
| Example from the story | "Only what we really ate counts." – the tomato pasta, or the pizza they ordered. |
| Namespace | `(family_id, "dinners")` |
| Key | `date:dish`, normalized: `2027-03-01:tomato pasta` |
| Value | `dish`, `date` |
| When is it saved? | When the user says that a dinner was eaten, cooked or ordered. Never because the agent suggested it. |
| Who decides? | The model, by calling `record_dinner`. Python checks that the user's own message reports a finished meal, computes the date from `today` and rejects future dates. |
| When is it read? | Only when needed: in `find_recipes` for the 7-day rule and in `get_dinner_history` for questions. |
| Node or tool? | Tools only. The history grows, so it is not loaded on every turn. |
| What if it changes? | A wrong report is deleted with `delete_memory`. |
| What happens to the old value? | The same dish on the same date is stored once. The same dish on another date is a new item. |
| Why this structure? | The date in the key makes repeated reports harmless and keeps a real history. |

Dinners outside `recipes.json`, such as pizza, are saved because they were eaten. They are never
suggested. A dish eaten 0–6 days ago is blocked; exactly 7 days ago is allowed.

## 5. Temporary information

| Question | Decision |
|---|---|
| What is it? | Details that matter for one evening: a guest's diet, the time available, a mood. |
| Example from the story | "Sometimes we have a guest who doesn't eat meat, but that's one evening." |
| Namespace, key, value | None in the Store. |
| Where does it live? | In the messages of the conversation, kept by PostgresSaver under the `thread_id`. |
| Who decides? | The model passes it to `find_recipes` as `max_minutes`, `guest_diet` or `guest_avoid`. |
| When is it read? | During the same conversation, on the same day. |
| What if it changes? | The next message replaces it. When a thread continues on a later date, the model receives only the messages of the new day. |
| Why this structure? | A new rule for the family must not be created by one visitor. |

**PostgresSaver and PostgresStore are different memories.** PostgresSaver keeps the transcript of one
conversation. PostgresStore keeps facts that every future conversation of the family may use. Deleting
a fact does not erase the transcript in which it was mentioned.

A thread belongs to the family that opened it. The owner is kept in the graph state, and a call with
another `family_id` is stopped before the model sees any message.

## 6. What is not saved

| The user might say | Why it stays out of long-term memory |
|---|---|
| "I'm exhausted." | A mood. It is wrong by tomorrow. |
| "I only have 10 minutes today." | The time available belongs to one evening. |
| "My sister is vegan and she's coming tonight." | A guest is not a family member. Saving it would remove most recipes forever. |
| "Maybe the omelette, or the stir-fry." | Hesitation, or a suggestion, is not a dinner. Saving it would block a dish nobody ate. |
| "Adam is 8 and Lily is 5." | No rule uses ages, they become outdated, and they are personal data about children. |
| "Everyone loved the stir-fry!" | Praise for one meal. A lasting preference has to be stated as one. |

## 7. A rejected alternative

One text summary per family ("Adam is allergic to nuts, Tom hates mushrooms, they had pasta on
Monday…"), rewritten after each conversation, or facts stored under random keys.

- **Duplicates:** with random keys, telling the agent about the nuts twice creates two items.
- **Updating an allergy:** after a clearance, every copy has to be found. One that is missed keeps blocking pesto; one deleted by mistake exposes Adam.
- **Contradictions:** "likes" and "dislikes" can both exist, with no rule for which one wins.
- **Dates:** the 7-day rule needs dates that code can compare, not sentences.
- **Dependence on the model:** each rewrite of the summary can silently drop a fact.
- **Safety:** if the nuts are lost in one rewrite, the agent can suggest pesto again. That is exactly what Rina said can't happen.

Explicit namespaces and meaningful keys let Python answer "what may this family eat tonight?"
without asking a model to interpret text.

## 8. After the conversation

Nothing runs after the conversation ends. In class, `reflect` summarized the last conversation. Here
every useful fact is stated explicitly and saved at that moment, and a summary could store a
suggestion as if it had been eaten.

## 9. What changed while building

- **The last check on the answer.** The design relied on `find_recipes` to return only safe dishes, but nothing stopped the
  model from naming another recipe in its text. A `check_answer` node was added. It compares the names in the answer with
  what the tools returned in this turn.
- **Clauses instead of sentences.** The check that a dinner was really eaten first judged whole sentences. "We made the pasta
  last night, what can I make now?" ends with a question mark, so a true report would have been refused. The text is now
  split at commas too.
- **Peanuts and nuts.** Both block the same recipes, but they keep separate keys (`adam:peanuts`, `adam:nuts`). With one
  shared key, clearing one of them would have removed the other.

The namespaces, the keys and the values did not change.
