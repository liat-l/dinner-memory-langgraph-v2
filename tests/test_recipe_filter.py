"""The recipe filter is plain Python, so these tests need no model and no database."""
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from dinner_agent import RECIPES, filter_recipes

TODAY = date(2027, 3, 8)
ALLERGY = [{"person": "Adam", "allergen": "nuts"}]
DISLIKE = [{"person": "Tom", "food": "mushrooms", "preference": "dislike"}]


def names(allergies=(), preferences=(), dinners=(), **limits):
    return [r["name"] for r in filter_recipes(allergies, preferences, dinners, TODAY, **limits)[0]]


def ate(dish, days_ago):
    return [{"dish": dish, "date": str(TODAY - timedelta(days=days_ago))}]


def test_recipes_are_the_lecturers_file():
    assert RECIPES == json.loads((Path(__file__).parents[1] / "recipes.json").read_text())
    assert len(RECIPES) == 12 and len(names()) == 12


def test_nut_allergy():
    assert set(names()) - set(names(ALLERGY)) == {"Pad Thai", "Pesto Gnocchi"}


@pytest.mark.parametrize("nut", ["peanuts", "Walnuts", "pine nuts", "nut"])
def test_every_nut_counts_as_nuts(nut):
    assert "Pesto Gnocchi" not in names([{"person": "Adam", "allergen": nut}])


def test_unknown_allergen_fails_closed():
    recipes, removed = filter_recipes([{"person": "Lily", "allergen": "sesame"}], [], [], TODAY)
    assert recipes == [] and "sesame" in next(iter(removed))


def test_dislike_of_an_ingredient():
    assert set(names()) - set(names(preferences=DISLIKE)) == {"Mushroom Risotto", "Mushroom Burgers"}


def test_dislike_of_a_dish_word_removes_only_that_dish():
    dislike = [{"person": "Tom", "food": "beef", "preference": "dislike"}]
    assert set(names()) - set(names(preferences=dislike)) == {"Beef Chili"}


def test_like_changes_only_the_order():
    like = [{"person": "Lily", "food": "salmon", "preference": "like"}]
    assert names(preferences=like)[0] == "Baked Salmon" and set(names(preferences=like)) == set(names())


def test_time_limit_is_inclusive():
    assert set(names(max_minutes=20)) == {"Tomato Pasta", "Pesto Gnocchi", "Vegetable Stir-Fry", "Cheese Omelette"}
    assert names(max_minutes=10) == ["Cheese Omelette"]


def test_vegan_guest():
    assert set(names(guest_diet="vegan")) == {"Tomato Pasta", "Lentil Soup", "Vegetable Stir-Fry", "Mushroom Burgers"}


def test_vegetarian_guest():
    assert set(names()) - set(names(guest_diet="vegetarian")) == {"Chicken Schnitzel", "Beef Chili", "Baked Salmon"}


@pytest.mark.parametrize("days_ago, allowed", [(0, False), (1, False), (6, False), (7, True), (8, True)])
def test_seven_day_rule(days_ago, allowed):
    assert ("Lentil Soup" in names(dinners=ate("Lentil Soup", days_ago))) is allowed


def test_no_suitable_recipe():
    recipes, removed = filter_recipes(ALLERGY, DISLIKE, ate("Cheese Omelette", 1), TODAY, max_minutes=10)
    assert recipes == [] and removed["eaten less than 7 days ago"] == 1


def test_off_menu_dinner_is_never_offered():
    assert "Pizza" not in names(dinners=ate("Pizza", 30))
