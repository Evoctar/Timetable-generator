# run_enhanced_timetable.py
"""
Practical example: Generate timetable with lectures, labs, and tutorials
"""

from enhanced_data_loader import EnhancedDataLoader
from enhanced_csp_solver import EnhancedCSPSolver
import random
import pandas as pd

def auto_patch_instructors(class_sessions, instructors):
    """Automatically assign instructors to courses without qualified instructors"""
    print("\n" + "="*80)
    print("AUTO-PATCHING INSTRUCTOR QUALIFICATIONS")
    print("="*80)
    
    patched_courses = set()
    
    for session in class_sessions:
        course_code = session.course.course_code
        
        # Check if any instructor is qualified
        qualified = [i for i in instructors if course_code in i.qualified_courses]
        
        if not qualified:
            # Assign 3 random instructors to this course
            candidates = random.sample(instructors, min(len(instructors), 3))
            for instr in candidates:
                if course_code not in instr.qualified_courses:
                    instr.qualified_courses.append(course_code)
            patched_courses.add(course_code)
    
    if patched_courses:
        print(f"⚠️  Auto-patched {len(patched_courses)} courses with random instructors")
        print(f"   Sample: {list(patched_courses)[:5]}")
    else:
        print("✓ All courses have qualified instructors")
    
    print("="*80)

def main():
    print("="*80)
    print("ENHANCED TIMETABLE GENERATOR")
    print("Lectures + Labs + Tutorials for Each Section")
    print("="*80)
    
    # Configuration
    LEVEL_FILTER = 1  # Only schedule Level 1 (change to None for all levels)
    MAX_SESSIONS = 100  # Limit for testing (change to None for all)
    TIMEOUT = 180  # seconds
    
    print(f"\nConfiguration:")
    print(f"  Level Filter: {LEVEL_FILTER if LEVEL_FILTER else 'All levels'}")
    print(f"  Max Sessions: {MAX_SESSIONS if MAX_SESSIONS else 'Unlimited'}")
    print(f"  Timeout: {TIMEOUT} seconds")
    
    # Step 1: Load data
    print("\n" + "="*80)
    print("STEP 1: LOADING DATA")
    print("="*80)
    
    loader = EnhancedDataLoader()
    loader.load_all_data(level_filter=LEVEL_FILTER, max_sessions=MAX_SESSIONS)
    
    # Step 2: Auto-patch instructors
    auto_patch_instructors(loader.get_class_sessions(), loader.get_instructors())
    
    # Step 3: Create solver
    print("\n" + "="*80)
    print("STEP 2: CREATING CSP SOLVER")
    print("="*80)
    
    solver = EnhancedCSPSolver(
        class_sessions=loader.get_class_sessions(),
        instructors=loader.get_instructors(),
        rooms=loader.get_rooms(),
        timeslots=loader.get_timeslots()
    )
    
    # Step 4: Solve
    print("\n" + "="*80)
    print("STEP 3: SOLVING")
    print("="*80)
    
    success = solver.solve_with_distribution(timeout_seconds=TIMEOUT)
    
    # Step 5: Display results
    if success:
        print("\n" + "="*80)
        print("STEP 4: RESULTS")
        print("="*80)
        
        # Print summary
        solver.print_solution_summary()
        
        # Export to DataFrame
        df = solver.export_to_dataframe()
        
        # Display sample
        print("\n" + "="*80)
        print("SAMPLE SCHEDULE (First 20 entries)")
        print("="*80)
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        print(df.head(20).to_string(index=False))
        
        # Save to CSV
        output_file = 'enhanced_timetable_output.csv'
        df.to_csv(output_file, index=False)
        print(f"\n✅ Full schedule saved to: {output_file}")
        
        # Statistics
        print("\n" + "="*80)
        print("STATISTICS")
        print("="*80)
        
        print(f"\n📊 Session Type Distribution:")
        session_counts = df['Session Type'].value_counts()
        for session_type, count in session_counts.items():
            percentage = (count / len(df)) * 100
            print(f"  {session_type:10}: {count:3} ({percentage:5.1f}%)")
        
        print(f"\n📚 Courses Scheduled:")
        unique_courses = df['Course Code'].nunique()
        print(f"  Unique courses: {unique_courses}")
        
        print(f"\n👥 Sections Scheduled:")
        unique_sections = df['Section'].nunique()
        print(f"  Unique sections: {unique_sections}")
        
        print(f"\n🏫 Room Utilization:")
        room_usage = df.groupby('Room Type').size()
        for room_type, count in room_usage.items():
            print(f"  {room_type:10} rooms: {count:3} sessions")
        
        # Check for conflicts
        print(f"\n🔍 Conflict Check:")
        
        # Section conflicts (same section, same time)
        section_conflicts = df.groupby(['Section', 'Day', 'Time']).size()
        section_conflicts = section_conflicts[section_conflicts > 1]
        if len(section_conflicts) > 0:
            print(f"  ❌ Section conflicts found: {len(section_conflicts)}")
            print(section_conflicts.head())
        else:
            print(f"  ✅ No section conflicts")
        
        # Room conflicts (same room, same time)
        room_conflicts = df.groupby(['Room', 'Day', 'Time']).size()
        room_conflicts = room_conflicts[room_conflicts > 1]
        if len(room_conflicts) > 0:
            print(f"  ❌ Room conflicts found: {len(room_conflicts)}")
            print(room_conflicts.head())
        else:
            print(f"  ✅ No room conflicts")
        
        # Instructor conflicts (same instructor, same time)
        instructor_conflicts = df.groupby(['Instructor', 'Day', 'Time']).size()
        instructor_conflicts = instructor_conflicts[instructor_conflicts > 1]
        if len(instructor_conflicts) > 0:
            print(f"  ❌ Instructor conflicts found: {len(instructor_conflicts)}")
            print(instructor_conflicts.head())
        else:
            print(f"  ✅ No instructor conflicts")
        
        print("\n" + "="*80)
        print("✅ TIMETABLE GENERATION COMPLETE!")
        print("="*80)
        
    else:
        print("\n" + "="*80)
        print("❌ TIMETABLE GENERATION FAILED")
        print("="*80)
        
        print(f"\nPartial solution: {len(solver.assignments)}/{len(loader.get_class_sessions())} sessions")
        
        print("\nPossible reasons:")
        print("  1. Not enough qualified instructors (try auto-patching)")
        print("  2. Not enough rooms (especially lab rooms)")
        print("  3. Too many sessions for available timeslots")
        print("  4. Timeout too short (increase timeout)")
        print("  5. Conflicting constraints")
        
        print("\nSuggestions:")
        print("  1. Reduce MAX_SESSIONS for testing")
        print("  2. Schedule one level at a time (set LEVEL_FILTER)")
        print("  3. Increase TIMEOUT")
        print("  4. Add more rooms or timeslots")
        print("  5. Use OR-Tools for large instances (1000+ sessions)")

if __name__ == "__main__":
    main()
