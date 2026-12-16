
from student import Student
import random


def generate_students():

    students = []

    groups = [
        (2, "B", "B1", 25),
        (2, "B", "B2", 25),
        (2, "B", "B3", 25),

        (2, "C", "C1", 25),
        (2, "C", "C2", 25),
        (2, "C", "C3", 25),

        (3, "B", "B1", 25),
        (3, "B", "B2", 25),
        (3, "B", "B3", 25),

        (3, "C", "C1", 25),
        (3, "C", "C2", 25),
        (3, "C", "C3", 25)
    ]

    preferences = ["low", "medium", "high"]

    student_id = 1

    for year, division, batch, count in groups:

        for roll_no in range(1, count + 1):

            student = Student(
                student_id=f"VS{student_id:03d}",
                department="CSE",
                year=year,
                division=division,
                batch=batch,
                roll_no=roll_no,
                walking_speed=round(random.uniform(0.9, 1.5), 2),
                canteen_preference=random.choice(preferences),
                transition_delay=random.randint(0, 60)
            )

            students.append(student)
            student_id += 1

    return students
