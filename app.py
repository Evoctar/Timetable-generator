import streamlit as st
import pandas as pd
import sys
import os
import io
import contextlib
import time

# Add current directory to path
sys.path.append(os.getcwd())

from data_loader import DataLoader
from csp_model import CSPTimetable
from main import find_schedulable_courses

st.set_page_config(
    page_title="CSP Timetable Generator",
    page_icon="📅",
    layout="wide"
)

# Custom CSS for "Space Dark Mode" aesthetics
st.markdown("""
<style>
    /* Import Google Font */
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700&family=Inter:wght@300;400;600&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        color: #e0e0e0;
    }
    
    h1, h2, h3 {
        font-family: 'Orbitron', sans-serif;
        color: #00d2ff !important;
        text-shadow: 0 0 10px rgba(0, 210, 255, 0.5);
    }
    
    /* SPACE BACKGROUND - FASTER */
    .stApp {
        background-color: #0b0d17;
        background-image: 
            radial-gradient(white, rgba(255,255,255,.2) 2px, transparent 3px),
            radial-gradient(white, rgba(255,255,255,.15) 1px, transparent 2px),
            radial-gradient(white, rgba(255,255,255,.1) 2px, transparent 3px);
        background-size: 550px 550px, 350px 350px, 250px 250px;
        background-position: 0 0, 40px 60px, 130px 270px;
        animation: starsMove 40s linear infinite;
    }

    @keyframes starsMove {
        from { background-position: 0 0, 40px 60px, 130px 270px; }
        to { background-position: 550px 550px, 390px 410px, 380px 520px; }
    }

    /* Glassmorphism Containers */
    div[data-testid="stMetric"], div[data-testid="stExpander"], .stDataFrame {
        background-color: rgba(25, 30, 50, 0.7) !important;
        border: 1px solid rgba(0, 210, 255, 0.2);
        backdrop-filter: blur(10px);
        border-radius: 12px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    
    /* Metrics specific */
    div[data-testid="stMetric"] label {
        color: #00d2ff !important;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #ffffff !important;
        text-shadow: 0 0 10px rgba(255,255,255,0.5);
    }

    /* Tabs */
    .stTabs [data-baseweb="tab"] {
        color: #8899ac;
    }
    .stTabs [aria-selected="true"] {
        background-color: rgba(0, 210, 255, 0.1);
        color: #00d2ff;
        border-bottom: 2px solid #00d2ff;
    }

    /* Buttons */
    .stButton>button {
        background: linear-gradient(90deg, #00d2ff, #3a7bd5);
        color: white;
        border: none;
        border-radius: 8px;
        font-family: 'Orbitron', sans-serif;
        text-transform: uppercase;
        letter-spacing: 1px;
        box-shadow: 0 0 15px rgba(0, 210, 255, 0.4);
    }
    .stButton>button:hover {
        box-shadow: 0 0 25px rgba(0, 210, 255, 0.7);
        transform: scale(1.02);
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #05060a;
        border-right: 1px solid #1f2937;
    }
    
    /* Success/Info Alerts */
    .stAlert {
        background-color: rgba(0, 210, 255, 0.1);
        border: 1px solid #00d2ff;
        color: white;
    }

    /* --- GRAPHICAL TIMETABLE STYLES --- */
    .timetable-container {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 15px;
        margin-top: 20px;
        overflow-x: auto;
    }
    .day-column {
        background: rgba(255, 255, 255, 0.03);
        border-radius: 10px;
        border: 1px solid rgba(255,255,255,0.05);
        min-width: 200px;
    }
    .day-header {
        background: rgba(0, 210, 255, 0.1);
        color: #00d2ff;
        padding: 10px;
        text-align: center;
        font-family: 'Orbitron', sans-serif;
        font-weight: bold;
        border-top-left-radius: 10px;
        border-top-right-radius: 10px;
        border-bottom: 1px solid rgba(0, 210, 255, 0.2);
    }
    .slot-block {
        padding: 10px;
        border-bottom: 1px solid rgba(255,255,255,0.05);
    }
    .slot-time {
        font-size: 0.75rem;
        color: #8899ac;
        margin-bottom: 5px;
        display: block;
    }
    .course-card {
        background: linear-gradient(135deg, rgba(58, 123, 213, 0.2), rgba(0, 210, 255, 0.1));
        border-left: 3px solid #00d2ff;
        padding: 8px;
        border-radius: 6px;
        margin-bottom: 8px;
        transition: transform 0.2s;
    }
    .course-card:hover {
        transform: scale(1.02);
        background: linear-gradient(135deg, rgba(58, 123, 213, 0.4), rgba(0, 210, 255, 0.2));
    }
    .course-id {
        font-weight: bold;
        color: #fff;
        font-size: 0.9rem;
    }
    .course-detail {
        font-size: 0.8rem;
        color: #ccc;
    }
    .empty-slot {
        padding: 20px;
        font-style: italic;
        color: #444;
        text-align: center;
        font-size: 0.8rem;
    }
</style>
""", unsafe_allow_html=True)

def render_graphical_schedule(df_filter):
    """Generates a Kanban/Calendar style HTML grid for the schedule."""
    days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday']
    # Strict slots as per requirement
    slots = [
        "9:00 AM - 10:30 AM",
        "10:45 AM - 12:15 PM",
        "12:30 PM - 2:00 PM",
        "2:15 PM - 3:45 PM"
    ]
    
    html = '<div class="timetable-container">'
    
    for day in days:
        html += f'<div class="day-column"><div class="day-header">{day.upper()}</div>'
        
        # Filter dataframe for this day once
        day_df = df_filter[df_filter['Day'] == day]
        
        for slot in slots:
            html += f'<div class="slot-block">'
            html += f'<span class="slot-time">{slot}</span>'
            
            # Find classes in this slot
            idx_matches = day_df[day_df['Time'] == slot]
            
            if not idx_matches.empty:
                for _, row in idx_matches.iterrows():
                    course = row['Course ID']
                    room = row['Room']
                    instr = row['Instructor']
                    level = str(row.get('Level', '?'))
                    
                    html += f"""
                    <div class="course-card">
                        <div class="course-id">{course} <span style="opacity:0.6; font-size:0.7em">(L{level})</span></div>
                        <div class="course-detail">📍 {room}</div>
                        <div class="course-detail">👨‍🏫 {instr}</div>
                    </div>
                    """
            else:
                html += '<div class="empty-slot">--</div>'
                
            html += '</div>' # End slot-block
            
        html += '</div>' # End day-column
        
    html += '</div>' # End container
    return html

@st.cache_resource
def get_loader():
    """Load data once and cache it, with auto-patching for missing instructors"""
    loader = DataLoader()
    loader.load_all_data(
        'Courses.csv', 
        'Instructor.csv', 
        'Rooms.csv', 
        'TimeSlots.csv',
        levels_path='courses_colored_columns.csv'
    )
    
    # --- Auto-Assign Random Instructors ---
    import random
    all_instructors = loader.get_instructors()
    all_courses = loader.get_courses()
    patched_count = 0
    
    for course in all_courses:
        qualified = [instr for instr in all_instructors if course.course_id in instr.qualified_courses]
        if not qualified:
            if all_instructors:
                candidates = random.sample(all_instructors, min(len(all_instructors), 3))
                for instr in candidates:
                    instr.qualified_courses.append(course.course_id)
                patched_count += 1
                
    return loader, patched_count

def main():
    # Style is injected above
    st.title("🚀 TIMETABLE GEN")
    st.caption("Wild | csp solver")

    # Sidebar Config
    with st.sidebar:
        st.header("⚙️ SYSTEM CONFIG")
        
        loader, patched_count = get_loader()
        
        # Schedulable Logic
        schedulable = find_schedulable_courses(loader, max_courses=999)
        max_c = len(schedulable)
        
        st.subheader(" Solver Settings")
        num_courses = st.slider(
            "Courses to Schedule", 
            min_value=1, 
            max_value=max_c, 
            value=max_c,
            help="Select how many courses to include in the generation run."
        )
        
        timeout = st.number_input(
            "Time Limit (sec)",
            min_value=10,
            max_value=600,
            value=60,
            step=10
        )
        
        st.markdown("---")
        if patched_count > 0:
            st.warning(f"⚠️ **Auto-Patched:** {patched_count} orphan courses assigned random instructors.")
        else:
            st.success("✅ Data Integrity: Good")
            
        st.info("Ready to optimize schedule.")

    # --- Top Metrics Row ---
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Courses Loaded", len(loader.get_courses()), f"{len(schedulable)} Active")
    m2.metric("Instructors", len(loader.get_instructors()))
    m3.metric("Rooms", len(loader.get_rooms()))
    m4.metric("Time Slots", len(loader.get_timeslots()))
    
    st.markdown("###") # Spacer

    # --- Main Interface Tabs ---
    tab_gen, tab_data, tab_about = st.tabs(["🚀 Generator Dashboard", "📂 Dataset Explorer", "ℹ️ Documentation"])

    with tab_data:
        st.subheader("🗂️ Dataset Overview")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### 📖 Course Catalog")
            courses_data = [{"ID": c.course_id, "Name": c.name, "Level": c.level, "Type": c.type} for c in loader.get_courses()]
            st.dataframe(pd.DataFrame(courses_data), use_container_width=True, height=450)
        
        with col2:
            st.markdown("#### 👨‍🏫 Faculty List")
            instr_data = [{"ID": i.instructor_id, "Name": i.name, "Qualified": len(i.qualified_courses)} for i in loader.get_instructors()]
            st.dataframe(pd.DataFrame(instr_data), use_container_width=True, height=450)

    with tab_gen:
        # Settings Summary
        st.markdown(f"""
        <div style="background-color: #e8f4fd; padding: 20px; border-radius: 10px; border: 1px solid #b3e5fc; margin-bottom: 20px;">
            <h4 style="margin:0; color:#0277bd;">Ready to Generate</h4>
            <p style="margin:5px 0 0 0;">Scheduling <b>{num_courses} courses</b> with a <b>{timeout}s</b> timeout limit.</p>
        </div>
        """, unsafe_allow_html=True)
            
        if st.button("✨ START GENERATION ENGINE", type="primary", use_container_width=True):
            with st.status("🧠 **CSP Solver Running...**", expanded=True) as status:
                st.write("• Initializing constraint variables...")
                st.write("• Loading domains and constraints...")
                st.write("• Starting backtracking search...")
                
                output_buffer = io.StringIO()
                try:
                    with contextlib.redirect_stdout(output_buffer):
                        selected_courses = schedulable[:num_courses]
                        solver = CSPTimetable(
                            courses=selected_courses,
                            instructors=loader.get_instructors(),
                            rooms=loader.get_rooms(),
                            timeslots=loader.get_timeslots()
                        )
                        success = solver.solve_with_distribution(timeout_seconds=timeout)

                    logs = output_buffer.getvalue()
                    
                    if success:
                        status.update(label="✅ **Optimization Complete!**", state="complete", expanded=False)
                        st.balloons()
                        
                        # --- Processing Results ---
                        results = []
                        course_level_map = {c.course_id: c.level for c in loader.get_courses()}

                        for variable, assignment in solver.assignments.items():
                            timeslot, room, instructor = assignment
                            results.append({
                                "Level": course_level_map.get(variable.course_id, "Unknown"),
                                "Day": timeslot.day,
                                "Time": f"{timeslot.start_time} - {timeslot.end_time}",
                                "Course ID": variable.course_id,
                                "Section": variable.section_id,
                                "Room": room.room_id,
                                "Instructor": instructor.name,
                                "Room Type": room.type
                            })
                        
                        df = pd.DataFrame(results)
                        day_order = {d: i for i, d in enumerate(['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'])}
                        df['day_sort'] = df['Day'].map(day_order)
                        
                        # Master Sort
                        df = df.sort_values(by=['Level', 'day_sort', 'Time']).drop(columns=['day_sort'])
                        
                        # --- Results Dashboard ---
                        st.markdown("### 🗓️ Generated Timetables")
                        
                        # Filter Tabs
                        lvl_tabs = st.tabs(["🔒 Master View (All)", "1️⃣ Level 1", "2️⃣ Level 2", "3️⃣ Level 3", "4️⃣ Level 4"])
                        
                        # Master View
                        with lvl_tabs[0]:
                            st.dataframe(df, use_container_width=True, hide_index=True, height=600)
                            
                        # Level Views
                        for idx, lvl in enumerate(["1", "2", "3", "4"], 1):
                            with lvl_tabs[idx]:
                                df_lvl = df[df['Level'].astype(str) == lvl]
                                if not df_lvl.empty:
                                    st.dataframe(df_lvl, use_container_width=True, hide_index=True, height=500)
                                else:
                                    st.warning(f"No classes scheduled for Level {lvl}.")

                        # Export buttons
                        col_csv, col_pdf, col_logs = st.columns([1, 1, 2])
                        
                        with col_csv:
                            st.download_button(
                                label="📥 Export to CSV",
                                data=df.to_csv(index=False),
                                file_name="timetable.csv",
                                mime="text/csv",
                                use_container_width=True
                            )
                        
                        with col_pdf:
                            # Generate Enhanced PDF with grid format
                            from enhanced_pdf_generator import create_multi_level_timetable_pdf
                            
                            pdf_buffer = create_multi_level_timetable_pdf(df)
                            st.download_button(
                                label="📄 Export to PDF (Grid Format)",
                                data=pdf_buffer,
                                file_name="timetable_grid.pdf",
                                mime="application/pdf",
                                use_container_width=True,
                                help="Grid format: Days/Times on left, Levels on top, shows Lec/Lab/Tut"
                            )
                        
                        with col_logs:
                            with st.expander("Show Raw Solver Logs"):
                                st.code(logs)

                    else:
                        status.update(label="❌ **Generation Failed**", state="error")
                        st.error("The solver could not find a valid solution within the constraints/time.")
                        if solver.assignments:
                             st.warning(f"Partial Schedule: {len(solver.assignments)}/{num_courses} courses placed.")

                except Exception as e:
                    status.update(label="Critical Error", state="error")
                    st.exception(e)

    with tab_about:
        st.markdown("""
        ### 🧠 Algorithm details
        This system is built on **Constraint Satisfaction Programming (CSP)**.
        - **Variables**: Each Course Section
        - **Domains**: Cartesian product of (TimeSlots × Rooms × Instructors)
        - **Constraint Engine**: Backtracking with Minimum Remaining Values (MRV) heuristic.
        """)

if __name__ == "__main__":
    main()
