import streamlit as st
import requests

API = "http://localhost:8000"

st.set_page_config(page_title="Task Manager", layout="wide")

# --- Session State Initialization ---
if "token" not in st.session_state:
    st.session_state["token"] = None
    st.session_state["username"] = None

# --- Helper Functions ---
def api_get(endpoint, token):
    try:
        response = requests.get(f"{API}{endpoint}", headers={"Authorization": f"Bearer {token}"})
        if response.status_code == 401:
            return "unauthorized"
        return response.json() if response.ok else None
    except requests.exceptions.ConnectionError:
        return "connection_error"
    
def api_post(endpoint, token, data=None):
    try:
        response = requests.post(f"{API}{endpoint}", json=data, headers={"Authorization": f"Bearer {token}"})
        return response.ok
    except requests.exceptions.ConnectionError:
        return False
    
def api_patch(endpoint, token):
    try:
        response = requests.patch(f"{API}{endpoint}", headers={"Authorization": f"Bearer {token}"})
        return response.ok
    except requests.exceptions.ConnectionError:
        return False
    
# --- Login Window ---
if st.session_state["token"] is None:
    st.title("🔐Login")
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")
        if submitted:
            try:
                response = requests.post(f"{API}/auth/token", data={"username": username, "password": password})
                if response.status_code == 200:
                    st.session_state["token"] = response.json()["access_token"]
                    st.session_state["username"] = username
                    st.rerun()
                else:
                    st.error("Invalid Login Credentials")
            except requests.exceptions.ConnectionError:
                st.error("Can't connect to API.")
    st.stop()

# --- Logout Button ---
with st.popover(f"👤 {st.session_state['username']}"):
    if st.button("Logout"):
        st.session_state["token"] = None
        st.session_state["username"] = None
        st.rerun()


# --- Loading Data ---
token = st.session_state["token"]
stats = api_get("/stats", token)
tasks = api_get("/tasks", token)



# --- Error Handling ---
if tasks == "connection_error" or stats == "connection_error":
    st.error("❌Can't connect to API.")
    st.stop()
if tasks == "unauthorized" or stats == "unauthorized":
    st.error("❌Unauthorized access. Please login again.")
    st.session_state["token"] = None
    st.session_state["username"] = None
    st.rerun()


# --- Main Application ---
st.title("📝 Task Manager")

# --- Task Metrics ---
col1, col2, col3 = st.columns(3)
col1.metric("Total", stats.get("total", 0))
col2.metric("Done", stats.get("done", 0))
col3.metric("Pending", stats.get("pending", 0))

# --- Task List ---
st.subheader("Task List")
if tasks:
    for task in tasks:
        col_task, col_button = st.columns([4, 1])
        with col_task:
            status = "✅" if task["done"] else "❌"
            st.write(f"{status} {task['title']}")
        with col_button:
            label = "Undo" if task["done"] else "Complete"
            if st.button(label, key=f"toggle_{task['id']}"):
                api_patch(f"/tasks/{task['id']}", token)
                st.rerun()

st.divider()

# Add task form
with st.form("add_task", clear_on_submit=True):
    new_ttl = st.text_input("New Task Title")
    if st.form_submit_button("➕ New Task")and new_ttl.strip():
            api_post("/tasks", token, {"title": new_ttl.strip()})
            st.rerun()