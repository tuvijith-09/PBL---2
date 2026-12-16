
import pandas as pd
import os
from generator import generate_students

file_path = "virtual_students/virtual_students.csv"

if os.path.exists(file_path):

    df = pd.read_csv(file_path)
    print("Existing virtual students loaded successfully!")

else:

    students = generate_students()

    student_data = [student.to_dict() for student in students]

    df = pd.DataFrame(student_data)

    df.to_csv(file_path, index=False)

    print("New virtual students generated successfully!")

print("\nTotal Students:", len(df))

print("\nFirst 10 Students:")
print(df.head(10))

print("\nStudent Distribution:")
print(df.groupby(["year", "division"]).size())

print("\nBatch Distribution:")
print(df.groupby(["year", "division", "batch"]).size())

print("\nCanteen Preference Distribution:")
print(df["canteen_preference"].value_counts())

print("\nAverage Walking Speed:")
print(round(df["walking_speed"].mean(), 2), "m/s")

print("\nAverage Transition Delay:")
print(round(df["transition_delay"].mean(), 2), "seconds")
