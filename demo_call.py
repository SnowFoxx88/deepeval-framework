from create_chat_model import chat_model

chat = chat_model(model="deepseek-v4.1-flash", temperature=0)

response = chat.invoke("Was ist die Haupstadt von Österreich. Nenne 1 Wort.")
print("Answer :", response.content)
