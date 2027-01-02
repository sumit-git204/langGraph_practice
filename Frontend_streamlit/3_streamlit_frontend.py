import streamlit as st
from backend_chatbot_langgraph import chatBot
from langchain_core.messages import HumanMessage
import uuid


# ************************UTILITY FUNCTIONS ***********************

# generating random thread_Id
def generate_thread_id ():
    thread_id = uuid.uuid4()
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
    st.session_state['chat_threads'] = []


# insuring the initial thread that opens on refreshing page also gets registered in chat_threads/sidebar
#add_thread(st.session_state['thread_id'])

# **************************** SIDEBAR UI ************************

st.sidebar.title("LangGraph ChatBot")

if st.sidebar.button('NEW CHAT'):
    reset_chat()

st.sidebar.header('My Conversations')


for thread_id in st.session_state['chat_threads'][::-1]:
    if st.sidebar.button(str(thread_id)):
        st.session_state['thread_id'] = thread_id
        
        old_chat_messages = load_messages_from_thread_id(thread_id)
        # this old_chat_message is a dict which is not similar to the dict strcture of our message_history
        # so formating
        
        temp_messages = []

        for msg in old_chat_messages:
            if isinstance(msg,HumanMessage):
                role = 'user'
            else:
                role = 'assistant'

            temp_messages.append({'role' : role , 'content' : msg.content})

        st.session_state['message_history'] = temp_messages



# ***************************** MAIN UI **********************

#load the convo history
for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])


user_input = st.chat_input("type_here")

if user_input:

    is_new_thread = not any(
        t == st.session_state['thread_id'] for t in st.session_state['chat_threads']
    )
    # Register this thread in the sidebar only once a real message is sent
    add_thread(st.session_state['thread_id'])


    
    #first add message to message_history
    st.session_state['message_history'].append({'role' : 'user' , 'content' : user_input})
    with st.chat_message('user'):
        st.text(user_input)


#using STEAMING 
    CONFIG = {'configurable' : {'thread_id' : st.session_state['thread_id']}}

    with st.chat_message('assistent'):
        ai_message = st.write_stream(
            message_chunk.content for message_chunk , metadata in chatBot.stream(
                {'messages' : [('human' , user_input)]},
                config=CONFIG,
                stream_mode='messages'
            )
        )

    st.session_state['message_history'].append({'role':'assistent' , 'content' : ai_message})


    # to show the thread in sidebar after first user input
    if is_new_thread:
        st.rerun()