
from agent import app

print("Welcome to Cafe Combo Helper!")

while True:

    message = input("\nYou: ")

    if message.lower().strip() == "exit":
        print("Thank you for visiting Cafe Combo Helper!")
        break

    response = app.invoke(
        {
            "messages": [
                {"role": "user", "content": message}
            ]
        },
        config={"recursion_limit": 15}
    )

    final_message = response["messages"][-1]
    content = final_message.content

    if isinstance(content, list):
        content = "\n".join(
            block["text"]
            for block in content
            if isinstance(block, dict)
            and block.get("type") == "text"
        )

    print("\nCafe Assistant:", content)
