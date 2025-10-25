from constraint import Problem
from models import TimetableAssignment
import random

class ConstraintValidator:
    @staticmethod
    def no_instructor_overlap(assignment1, assignment2):
        """No instructor can teach two classes at same time"""
        instr1, room1, ts1 = assignment1
        instr2, room2, ts2 = assignment2
        if ts1.slot_code == ts2.slot_code:
            return instr1.instructor_id != instr2.instructor_id
        return True
    
    @staticmethod
    def no_room_overlap(assignment1, assignment2):
        """No room can host two classes at same time"""
        instr1, room1, ts1 = assignment1
        instr2, room2, ts2 = assignment2
        if ts1.slot_code == ts2.slot_code:
            return room1.room_id != room2.room_id
        return True
    
    @staticmethod
    def room_suitability(assignment, course, section, session_type):
        """Room must be suitable for course type"""
        instructor, room, timeslot = assignment
        return room.is_suitable_for_course(course.course_type, session_type, section.student_count)
    
    @staticmethod
    def instructor_qualification(assignment, course, section, session_type):
        """Instructor must be qualified to teach course"""
        instructor, room, timeslot = assignment
        return instructor.can_teach(course.course_code)
    
    @staticmethod
    def instructor_availability(assignment, course, section, session_type):
        """Instructor must be available on that day"""
        instructor, room, timeslot = assignment
        return instructor.is_available_on_day(timeslot.day)

class TimetableSolver:
    def __init__(self, data):
        self.courses = data['courses']
        self.instructors = data['instructors']
        self.rooms = data['rooms']
        self.sections = data['sections']
        self.timeslots = data['timeslots']
        self.problem = Problem()
        self.solution_found = False
    
    def _get_qualified_instructors(self, course_code):
        """Get instructors qualified to teach this course"""
        qualified = []
        for inst in self.instructors:
            if inst.can_teach(course_code):
                qualified.append(inst)
        return qualified
    
    def _get_suitable_rooms(self, course_type, session_type, student_count):
        """Get rooms suitable for this course session"""
        suitable = []
        for room in self.rooms:
            if room.is_suitable_for_course(course_type, session_type, student_count):
                suitable.append(room)
        return suitable
    
    def _should_assign_course_to_section(self, course, section):
        """Determine if course should be assigned to section"""
        if section.level != course.level:
            return False
        
        # Level 1-2: General courses for all
        if section.level in [1, 2] and section.major == 'General':
            return True
        
        # Level 3-4: Major-specific or core courses
        if section.level in [3, 4]:
            if course.course_type.upper() == section.major.upper():
                return True
            if course.course_type.lower() == 'core':
                return True
        
        return False
    
    def _create_variables_and_constraints(self):
        """Create CSP variables and constraints"""
        variables_created = 0
        
        for course in self.courses:
            print(f"Processing course: {course.course_code}")
            
            for section in self.sections:
                if not self._should_assign_course_to_section(course, section):
                    continue
                
                session_types = course.get_required_sessions()
                if not session_types:
                    continue
                
                for session_type in session_types:
                    var_name = f"{course.course_id}_{section.section_id}_{session_type}"
                    
                    # Get possible domain values
                    domain_values = []
                    qualified_instructors = self._get_qualified_instructors(course.course_code)
                    suitable_rooms = self._get_suitable_rooms(course.course_type, session_type, section.student_count)
                    
                    if not qualified_instructors:
                        print(f"  Warning: No qualified instructors for {course.course_code}")
                        continue
                    
                    if not suitable_rooms:
                        print(f"  Warning: No suitable rooms for {course.course_code} {session_type}")
                        continue
                    
                    # Create domain combinations
                    for instructor in qualified_instructors:
                        for room in suitable_rooms:
                            for timeslot in self.timeslots:
                                if instructor.is_available_on_day(timeslot.day):
                                    domain_values.append((instructor, room, timeslot))
                    
                    if domain_values:
                        self.problem.addVariable(var_name, domain_values)
                        variables_created += 1
                        
                        # Add unary constraints
                        self.problem.addConstraint(
                            lambda ass: ConstraintValidator.room_suitability(ass, course, section, session_type),
                            [var_name]
                        )
                        self.problem.addConstraint(
                            lambda ass: ConstraintValidator.instructor_qualification(ass, course, section, session_type),
                            [var_name]
                        )
                        self.problem.addConstraint(
                            lambda ass: ConstraintValidator.instructor_availability(ass, course, section, session_type),
                            [var_name]
                        )
        
        return variables_created
    
    def solve(self):
        """Solve the CSP problem"""
        print("Creating CSP variables and constraints...")
        
        variables_count = self._create_variables_and_constraints()
        print(f"Created {variables_count} variables")
        
        if variables_count == 0:
            print("No variables created - check data compatibility")
            return None
        
        # Add binary constraints
        variables = list(self.problem._variables.keys())
        print(f"Adding binary constraints for {len(variables)} variables...")
        
        constraint_count = 0
        for i in range(len(variables)):
            for j in range(i + 1, len(variables)):
                self.problem.addConstraint(
                    ConstraintValidator.no_instructor_overlap,
                    [variables[i], variables[j]]
                )
                self.problem.addConstraint(
                    ConstraintValidator.no_room_overlap,
                    [variables[i], variables[j]]
                )
                constraint_count += 2
        
        print(f"Added {constraint_count} binary constraints")
        print("Solving CSP... This may take a while for large problems...")
        
        # Try to get solution with timeout
        try:
            solution = self.problem.getSolution()
            if solution:
                print("Solution found!")
                self.solution_found = True
                return self._process_solution(solution)
            else:
                print("No solution found with current constraints")
                # Try with backtracking solver as fallback
                print("Trying with backtracking solver...")
                solutions = self.problem.getSolutions()
                if solutions:
                    print(f"Found {len(solutions)} solutions with backtracking")
                    return self._process_solution(solutions[0])
                else:
                    print("No solutions found even with backtracking")
                    return None
                    
        except Exception as e:
            print(f"Error during solving: {e}")
            return None
    
    def _process_solution(self, solution):
        """Convert CSP solution to timetable assignments"""
        assignments = []
        
        for var_name, assignment in solution.items():
            try:
                course_id, section_id, session_type = var_name.split('_')
                instructor, room, timeslot = assignment
                
                # Find course and section objects
                course = next((c for c in self.courses if str(c.course_id) == course_id), None)
                section = next((s for s in self.sections if s.section_id == section_id), None)
                
                if course and section:
                    timetable_assignment = TimetableAssignment(
                        course, section, session_type, instructor, room, timeslot
                    )
                    assignments.append(timetable_assignment)
                    
            except Exception as e:
                print(f"Error processing assignment {var_name}: {e}")
                continue
        
        return assignments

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