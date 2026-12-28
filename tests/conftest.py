import sys
from datetime import date
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

sys.path.insert(0, str(Path(__file__).parents[1]))
import dinner_agent as da  # noqa: E402


class ScriptedModel:
    """Stands in for the LLM: plays back prepared messages, so the tests check the code around the model."""

    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        self.seen.append(messages)
        reply = self.replies.pop(0)
        if isinstance(reply, str):
            return AIMessage(content=reply)
        return AIMessage(content="", tool_calls=[
            {"name": name, "args": args, "id": f"call-{len(self.seen)}-{i}"} for i, (name, args) in enumerate(reply)])


class Family:
    """One conversation partner with a scripted model."""

    def __init__(self, store, saver):
        self.store, self.saver, self.threads = store, saver, 0

    def say(self, text, *replies, family="rina", today=date(2027, 3, 8), thread=None):
        self.threads += 1
        self.model = ScriptedModel(*replies)
        graph = da.build_graph(self.store, self.saver, self.model)
        self.result = graph.invoke({"messages": [("user", text)]},
                                   {"configurable": {"thread_id": thread or f"t{self.threads}"}},
                                   context=da.Context(family, today))
        return self.result["messages"][-1].text

    def tool_results(self):
        return [m.text for m in self.result["messages"] if m.type == "tool"]

    def saved(self, kind, family="rina"):
        return {i.key: i.value for i in da.read_items(self.store, family, kind)}

    def put(self, kind, key, value, family="rina"):
        self.store.put((family, kind), key, value)


@pytest.fixture
def home():
    return Family(InMemoryStore(), InMemorySaver())


NUTS = {"person": "Adam", "allergen": "nuts", "updated_at": "2027-03-01"}


@pytest.fixture
def nuts(home):
    home.put("allergies", "adam:nuts", NUTS)
    return home
