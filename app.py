import streamlit as st
import pandas as pd
import datetime
import os
import plotly.express as px

# --- APP CONFIGURATION ---
st.set_page_config(page_title="PF Smart Tracker", page_icon="💪")

# --- DATA STORAGE FILES ---
WEIGHT_LOG_FILE = "weight_log.csv"
EXERCISE_PROG_FILE = "exercise_progress.csv"

# --- HELPER FUNCTIONS ---
def load_data(file, default_cols):
    if os.path.exists(file):
        return pd.read_csv(file)
    return pd.DataFrame(columns=default_cols)

def save_data(df, file):
    df.to_csv(file, index=False)

def get_current_exercise_weight(exercise_name, df_prog):
    if not df_prog.empty and exercise_name in df_prog["Exercise"].values:
        return float(df_prog.loc[df_prog["Exercise"] == exercise_name, "Weight"].values[0])
    return 0.0

# --- WORKOUT STRUCTURE ---
workouts = {
    "Strength Day (Days 1, 3, 5)": [
        {"target": "Legs", "name": "Goblet Squat", "increment": 5},
        {"target": "Back", "name": "Seated Cable Row", "increment": 5},
        {"target": "Chest", "name": "Dumbbell Chest Press", "increment": 5},
        {"target": "Hinge", "name": "Dumbbell RDL", "increment": 5},
        {"target": "Shoulders", "name": "DB Overhead Press", "increment": 2.5}, 
        {"target": "Core", "name": "Plank (Weighted)", "increment": 2.5},
    ],
    "Cardio & Tone (Days 2, 4)": [
        {"target": "Cardio", "name": "Incline Walk", "increment": 0},
        {"target": "Core", "name": "Bird-Dogs", "increment": 0},
    ]
}

# --- SIDEBAR: STARTING WEIGHTS ---
st.sidebar.header("⚙️ Settings")
st.sidebar.write("Current Weights in Database:")

df_prog = load_data(EXERCISE_PROG_FILE, ["Exercise", "Weight"])

# Initialize file if empty
if df_prog.empty:
    initial_data = []
    for day, exercises in workouts.items():
        for ex in exercises:
            initial_data.append({"Exercise": ex["name"], "Weight": 10.0}) 
    df_prog = pd.DataFrame(initial_data)
    save_data(df_prog, EXERCISE_PROG_FILE)

# Allow manual override in sidebar
with st.sidebar.expander("Edit Weights Manually"):
    with st.form("settings_form"):
        updated_weights = {}
        for index, row in df_prog.iterrows():
            val = st.number_input(f"{row['Exercise']} (lbs)", value=float(row['Weight']), step=2.5)
            updated_weights[row['Exercise']] = val
        
        if st.form_submit_button("Update All"):
            for ex, w in updated_weights.items():
                df_prog.loc[df_prog["Exercise"] == ex, "Weight"] = w
            save_data(df_prog, EXERCISE_PROG_FILE)
            st.success("Weights updated!")
            st.rerun()

# --- MAIN APP ---
st.title("📈 Smart Progression Tracker")

tab1, tab2 = st.tabs(["Daily Workout", "Body Weight Log"])

# === TAB 1: WORKOUT ===
with tab1:
    day_selection = st.selectbox("Select Day", ["Day 1 (Strength)", "Day 2 (Cardio)", "Day 3 (Strength)", "Day 4 (Cardio)", "Day 5 (Strength)"])
    
    if "Strength" in day_selection:
        active_routine = workouts["Strength Day (Days 1, 3, 5)"]
        is_strength_day = True
    else:
        active_routine = workouts["Cardio & Tone (Days 2, 4)"]
        is_strength_day = False

    st.markdown("---")
    
    # Dictionary to capture the state of each exercise
    session_results = {}

    st.write(f"### Routine for {day_selection}")
    if is_strength_day:
        st.info("🎯 **Goal:** 12 reps. If it was easy, select **'Increase'**. If it was hard, select **'Stay'**.")

    # Display Exercise List
    for ex in active_routine:
        current_w = get_current_exercise_weight(ex["name"], df_prog)
        
        # Visual container for each exercise
        with st.container():
            col1, col2 = st.columns([2, 3])
            
            with col1:
                st.markdown(f"**{ex['target']}**")
                st.markdown(f"### {current_w} lbs")
                st.caption(ex['name'])
            
            with col2:
                # The 3-Way Selector
                # If increment is 0 (Cardio), we only give a "Done" option to keep it simple
                if ex['increment'] > 0:
                    options = ["Todo", "Done (Stay)", f"Done (+{ex['increment']})"]
                    choice = st.radio(
                        "Status", 
                        options, 
                        key=f"{day_selection}_{ex['name']}", 
                        label_visibility="collapsed"
                    )
                else:
                    # Logic for non-weighted items (Cardio)
                    options = ["Todo", "Done"]
                    choice = st.radio(
                        "Status", 
                        options, 
                        key=f"{day_selection}_{ex['name']}", 
                        label_visibility="collapsed"
                    )
                
                session_results[ex['name']] = choice
        
        st.divider()

    # PROGRESSION LOGIC
    if is_strength_day:
        if st.button("💾 Finish & Save Progress"):
            changes_log = []
            
            for ex in active_routine:
                status = session_results.get(ex['name'])
                
                # Logic: Only update file if user selected the "Increase" option
                if status and "+" in status: # Checks for "Done (+5)" string
                    current_val = df_prog.loc[df_prog["Exercise"] == ex["name"], "Weight"].values[0]
                    new_val = current_val + ex["increment"]
                    df_prog.loc[df_prog["Exercise"] == ex["name"], "Weight"] = new_val
                    changes_log.append(f"{ex['name']} ⬆️ {new_val} lbs")
                
                elif status and "Stay" in status:
                     # We don't change the number, but we acknowledge they did it
                     changes_log.append(f"{ex['name']} (Maintained)")

            if changes_log:
                save_data(df_prog, EXERCISE_PROG_FILE)
                st.balloons()
                st.success("Workout Saved! Here is what happened:")
                for log in changes_log:
                    st.write(f"- {log}")
                st.info("Reload the page to see your new starting weights.")
            else:
                st.warning("No exercises marked as 'Done' yet!")

# === TAB 2: BODY WEIGHT LOG ===
with tab2:
    st.header("Body Weight Tracker")
    
    with st.form("weight_form"):
        c1, c2 = st.columns(2)
        d_input = c1.date_input("Date", datetime.date.today())
        w_input = c2.number_input("Weight (lbs)", step=0.1, format="%.1f")
        
        if st.form_submit_button("Log Body Weight"):
            df_w = load_data(WEIGHT_LOG_FILE, ["Date", "Weight"])
            new_entry = pd.DataFrame({"Date": [d_input], "Weight": [w_input]})
            df_w = pd.concat([df_w, new_entry], ignore_index=True)
            df_w["Date"] = pd.to_datetime(df_w["Date"])
            df_w = df_w.sort_values(by="Date")
            save_data(df_w, WEIGHT_LOG_FILE)
            st.success("Logged!")
            st.rerun()

    df_w = load_data(WEIGHT_LOG_FILE, ["Date", "Weight"])
    if not df_w.empty:
        fig = px.line(df_w, x="Date", y="Weight", title="Body Weight Trend", markers=True)
        st.plotly_chart(fig)
