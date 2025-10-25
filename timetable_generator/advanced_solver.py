import random
import time
from collections import defaultdict
from models import TimetableAssignment

class AdvancedTimetableSolver:
    def __init__(self, data):
        self.courses = data['courses']
        self.instructors = data['instructors']
        self.rooms = data['rooms']
        self.sections = data['sections']
        self.timeslots = data['timeslots']
        
        # Build lookup dictionaries
        self.instructor_by_id = {inst.instructor_id: inst for inst in self.instructors}
        self.room_by_id = {room.room_id: room for room in self.rooms}
        
        # Precompute qualified instructors for each course
        self.course_qualified_instructors = {}
        for course in self.courses:
            qualified = []
            for inst in self.instructors:
                if inst.can_teach(course.course_code):
                    qualified.append(inst)
            self.course_qualified_instructors[course.course_id] = qualified
        
        # Track assignments
        self.assignments = []
        self.instructor_schedule = defaultdict(set)  # instructor_id -> set of timeslot codes
        self.room_schedule = defaultdict(set)  # room_id -> set of timeslot codes
    
    def get_suitable_rooms(self, course_type, session_type, student_count):
        """Get suitable rooms for a session"""
        suitable = []
        for room in self.rooms:
            if room.is_suitable_for_course(course_type, session_type, student_count):
                suitable.append(room)
        return suitable
    
    def should_assign_course_to_section(self, course, section):
        """Determine if course should be assigned to section"""
        if section.level != course.level:
            return False
        
        if section.level in [1, 2] and section.major == 'General':
            return True
        
        if section.level in [3, 4]:
            if course.course_type.upper() == section.major.upper():
                return True
            if course.course_type.lower() == 'core':
                return True
        
        return False
    
    def is_timeslot_available(self, instructor, room, timeslot):
        """Check if timeslot is available for instructor and room"""
        return (timeslot.slot_code not in self.instructor_schedule[instructor.instructor_id] and
                timeslot.slot_code not in self.room_schedule[room.room_id] and
                instructor.is_available_on_day(timeslot.day))
    
    def solve_iterative(self, max_iterations=1000):
        """Solve using iterative assignment with conflict resolution"""
        print("Starting iterative solver...")
        
        # Create all required sessions
        required_sessions = []
        for course in self.courses:
            for section in self.sections:
                if self.should_assign_course_to_section(course, section):
                    for session_type in course.get_required_sessions():
                        required_sessions.append((course, section, session_type))
        
        print(f"Total sessions to schedule: {len(required_sessions)}")
        
        # Sort by difficulty (courses with fewer options first)
        required_sessions.sort(key=lambda x: (
            len(self.course_qualified_instructors.get(x[0].course_id, [])),
            len(self.get_suitable_rooms(x[0].course_type, x[2], x[1].student_count))
        ))
        
        scheduled_count = 0
        
        for iteration in range(max_iterations):
            if scheduled_count >= len(required_sessions):
                break
            
            for course, section, session_type in required_sessions:
                # Skip if already scheduled
                already_scheduled = any(
                    a.course.course_id == course.course_id and 
                    a.section.section_id == section.section_id and 
                    a.session_type == session_type 
                    for a in self.assignments
                )
                if already_scheduled:
                    continue
                
                qualified_instructors = self.course_qualified_instructors.get(course.course_id, [])
                suitable_rooms = self.get_suitable_rooms(course.course_type, session_type, section.student_count)
                
                if not qualified_instructors or not suitable_rooms:
                    continue
                
                # Try to find a valid assignment
                for instructor in qualified_instructors:
                    for room in suitable_rooms:
                        for timeslot in self.timeslots:
                            if self.is_timeslot_available(instructor, room, timeslot):
                                # Make the assignment
                                assignment = TimetableAssignment(course, section, session_type, instructor, room, timeslot)
                                self.assignments.append(assignment)
                                self.instructor_schedule[instructor.instructor_id].add(timeslot.slot_code)
                                self.room_schedule[room.room_id].add(timeslot.slot_code)
                                scheduled_count += 1
                                break
                        else:
                            continue
                        break
                    else:
                        continue
                    break
        
        print(f"Scheduled {scheduled_count} out of {len(required_sessions)} sessions")
        return self.assignments
    
    def solve_genetic_simple(self, population_size=20, generations=50):
        """Simplified genetic algorithm"""
        print("Starting simplified genetic algorithm...")
        
        # Create initial population
        best_solution = []
        best_score = 0
        
        for generation in range(generations):
            # Create random solution
            solution = self.create_random_solution()
            score = self.evaluate_solution(solution)
            
            if score > best_score:
                best_score = score
                best_solution = solution
            
            if generation % 10 == 0:
                print(f"Generation {generation}: Best score = {best_score}")
        
        self.assignments = best_solution
        return best_solution
    
    def create_random_solution(self):
        """Create a random valid solution"""
        assignments = []
        temp_instructor_schedule = defaultdict(set)
        temp_room_schedule = defaultdict(set)
        
        # Shuffle to get different solutions each time
        courses = self.courses.copy()
        random.shuffle(courses)
        
        for course in courses:
            for section in self.sections:
                if self.should_assign_course_to_section(course, section):
                    for session_type in course.get_required_sessions():
                        qualified_instructors = self.course_qualified_instructors.get(course.course_id, [])
                        suitable_rooms = self.get_suitable_rooms(course.course_type, session_type, section.student_count)
                        
                        if qualified_instructors and suitable_rooms:
                            # Try instructors in random order
                            random.shuffle(qualified_instructors)
                            random.shuffle(suitable_rooms)
                            random.shuffle(self.timeslots)
                            
                            for instructor in qualified_instructors:
                                for room in suitable_rooms:
                                    for timeslot in self.timeslots:
                                        if (timeslot.slot_code not in temp_instructor_schedule[instructor.instructor_id] and
                                            timeslot.slot_code not in temp_room_schedule[room.room_id] and
                                            instructor.is_available_on_day(timeslot.day)):
                                            
                                            assignment = TimetableAssignment(course, section, session_type, instructor, room, timeslot)
                                            assignments.append(assignment)
                                            temp_instructor_schedule[instructor.instructor_id].add(timeslot.slot_code)
                                            temp_room_schedule[room.room_id].add(timeslot.slot_code)
                                            break
                                    else:
                                        continue
                                    break
                                else:
                                    continue
                                break
        
        return assignments
    
    def evaluate_solution(self, solution):
        """Evaluate solution quality"""
        if not solution:
            return 0
        
        # Count unique scheduled sessions
        scheduled_sessions = set()
        for assignment in solution:
            key = (assignment.course.course_id, assignment.section.section_id, assignment.session_type)
            scheduled_sessions.add(key)
        
        # Count total required sessions
        total_sessions = 0
        for course in self.courses:
            for section in self.sections:
                if self.should_assign_course_to_section(course, section):
                    total_sessions += len(course.get_required_sessions())
        
        # Check for conflicts
        conflicts = 0
        instructor_slots = defaultdict(set)
        room_slots = defaultdict(set)
        
        for assignment in solution:
            if assignment.timeslot.slot_code in instructor_slots[assignment.instructor.instructor_id]:
                conflicts += 1
            instructor_slots[assignment.instructor.instructor_id].add(assignment.timeslot.slot_code)
            
            if assignment.timeslot.slot_code in room_slots[assignment.room.room_id]:
                conflicts += 1
            room_slots[assignment.room.room_id].add(assignment.timeslot.slot_code)
        
        coverage = len(scheduled_sessions) / total_sessions if total_sessions > 0 else 0
        conflict_penalty = conflicts * 0.1
        
        return max(0, coverage - conflict_penalty)
    
    def solve(self, method='iterative'):
        """Main solve method"""
        start_time = time.time()
        
        if method == 'iterative':
            result = self.solve_iterative()
        elif method == 'genetic':
            result = self.solve_genetic_simple()
        else:
            # Try iterative first
            result = self.solve_iterative()
            if len(result) == 0:
                print("Iterative failed, trying genetic...")
                result = self.solve_genetic_simple()
        
        end_time = time.time()
        print(f"Solving completed in {end_time - start_time:.2f} seconds")
        print(f"Scheduled {len(result)} assignments")
        
        return result

def export_to_excel(assignments, filename="timetable_output.xlsx"):
    import pandas as pd
    from datetime import datetime
    
    if not assignments:
        print("No assignments to export")
        return None
    
    data = []
    for assignment in assignments:
        data.append({
            'Course Code': assignment.course.course_code,
            'Course Name': assignment.course.course_name,
            'Section': assignment.section.section_id,
            'Session Type': assignment.session_type,
            'Instructor': assignment.instructor.name,
            'Instructor ID': assignment.instructor.instructor_id,
            'Room': assignment.room.room_id,
            'Room Type': assignment.room.room_type,
            'Day': assignment.timeslot.day,
            'Start Time': assignment.timeslot.start_time,
            'End Time': assignment.timeslot.end_time,
            'Time Slot': assignment.timeslot.slot_code,
            'Student Count': assignment.section.student_count
        })
    
    df = pd.DataFrame(data)
    
    # Sort by day and time
    day_order = {'Sunday': 1, 'Monday': 2, 'Tuesday': 3, 'Wednesday': 4, 'Thursday': 5}
    df['Day_Order'] = df['Day'].map(day_order)
    df = df.sort_values(['Day_Order', 'Start Time', 'Section'])
    df = df.drop('Day_Order', axis=1)
    
    try:
        df.to_excel(filename, index=False)
        print(f"Timetable exported to {filename}")
        return filename
    except Exception as e:
        print(f"Error exporting to Excel: {e}")
        return None