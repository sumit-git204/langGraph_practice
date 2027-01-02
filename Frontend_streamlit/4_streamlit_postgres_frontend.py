import streamlit as st
from backend_postgres_chatbot_langgraph import ( chatBot , retrieve_all_threads , make_fallback_title , generate_summary_title , upsert_thread_title)
from langchain_core.messages import HumanMessage
import uuid


# ************************UTILITY FUNCTIONS ***********************

# generating random thread_Id
def generate_thread_id ():
    thread_id =str(uuid.uuid4())
    return thread_id



# function to call new chat
#  by empting the message_history
#  by generating new thread_id
#  save that in a session
def reset_chat():
    thread_id = generate_thread_id()
    st.session_state['thread_id'] = thread_id
    #add_thread(st.session_state['thread_id']) 
    st.session_state['message_history'] = []


# fuction to store the thread_id in a list
def add_thread(thread_id):
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)




# function to extract the messages from the click on thread in sidebar 
def load_messages_from_thread_id (thread_id):
    state = chatBot.get_state(config = {'configurable' : {'thread_id' : thread_id}})
    return state.values.get('messages' , [])




# ************************ SESSION SETUP ********************
if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()

if 'chat_threads' not in st.session_state:
    st.session_state['chat_threads'] = retrieve_all_threads()


# insuring the initial thread that opens on refreshing page also gets registered in chat_threads/sidebar
#add_thread(st.session_state['thread_id'])

# **************************** SIDEBAR UI ************************

st.sidebar.title("LangGraph ChatBot")

if st.sidebar.button('NEW CHAT'):
    reset_chat()
    st.rerun()

st.sidebar.header('My Conversations')


for thread_id, title in st.session_state["chat_threads"]:
    label = title or f"Chat {thread_id[:8]}"
    if st.sidebar.button(label, key=f"thread_{thread_id}", use_container_width=True):
        st.session_state["thread_id"] = thread_id
        old_chat_messages = load_messages_from_thread_id(thread_id)
        temp_messages = []

        for msg in old_chat_messages:
            if isinstance(msg,HumanMessage):
                role = 'user'
            else:
                role = 'assistant'

            temp_messages.append({'role' : role , 'content' : msg.content})

        st.session_state['message_history'] = temp_messages
        st.rerun()



# ***************************** MAIN UI **********************

#load the convo history
for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])


user_input = st.chat_input("Type Here ...")

if user_input:

    tid = st.session_state["thread_id"]
    existing_ids = {t_id for t_id, _ in st.session_state["chat_threads"]}
    is_new_thread = tid not in existing_ids
    # Register this thread in the sidebar only once a real message is sent
    #add_thread(st.session_state['thread_id'])


    # Instant placeholder from the first query (zero latency)
    fallback_title = make_fallback_title(user_input)
    upsert_thread_title(tid, fallback_title, only_if_missing=True)

    
    #first add message to message_history
    st.session_state['message_history'].append({'role' : 'user' , 'content' : user_input})
    with st.chat_message('user'):
        st.text(user_input)


#using STEAMING 
    CONFIG = {'configurable' : {'thread_id' : st.session_state['thread_id']}}

    with st.chat_message('assistant'):
        ai_message = st.write_stream(
            message_chunk.content for message_chunk , metadata in chatBot.stream(
                {'messages' : [('human' , user_input)]},
                config=CONFIG,
                stream_mode='messages'
            )
        )

    st.session_state['message_history'].append({'role':'assistant' , 'content' : ai_message})


    # Upgrade the sidebar title after the first turn finishes
    if is_new_thread:
        summary_title = generate_summary_title(user_input, str(ai_message))
        upsert_thread_title(tid, summary_title, only_if_missing=False)
        st.session_state["chat_threads"] = retrieve_all_threads()
        st.rerun()