"""Memory, tools and graph, with an in-memory Store and a scripted model. No API key is needed."""
import json
import re
from datetime import date
from pathlib import Path

import pytest

import dinner_agent as da
from conftest import NUTS

ROOT = Path(__file__).parents[1]
SAVE_NUTS = ("save_allergy", {"person": "Adam", "allergen": "nuts", "is_guest": False})
REMOVE_NUTS = ("remove_allergy", {"person": "Adam", "allergen": "nuts"})
CLEARED = "Great news: the doctor says Adam is no longer allergic to nuts! What can I make in 15 minutes?"


# --- dinners ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("when, day", [("last night", "2027-03-07"), ("yesterday", "2027-03-07"), ("tonight", "2027-03-08"),
                                       ("on Friday", "2027-03-05"), ("monday", "2027-03-01"), ("2 days ago", "2027-03-06"),
                                       ("2027-03-01", "2027-03-01")])
def test_dates_are_computed_from_context(when, day):
    assert str(da.dinner_date(when, date(2027, 3, 8))) == day


def test_yesterdays_dinner_is_saved_once(home):
    report = ("record_dinner", {"dish": "the tomato pasta", "when": "last night"})
    for _ in range(2):
        home.say("We made the tomato pasta last night, what now?", [report], "Noted.", today=date(2027, 3, 2))
    assert home.saved("dinners") == {"2027-03-01:tomato pasta": {"dish": "Tomato Pasta", "date": "2027-03-01"}}
    home.say("We had tomato pasta yesterday.", [report], "Noted.", today=date(2027, 3, 20))
    assert len(home.saved("dinners")) == 2


def test_pizza_is_saved_although_it_is_not_a_recipe(home):
    home.say("In the end we ordered pizza last night.", [("record_dinner", {"dish": "pizza", "when": "last night"})], "Ok.")
    assert list(home.saved("dinners")) == ["2027-03-07:pizza"]


def test_future_dinner_is_rejected(home):
    home.say("We made pizza.", [("record_dinner", {"dish": "pizza", "when": "2027-03-09"})], "Ok.")
    assert home.saved("dinners") == {} and "future" in home.tool_results()[0]


@pytest.mark.parametrize("text", ["Thanks, the cheese omelette sounds good!", "Maybe we'll make the cheese omelette.",
                                  "What did we eat, the cheese omelette?", "We didn't make the cheese omelette.",
                                  "Did we have cheese omelette yesterday, or not?", "We never made the cheese omelette",
                                  "We are going to have the cheese omelette tonight."])
def test_a_suggestion_or_plan_is_not_a_dinner(home, text):
    home.say(text, [("record_dinner", {"dish": "Cheese Omelette", "when": "today"})], "Ok.")
    assert home.saved("dinners") == {} and "Not recorded" in home.tool_results()[0]


# --- allergies -------------------------------------------------------------------------------------

def test_allergy_is_saved_once(home):
    for _ in range(2):
        home.say("Adam is allergic to nuts.", [SAVE_NUTS, ("save_allergy", {"person": " ADAM ", "allergen": "nut", "is_guest": False})], "Ok.")
    assert list(home.saved("allergies")) == ["adam:nuts"]


@pytest.mark.parametrize("text", [CLEARED, "The allergist confirmed it. He's no longer allergic to nuts.",
                                  "The doctor said Adam outgrew his nut allergy, what can I make?"])
def test_doctor_clearance_removes_the_allergy(nuts, text):
    nuts.put("allergies", "adam:eggs", NUTS | {"allergen": "eggs"})
    nuts.say(text, [REMOVE_NUTS], "Great news!")
    assert list(nuts.saved("allergies")) == ["adam:eggs"]


@pytest.mark.parametrize("text", [
    "Adam wants pesto tonight.", "Adam is no longer allergic to nuts.", "The doctor says Adam may outgrow his nut allergy.",
    "What if the doctor says Adam is no longer allergic to nuts?", "Did the doctor say Adam is no longer allergic to nuts, or not?",
    "The doctor didn't say that Adam is no longer allergic to nuts.", "The doctor says Lily is no longer allergic to nuts.",
    "The doctor says Adam is no longer allergic to eggs, but nuts are a problem.", "I think the doctor said Adam is not allergic to nuts.",
    "The doctor says Adam is no longer allergic to eggs and still allergic to nuts.",
    "When the doctor says Adam is no longer allergic to nuts we will celebrate."])
def test_vague_messages_do_not_remove_an_allergy(nuts, text):
    nuts.say(text, [REMOVE_NUTS], "The allergy stays.")
    assert list(nuts.saved("allergies")) == ["adam:nuts"]


def test_result_limits_cannot_hide_an_allergy(nuts):
    for i in range(250):
        nuts.put("allergies", f"cousin{i}:eggs", {"person": f"Cousin{i}", "allergen": "eggs", "updated_at": "2027-03-02"})
    values = da.read_values(nuts.store, "rina", "allergies")
    assert len(values) == 251 and NUTS in values


# --- preferences and temporary information -----------------------------------------------------------

def test_a_new_opinion_replaces_the_old_one(home):
    for opinion in ("dislike", "like"):
        home.say("Tom changed his mind.", [("save_preference", {"person": "Tom", "food": "mushrooms", "preference": opinion, "is_guest": False})], "Ok.")
    assert [p["preference"] for p in home.saved("preferences").values()] == ["like"]


def test_praise_for_one_meal_is_not_a_preference(home):
    home.say("We made the stir-fry yesterday and everyone loved it!",
             [("save_preference", {"person": "everyone", "food": "stir-fry", "preference": "like", "is_guest": False})], "Ok.")
    assert home.saved("preferences") == {}


def test_guest_restrictions_are_not_saved(home):
    home.say("My sister is coming, she's vegan and allergic to nuts.",
             [("save_preference", {"person": "sister", "food": "vegan", "preference": "like", "is_guest": True}),
              ("save_preference", {"person": "sister", "food": "vegan", "preference": "like", "is_guest": False}),
              ("save_allergy", {"person": "sister", "allergen": "nuts", "is_guest": True})], "Ok.")
    assert home.store.search(("rina",)) == []


def test_yesterdays_messages_are_not_sent_to_the_model(home):
    home.say("My sister is vegan.", "Ok.", thread="same", today=date(2027, 3, 4))
    home.say("What about tonight?", "Ok.", thread="same", today=date(2027, 3, 5))
    assert "vegan" not in str(home.model.seen[0][1:]) and len(home.model.seen[0]) == 2
    home.say("And 10 minutes?", "Ok.", thread="same", today=date(2027, 3, 5))
    assert len(home.model.seen[0]) == 4  # the same day's messages are still there


# --- graph -----------------------------------------------------------------------------------------

def test_writes_run_before_the_search_whatever_the_order(home):
    answer = home.say("Adam is allergic to nuts. 15 minutes?", [("find_recipes", {"max_minutes": 15}), SAVE_NUTS],
                      "You can make a Cheese Omelette.")
    assert "Pesto" not in str(home.tool_results()) and answer == "You can make a Cheese Omelette."


def test_clearance_and_search_in_one_message(nuts):
    nuts.say(CLEARED, [("find_recipes", {"max_minutes": 15}), REMOVE_NUTS], "Pesto Gnocchi or Cheese Omelette.")
    assert "Pesto Gnocchi" in nuts.tool_results()[-1]


def test_an_answer_based_on_old_memory_is_rejected(home):
    answer = home.say("10 minutes? Oh, and Lily is allergic to eggs.", [("find_recipes", {"max_minutes": 10})],
                      [("save_allergy", {"person": "Lily", "allergen": "eggs", "is_guest": False})], "Cheese Omelette!",
                      [("find_recipes", {"max_minutes": 10})], "Sorry, nothing fits.")
    assert answer == "Sorry, nothing fits." and "memory changed" in home.model.seen[3][0].text


def test_a_dish_that_was_not_returned_is_rejected(nuts):
    search = [("find_recipes", {"max_minutes": 15})]
    assert nuts.say("15 minutes?", search, "Pesto Gnocchi!", "Cheese Omelette!") == "Cheese Omelette!"
    assert "Pesto" not in str([m.text for m in nuts.result["messages"]])
    # a model that insists is replaced by an answer that code writes
    assert nuts.say("15 minutes?", search, *["Pesto Gnocchi!"] * 3) == "From your recipe list, you can make: Cheese Omelette (10 min)."
    assert "Pesto" not in nuts.say("15 minutes?", *["Pesto Gnocchi!"] * 3)


def test_no_suitable_recipe_is_reported(nuts):
    nuts.say("5 minutes?", [("find_recipes", {"max_minutes": 5})], "Nothing fits.")
    assert "No recipe" in nuts.tool_results()[0]


def test_invalid_tool_input_does_not_stop_the_graph(home):
    home.say("Hi", [("find_recipes", {"max_minutes": -5}), ("save_allergy", {"person": "", "allergen": "nuts", "is_guest": False})], "Sorry?")
    assert len(home.tool_results()) == 2 and home.saved("allergies") == {}


# --- families -------------------------------------------------------------------------------------

def test_families_are_separate(nuts):
    nuts.say("Do we have allergies?", [("get_family_memory", {})], "I don't know of any yet.", family="dan")
    assert "Nothing is saved" in nuts.tool_results()[0] and "Adam" not in str(nuts.model.seen)
    nuts.say(CLEARED, [REMOVE_NUTS], "Hm.", family="dan")
    nuts.say("Forget it.", [("delete_memory", {"kind": "preference", "person": "Tom", "food": "mushrooms"})], "Hm.", family="dan")
    assert list(nuts.saved("allergies")) == ["adam:nuts"] and nuts.store.search(("dan",)) == []


def test_no_tool_lets_the_model_choose_a_family():
    for t in da.WRITE_TOOLS + da.READ_TOOLS:
        assert not {"family_id", "family", "today", "runtime"} & set(t.tool_call_schema.model_json_schema()["properties"])


def test_a_thread_cannot_be_opened_by_another_family(nuts):
    nuts.say("Adam is allergic to nuts.", "Ok.", thread="private")
    with pytest.raises(PermissionError):
        nuts.say("What did we talk about?", "Adam...", family="dan", thread="private")
    assert nuts.model.seen == []


@pytest.mark.parametrize("family", ["", "rina.allergies", "ri%", "Rina", "rina/dan"])
def test_family_id_is_validated(family):
    with pytest.raises(ValueError):
        da.Context(family, date(2027, 3, 1))


# --- history and bonus -----------------------------------------------------------------------------

@pytest.fixture
def week(nuts):
    for day, dish in [("2027-02-20", "Lentil Soup"), ("2027-03-01", "Tomato Pasta"), ("2027-03-02", "Pizza"), ("2027-03-04", "Vegetable Stir-Fry")]:
        nuts.put("dinners", f"{day}:{dish.lower()}", {"dish": dish, "date": day})
    nuts.put("preferences", "tom:mushrooms", {"person": "Tom", "food": "mushrooms", "preference": "dislike", "updated_at": "2027-03-01"})
    return nuts


def test_history_of_last_week(week):
    answer = "Tomato Pasta, Pizza and Vegetable Stir-Fry."
    assert week.say("What did we have last week?", [("get_dinner_history", {"period": "last_week"})], answer) == answer
    text = week.tool_results()[0]
    assert text.count("\n") == 2 and "Lentil" not in text and "Monday, March 01, 2027: Tomato Pasta" in text


def test_bonus_show_everything(week):
    week.say("What do you know about us?", [("get_family_memory", {})], "Here it is.")
    assert {k: len(v) for k, v in json.loads(week.tool_results()[0]).items()} == {"allergies": 1, "preferences": 1, "dinners": 4}


def test_bonus_delete_one_memory(week):
    week.say("Forget that Tom dislikes mushrooms.", [("delete_memory", {"kind": "preference", "person": "Tom", "food": "mushrooms"})], "Done.")
    week.say("The pizza was a mistake, delete it.", [("delete_memory", {"kind": "dinner", "dish": "pizza"})], "Done.")
    assert week.saved("preferences") == {} and len(week.saved("dinners")) == 3 and len(week.saved("allergies")) == 1
    assert '"dish": "Pizza"' in week.tool_results()[0]


def test_bonus_delete_needs_a_request_and_a_clear_target(week):
    week.say("What can I make?", [("delete_memory", {"kind": "dinner", "dish": "pizza"})], "Ok.")
    week.put("dinners", "2027-03-07:pizza", {"dish": "Pizza", "date": "2027-03-07"})
    week.say("Forget the pizza.", [("delete_memory", {"kind": "dinner", "dish": "pizza"})], "Which one?")
    assert "ask which date" in week.tool_results()[0] and len(week.saved("dinners")) == 5
    week.say("Forget the allergy.", [("delete_memory", {"kind": "allergy", "person": "Adam", "food": "nuts"})], "I can't.")
    assert list(week.saved("allergies")) == ["adam:nuts"]


# --- project files ---------------------------------------------------------------------------------

def test_notebook_contains_the_same_code():
    path = ROOT / "Dinner_Memory.ipynb"
    if not path.exists():
        pytest.skip("notebook not built yet")
    cells = ["".join(c["source"]).strip() for c in json.loads(path.read_text(encoding="utf-8"))["cells"]]
    sections = re.split(r"^# %% .*\n", (ROOT / "dinner_agent.py").read_text(encoding="utf-8"), flags=re.M)[1:]
    assert [s[:60] for s in sections if s.strip() not in cells] == []
