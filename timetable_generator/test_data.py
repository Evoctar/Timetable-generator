from data_loader import DataLoader

def test_data_loading():
    print("Testing data loading...")
    loader = DataLoader("data")
    data = loader.load_all_data()
    
    print("\n=== DATA SUMMARY ===")
    print(f"Courses: {len(data['courses'])}")
    print(f"Instructors: {len(data['instructors'])}")
    print(f"Rooms: {len(data['rooms'])}")
    print(f"Sections: {len(data['sections'])}")
    print(f"TimeSlots: {len(data['timeslots'])}")
    
    print("\n=== SAMPLE DATA ===")
    if data['courses']:
        print(f"First course: {data['courses'][0]}")
    if data['instructors']:
        print(f"First instructor: {data['instructors'][0]}")
        print(f"Qualified courses: {data['instructors'][0].qualified_courses}")
    if data['rooms']:
        print(f"First room: {data['rooms'][0]}")
    if data['sections']:
        print(f"First section: {data['sections'][0]}")
    if data['timeslots']:
        print(f"First timeslot: {data['timeslots'][0]}")

if __name__ == "__main__":
    test_data_loading()