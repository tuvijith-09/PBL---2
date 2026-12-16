
class Student:

    def __init__(
        self,
        student_id,
        department,
        year,
        division,
        batch,
        roll_no,
        walking_speed,
        canteen_preference,
        transition_delay
    ):
        self.student_id = student_id
        self.department = department
        self.year = year
        self.division = division
        self.batch = batch
        self.roll_no = roll_no
        self.walking_speed = walking_speed
        self.canteen_preference = canteen_preference
        self.transition_delay = transition_delay

    def to_dict(self):
        return {
            "student_id": self.student_id,
            "department": self.department,
            "year": self.year,
            "division": self.division,
            "batch": self.batch,
            "roll_no": self.roll_no,
            "walking_speed": self.walking_speed,
            "canteen_preference": self.canteen_preference,
            "transition_delay": self.transition_delay
        }
