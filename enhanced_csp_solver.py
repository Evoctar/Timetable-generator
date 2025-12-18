# enhanced_csp_solver.py
"""
Enhanced CSP Solver for scheduling lectures, labs, and tutorials for each section
"""

import time
from enhanced_data_loader import ClassSession

class EnhancedCSPSolver:
    """CSP Solver for class sessions (lectures, labs, tutorials)"""
    
    def __init__(self, class_sessions, instructors, rooms, timeslots):
        self.class_sessions = class_sessions
        self.instructors = instructors
        self.rooms = rooms
        self.timeslots = timeslots
        
        self.assignments = {}
        self.domains = {}
    
    def create_domains(self):
        """Create filtered domains for each class session"""
        print("\nCreating domains for class sessions...")
        
        for session in self.class_sessions:
            # Filter instructors: must be qualified for the course
            qualified_instructors = [
                instr for instr in self.instructors
                if session.course.course_code in instr.qualified_courses
            ]
            
            # Filter rooms: match session type
            required_room_type = session.get_required_room_type()
            suitable_rooms = [r for r in self.rooms if r.type == required_room_type]
            
            # Create domain: all combinations of (timeslot, room, instructor)
            domain = []
            for timeslot in self.timeslots:
                for room in suitable_rooms:
                    for instructor in qualified_instructors:
                        domain.append((timeslot, room, instructor))
            
            self.domains[session] = domain
        
        # Print summary
        total_domain_size = sum(len(d) for d in self.domains.values())
        avg_domain_size = total_domain_size / len(self.domains) if self.domains else 0
        
        print(f"✓ Created domains for {len(self.domains)} sessions")
        print(f"  Average domain size: {avg_domain_size:.0f} assignments")
        
        # Show sessions with small domains (potential problems)
        small_domains = [(s, len(self.domains[s])) for s in self.class_sessions if len(self.domains.get(s, [])) < 100]
        if small_domains:
            print(f"\n⚠️ Sessions with small domains (<100 options):")
            for session, size in small_domains[:5]:
                print(f"    {session}: {size} options")
    
    def is_assignment_valid(self, session, timeslot, room, instructor):
        """Check if assignment satisfies all hard constraints"""
        
        # HC1: Room type must match session type
        required_room_type = session.get_required_room_type()
        if room.type != required_room_type:
            return False
        
        # HC2: Instructor must be qualified
        if session.course.course_code not in instructor.qualified_courses:
            return False
        
        # HC3: Instructor availability
        unavailable_day = instructor.unavailable_day.replace("Not on", "").strip()
        if timeslot.day.lower() == unavailable_day.lower():
            return False
        
        # HC4: No room conflicts
        for other_session, other_assignment in self.assignments.items():
            if other_assignment[0] == timeslot and other_assignment[1] == room:
                return False
        
        # HC5: No instructor conflicts
        for other_session, other_assignment in self.assignments.items():
            if other_assignment[0] == timeslot and other_assignment[2] == instructor:
                return False
        
        # HC6: No section conflicts (same section can't have multiple classes at same time)
        for other_session, other_assignment in self.assignments.items():
            if (other_session.section.section_id == session.section.section_id and
                other_assignment[0] == timeslot):
                return False
        
        return True
    
    def solve_with_distribution(self, timeout_seconds=120):
        """Solve using backtracking with day/timeslot distribution"""
        print("\n" + "="*80)
        print("STARTING ENHANCED CSP SOLVER")
        print("="*80)
        
        start_time = time.time()
        
        if not self.domains:
            self.create_domains()
        
        self.start_time = start_time
        self.timeout_seconds = timeout_seconds
        
        print(f"\nSolving for {len(self.class_sessions)} class sessions...")
        print(f"Timeout: {timeout_seconds} seconds\n")
        
        result = self._backtrack_with_distribution()
        
        end_time = time.time()
        elapsed = end_time - start_time
        
        print("\n" + "="*80)
        if result:
            print(f"✅ SOLUTION FOUND in {elapsed:.2f} seconds")
            print(f"   Scheduled {len(self.assignments)}/{len(self.class_sessions)} sessions")
        else:
            print(f"❌ NO SOLUTION FOUND (timeout or infeasible)")
            print(f"   Partial: {len(self.assignments)}/{len(self.class_sessions)} sessions")
        print("="*80)
        
        return result
    
    def _backtrack_with_distribution(self):
        """Backtracking with MRV, forward checking, and distribution heuristics"""
        
        # Timeout check
        if time.time() - self.start_time > self.timeout_seconds:
            print("⏰ Timeout reached!")
            return False
        
        # Base case: all sessions assigned
        if len(self.assignments) == len(self.class_sessions):
            return True
        
        # MRV: Select session with smallest domain
        unassigned = [s for s in self.class_sessions if s not in self.assignments]
        session = min(unassigned, key=lambda s: len(self.domains.get(s, [])))
        
        # Progress tracking
        if len(self.assignments) % 10 == 0:
            progress = (len(self.assignments) / len(self.class_sessions)) * 100
            print(f"  Progress: {len(self.assignments)}/{len(self.class_sessions)} ({progress:.1f}%)")
        
        # Sort domain by day and timeslot distribution
        domain = self._sort_domain_by_distribution(self.domains.get(session, []))
        
        # Try each assignment
        for assignment in domain:
            timeslot, room, instructor = assignment
            
            if self.is_assignment_valid(session, timeslot, room, instructor):
                # Save state
                original_domains = {s: list(self.domains.get(s, [])) for s in self.class_sessions}
                
                # Make assignment
                self.assignments[session] = assignment
                
                # Forward checking
                success = True
                for other_session in self.class_sessions:
                    if other_session not in self.assignments:
                        self.domains[other_session] = [
                            ass for ass in self.domains.get(other_session, [])
                            if self.is_assignment_valid(other_session, ass[0], ass[1], ass[2])
                        ]
                        if not self.domains[other_session]:
                            success = False
                            break
                
                # Recurse
                if success and self._backtrack_with_distribution():
                    return True
                
                # Backtrack
                del self.assignments[session]
                self.domains = original_domains
        
        return False
    
    def _sort_domain_by_distribution(self, domain):
        """Sort domain to prefer less-used days and timeslots"""
        
        # Count assignments per day
        day_counts = {}
        for assignment in self.assignments.values():
            day = assignment[0].day
            day_counts[day] = day_counts.get(day, 0) + 1
        
        # Count assignments per timeslot
        timeslot_counts = {}
        for assignment in self.assignments.values():
            timeslot_key = f"{assignment[0].day}_{assignment[0].start_time}"
            timeslot_counts[timeslot_key] = timeslot_counts.get(timeslot_key, 0) + 1
        
        # Initialize all days
        for day in ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday']:
            if day not in day_counts:
                day_counts[day] = 0
        
        def combined_priority(assignment):
            timeslot, room, instructor = assignment
            
            # Day score (weight: 2x)
            day_score = day_counts[timeslot.day] * 2
            
            # Timeslot score (weight: 1x)
            timeslot_key = f"{timeslot.day}_{timeslot.start_time}"
            timeslot_score = timeslot_counts.get(timeslot_key, 0)
            
            return day_score + timeslot_score
        
        return sorted(domain, key=combined_priority)
    
    def export_to_dataframe(self):
        """Export solution to pandas DataFrame"""
        import pandas as pd
        
        if not self.assignments:
            return pd.DataFrame()
        
        results = []
        for session, assignment in self.assignments.items():
            timeslot, room, instructor = assignment
            results.append({
                'Level': session.course.level,
                'Section': session.section.section_id,
                'Course Code': session.course.course_code,
                'Course Name': session.course.name,
                'Session Type': session.session_type,
                'Day': timeslot.day,
                'Time': f"{timeslot.start_time} - {timeslot.end_time}",
                'Room': room.room_id,
                'Room Type': room.type,
                'Instructor': instructor.name,
                'Students': session.section.student_count
            })
        
        df = pd.DataFrame(results)
        
        # Sort by level, section, day, time
        day_order = {d: i for i, d in enumerate(['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday'])}
        df['day_sort'] = df['Day'].map(day_order)
        df = df.sort_values(by=['Level', 'Section', 'day_sort', 'Time']).drop(columns=['day_sort'])
        
        return df
    
    def print_solution_summary(self):
        """Print summary of the solution"""
        if not self.assignments:
            print("No solution to display.")
            return
        
        print("\n" + "="*80)
        print("SOLUTION SUMMARY")
        print("="*80)
        
        # Count by session type
        lecture_count = sum(1 for s in self.assignments.keys() if s.session_type == "Lecture")
        lab_count = sum(1 for s in self.assignments.keys() if s.session_type == "Lab")
        tutorial_count = sum(1 for s in self.assignments.keys() if s.session_type == "Tutorial")
        
        print(f"\n📊 Sessions Scheduled:")
        print(f"  Lectures:  {lecture_count}")
        print(f"  Labs:      {lab_count}")
        print(f"  Tutorials: {tutorial_count}")
        print(f"  TOTAL:     {len(self.assignments)}")
        
        # Count by level
        print(f"\n📚 By Level:")
        levels = sorted(set(s.course.level for s in self.assignments.keys()))
        for level in levels:
            level_sessions = [s for s in self.assignments.keys() if s.course.level == level]
            print(f"  Level {level}: {len(level_sessions)} sessions")
        
        # Count by day
        print(f"\n📅 By Day:")
        day_counts = {}
        for assignment in self.assignments.values():
            day = assignment[0].day
            day_counts[day] = day_counts.get(day, 0) + 1
        
        for day in ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday']:
            count = day_counts.get(day, 0)
            bar = "█" * (count // 5)
            print(f"  {day:12}: {count:3} sessions {bar}")
        
        print("="*80)

if __name__ == "__main__":
    # Test the enhanced solver
    from enhanced_data_loader import EnhancedDataLoader
    
    print("Testing Enhanced CSP Solver")
    print("="*80)
    
    # Load data (Level 1 only, limited sessions for testing)
    loader = EnhancedDataLoader()
    loader.load_all_data(level_filter=1, max_sessions=30)
    
    # Create solver
    solver = EnhancedCSPSolver(
        class_sessions=loader.get_class_sessions(),
        instructors=loader.get_instructors(),
        rooms=loader.get_rooms(),
        timeslots=loader.get_timeslots()
    )
    
    # Solve
    success = solver.solve_with_distribution(timeout_seconds=60)
    
    if success:
        solver.print_solution_summary()
        
        # Export to DataFrame
        df = solver.export_to_dataframe()
        print("\n" + "="*80)
        print("SAMPLE SCHEDULE (First 10 entries)")
        print("="*80)
        print(df.head(10).to_string(index=False))
