
import os
from typing import TypedDict, Annotated

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from cafe_menu import SNACKS, DRINKS

load_dotenv()


# 1. Menu Advisor
@tool
def menu_advisor(category: str, budget: int, preference: str):
    """Find available snacks or drinks within budget and preference."""

    category = category.lower().strip()
    preference = preference.lower().strip()

    if category in ["snack", "snacks"]:
        menu = SNACKS
    elif category in ["drink", "drinks"]:
        menu = DRINKS
    else:
        return {"error": "Invalid category"}

    return {
        name: item["price"]
        for name, item in menu.items()
        if item["price"] <= budget
        and (preference == "any" or item["type"] == preference)
    }


# 2. Combo Builder
@tool
def combo_builder(snack: str, drink: str, budget: int):
    """Calculate combo price and reject combinations over budget."""

    if snack not in SNACKS or drink not in DRINKS:
        return {"error": "Item not found in menu"}

    total = SNACKS[snack]["price"] + DRINKS[drink]["price"]

    if total > budget:
        return {
            "error": "Combo exceeds budget",
            "total": total,
            "message": "Choose another combination within budget."
        }

    return {
        "snack": snack,
        "drink": drink,
        "total": total
    }


# 3. Bill Checker
@tool
def bill_checker(total: int, budget: int):
    """Check the total bill against the user's budget."""

    if total <= budget:
        return f"Within budget. Balance: Rs.{budget - total}"

    return f"Over budget by Rs.{total - budget}"


# 4. Alternative Drink
@tool
def alternative_drink(budget: int, avoid: str):
    """Find another drink within budget, excluding the disliked drink."""

    return {
        name: item["price"]
        for name, item in DRINKS.items()
        if item["price"] <= budget
        and name.lower() != avoid.lower()
    }


# Register tools
tools = [
    menu_advisor,
    combo_builder,
    bill_checker,
    alternative_drink
]


# Initialize Gemini
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    google_api_key=os.getenv("GEMINI_API_KEY")
)

llm_with_tools = llm.bind_tools(tools)


# Shared graph state
class CafeState(TypedDict):
    messages: Annotated[list, add_messages]


# System instructions
SYSTEM_PROMPT = """
You are a Cafe Combo Recommendation Assistant.

For every new combo request:

1. Understand the user's budget and preferences.
2. Call menu_advisor for snacks.
3. Call menu_advisor for drinks.
4. Check the prices returned by both tools.
5. Select a combination whose total is within the budget.
6. Call combo_builder with snack, drink and budget.
7. If the combo exceeds the budget, select another combination.
8. Call bill_checker for a valid combo.
9. Give the final recommendation with item prices, total and balance.

Never recommend an over-budget combination.
Never invent menu items or prices.

If the user dislikes a drink, use alternative_drink
to suggest another available drink.
"""


# Agent node
def agent(state: CafeState):
    response = llm_with_tools.invoke(
        [SystemMessage(content=SYSTEM_PROMPT)]
        + state["messages"]
    )

    return {"messages": [response]}


# Build LangGraph
workflow = StateGraph(CafeState)

workflow.add_node("agent", agent)
workflow.add_node("tools", ToolNode(tools))

workflow.add_edge(START, "agent")

workflow.add_conditional_edges(
    "agent",
    tools_condition
)

workflow.add_edge("tools", "agent")

app = workflow.compile()
