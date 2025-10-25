import pandas as pd
from pathlib import Path
from models import Course, Instructor, Room, Section, TimeSlot

class DataLoader:
    def __init__(self, data_directory="data"):
        self.data_directory = Path(data_directory)
    
    def load_courses(self):
        try:
            df = pd.read_excel(self.data_directory / "courses_colored_columns.xlsx", sheet_name="Courses")
            courses = []
            for _, row in df.iterrows():
                course = Course(
                    course_id=row['CourseID'],
                    course_code=row['CourseCode'],
                    course_name=row['CourseName'],
                    level=row['Level'],
                    semester=row['Semester'],
                    has_lecture=row['HasLecture'],
                    has_lab=row['HasLab'],
                    has_section=row['HasSection'],
                    credit_hours=row['CreditHours'],
                    course_type=row['course type']
                )
                courses.append(course)
            print(f"Loaded {len(courses)} courses")
            return courses
        except Exception as e:
            print(f"Error loading courses: {e}")
            return []
    
    def load_instructors(self):
        try:
            df = pd.read_excel(self.data_directory / "AcademicStaffData.xlsx", sheet_name="AcademicStaffData")
            instructors = []
            for _, row in df.iterrows():
                # Handle NaN values
                qualified_courses = row['QualifiedCourses'] if pd.notna(row['QualifiedCourses']) else ""
                assigned_courses = row['AssignedCourses'] if pd.notna(row['AssignedCourses']) else ""
                preferred_slots = row['PreferredSlots'] if pd.notna(row['PreferredSlots']) else ""
                
                instructor = Instructor(
                    instructor_id=row['InstructorID'],
                    name=row['Name'],
                    role=row['Role'],
                    preferred_slots=preferred_slots,
                    qualified_courses=qualified_courses,
                    assigned_courses=assigned_courses
                )
                instructors.append(instructor)
            print(f"Loaded {len(instructors)} instructors")
            return instructors
        except Exception as e:
            print(f"Error loading instructors: {e}")
            return []
    
    def load_rooms(self):
        try:
            df = pd.read_excel(self.data_directory / "room_data.xlsx")
            rooms = []
            
            # Debug: print column names to see what's available
            print("Room data columns:", df.columns.tolist())
            
            # Handle different possible column names
            capacity_col = None
            room_type_col = None
            
            for col in df.columns:
                if 'capacity' in col.lower():
                    capacity_col = col
                elif 'type' in col.lower() or 'space' in col.lower():
                    room_type_col = col
            
            # Default to first columns if specific ones not found
            if not capacity_col and len(df.columns) >= 2:
                capacity_col = df.columns[1]
            if not room_type_col and len(df.columns) >= 3:
                room_type_col = df.columns[2]
            
            print(f"Using capacity column: {capacity_col}")
            print(f"Using room type column: {room_type_col}")
            
            for _, row in df.iterrows():
                room_id = row[df.columns[0]]  # First column is always room ID
                capacity = row[capacity_col] if capacity_col else 30  # default capacity
                room_type = row[room_type_col] if room_type_col else 'Classroom'
                
                # Ensure capacity is integer
                try:
                    capacity = int(capacity)
                except (ValueError, TypeError):
                    capacity = 30  # default capacity
                
                room = Room(
                    room_id=room_id,
                    capacity=capacity,
                    room_type=room_type
                )
                rooms.append(room)
            
            print(f"Loaded {len(rooms)} rooms")
            return rooms
        except Exception as e:
            print(f"Error loading rooms: {e}")
            return []
    
    def load_sections(self):
        try:
            df = pd.read_excel(self.data_directory / "Sections.xlsx")
            sections = []
            for _, row in df.iterrows():
                section = Section(
                    section_id=row['SectionID'],
                    level=row['Level'],
                    major=row['Major'],
                    student_count=row['StudentCount']
                )
                sections.append(section)
            print(f"Loaded {len(sections)} sections")
            return sections
        except Exception as e:
            print(f"Error loading sections: {e}")
            return []
    
    def load_timeslots(self):
        try:
            df = pd.read_excel(self.data_directory / "TimeSlots.xlsx")
            timeslots = []
            for _, row in df.iterrows():
                timeslot = TimeSlot(
                    slot_code=row['SlotCode'],
                    day=row['Day'],
                    start_time=row['StartTime'],
                    end_time=row['EndTime'],
                    slot_type=row['Type']
                )
                timeslots.append(timeslot)
            print(f"Loaded {len(timeslots)} timeslots")
            return timeslots
        except Exception as e:
            print(f"Error loading timeslots: {e}")
            return []
    
    def load_all_data(self):
        print("Starting data loading process...")
        courses = self.load_courses()
        instructors = self.load_instructors()
        rooms = self.load_rooms()
        sections = self.load_sections()
        timeslots = self.load_timeslots()
        
        # Filter only session timeslots (exclude breaks)
        session_timeslots = [ts for ts in timeslots if not ts.is_break()]
        print(f"Filtered to {len(session_timeslots)} session timeslots")
        
        return {
            'courses': courses,
            'instructors': instructors,
            'rooms': rooms,
            'sections': sections,
            'timeslots': session_timeslots
        }