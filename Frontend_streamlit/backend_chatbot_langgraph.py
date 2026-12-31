

from langgraph.graph import StateGraph , START , END
from typing import TypedDict , Annotated, Literal
from langchain_core.messages import BaseMessage,HumanMessage,AIMessage
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
load_dotenv(override=True)


from langgraph.checkpoint.memory import MemorySaver

# add_messages is the reducer built in in langgraph used for adding messages
from langgraph.graph import add_messages

class ChatState(TypedDict):

    messages : Annotated[list[BaseMessage] , add_messages]

model = ChatOpenAI(model_name= "gpt-6-luna")

def chat_node(state : ChatState):

    #take user query fro the state
    messages = state["messages"]

    #llm response
    response = model.invoke(messages)

    return {
        "messages" : [response]
    }


checkpointer = MemorySaver()

graph = StateGraph(ChatState)


graph.add_node("chat_node", chat_node)

graph.add_edge(START,"chat_node")
graph.add_edge("chat_node",END)

chatBot = graph.compile(checkpointer = checkpointer)


# thread_id = '1'
# while True:
#     input_message = input("type here :")
#     print("User : ",input_message)

#     if input_message.strip().lower() in ["bye" , "exit" ,"quit"]:
#         break

#     config = {'configurable' : {'thread_id' : thread_id}}
    
#     response = chatBot.invoke({"messages" : [("human" ,input_message)]} , config=config)

#     print ("AI : ",response['messages'][-1].content)











# using stream for user interaction experience 

# for message_chunk, metadata in chatBot.stream(
#     {"messages": [("human", "what is the recipe to make a chocolate cake")]},
#     config={"configurable": {"thread_id": "t2"}},
#     stream_mode="messages",
# ):
#     if message_chunk.content:
#         print(message_chunk.content, end=" ", flush=True)