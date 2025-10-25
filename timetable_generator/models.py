class Course:
    def __init__(self, course_id, course_code, course_name, level, semester, 
                 has_lecture, has_lab, has_section, credit_hours, course_type):
        self.course_id = course_id
        self.course_code = course_code.strip()
        self.course_name = course_name
        self.level = int(level)
        self.semester = int(semester)
        self.has_lecture = bool(has_lecture)
        self.has_lab = bool(has_lab)
        self.has_section = bool(has_section)
        self.credit_hours = credit_hours
        self.course_type = course_type
    
    def get_required_sessions(self):
        sessions = []
        if self.has_lecture:
            sessions.append('lecture')
        if self.has_lab:
            sessions.append('lab')
        if self.has_section:
            sessions.append('section')
        return sessions
    
    def __repr__(self):
        return f"Course({self.course_code}: {self.course_name})"

class Instructor:
    def __init__(self, instructor_id, name, role, preferred_slots, qualified_courses, assigned_courses):
        self.instructor_id = instructor_id
        self.name = name
        self.role = role
        self.preferred_slots = self._parse_preferred_slots(preferred_slots)
        self.qualified_courses = self._parse_course_list(qualified_courses)
        self.assigned_courses = self._parse_course_list(assigned_courses)
    
    def _parse_preferred_slots(self, preferred_slots):
        if not preferred_slots or str(preferred_slots).strip().upper() == "NULL":
            return []
        preferred_slots = str(preferred_slots)
        if "Not on" in preferred_slots:
            day = preferred_slots.replace("Not on", "").strip()
            return [day.lower()]
        return []
    
    def _parse_course_list(self, course_list):
        if not course_list or str(course_list).strip().upper() == "NULL":
            return []
        courses = [course.strip() for course in str(course_list).split(',')]
        # Filter out empty strings and "NULL"
        return [c for c in courses if c and c.upper() != "NULL"]
    
def can_teach(self, course_code):
    """Check if instructor can teach this course with flexible matching"""
    if not self.qualified_courses:
        return False
    
    # Clean course code for comparison
    clean_course_code = course_code.replace(" ", "").upper()
    
    for qualified_course in self.qualified_courses:
        clean_qualified = qualified_course.replace(" ", "").upper()
        
        # Exact match or prefix match (e.g., "CSC111" matches "CSC111")
        if clean_course_code == clean_qualified:
            return True
        
        # Course code without space matching (e.g., "CSC111" matches "CSC 111")
        if clean_course_code in clean_qualified:
            return True
        
        # Handle cases where qualified course might be a list or have variations
        if clean_qualified in clean_course_code:
            return True
    
    return False
    
    def is_available_on_day(self, day):
        return day.lower() not in [p.lower() for p in self.preferred_slots]
    
    def __repr__(self):
        return f"Instructor({self.instructor_id}: {self.name})"

class Room:
    def __init__(self, room_id, capacity, room_type):
        self.room_id = room_id
        self.capacity = int(capacity)
        self.room_type = str(room_type).lower()
    
    def is_suitable_for_course(self, course_type, session_type, student_count):
        # Check capacity
        if student_count > self.capacity:
            return False
        
        # Check room type compatibility
        session_type = session_type.lower()
        
        if session_type == 'lab':
            # Labs need lab, computer, or drawing facilities
            lab_keywords = ['lab', 'computer', 'drawing', 'studio']
            return any(keyword in self.room_type for keyword in lab_keywords)
        elif session_type == 'lecture':
            # Lectures need classrooms, halls, or theaters
            lecture_keywords = ['classroom', 'hall', 'theater', 'room']
            return any(keyword in self.room_type for keyword in lecture_keywords)
        
        return True
    
    def __repr__(self):
        return f"Room({self.room_id}: {self.room_type}, cap:{self.capacity})"

class Section:
    def __init__(self, section_id, level, major, student_count):
        self.section_id = section_id
        self.level = int(level)
        self.major = major
        self.student_count = int(student_count)
    
    def __repr__(self):
        return f"Section({self.section_id}: {self.major} L{self.level})"

class TimeSlot:
    def __init__(self, slot_code, day, start_time, end_time, slot_type):
        self.slot_code = slot_code
        self.day = day
        self.start_time = start_time
        self.end_time = end_time
        self.slot_type = slot_type
    
    def is_break(self):
        return self.slot_type.lower() == 'break'
    
    def __repr__(self):
        return f"TimeSlot({self.slot_code}: {self.day} {self.start_time}-{self.end_time})"

class TimetableAssignment:
    def __init__(self, course, section, session_type, instructor, room, timeslot):
        self.course = course
        self.section = section
        self.session_type = session_type
        self.instructor = instructor
        self.room = room
        self.timeslot = timeslot
    
    def __repr__(self):
        return f"{self.course.course_code}-{self.session_type} | {self.section.section_id} | {self.instructor.name} | {self.room.room_id} | {self.timeslot.day} {self.timeslot.start_time}"