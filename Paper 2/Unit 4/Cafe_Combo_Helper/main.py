from cafe_assistant import chat

print("Welcome to Cafe Combo Helper!")

while True:
    message = input("\nYou: ")

    if message.lower() == "exit":
        break

    response = chat.send_message(message)
    print("\nCafe Assistant:", response.text)