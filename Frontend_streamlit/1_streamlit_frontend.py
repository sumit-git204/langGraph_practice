import streamlit as st
from backend_chatbot_langgraph import chatBot
from langchain_core.messages import HumanMessage

if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

#load the convo history
for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])


user_input = st.chat_input("type_here")

if user_input:

    st.session_state['message_history'].append({'role' : 'user' , 'content' : user_input})
    with st.chat_message('user'):
        st.text(user_input)


    CONFIG = {'configurable' : {'thread_id' : 'T1'}}

    response = chatBot.invoke({"messages" : [("human" ,user_input)]} , config=CONFIG)

    ai_message = response['messages'][-1].content
    
    st.session_state['message_history'].append({'role':'assistent' , 'content' : ai_message})
    with st.chat_message('assistent'):
        st.text(ai_message)