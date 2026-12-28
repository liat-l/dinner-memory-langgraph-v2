# Notes for the class discussion

**Why is an allergy different from an ordinary preference?**
The price of a mistake is different. A forgotten dislike spoils a dinner; a forgotten allergy can hurt Adam. Both are
read on every turn and inside the recipe search, but they are deleted differently. A new opinion simply replaces the
old one. An allergy is removed only when the user's own message reports a medical clearance.

**When is it right to delete an allergy? Is one message enough?**
One message is enough only if it is explicit: who, which allergen, and that a doctor confirmed it. "Adam wants pesto",
"he may outgrow it" and "what if the doctor says…" are not enough, and code checks this, not only the prompt. The agent
trusts the report; it cannot verify it. A real product could ask for a second confirmation and keep a record of removals.

**Why filter recipes in code and not trust the model?**
If the model had to remember to pass "no nuts" to the tool, one forgotten argument would bring pesto back. Here
`find_recipes` reads the allergies from the Store by itself, and has no parameter that turns them off. The same input
always gives the same result, and it can be tested without a model.

**A year later there are 300 dinners. What still works?**
- The 7-day rule, the keys and the history by date still work. The history never enters the prompt as a whole.
- Allergies are in their own namespace, so 300 dinners cannot push them out of a result. All reads go page by page
  until the end; `store.search` returns only 10 items by default, which is how an allergy could have been missed.
- What becomes wasteful: every recipe search reads all the dinners (four pages of 100) to use the last seven days.
  The next step would be a filter on `date` in the database, or a namespace per month.
- "What do you know about us?" would return a very long list and should show only recent dinners.

**The family made the stir-fry six times. Do they like it?**
Not necessarily: it may just be quick. The agent does not infer it. A good design would ask, "You make it often, is it a
favourite?", and save a preference only after a yes. It would then be a normal item in `preferences`.

**What could be improved?**
- Login, so that `family_id` comes from a verified user.
- A date filter in the database query.
- A guest list with dates, for guests who come often.
- More ingredients in the recipe file, so that allergies such as sesame can be checked.
- Checks of the user's words in other languages. They currently understand English only.
