# enhanced_data_loader.py
"""
Enhanced Data Loader that handles Lectures, Labs, and Tutorials for each section
"""

import pandas as pd
from csp_model import Course, Instructor, Room, Timeslot

class EnhancedCourse:
    """Enhanced course with lecture, lab, and tutorial information"""
    def __init__(self, course_id, course_code, name, level, semester, 
                 has_lecture, has_lab, has_section, credit_hours, course_type):
        self.course_id = course_id
        self.course_code = course_code
        self.name = name
        self.level = level
        self.semester = semester
        self.has_lecture = bool(int(has_lecture))
        self.has_lab = bool(int(has_lab))
        self.has_section = bool(int(has_section))  # Tutorial/Section
        self.credit_hours = credit_hours
        self.course_type = course_type
    
    def __repr__(self):
        components = []
        if self.has_lecture:
            components.append("Lecture")
        if self.has_lab:
            components.append("Lab")
        if self.has_section:
            components.append("Tutorial")
        return f"Course({self.course_code}: {'+'.join(components)})"

class Section:
    """Represents a student section"""
    def __init__(self, section_id, level, major, student_count):
        self.section_id = section_id
        self.level = level
        self.major = major
        self.student_count = student_count
    
    def __repr__(self):
        return f"Section({self.section_id}: L{self.level} {self.major})"

class ClassSession:
    """Represents a specific class session (lecture, lab, or tutorial)"""
    def __init__(self, course, section, session_type):
        self.course = course
        self.section = section
        self.session_type = session_type  # "Lecture", "Lab", or "Tutorial"
        self.id = f"{course.course_code}_{section.section_id}_{session_type}"
    
    def __repr__(self):
        return f"{self.course.course_code}-{self.section.section_id} ({self.session_type})"
    
    def get_required_room_type(self):
        """Get the room type required for this session"""
        if self.session_type == "Lab":
            return "Lab"
        else:
            return "Lecture"

class EnhancedDataLoader:
    """Enhanced data loader for courses with sections"""
    
    def __init__(self):
        self.courses = []
        self.sections = []
        self.instructors = []
        self.rooms = []
        self.timeslots = []
        self.class_sessions = []
    
    def load_enhanced_courses(self, filepath='courses_colored_columns.csv'):
        """Load courses with lecture/lab/tutorial information"""
        df = pd.read_csv(filepath)
        
        for _, row in df.iterrows():
            course = EnhancedCourse(
                course_id=row['CourseID'],
                course_code=row['CourseCode'],
                name=row['CourseName'],
                level=row['Level'],
                semester=row['Semester'],
                has_lecture=row['HasLecture'],
                has_lab=row['HasLab'],
                has_section=row['HasTutorial'],
                credit_hours=row['CreditHours'],
                course_type=row['course type']
            )
            self.courses.append(course)
        
        print(f"✓ Loaded {len(self.courses)} courses")
        
        # Print summary
        lecture_count = sum(1 for c in self.courses if c.has_lecture)
        lab_count = sum(1 for c in self.courses if c.has_lab)
        tutorial_count = sum(1 for c in self.courses if c.has_section)
        print(f"  - {lecture_count} courses with lectures")
        print(f"  - {lab_count} courses with labs")
        print(f"  - {tutorial_count} courses with tutorials")
    
    def load_sections(self, filepath='Sections.xlsx'):
        """Load student sections"""
        df = pd.read_excel(filepath)
        
        for _, row in df.iterrows():
            section = Section(
                section_id=row['SectionID'],
                level=row['Level'],
                major=row['Major'],
                student_count=row['StudentCount']
            )
            self.sections.append(section)
        
        print(f"✓ Loaded {len(self.sections)} sections")
        
        # Print summary by level
        for level in sorted(set(s.level for s in self.sections)):
            level_sections = [s for s in self.sections if s.level == level]
            print(f"  - Level {level}: {len(level_sections)} sections")
    
    def load_instructors(self, filepath='Instructor.csv'):
        """Load instructors (same as before)"""
        df = pd.read_csv(filepath)
        
        for _, row in df.iterrows():
            qualified = row['QualifiedCourses'].split(',') if pd.notna(row['QualifiedCourses']) else []
            qualified = [c.strip() for c in qualified]
            
            instructor = Instructor(
                instructor_id=row['InstructorID'],
                name=row['Name'],
                role=row['Role'],
                preferred_slots=row['PreferredSlots'],
                qualified_courses=qualified
            )
            self.instructors.append(instructor)
        
        print(f"✓ Loaded {len(self.instructors)} instructors")
    
    def load_rooms(self, filepath='Rooms.csv'):
        """Load rooms (same as before)"""
        df = pd.read_csv(filepath)
        
        for _, row in df.iterrows():
            room = Room(
                room_id=row['RoomID'],
                type=row['Type'],
                capacity=row['Capacity']
            )
            self.rooms.append(room)
        
        print(f"✓ Loaded {len(self.rooms)} rooms")
        lecture_rooms = [r for r in self.rooms if r.type == "Lecture"]
        lab_rooms = [r for r in self.rooms if r.type == "Lab"]
        print(f"  - {len(lecture_rooms)} lecture rooms")
        print(f"  - {len(lab_rooms)} lab rooms")
    
    def load_timeslots(self, filepath='TimeSlots.csv'):
        """Load timeslots (same as before)"""
        df = pd.read_csv(filepath)
        
        for _, row in df.iterrows():
            timeslot = Timeslot(
                day=row['Day'],
                start_time=row['StartTime'],
                end_time=row['EndTime']
            )
            self.timeslots.append(timeslot)
        
        print(f"✓ Loaded {len(self.timeslots)} timeslots")
    
    def create_class_sessions(self, level_filter=None, max_sessions=None):
        """
        Create class sessions for each course-section combination
        
        Args:
            level_filter: If specified, only create sessions for this level
            max_sessions: Maximum number of sessions to create (for testing)
        """
        self.class_sessions = []
        
        # Filter sections by level if specified
        sections_to_schedule = self.sections
        if level_filter:
            sections_to_schedule = [s for s in self.sections if s.level == level_filter]
        
        # Filter courses by level if specified
        courses_to_schedule = self.courses
        if level_filter:
            courses_to_schedule = [c for c in self.courses if c.level == level_filter]
        
        print(f"\nCreating class sessions...")
        print(f"  Courses: {len(courses_to_schedule)}")
        print(f"  Sections: {len(sections_to_schedule)}")
        
        for course in courses_to_schedule:
            for section in sections_to_schedule:
                # Only schedule courses for sections of the same level
                if course.level != section.level:
                    continue
                
                # Create lecture session
                if course.has_lecture:
                    session = ClassSession(course, section, "Lecture")
                    self.class_sessions.append(session)
                
                # Create lab session
                if course.has_lab:
                    session = ClassSession(course, section, "Lab")
                    self.class_sessions.append(session)
                
                # Create tutorial session
                if course.has_section:
                    session = ClassSession(course, section, "Tutorial")
                    self.class_sessions.append(session)
        
        # Limit sessions if max_sessions specified
        if max_sessions and len(self.class_sessions) > max_sessions:
            print(f"  ⚠️ Limiting to {max_sessions} sessions (from {len(self.class_sessions)})")
            self.class_sessions = self.class_sessions[:max_sessions]
        
        print(f"✓ Created {len(self.class_sessions)} class sessions")
        
        # Print breakdown
        lecture_sessions = [s for s in self.class_sessions if s.session_type == "Lecture"]
        lab_sessions = [s for s in self.class_sessions if s.session_type == "Lab"]
        tutorial_sessions = [s for s in self.class_sessions if s.session_type == "Tutorial"]
        
        print(f"  - {len(lecture_sessions)} lecture sessions")
        print(f"  - {len(lab_sessions)} lab sessions")
        print(f"  - {len(tutorial_sessions)} tutorial sessions")
        
        return self.class_sessions
    
    def load_all_data(self, level_filter=None, max_sessions=None):
        """Load all data files"""
        print("="*80)
        print("LOADING ENHANCED TIMETABLE DATA")
        print("="*80)
        
        self.load_enhanced_courses()
        self.load_sections()
        self.load_instructors()
        self.load_rooms()
        self.load_timeslots()
        self.create_class_sessions(level_filter=level_filter, max_sessions=max_sessions)
        
        print("="*80)
        print("DATA LOADING COMPLETE")
        print("="*80)
    
    def get_class_sessions(self):
        """Get all class sessions"""
        return self.class_sessions
    
    def get_instructors(self):
        """Get all instructors"""
        return self.instructors
    
    def get_rooms(self):
        """Get all rooms"""
        return self.rooms
    
    def get_timeslots(self):
        """Get all timeslots"""
        return self.timeslots

if __name__ == "__main__":
    # Test the enhanced data loader
    loader = EnhancedDataLoader()
    
    # Test with Level 1 only and limited sessions
    loader.load_all_data(level_filter=1, max_sessions=50)
    
    # Show some examples
    print("\n" + "="*80)
    print("SAMPLE CLASS SESSIONS")
    print("="*80)
    for session in loader.class_sessions[:10]:
        print(f"  {session}")
