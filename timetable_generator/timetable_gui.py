import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
import os
import sys

# Add current directory to path to import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data_loader import DataLoader
from advanced_solver import AdvancedTimetableSolver, export_to_excel
from models import TimetableAssignment

class TimetableGeneratorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Intelligent Timetable Generator - CSP Solver")
        self.root.geometry("1200x800")
        self.root.configure(bg='#2c3e50')
        
        self.data = None
        self.assignments = None
        self.setup_gui()
    
    def setup_gui(self):
        # Header
        header_frame = tk.Frame(self.root, bg='#34495e', height=80)
        header_frame.pack(fill=tk.X, padx=10, pady=10)
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(header_frame, text="Intelligent Timetable Generator", 
                              font=('Arial', 20, 'bold'), fg='white', bg='#34495e')
        title_label.pack(pady=20)
        
        subtitle_label = tk.Label(header_frame, text="Constraint Satisfaction Problem Solver", 
                                 font=('Arial', 12), fg='#ecf0f1', bg='#34495e')
        subtitle_label.pack()
        
        # Main content frame
        main_frame = tk.Frame(self.root, bg='#2c3e50')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left panel - Controls
        left_frame = tk.Frame(main_frame, bg='#34495e', width=300)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left_frame.pack_propagate(False)
        
        # Right panel - Output
        right_frame = tk.Frame(main_frame, bg='#2c3e50')
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Controls
        controls_frame = tk.Frame(left_frame, bg='#34495e')
        controls_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(controls_frame, text="CONTROLS", font=('Arial', 14, 'bold'), 
                fg='white', bg='#34495e').pack(pady=(0, 10))
        
        # Load Data Button
        self.load_btn = tk.Button(controls_frame, text="📊 Load Data", 
                                 command=self.load_data,
                                 font=('Arial', 12), bg='#3498db', fg='white',
                                 relief=tk.RAISED, bd=3, width=20, height=2)
        self.load_btn.pack(pady=5)
        
        # Generate Timetable Button
        self.generate_btn = tk.Button(controls_frame, text="⚡ Generate Timetable", 
                                     command=self.generate_timetable,
                                     font=('Arial', 12), bg='#27ae60', fg='white',
                                     relief=tk.RAISED, bd=3, width=20, height=2,
                                     state=tk.DISABLED)
        self.generate_btn.pack(pady=5)
        
        # Export Button
        self.export_btn = tk.Button(controls_frame, text="💾 Export to Excel", 
                                   command=self.export_timetable,
                                   font=('Arial', 12), bg='#e67e22', fg='white',
                                   relief=tk.RAISED, bd=3, width=20, height=2,
                                   state=tk.DISABLED)
        self.export_btn.pack(pady=5)
        
        # Clear Button
        self.clear_btn = tk.Button(controls_frame, text="🗑️ Clear Results", 
                                  command=self.clear_results,
                                  font=('Arial', 12), bg='#e74c3c', fg='white',
                                  relief=tk.RAISED, bd=3, width=20, height=2)
        self.clear_btn.pack(pady=5)
        
        # Statistics Frame
        stats_frame = tk.Frame(left_frame, bg='#34495e')
        stats_frame.pack(fill=tk.X, padx=10, pady=20)
        
        tk.Label(stats_frame, text="STATISTICS", font=('Arial', 14, 'bold'), 
                fg='white', bg='#34495e').pack(pady=(0, 10))
        
        self.stats_text = scrolledtext.ScrolledText(stats_frame, height=15, width=35,
                                                   font=('Arial', 10), bg='#2c3e50', 
                                                   fg='white', relief=tk.SUNKEN, bd=2)
        self.stats_text.pack(fill=tk.BOTH, expand=True)
        
        # Output Frame
        output_frame = tk.Frame(right_frame, bg='#2c3e50')
        output_frame.pack(fill=tk.BOTH, expand=True)
        
        # Notebook for tabs
        self.notebook = ttk.Notebook(output_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Timetable Tab
        self.timetable_frame = tk.Frame(self.notebook, bg='#2c3e50')
        self.notebook.add(self.timetable_frame, text="Timetable")
        
        # Create treeview for timetable
        columns = ('Course', 'Section', 'Type', 'Instructor', 'Room', 'Day', 'Time')
        self.timetable_tree = ttk.Treeview(self.timetable_frame, columns=columns, show='headings', height=20)
        
        for col in columns:
            self.timetable_tree.heading(col, text=col)
            self.timetable_tree.column(col, width=120)
        
        scrollbar = ttk.Scrollbar(self.timetable_frame, orient=tk.VERTICAL, command=self.timetable_tree.yview)
        self.timetable_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.timetable_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Console Tab
        self.console_frame = tk.Frame(self.notebook, bg='#2c3e50')
        self.notebook.add(self.console_frame, text="Console Output")
        
        self.console_text = scrolledtext.ScrolledText(self.console_frame, height=20,
                                                     font=('Consolas', 10), bg='black', 
                                                     fg='#00ff00', relief=tk.SUNKEN, bd=2)
        self.console_text.pack(fill=tk.BOTH, expand=True)
        
        # Progress bar
        self.progress = ttk.Progressbar(self.root, mode='indeterminate')
        self.progress.pack(fill=tk.X, padx=10, pady=5)
    
    def log_console(self, message):
        self.console_text.insert(tk.END, f"{message}\n")
        self.console_text.see(tk.END)
        self.root.update()
    
    def load_data(self):
        self.log_console("Loading data from Excel files...")
        self.load_btn.config(state=tk.DISABLED)
        
        def load_thread():
            try:
                loader = DataLoader("data")
                self.data = loader.load_all_data()
                
                self.root.after(0, self.on_data_loaded)
            except Exception as e:
                self.root.after(0, lambda: self.on_data_error(str(e)))
        
        threading.Thread(target=load_thread, daemon=True).start()
    
    def on_data_loaded(self):
        courses = len(self.data['courses'])
        instructors = len(self.data['instructors'])
        rooms = len(self.data['rooms'])
        sections = len(self.data['sections'])
        timeslots = len([ts for ts in self.data['timeslots'] if not ts.is_break()])
        
        self.log_console(f"✓ Data loaded successfully!")
        self.log_console(f"  Courses: {courses}")
        self.log_console(f"  Instructors: {instructors}")
        self.log_console(f"  Rooms: {rooms}")
        self.log_console(f"  Sections: {sections}")
        self.log_console(f"  Time slots: {timeslots}")
        
        self.generate_btn.config(state=tk.NORMAL)
        self.load_btn.config(state=tk.NORMAL)
        
        # Update statistics
        self.update_statistics()
    
    def on_data_error(self, error):
        self.log_console(f"✗ Error loading data: {error}")
        self.load_btn.config(state=tk.NORMAL)
        messagebox.showerror("Data Loading Error", f"Failed to load data: {error}")
    
    def generate_timetable(self):
        if not self.data:
            messagebox.showwarning("No Data", "Please load data first!")
            return
        
        self.log_console("Starting advanced timetable generation...")
        self.generate_btn.config(state=tk.DISABLED)
        self.progress.start()
        
        def solve_thread():
            try:
                start_time = time.time()
                # Use advanced solver
                solver = AdvancedTimetableSolver(self.data)
                assignments = solver.solve(method='genetic')  # Try genetic algorithm first
                end_time = time.time()
                
                self.root.after(0, lambda: self.on_generation_complete(assignments, end_time - start_time))
            except Exception as e:
                self.root.after(0, lambda: self.on_generation_error(str(e)))
        
        threading.Thread(target=solve_thread, daemon=True).start()
    
    def on_generation_complete(self, assignments, duration):
        self.progress.stop()
        self.assignments = assignments
        
        if assignments:
            self.log_console(f"✓ Timetable generated successfully in {duration:.2f} seconds!")
            self.log_console(f"✓ Created {len(assignments)} timetable assignments")
            self.export_btn.config(state=tk.NORMAL)
            self.display_timetable(assignments)
        else:
            self.log_console("✗ No feasible timetable found!")
            messagebox.showwarning("No Solution", "No feasible timetable could be generated with the current constraints.")
        
        self.generate_btn.config(state=tk.NORMAL)
        self.update_statistics()
    
    def on_generation_error(self, error):
        self.progress.stop()
        self.log_console(f"✗ Error generating timetable: {error}")
        self.generate_btn.config(state=tk.NORMAL)
        messagebox.showerror("Generation Error", f"Failed to generate timetable: {error}")
    
    def display_timetable(self, assignments):
        # Clear existing items
        for item in self.timetable_tree.get_children():
            self.timetable_tree.delete(item)
        
        # Sort assignments by day and time
        day_order = {'Sunday': 1, 'Monday': 2, 'Tuesday': 3, 'Wednesday': 4, 'Thursday': 5}
        sorted_assignments = sorted(assignments, key=lambda x: (day_order[x.timeslot.day], x.timeslot.start_time))
        
        for assignment in sorted_assignments:
            time_str = f"{assignment.timeslot.start_time}-{assignment.timeslot.end_time}"
            self.timetable_tree.insert('', tk.END, values=(
                assignment.course.course_code,
                assignment.section.section_id,
                assignment.session_type,
                assignment.instructor.name,
                assignment.room.room_id,
                assignment.timeslot.day,
                time_str
            ))
    
    def export_timetable(self):
        if not self.assignments:
            messagebox.showwarning("No Data", "No timetable to export!")
            return
        
        try:
            filename = export_to_excel(self.assignments)
            self.log_console(f"✓ Timetable exported to: {filename}")
            messagebox.showinfo("Export Successful", f"Timetable exported to:\n{filename}")
        except Exception as e:
            self.log_console(f"✗ Export failed: {e}")
            messagebox.showerror("Export Error", f"Failed to export timetable: {e}")
    
    def clear_results(self):
        self.assignments = None
        for item in self.timetable_tree.get_children():
            self.timetable_tree.delete(item)
        self.console_text.delete(1.0, tk.END)
        self.stats_text.delete(1.0, tk.END)
        self.export_btn.config(state=tk.DISABLED)
        self.log_console("Results cleared.")
    
    def update_statistics(self):
        if not self.data:
            return
            
        stats_text = ""
        stats_text += f"Courses: {len(self.data['courses'])}\n"
        stats_text += f"Instructors: {len(self.data['instructors'])}\n"
        stats_text += f"Rooms: {len(self.data['rooms'])}\n"
        stats_text += f"Sections: {len(self.data['sections'])}\n"
        timeslot_count = len([ts for ts in self.data['timeslots'] if not ts.is_break()])
        stats_text += f"Time Slots: {timeslot_count}\n\n"
        
        if self.assignments:
            stats_text += f"Generated Assignments: {len(self.assignments)}\n\n"
            
            # Count by day
            days = {}
            session_types = {}
            for assignment in self.assignments:
                day = assignment.timeslot.day
                session_type = assignment.session_type
                days[day] = days.get(day, 0) + 1
                session_types[session_type] = session_types.get(session_type, 0) + 1
            
            stats_text += "Assignments by Day:\n"
            for day, count in sorted(days.items()):
                stats_text += f"  {day}: {count}\n"
            
            stats_text += "\nAssignments by Type:\n"
            for session_type, count in sorted(session_types.items()):
                stats_text += f"  {session_type}: {count}\n"
        
        self.stats_text.delete(1.0, tk.END)
        self.stats_text.insert(1.0, stats_text)

def main():
    root = tk.Tk()
    app = TimetableGeneratorGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()