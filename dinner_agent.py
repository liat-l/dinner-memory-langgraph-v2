"""Dinner Memory Agent: memory operations, recipe filter, tools and graph.

The notebook contains the same code, section by section (tests/test_memory.py checks that).
"""

# %% Imports
import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Annotated, Literal

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime
from pydantic import Field

MODEL_NAME = "gpt-4o-mini"  # the only place that names the model


# %% Runtime Context
@dataclass
class Context:
    family_id: str    # whose memories
    today: date       # the date of this conversation

    def __post_init__(self):
        if not re.fullmatch(r"[a-z0-9-]+", self.family_id):
            raise ValueError("family_id may contain only a-z, 0-9 and '-'")


# %% Recipe Loading
def load_recipes(path="recipes.json"):
    recipes = json.loads(Path(path).read_text(encoding="utf-8"))
    for r in recipes:
        assert isinstance(r["name"], str) and isinstance(r["minutes"], int) and isinstance(r["contains"], list)
    return recipes


try:
    RECIPE_FILE = Path(__file__).with_name("recipes.json")
except NameError:  # inside a notebook
    RECIPE_FILE = Path("recipes.json")

RECIPES = load_recipes(RECIPE_FILE)
INGREDIENTS = {i for r in RECIPES for i in r["contains"]}


# %% Memory Operations
SYNONYMS = {
    "nut": "nuts", "tree nut": "nuts", "tree nuts": "nuts", "peanut": "nuts", "peanuts": "nuts",
    "walnut": "nuts", "walnuts": "nuts", "almond": "nuts", "almonds": "nuts", "cashew": "nuts",
    "cashews": "nuts", "hazelnut": "nuts", "hazelnuts": "nuts", "pistachio": "nuts", "pistachios": "nuts",
    "pecan": "nuts", "pecans": "nuts", "pine nut": "nuts", "pine nuts": "nuts",
    "egg": "eggs", "mushroom": "mushrooms", "wheat": "gluten", "milk": "dairy", "lactose": "dairy",
    "cheese": "dairy", "butter": "dairy", "cream": "dairy", "salmon": "fish", "tuna": "fish",
    "seafood": "fish", "beef": "meat", "chicken": "meat", "poultry": "meat", "red meat": "meat",
}
NOT_VEGETARIAN = {"meat", "fish"}
DIETS = {"none": set(), "vegetarian": NOT_VEGETARIAN, "vegan": NOT_VEGETARIAN | {"eggs", "dairy"}}


def norm(text):
    """Lower case, single spaces, no characters that are special inside a key."""
    text = " ".join(str(text).replace("’", "'").replace(":", " ").casefold().split()).strip(" .,!?")
    if not text or len(text) > 60:
        raise ValueError("Expected a short name.")
    return text


def ingredient(food):
    """The ingredient of recipes.json that a food belongs to: walnuts -> nuts."""
    return SYNONYMS.get(norm(food), norm(food))


def tidy(food):
    """The spelling used in a key. Only spelling: 'nut' -> 'nuts', but peanuts stay peanuts."""
    food = norm(food)
    return food + "s" if food + "s" in INGREDIENTS else food


def dish_name(dish):
    """The recipe's own name when the dish is one of Rina's recipes, otherwise the dish as reported."""
    said = re.sub(r"^(the|a|an|some|our) ", "", norm(dish)).replace("-", " ")
    names = {norm(r["name"]).replace("-", " "): r["name"] for r in RECIPES}
    if said in names:
        return names[said]
    partial = [name for key, name in names.items() if set(said.split()) <= set(key.split())]
    return partial[0] if len(partial) == 1 else said.title()


WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def dinner_date(when, today):
    """Turn 'last night', 'friday', '2 days ago' or '2027-03-01' into a date that is not in the future."""
    when = re.sub(r"^(on|last) (?=\w+day$)", "", norm(when))
    ago = re.fullmatch(r"(\d+) days? ago", when)
    if when in ("today", "tonight", "this evening"):
        day = today
    elif when in ("yesterday", "last night", "yesterday evening"):
        day = today - timedelta(days=1)
    elif when in WEEKDAYS:
        day = today - timedelta(days=(today.weekday() - WEEKDAYS.index(when)) % 7 or 7)
    elif ago:
        day = today - timedelta(days=int(ago[1]))
    else:
        day = date.fromisoformat(when)
    if day > today:
        raise ValueError("That date is in the future, so the dinner has not been eaten yet.")
    return day


def read_items(store, family_id, kind):
    """All items of one kind. Reads page by page, so no result limit can hide an allergy."""
    items, page = [], 100
    while True:
        batch = store.search((family_id, kind), limit=page, offset=len(items))
        items += batch
        if len(batch) < page:
            return [i for i in items if i.namespace == (family_id, kind)]


def read_values(store, family_id, kind):
    return [item.value for item in read_items(store, family_id, kind)]


# %% What did the user really say?
def clauses(text):
    """Lower-case clauses. 'We made pasta last night, what now?' -> a fact and a question."""
    text = text.replace("’", "'").casefold()
    return [c for c in re.split(r"(?<=[.!?;,\n])\s+|\s+(?=but\b)", text) if c.strip()]


UNSURE = (r"\b(if|when|until|once|may|might|maybe|perhaps|could|hope|hopes|hopefully|wish|thinks?|thought|believes?|guess"
          r"|seems|unless|probably|not sure|soon|someday|one day|didn't|did not|hasn't|haven't|never|almost)\b|\?"
          r"|^(but |and |so )?(did|do|does|is|are|was|has|have|can|should|what|which|how|why)\b")
ATE = r"\b(ate|eaten|made|cooked|had|ordered|finished|served|prepared|baked|grilled|got)\b"
NOT_EATEN = UNSURE + r"|\b(will|going to|gonna|plan|planning|planned|want|wanted|should|would|can|suggested|recommended)\b"
CLEARED = (r"\b(no longer|not|isn't) (\w+ )?allergic\b|\b(outgrew|outgrown)\b"
           r"|\ballergy (is|has) (gone|passed|over)\b|\bcleared (of|from)\b")
MEDICAL = r"\b(doctor|doctors|dr|allergist|pediatrician|paediatrician|physician|clinic|hospital)\b"


def reports_eating(message, dish):
    """True when one clause says, as a fact, that this dish was eaten."""
    words = set(re.findall(r"\w+", dish.casefold())) | {"it", "that", "this"}
    return any(re.search(ATE, c) and not re.search(NOT_EATEN, c) and words & set(re.findall(r"\w+", c))
               for c in clauses(message))


def reports_clearance(message, person, allergen):
    """True when the message says, as a fact, that a medical professional cleared this allergy."""
    foods = {norm(allergen), norm(allergen).rstrip("s"), ingredient(allergen), ingredient(allergen).rstrip("s")}
    food = r"\b(" + "|".join(map(re.escape, foods)) + r")\b"
    who = rf"\b({re.escape(norm(person))}|he|she|they|him|her)('s)?\b"
    return bool(re.search(MEDICAL, message.casefold())) and any(
        re.search(CLEARED, c) and re.search(who, c) and re.search(food, c)
        and not re.search(UNSURE + r"|\b(still|not yet)\b", c) for c in clauses(message))


# %% Recipe Filtering
def filter_recipes(allergies, preferences, dinners, today, max_minutes=None, guest_diet="none", guest_avoid=()):
    """Apply every rule in plain Python. Returns (suitable recipes, how many recipes each rule removed)."""
    allergens = {ingredient(a["allergen"]) for a in allergies}
    unknown = sorted(allergens - INGREDIENTS)
    if unknown:  # fail closed: the file cannot show which dishes are safe
        return [], {f"recipes.json does not say which dishes contain {', '.join(unknown)}": len(RECIPES)}

    disliked = {norm(p["food"]) for p in preferences if p["preference"] == "dislike"}
    liked = {norm(p["food"]) for p in preferences if p["preference"] == "like"}
    guest = {ingredient(g) for g in guest_avoid} | DIETS[guest_diet]
    recent = {norm(d["dish"]) for d in dinners if 0 <= (today - date.fromisoformat(d["date"])).days < 7}

    def matches(recipe, foods):
        """A preference may name a dish, a word of a dish name (chicken) or an ingredient (mushrooms)."""
        names = " | ".join(norm(r["name"]) for r in RECIPES)
        return any(re.search(rf"\b{re.escape(f)}\b", norm(recipe["name"])) if re.search(rf"\b{re.escape(f)}\b", names)
                   and tidy(f) not in INGREDIENTS else ingredient(f) in recipe["contains"] for f in foods)

    suitable, removed = [], Counter()
    for recipe in RECIPES:
        contains = set(recipe["contains"])
        reasons = [reason for reason, hit in {
            "family allergy": contains & allergens,
            "family dislike": matches(recipe, disliked),
            f"guest restriction ({', '.join(sorted(guest))})": contains & guest,
            "eaten less than 7 days ago": norm(recipe["name"]) in recent,
            f"takes more than {max_minutes} minutes": max_minutes is not None and recipe["minutes"] > max_minutes,
        }.items() if hit]
        removed.update(reasons)
        if not reasons:
            suitable.append(recipe)
    return sorted(suitable, key=lambda r: not matches(r, liked)), dict(removed)


# %% Agent Tools - writing
def last_user_message(runtime):
    return next(m.text for m in reversed(runtime.state["messages"]) if isinstance(m, HumanMessage))


@tool
def save_allergy(person: str, allergen: str, is_guest: bool, runtime: ToolRuntime[Context]) -> str:
    """Save a lasting allergy of a family member. Call once per person and allergen.

    person: the family member's first name. allergen: one food, e.g. "nuts".
    is_guest: true when the person is only visiting. A guest's allergy is not saved.
    """
    if is_guest:
        return "Not saved: a guest is not a family member. Pass this to find_recipes in guest_avoid."
    value = {"person": norm(person).title(), "allergen": tidy(allergen), "updated_at": str(runtime.context.today)}
    runtime.store.put((runtime.context.family_id, "allergies"), f"{norm(person)}:{tidy(allergen)}", value)
    return f"Saved: {value['person']} is allergic to {value['allergen']}."


@tool
def remove_allergy(person: str, allergen: str, runtime: ToolRuntime[Context]) -> str:
    """Remove a saved allergy, only when the user says that a doctor confirmed it is gone.

    Never call this because someone wants a certain dish, is unsure, or did not mention the allergy.
    """
    namespace, key = (runtime.context.family_id, "allergies"), f"{norm(person)}:{tidy(allergen)}"
    if runtime.store.get(namespace, key) is None:
        saved = [f"{a['person']}: {a['allergen']}" for a in read_values(runtime.store, namespace[0], "allergies")]
        return f"Nothing removed: no such allergy is saved. Saved allergies: {', '.join(saved) or 'none'}."
    if not reports_clearance(last_user_message(runtime), person, allergen):
        return ("Nothing removed. For safety, the user must state clearly that a doctor confirmed that "
                f"{norm(person).title()} is no longer allergic to {tidy(allergen)}.")
    runtime.store.delete(namespace, key)
    return f"Removed: {norm(person).title()}'s allergy to {tidy(allergen)}, as reported by the user."


@tool
def save_preference(person: str, food: str, preference: Literal["like", "dislike"], is_guest: bool,
                    runtime: ToolRuntime[Context]) -> str:
    """Save a lasting food opinion that a family member stated. Saving again replaces the old opinion.

    Not for praise of one meal ("everyone loved it"), a mood, a guest, or an allergy.
    """
    if is_guest:
        return "Not saved: a guest is not a family member. Pass this to find_recipes instead."
    if norm(food) in ("vegan", "vegetarian"):
        return "Not saved: for a family member's lasting diet, save each food they avoid as a dislike."
    if preference == "like" and reports_eating(last_user_message(runtime), food):
        return "Not saved: enjoying one meal is not a lasting preference."
    value = {"person": norm(person).title(), "food": tidy(food), "preference": preference,
             "updated_at": str(runtime.context.today)}
    runtime.store.put((runtime.context.family_id, "preferences"), f"{norm(person)}:{tidy(food)}", value)
    return f"Saved: {value['person']} {preference}s {value['food']}."


@tool
def record_dinner(dish: str, when: str, runtime: ToolRuntime[Context]) -> str:
    """Record a dinner that the user says the family really ate, cooked or ordered (takeout counts).

    Never record a suggestion, a plan or a question.
    when: the user's words: "today", "last night", "yesterday", "friday", "2 days ago", or YYYY-MM-DD.
    """
    if not reports_eating(last_user_message(runtime), dish):
        return "Not recorded: the user has not said that this dinner was eaten."
    name, day = dish_name(dish), str(dinner_date(when, runtime.context.today))
    runtime.store.put((runtime.context.family_id, "dinners"), f"{day}:{norm(name)}", {"dish": name, "date": day})
    return f"Recorded: {name} on {day}."


@tool
def delete_memory(kind: Literal["preference", "dinner"], runtime: ToolRuntime[Context], person: str = "",
                  food: str = "", dish: str = "", when: str = "") -> str:
    """Delete one saved preference (person and food) or one saved dinner (dish, and when if known).

    Only when the user asks to forget, delete or correct it. Allergies cannot be deleted with this tool.
    """
    family_id, store = runtime.context.family_id, runtime.store
    if not re.search(r"\b(forget|delete|remove|erase|clear|wrong|mistake|actually|didn't|not true|no longer|anymore)\b",
                     last_user_message(runtime).replace("’", "'").casefold()):
        return "Nothing deleted: the user did not ask to delete anything."
    if kind == "preference":
        found = [i for i in read_items(store, family_id, "preferences") if i.key == f"{norm(person)}:{tidy(food)}"]
    else:
        day = str(dinner_date(when, runtime.context.today)) if when else None
        found = [i for i in read_items(store, family_id, "dinners")
                 if i.value["dish"] == dish_name(dish) and day in (None, i.value["date"])]
    if len(found) != 1:
        return ("Nothing deleted: no such memory." if not found else
                "Nothing deleted: ask which date. Saved on " + ", ".join(sorted(i.value["date"] for i in found)))
    store.delete(found[0].namespace, found[0].key)
    return f"Deleted: {json.dumps(found[0].value, ensure_ascii=False)}"


# %% Agent Tools - reading
@tool(response_format="content_and_artifact")
def find_recipes(
    runtime: ToolRuntime[Context],
    max_minutes: Annotated[int | None, Field(gt=0, description="Time available today. Omit if not mentioned.")] = None,
    guest_diet: Annotated[Literal["none", "vegetarian", "vegan"], Field(description="Diet of tonight's guest.")] = "none",
    guest_avoid: Annotated[list[str], Field(description="Foods that tonight's GUEST avoids. Never family allergies.")] = [],
):
    """Find recipes that suit the family tonight. The only source of dinner suggestions.

    The tool reads the family's allergies, dislikes and recent dinners by itself. Do not repeat them here.
    """
    family_id, store = runtime.context.family_id, runtime.store
    suitable, removed = filter_recipes(
        *(read_values(store, family_id, kind) for kind in ("allergies", "preferences", "dinners")),
        runtime.context.today, max_minutes, guest_diet, guest_avoid)
    lines = [f"- {r['name']} ({r['minutes']} min)" for r in suitable] or ["No recipe in the family's list is suitable."]
    lines += ["Recipes removed by each rule: " + "; ".join(f"{why}: {n}" for why, n in removed.items())] if removed else []
    if guest_avoid:
        lines.append("guest_avoid was applied. If no guest was mentioned, call again without it.")
    return "\n".join(lines), {"suggested": [r["name"] for r in suitable], "minutes": {r["name"]: r["minutes"] for r in suitable}}


@tool(response_format="content_and_artifact")
def get_dinner_history(period: Literal["yesterday", "last_week", "recent", "all"], runtime: ToolRuntime[Context]):
    """Dinners the family really ate. last_week = the previous 7 days, recent = the previous 14 days."""
    today = runtime.context.today
    days = {"yesterday": 1, "last_week": 7, "recent": 14, "all": 10**6}[period]
    dinners = sorted((d for d in read_values(runtime.store, runtime.context.family_id, "dinners")
                      if (0 if period in ("recent", "all") else 1) <= (today - date.fromisoformat(d["date"])).days <= days),
                     key=lambda d: d["date"])
    text = "\n".join(f"- {date.fromisoformat(d['date']):%A, %B %d, %Y}: {d['dish']}" for d in dinners)
    return text or "No dinners are saved for this period.", {"mentioned": [d["dish"] for d in dinners]}


@tool(response_format="content_and_artifact")
def get_family_memory(runtime: ToolRuntime[Context]):
    """Everything saved about this family. Use it for "What do you know about us?"."""
    memory = {kind: read_values(runtime.store, runtime.context.family_id, kind)
              for kind in ("allergies", "preferences", "dinners")}
    if not any(memory.values()):
        return "Nothing is saved about this family yet.", {"mentioned": []}
    return json.dumps(memory, ensure_ascii=False), {"mentioned": [d["dish"] for d in memory["dinners"]]}


WRITE_TOOLS = [save_allergy, remove_allergy, save_preference, record_dinner, delete_memory]
READ_TOOLS = [find_recipes, get_dinner_history, get_family_memory]
WRITE_NAMES = {t.name for t in WRITE_TOOLS}


# %% System Prompt
SYSTEM_PROMPT = """You are a helpful family dinner assistant. Be friendly, short and reliable.

Order of work, for every message:
1. SAVE first. Go over the message and call the matching tool for each fact it states:
   an allergy of a family member, a lasting food like or dislike, a dinner that was really eaten or ordered,
   a doctor's confirmation that an allergy is gone. Use one call per fact.
2. READ next. If the user wants dinner ideas, call find_recipes. If they ask what they ate, call get_dinner_history.
   If they ask what you know about them, call get_family_memory.
3. ANSWER only after the tool results arrive.

Recipes:
- Always use find_recipes before recommending a dinner, even if you already suggested one earlier.
- Never recommend a dish that find_recipes did not return, and never invent recipes.
- Offer all the dishes it returned, with their minutes. Do not name dishes that were ruled out.
- If it returned nothing, say so clearly and explain which rule removed the recipes. Never bend an allergy.

Memory:
- Allergies are strict safety constraints. Respect family dislikes.
- Do not ask again about information that is already in the family profile below.
- Record only dinners the user explicitly says were eaten. A suggestion is not an eaten dinner.
- Praise for a meal ("everyone loved it") is not a lasting preference.
- A guest's diet, the time available, tiredness and children's ages are never saved.
- A guest restriction applies only to the dinner it was mentioned for.
- If a tool answers that nothing was saved or removed, tell the user the truth about it.
- Do not claim to know anything that is not in this family's memory. If no allergies are saved, say you do not
  know of any yet and ask.
- You report what the family told you. You do not give or verify medical advice.

You serve one family, chosen by the application. You cannot see or discuss other families.
You do not order groceries or perform other external actions."""


# %% LangGraph Construction
class State(MessagesState):
    family_id: str      # the family that opened this thread
    day: str            # the date of the newest message
    day_start: int      # index of the first message of that date
    profile: str        # allergies and preferences, read from the Store
    correction: str     # what was wrong with a rejected answer
    corrections: int    # how many answers were rejected in this turn


def this_turn(messages):
    """The messages after the newest user message."""
    last = max(i for i, m in enumerate(messages) if isinstance(m, HumanMessage))
    return messages[last + 1:]


def load_profile(state: State, runtime: Runtime[Context]):
    """Check who owns the thread, then read the safety facts from the Store."""
    family_id, today = runtime.context.family_id, str(runtime.context.today)
    if state.get("family_id", family_id) != family_id:
        raise PermissionError("This conversation belongs to another family.")
    allergies = [f"{a['person']} is allergic to {a['allergen']}" for a in read_values(runtime.store, family_id, "allergies")]
    opinions = [f"{p['person']} {p['preference']}s {p['food']}" for p in read_values(runtime.store, family_id, "preferences")]
    update = {"family_id": family_id,
              "profile": f"Allergies: {'; '.join(allergies) or 'none saved'}\nPreferences: {'; '.join(opinions) or 'none saved'}"}
    if isinstance(state["messages"][-1], HumanMessage):  # a new user message, not a return from the tools
        update |= {"correction": "", "corrections": 0}
        if state.get("day") != today:  # yesterday's guest and yesterday's 10 minutes no longer apply
            update |= {"day": today, "day_start": len(state["messages"]) - 1}
    return update


def make_chatbot(model):
    model = model.bind_tools(WRITE_TOOLS + READ_TOOLS)

    def chatbot(state: State, runtime: Runtime[Context]):
        system = f"{SYSTEM_PROMPT}\n\nToday is {runtime.context.today:%A, %Y-%m-%d}.\nFamily profile:\n{state['profile']}"
        if state["correction"]:
            system += f"\n\nYour previous answer was rejected: {state['correction']}"
        return {"messages": [model.invoke([SystemMessage(system), *state["messages"][state["day_start"]:]])]}

    return chatbot


def make_tool_step(tools, wants_writes):
    """Run this step's calls one after another. The write step always finishes before the read step starts."""
    node = ToolNode(tools, handle_tool_errors=lambda e: f"Not done: {e}")

    def run_tools(state: State):
        calls = next(m for m in reversed(state["messages"]) if isinstance(m, AIMessage)).tool_calls
        results = []
        for call in calls:
            if (call["name"] in WRITE_NAMES) == wants_writes:
                request = AIMessage(content="", tool_calls=[call])
                results += node.invoke({**state, "messages": [*state["messages"], request]})["messages"]
        return {"messages": results}

    return run_tools


def check_answer(state: State):
    """A last check in code: the answer may name only recipes that a tool returned in this turn."""
    turn = this_turn(state["messages"])
    answer, results = turn[-1], [m for m in turn if isinstance(m, ToolMessage)]
    searches = [i for i, m in enumerate(results) if m.name == "find_recipes" and m.artifact]
    changes = [i for i, m in enumerate(results) if m.name in WRITE_NAMES and m.text.startswith(("Saved", "Removed", "Recorded", "Deleted"))]
    found = results[searches[-1]].artifact if searches else {"suggested": [], "minutes": {}}
    allowed = set(found["suggested"])
    for m in results:
        allowed |= set((m.artifact or {}).get("mentioned", []))
        allowed |= {r["name"] for r in RECIPES if m.name in WRITE_NAMES and r["name"] in m.text}
    text = re.sub(r"[-\s]+", " ", answer.text.casefold())
    named = {r["name"] for r in RECIPES if r["name"].casefold().replace("-", " ") in text}

    if searches and changes and changes[-1] > searches[-1]:
        problem = "The memory changed after the recipe search. Call find_recipes again."
    elif named - allowed:
        problem = (f"It named {', '.join(sorted(named - allowed))}, which no tool returned in this turn. "
                   "Call find_recipes if needed, and name only the dishes it returns.")
    else:
        return {"correction": ""}
    if state["corrections"] < 2:
        return {"messages": [RemoveMessage(id=answer.id)], "correction": problem, "corrections": state["corrections"] + 1}
    stale = searches and changes and changes[-1] > searches[-1]
    options = [] if stale else [f"{name} ({found['minutes'][name]} min)" for name in found["suggested"]]
    safe = f"From your recipe list, you can make: {', '.join(options)}." if options else \
        "I could not prepare a reliable suggestion. Please ask me again."
    return {"messages": [AIMessage(content=safe, id=answer.id)], "correction": ""}


def after_chatbot(state: State) -> Literal["save_memory", "check_answer"]:
    return "save_memory" if state["messages"][-1].tool_calls else "check_answer"


def after_check(state: State) -> Literal["chatbot", "__end__"]:
    return "chatbot" if state["correction"] else END


def build_graph(store, checkpointer, model=None):
    builder = StateGraph(State, context_schema=Context)
    builder.add_node("load_profile", load_profile)
    builder.add_node("chatbot", make_chatbot(model or ChatOpenAI(model=MODEL_NAME, temperature=0)))
    builder.add_node("save_memory", make_tool_step(WRITE_TOOLS, wants_writes=True))
    builder.add_node("read_memory", make_tool_step(READ_TOOLS, wants_writes=False))
    builder.add_node("check_answer", check_answer)
    builder.add_edge(START, "load_profile")
    builder.add_edge("load_profile", "chatbot")
    builder.add_conditional_edges("chatbot", after_chatbot)
    builder.add_edge("save_memory", "read_memory")
    builder.add_edge("read_memory", "load_profile")
    builder.add_conditional_edges("check_answer", after_check)
    return builder.compile(checkpointer=checkpointer, store=store).with_config(recursion_limit=30)
