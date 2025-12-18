"""
Enhanced PDF Timetable Generator
Creates a grid-style timetable with days/timeslots on left, levels on top
Shows lectures, labs, and tutorials in each cell
"""

from reportlab.lib.pagesizes import letter, landscape, A4, A3
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from io import BytesIO
import pandas as pd
import time

def create_enhanced_timetable_pdf(dataframe, output_filename=None):
    """
    Create a grid-style PDF timetable
    
    Format:
    - Rows: Days and Timeslots
    - Columns: Levels (1, 2, 3, 4)
    - Cells: Course Code + Session Type (Lec/Lab/Tut)
    """
    
    # Use BytesIO if no filename provided (for Streamlit)
    if output_filename:
        buffer = output_filename
    else:
        buffer = BytesIO()
    
    # Use A3 landscape for more space
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A3), 
                           rightMargin=0.5*inch, leftMargin=0.5*inch,
                           topMargin=0.5*inch, bottomMargin=0.5*inch)
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1565c0'),
        spaceAfter=20,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    elements.append(Paragraph("CSIT Department Timetable", title_style))
    elements.append(Paragraph(f"Generated: {time.strftime('%Y-%m-%d %H:%M')}", styles['Normal']))
    elements.append(Spacer(1, 0.3*inch))
    
    # Get unique levels
    levels = sorted(dataframe['Level'].unique())
    
    # Create timetable for each level separately (one per page)
    for level in levels:
        level_df = dataframe[dataframe['Level'] == level]
        
        # Level header
        level_header = Paragraph(f"<b>Level {level}</b>", styles['Heading2'])
        elements.append(level_header)
        elements.append(Spacer(1, 0.1*inch))
        
        # Create grid
        table_data = create_timetable_grid(level_df, level)
        
        if table_data:
            # Create table
            t = Table(table_data)
            
            # Style the table
            t.setStyle(TableStyle([
                # Header row (days)
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1976d2')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                
                # Time column (first column)
                ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#e3f2fd')),
                ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 1), (0, -1), 8),
                ('ALIGN', (0, 1), (0, -1), 'CENTER'),
                
                # All cells
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('FONTSIZE', (1, 1), (-1, -1), 7),
                ('LEFTPADDING', (0, 0), (-1, -1), 3),
                ('RIGHTPADDING', (0, 0), (-1, -1), 3),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ]))
            
            elements.append(t)
        else:
            elements.append(Paragraph(f"No classes scheduled for Level {level}", styles['Normal']))
        
        # Page break after each level
        if level != levels[-1]:
            elements.append(PageBreak())
    
    # Build PDF
    doc.build(elements)
    
    if isinstance(buffer, BytesIO):
        buffer.seek(0)
        return buffer
    else:
        return None

def create_timetable_grid(level_df, level):
    """
    Create a grid with:
    - Rows: Timeslots
    - Columns: Days
    - Cells: Course info (Code + Type + Section)
    """
    
    # Define days and timeslots
    days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday']
    timeslots = [
        "9:00 AM - 10:30 AM",
        "10:45 AM - 12:15 PM",
        "12:30 PM - 2:00 PM",
        "2:15 PM - 3:45 PM"
    ]
    
    # Create header row: [Time] + [Days]
    header = ['Time'] + days
    table_data = [header]
    
    # Create rows for each timeslot
    for timeslot in timeslots:
        row = [timeslot]  # First column is the time
        
        for day in days:
            # Get all classes for this day and timeslot
            classes = level_df[
                (level_df['Day'] == day) & 
                (level_df['Time'] == timeslot)
            ]
            
            # Format cell content
            cell_content = format_cell_content(classes)
            row.append(cell_content)
        
        table_data.append(row)
    
    return table_data

def format_cell_content(classes_df):
    """
    Format the content of a timetable cell
    Shows: Course Code + Type + Section
    
    Example:
    PHY 113 (Lec) SEC1-1
    CSC 111 (Lab) SEC2-1
    """
    if classes_df.empty:
        return ""
    
    lines = []
    for _, row in classes_df.iterrows():
        # Handle both 'Course Code' and 'Course ID' column names
        if 'Course Code' in row:
            course_code = row['Course Code']
        elif 'Course ID' in row:
            course_code = row['Course ID']
        else:
            course_code = "Unknown"
        
        # Handle both 'Session Type' and 'Room Type' (fallback)
        if 'Session Type' in row:
            session_type = row['Session Type']
        elif 'Room Type' in row:
            session_type = 'Lab' if row['Room Type'] == 'Lab' else 'Lecture'
        else:
            session_type = 'Lecture'
        
        # Handle Section column (may not exist in original app)
        if 'Section' in row:
            section = row['Section']
        else:
            section = ""
        
        # Abbreviate session type
        type_abbr = {
            'Lecture': 'Lec',
            'Lab': 'Lab',
            'Tutorial': 'Tut'
        }.get(session_type, session_type[:3])
        
        # Format: "COURSE (TYPE) SECTION" or just "COURSE (TYPE)" if no section
        if section:
            line = f"{course_code} ({type_abbr})\n{section}"
        else:
            line = f"{course_code} ({type_abbr})"
        lines.append(line)
    
    return "\n\n".join(lines)

def create_multi_level_timetable_pdf(dataframe, output_filename=None):
    """
    Create a grid-style PDF with all levels side-by-side
    
    Format:
    - Rows: Days and Timeslots
    - Columns: Level 1, Level 2, Level 3, Level 4
    - Cells: Course Code + Session Type
    """
    
    # Use BytesIO if no filename provided
    if output_filename:
        buffer = output_filename
    else:
        buffer = BytesIO()
    
    # Use A3 landscape for more space
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A3),
                           rightMargin=0.3*inch, leftMargin=0.3*inch,
                           topMargin=0.5*inch, bottomMargin=0.5*inch)
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1565c0'),
        spaceAfter=20,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    elements.append(Paragraph("CSIT Department Master Timetable", title_style))
    elements.append(Paragraph(f"Generated: {time.strftime('%Y-%m-%d %H:%M')}", styles['Normal']))
    elements.append(Spacer(1, 0.2*inch))
    
    # Get unique levels
    levels = sorted(dataframe['Level'].unique())
    
    # Define days and timeslots
    days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday']
    timeslots = [
        "9:00 AM - 10:30 AM",
        "10:45 AM - 12:15 PM",
        "12:30 PM - 2:00 PM",
        "2:15 PM - 3:45 PM"
    ]
    
    # Create table for each day
    for day in days:
        # Day header
        day_header = Paragraph(f"<b>{day.upper()}</b>", styles['Heading3'])
        elements.append(day_header)
        elements.append(Spacer(1, 0.05*inch))
        
        # Create header: [Time] + [Level 1] + [Level 2] + [Level 3] + [Level 4]
        header = ['Time'] + [f'Level {level}' for level in levels]
        table_data = [header]
        
        # Create rows for each timeslot
        for timeslot in timeslots:
            row = [timeslot.replace(' - ', '\n')]  # Time in first column
            
            for level in levels:
                # Get classes for this level, day, and timeslot
                classes = dataframe[
                    (dataframe['Level'] == level) &
                    (dataframe['Day'] == day) &
                    (dataframe['Time'] == timeslot)
                ]
                
                # Format cell content
                cell_content = format_cell_content_compact(classes)
                row.append(cell_content)
            
            table_data.append(row)
        
        # Create table
        col_widths = [1.2*inch] + [2.0*inch] * len(levels)
        t = Table(table_data, colWidths=col_widths)
        
        # Style the table
        t.setStyle(TableStyle([
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1976d2')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            
            # Time column
            ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#e3f2fd')),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 1), (0, -1), 7),
            ('ALIGN', (0, 1), (0, -1), 'CENTER'),
            
            # All cells
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTSIZE', (1, 1), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 2),
            ('RIGHTPADDING', (0, 0), (-1, -1), 2),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ]))
        
        elements.append(t)
        elements.append(Spacer(1, 0.2*inch))
    
    # Build PDF
    doc.build(elements)
    
    if isinstance(buffer, BytesIO):
        buffer.seek(0)
        return buffer
    else:
        return None

def format_cell_content_compact(classes_df):
    """
    Format cell content in compact form
    Shows: Course Code (Type)
    
    Example:
    PHY 113 (Lec)
    CSC 111 (Lab)
    MTH 111 (Tut)
    """
    if classes_df.empty:
        return ""
    
    lines = []
    for _, row in classes_df.iterrows():
        # Handle both 'Course Code' and 'Course ID' column names
        if 'Course Code' in row:
            course_code = row['Course Code']
        elif 'Course ID' in row:
            course_code = row['Course ID']
        else:
            course_code = "Unknown"
        
        # Handle both 'Session Type' and 'Room Type' (fallback)
        if 'Session Type' in row:
            session_type = row['Session Type']
        elif 'Room Type' in row:
            # Infer from room type if session type not available
            session_type = 'Lab' if row['Room Type'] == 'Lab' else 'Lecture'
        else:
            session_type = 'Lecture'
        
        # Abbreviate session type
        type_abbr = {
            'Lecture': 'L',
            'Lab': 'B',
            'Tutorial': 'T'
        }.get(session_type, session_type[0])
        
        # Format: "COURSE (TYPE)"
        line = f"{course_code}({type_abbr})"
        lines.append(line)
    
    return "\n".join(lines)

if __name__ == "__main__":
    # Test with sample data
    import pandas as pd
    
    # Create sample data
    sample_data = {
        'Level': [1, 1, 1, 1, 2, 2],
        'Section': ['SEC1-1', 'SEC1-1', 'SEC2-1', 'SEC2-1', 'SEC1-2', 'SEC1-2'],
        'Course Code': ['PHY 113', 'PHY 113', 'CSC 111', 'CSC 111', 'CSC 221', 'CSC 221'],
        'Course Name': ['Physics 1', 'Physics 1', 'Programming', 'Programming', 'OS', 'OS'],
        'Session Type': ['Lecture', 'Lab', 'Lecture', 'Tutorial', 'Lecture', 'Lab'],
        'Day': ['Sunday', 'Monday', 'Sunday', 'Tuesday', 'Sunday', 'Monday'],
        'Time': ['9:00 AM - 10:30 AM', '10:45 AM - 12:15 PM', '9:00 AM - 10:30 AM', 
                 '12:30 PM - 2:00 PM', '10:45 AM - 12:15 PM', '12:30 PM - 2:00 PM'],
        'Room': ['R101', 'Lab-A', 'R102', 'R103', 'R201', 'Lab-B'],
        'Instructor': ['Dr. Ahmed', 'Dr. Ahmed', 'Ms. Sara', 'Dr. Omar', 'Dr. Ali', 'Dr. Ali'],
        'Students': [28, 28, 29, 29, 27, 27]
    }
    
    df = pd.DataFrame(sample_data)
    
    # Test both formats
    print("Creating enhanced timetable PDF (one level per page)...")
    create_enhanced_timetable_pdf(df, 'test_timetable_enhanced.pdf')
    print("✓ Created: test_timetable_enhanced.pdf")
    
    print("\nCreating multi-level timetable PDF (all levels side-by-side)...")
    create_multi_level_timetable_pdf(df, 'test_timetable_multilevel.pdf')
    print("✓ Created: test_timetable_multilevel.pdf")
    
    print("\n✅ PDF generation test complete!")
