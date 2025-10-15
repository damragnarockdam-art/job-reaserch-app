from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

def create_student_schedule(student_info):
    """
    Create a PDF schedule for a student
    """
    filename = f"{student_info['prenom'].lower()}_{student_info['nom'].lower()}_schedule.pdf"
    
    # Create a canvas
    c = canvas.Canvas(filename, pagesize=letter)
    width, height = letter
    
    # Title
    c.setFont("Helvetica-Bold", 24)
    c.drawCentredString(width/2.0, height - 50, f"Schedule for {student_info['prenom']} {student_info['nom']}")
    
    # Student info
    c.setFont("Helvetica", 14)
    y_position = height - 100
    c.drawString(50, y_position, f"Student Code: {student_info['code']}")
    y_position -= 20
    c.drawString(50, y_position, f"Class: {student_info['classe']}")
    y_position -= 40
    
    # Schedule table
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y_position, "Weekly Schedule")
    y_position -= 30
    
    # Table headers
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y_position, "Time")
    c.drawString(150, y_position, "Monday")
    c.drawString(250, y_position, "Tuesday")
    c.drawString(350, y_position, "Wednesday")
    c.drawString(450, y_position, "Thursday")
    c.drawString(550, y_position, "Friday")
    y_position -= 20
    
    # Table lines
    c.line(40, y_position + 10, width - 40, y_position + 10)
    
    # Schedule content (sample data)
    schedule_data = [
        ("08:00-09:00", "Math", "English", "Science", "Math", "PE"),
        ("09:00-10:00", "English", "Math", "PE", "Science", "History"),
        ("10:00-11:00", "Science", "History", "Math", "English", "Science"),
        ("11:00-11:20", "Break", "Break", "Break", "Break", "Break"),
        ("11:20-12:20", "History", "Science", "English", "History", "Math"),
        ("12:20-13:20", "Lunch", "Lunch", "Lunch", "Lunch", "Lunch"),
        ("13:20-14:20", "PE", "Art", "Music", "Geography", "Computer"),
        ("14:20-15:20", "Art", "Geography", "Computer", "PE", "Art"),
    ]
    
    c.setFont("Helvetica", 10)
    for time, mon, tue, wed, thu, fri in schedule_data:
        c.drawString(50, y_position, time)
        c.drawString(150, y_position, mon)
        c.drawString(250, y_position, tue)
        c.drawString(350, y_position, wed)
        c.drawString(450, y_position, thu)
        c.drawString(550, y_position, fri)
        y_position -= 15
    
    # Footer
    c.setFont("Helvetica", 10)
    c.drawString(50, 50, f"Generated on: {student_info.get('date', '2025-01-01')}")
    c.drawRightString(width - 50, 50, "School Management System")
    
    # Save the PDF
    c.save()
    print(f"Created schedule for {student_info['prenom']} {student_info['nom']}: {filename}")
    return filename

def generate_all_schedules():
    """
    Generate schedules for all students
    """
    # Sample student data - replace with your actual student data
    students = [
        {"nom": "Aloui", "prenom": "Ahmed", "code": "123456789012345", "classe": "5 A", "date": "2025-01-01"},
        {"nom": "Zahra", "prenom": "Fatima", "code": "987654321098765", "classe": "3 B", "date": "2025-01-01"},
        {"nom": "Mohamed", "prenom": "Youssef", "code": "456789123456789", "classe": "6 A", "date": "2025-01-01"},
        {"nom": "Souad", "prenom": "Leila", "code": "789123456789123", "classe": "4 A", "date": "2025-01-01"},
        {"nom": "Ali", "prenom": "Karim", "code": "321654987012345", "classe": "3 A", "date": "2025-01-01"},
    ]
    
    # Create directory for schedules if it doesn't exist
    if not os.path.exists("schedules"):
        os.makedirs("schedules")
    
    # Change to schedules directory
    os.chdir("schedules")
    
    for student in students:
        create_student_schedule(student)
    
    print("\nAll schedules generated successfully!")
    print("Now upload these PDF files to your Appwrite storage bucket.")

if __name__ == "__main__":
    generate_all_schedules()