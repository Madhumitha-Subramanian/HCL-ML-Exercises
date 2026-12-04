
from dotenv import load_dotenv
from google import genai
from google.genai import types
from cafe_menu import SNACKS, DRINKS

load_dotenv()

client = genai.Client()
MODEL = "gemini-3.5-flash-lite"


def menu_advisor(category: str, budget: int, preference: str):
    print("Menu Advisor activated")

    menu = SNACKS if category == "snacks" else DRINKS

    return {
        name: item["price"]
        for name, item in menu.items()
        if item["price"] <= budget
        and (preference == "any" or item["type"] == preference)
    }


def combo_builder(snack: str, drink: str):
    print("Combo Builder activated")

    snack_price = SNACKS[snack]["price"]
    drink_price = DRINKS[drink]["price"]

    return {
        "snack": snack,
        "drink": drink,
        "total": snack_price + drink_price
    }


def bill_checker(total: int, budget: int):
    print("Bill Checker activated")

    if total <= budget:
        return f"Within budget. Balance: Rs.{budget - total}"
    else:
        return f"Over budget by Rs.{total - budget}"


def alternative_drink(budget: int, avoid: str):
    print("Alternative Drink activated")

    return {
        name: item["price"]
        for name, item in DRINKS.items()
        if item["price"] <= budget and name.lower() != avoid.lower()
    }



chat = client.chats.create(
    model=MODEL,
    config=types.GenerateContentConfig(
        tools=[
            menu_advisor,
            combo_builder,
            bill_checker,
            alternative_drink
        ],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(
            maximum_remote_calls=15
        ),
        system_instruction="""
        You are a Cafe Recommendation Manager.

        For a new request:
        1. Call menu_advisor once for snacks.
        2. Call menu_advisor once for drinks.
        3. Select suitable items within the budget.
        4. Call combo_builder once.
        5. Call bill_checker once.
        6. Give the final recommendation in text.

        Do not repeat tool calls unnecessarily.

        If the user dislikes an item, use alternative_drink
        to find another option and update the combo.
        """
    )
)
