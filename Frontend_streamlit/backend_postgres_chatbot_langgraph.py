

from langgraph.graph import StateGraph , START , END
from typing import TypedDict , Annotated, Literal
from langchain_core.messages import BaseMessage,HumanMessage,AIMessage
from langchain_openai import ChatOpenAI

from langgraph.checkpoint.postgres import PostgresSaver
from psycopg_pool import ConnectionPool

import os
from dotenv import load_dotenv
load_dotenv(override=True)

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


#postgresql connection
pool = ConnectionPool(conninfo=os.environ["DATABASE_URL"], kwargs={"autocommit": True})
checkpointer = PostgresSaver(pool)
checkpointer.setup()  # creates LangGraph tables on first run

def init_thread_metadata_table():
    with pool.connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_threads (
                thread_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                updated_at TIMESTAMPTZ DEFAULT NOW()
            );
            """
        )

init_thread_metadata_table()

# graph 
graph = StateGraph(ChatState)

#   adding node
graph.add_node("chat_node", chat_node)

#  add edges
graph.add_edge(START,"chat_node")
graph.add_edge("chat_node",END)

# compile
chatBot = graph.compile(checkpointer = checkpointer)


# initial title with first user query in sidebar
def make_fallback_title(text: str, max_len: int = 42) -> str:
    clean = " ".join(text.strip().split())
    return clean if len(clean) <= max_len else clean[:max_len].rstrip() + "…"


def upsert_thread_title(thread_id: str, title: str, *, only_if_missing: bool = False):
    thread_id = str(thread_id)
    with pool.connection() as conn:
        if only_if_missing:
            conn.execute(
                """
                INSERT INTO chat_threads (thread_id, title)
                VALUES (%s, %s)
                ON CONFLICT (thread_id) DO UPDATE
                SET updated_at = NOW();
                """,
                (thread_id, title),
            )
        else:
            conn.execute(
                """
                INSERT INTO chat_threads (thread_id, title)
                VALUES (%s, %s)
                ON CONFLICT (thread_id) DO UPDATE
                SET title = EXCLUDED.title, updated_at = NOW();
                """,
                (thread_id, title),
            )



# updating the sidebar title from first user message to summary
def generate_summary_title(user_msg: str, assistant_msg: str) -> str:
    prompt = (
        "Create a concise 3 to 6 word sidebar title for this chat. "
        "No quotes, no trailing punctuation, no filler.\n\n"
        f"User: {user_msg[:400]}\n"
        f"Assistant: {assistant_msg[:400]}"
    )
    resp = model.invoke(prompt)
    title = (resp.content or "").strip().strip('"').strip("'")
    return title or make_fallback_title(user_msg)


#retrieving the thread list from postgres database
def retrieve_all_threads() -> list[tuple[str, str]]:
    """Returns [(thread_id, title), ...] ordered newest-first."""
    with pool.connection() as conn:
        rows = conn.execute(
            """
            SELECT thread_id, title
            FROM chat_threads
            ORDER BY updated_at DESC;
            """
        ).fetchall()

    results = [(r[0], r[1]) for r in rows]

    return results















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