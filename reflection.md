# Reflection

None of the eight official tests failed: T1–T8 passed on the first run with the real model and Supabase, including a real
restart of the runtime after T5. The test I watched most closely was T6, because in my earlier version of this exercise it
failed: the allergy was deleted correctly, but the model passed the nuts on again as a temporary restriction, which was a
problem of using the memory and not of saving or reading it. In this version the recipe tool reads the allergies by itself
and runs only after all the writes, so pesto was offered as soon as the allergy was removed. I did not find anything in the
Store that should not be there: no suggested omelette, no vegan guest and nothing about being tired. The Brightloop chatbot
in class kept facts and a summary of the last conversation, while here allergies, preferences and dated dinners are separate
items with meaningful keys, because a family needs to remove one allergy exactly and to count seven days, and a summary
cannot guarantee either.
