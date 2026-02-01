from datetime import datetime
import streamlit as st
import time
from google import genai
import json
import streamlit as st
import pandas as pd
import plotly.express as px
import sqlite3
import json
import matplotlib.pyplot as plt
import plotly.graph_objects as go

from sidebar import sidebar
from argo_search import search

client = genai.Client()  
def run_local_code(code):
    with st.container() as ai_container:
        local_vars = {
            "st": ai_container,  # all st commands inside container
            "pd": pd,
            "px": px,
            "sqlite3": sqlite3
        }
        try:
            exec(code, {}, local_vars)
        except Exception as e:
            st.error(f"Error executing AI-generated code: {e}")

def get_gemini_response(prompt: str):
    # Step 1: run search
    search_results = search(prompt)

    # Step 3: build actual prompt for Gemini
    actual_prompt = f"""
    You are ARGO Chatbot. Users ask natural language questions about ARGO floats and oceanographic data.

    Instructions:
    1. Respond ONLY in valid JSON with exactly these keys:
        - "user_message": A concise, professional, human-like summary with only essential information.
        - "date": The date the user is referring to. Use ISO format YYYY-MM-DD. If unclear, return null.
        - "parameter": The parameter the user wants ("temperature", "salinity", "oxygen", etc.). 
        If the user wants "all parameters" or doesn't specify, set "temperature" as the default.
        - "plot_code": OPTIONAL. Python code to generate an additional plot illustrating the data discussed. 
        Only include this if it adds value beyond the main temperature, salinity, or geospatial plots.
        Code should be minimal and self-contained, using the following pre-imported objects: 
        `plt` (matplotlib.pyplot), `px` (plotly.express), `go` (plotly.graph_objects), `st` (Streamlit). 
        Do NOT include any import statements. Do NOT write to files or use system commands. 
        Code should produce a figure assigned to `fig` (`fig = ...`) which can be rendered via `st.plotly_chart(fig)` 
        or `st.pyplot(fig)`.

    2. Style:
        - "user_message" should read like an oceanography expert explaining to a colleague.
        - Avoid rigid templates, keep sentence structures natural.

    3. Data handling:
        - Summarize retrieved context into trends, averages, ranges, anomalies, or comparisons.
        - If no relevant data exists, set "user_message" to a natural explanation, 
        and "date", "parameter", and "plot_code" to null.

    4. User guidance:
        - Subtly remind users about available sidebar tools (geospatial maps, temperature/salinity plots, 
        parameter & date selection).

    5. Constraints for plots:
        - Do NOT attempt to recreate the main temperature, salinity, or geospatial plots — only produce additional insights or comparisons.
        - Code should be ready to execute in Streamlit using the provided plotting objects.

    Retrieved context:
    {search_results}

    User query:
    {prompt}
    """
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=actual_prompt
        )
        # Clean Gemini output
        clean_text = response.text.strip().lstrip("```json").rstrip("```").strip()
        data = json.loads(clean_text)
        print(data)

        """
            # handle date
            date_val = data.get("date")
            if date_val and date_val.lower() != "null":
                try:
                    st.session_state.update({"selected_day": datetime.fromisoformat(data["date"]).date()})
                    st.rerun() 
                except ValueError:
                    pass

            # handle parameter
            param_val = data.get("parameter")
            if param_val and param_val.lower() != "null":
                st.session_state.parameter = param_val
            else:
                # fallback to previous parameter or default
                st.session_state.parameter = st.session_state.get("parameter", "temperature")
        """
        
        # handle plot code
        plot_code = data.get("plot_code")
        # run_plot_code_safe(plot_code)
 
        # return the user message
        return data["user_message"]

    except Exception as e:
        return f"Error: {e}"

def float_chat():
    st.subheader("Chat")

    # Sidebar clear chat button
    with st.sidebar:
        if st.button("🗑️ Clear Chat"):
            st.session_state.messages = []

    # Initialize session state
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Hi! 👋 I can help you explore float data, temperature profiles, salinity, and more. Ask me anything!"}
        ]

    # Inject CSS for chat layout
    st.markdown("""
        <style>
        .chat-container {
            height: 60vh;
            overflow-y:auto;
            padding: 10px;
            border: 1px solid #ccc;
            border-radius: 10px;
            background-color: #f9f9f9;
        }
        .assistant-bubble {
            text-align: left;
            margin: 5px 0;
        }
        .assistant-bubble span {
            background-color: #e0e0e0;
            padding: 8px 12px;
            border-radius: 10px;
            display: inline-block;
            max-width: 70%;
        }
        .user-bubble {
            text-align: right;
            margin: 5px 0;
        }
        .user-bubble span {
            background-color: #0084ff;
            color: white;
            padding: 8px 12px;
            border-radius: 10px;
            display: inline-block;
            max-width: 70%;
        }
        </style>
    """, unsafe_allow_html=True)

    chat_placeholder = st.empty()

    def render_chat():
        chat_html = '<div class="chat-container">'
        for m in st.session_state.messages:
            if m["role"] == "assistant":
                chat_html += f'<div class="assistant-bubble"><span> {m["content"]}</span></div>'
            else:
                chat_html += f'<div class="user-bubble"><span> {m["content"]}</span></div>'
        chat_html += '</div>'
        chat_placeholder.markdown(chat_html, unsafe_allow_html=True)

    render_chat()

    # Chat input
    prompt = st.chat_input("Ask me something about the floats:")
    if prompt:
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        render_chat()

        # Add temporary "typing" message
        st.session_state.messages.append({"role": "assistant", "content": "Thinking..."})
        render_chat()

        # Simulate typing delay
        time.sleep(1.5)

        # Replace the last message with actual response
        response = f"You asked: {prompt}\nFun fact: Some floats can dive down 2000 meters!"
        response = get_gemini_response(prompt)
        st.session_state.messages[-1] = {"role": "assistant", "content": response}
        render_chat()

def run_plot_code_safe(plot_code: str):
    if not plot_code or plot_code.lower() == "null":
        return

    # Pre-provide plotting libraries
    safe_locals = {
        "st": st,
        "plt": plt,
        "go": go,
        "px": px,
    }

    try:
        # Execute code safely without imports
        exec(plot_code, {"__builtins__": {}}, safe_locals)

        # Check for a generated figure
        fig = safe_locals.get("fig")
        if fig:
            # Plotly figure
            if isinstance(fig, go.Figure):
                st.plotly_chart(fig, use_container_width=True)
            # Matplotlib figure
            elif isinstance(fig, plt.Figure):
                st.pyplot(fig)
            else:
                st.write("Generated figure is not a recognized plot type.")
    except Exception as e:
        st.error(f"Error running generated plot code: {e}")
