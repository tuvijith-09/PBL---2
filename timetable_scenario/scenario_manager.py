
import pandas as pd
import os
import re

from timetable_scenario.student_assignment_manager import (
    generate_student_assignments,
    save_student_assignments
)

from timetable_scenario.validate_scenario import (
    check_classroom_conflicts,
    check_faculty_conflicts,
    check_student_conflicts,
    check_practical_sessions
)


class ScenarioManager:

    TIME_SLOTS = [
        "9:00 - 9:55",
        "9:55 - 10:50",
        "10:50 - 11:45",
        "11:45 - 12:40",
        "12:40 - 1:35",
        "1:35- 2:30",
        "2:30 - 3:25",
        "3:25 - 4:20"
    ]

    def __init__(
        self,
        timetable_path,
        students_path="virtual_students/virtual_students.csv"
    ):

        self.original_timetable = pd.read_csv(timetable_path)
        self.current_scenario = self.original_timetable.copy()
        self.students_path = students_path

        print("Original timetable loaded successfully!")
        print("Total timetable entries:", len(self.original_timetable))

    # --------------------------------------------------
    # RESET SCENARIO
    # --------------------------------------------------

    def reset_scenario(self):

        self.current_scenario = self.original_timetable.copy()
        print("Scenario reset successfully.")

    # --------------------------------------------------
    # FIND A SPECIFIC CLASS
    # --------------------------------------------------

    def find_class(self, year, division, day, time_slot, entry):

        return self.current_scenario[
            (self.current_scenario["year"] == year) &
            (self.current_scenario["division"] == division) &
            (self.current_scenario["day"] == day) &
            (self.current_scenario["time_slot"] == time_slot) &
            (self.current_scenario["entry"] == entry)
        ]

    # --------------------------------------------------
    # CHECK WHETHER A CLASS IS PRACTICAL
    # --------------------------------------------------

    def is_practical(self, matching_rows):

        return (
            not matching_rows.empty and
            str(matching_rows.iloc[0]["entry_type"]).lower()
            == "practical"
        )

    # --------------------------------------------------
    # CHANGE REGULAR CLASSROOM
    # --------------------------------------------------

    def change_room(
        self, year, division, day, time_slot, entry, new_room
    ):

        matching_rows = self.find_class(
            year, division, day, time_slot, entry
        )

        if matching_rows.empty:
            print("Class not found!")
            return False

        if self.is_practical(matching_rows):
            print("This is a lab. Use change_lab_room() instead.")
            return False

        original_rooms = self.current_scenario.loc[
            matching_rows.index, "classroom"
        ].copy()

        self.current_scenario.loc[
            matching_rows.index, "classroom"
        ] = new_room

        conflicts = check_classroom_conflicts(
            self.current_scenario
        )

        if len(conflicts) > 0:

            self.current_scenario.loc[
                matching_rows.index, "classroom"
            ] = original_rooms

            print("\nCLASSROOM CHANGE REJECTED!")
            print("Classroom conflicts:", len(conflicts))
            print("Original classroom restored.")

            return False

        print(f"Classroom changed to {new_room} successfully.")
        return True

    # --------------------------------------------------
    # CHANGE REGULAR CLASS TIMING
    # --------------------------------------------------

    def change_time(
        self, year, division, day, time_slot, entry, new_time
    ):

        matching_rows = self.find_class(
            year, division, day, time_slot, entry
        )

        if matching_rows.empty:
            print("Class not found!")
            return False

        if self.is_practical(matching_rows):
            print("This is a lab. Use move_lab_session() instead.")
            return False

        original_times = self.current_scenario.loc[
            matching_rows.index, "time_slot"
        ].copy()

        self.current_scenario.loc[
            matching_rows.index, "time_slot"
        ] = new_time

        assignments = self.generate_scenario_assignments()

        classroom_conflicts = check_classroom_conflicts(
            self.current_scenario
        )

        faculty_conflicts = check_faculty_conflicts(
            self.current_scenario
        )

        student_conflicts = check_student_conflicts(
            assignments
        )

        if (
            len(classroom_conflicts) > 0
            or len(faculty_conflicts) > 0
            or len(student_conflicts) > 0
        ):

            self.current_scenario.loc[
                matching_rows.index, "time_slot"
            ] = original_times

            print("\nCLASS TIMING CHANGE REJECTED!")
            print("Classroom conflicts:", len(classroom_conflicts))
            print("Faculty conflicts:", len(faculty_conflicts))
            print("Student conflicts:", len(student_conflicts))
            print("Original timing has been restored.")

            return False

        print(f"\nClass time changed to {new_time} successfully.")
        return True

    # --------------------------------------------------
    # CANCEL A NON-LAB CLASS
    # --------------------------------------------------

    
    # --------------------------------------------------
    # CANCEL A NON-LAB CLASS SAFELY
    # --------------------------------------------------

    def cancel_class(
        self,
        year,
        division,
        day,
        time_slot,
        entry,
        replacement_type="free",
        replacement_subject=None
    ):

        # STEP 1: Find the class
        matching_rows = self.find_class(
            year, division, day, time_slot, entry
        )

        if matching_rows.empty:
            print("Class not found!")
            return False

        # We expect exactly one timetable record.
        if len(matching_rows) != 1:
            print("Multiple matching records found!")
            print("Cancellation stopped to avoid data loss.")
            return False

        # STEP 2: Prevent cancellation of practical classes
        if self.is_practical(matching_rows):
            print("This is a lab. Use cancel_lab_session() instead.")
            return False

        # STEP 3: Validate replacement type
        replacement_type = str(replacement_type).strip().lower()

        allowed_types = [
            "free", "self_study", "subject", "activity"
        ]

        if replacement_type not in allowed_types:
            print("Invalid replacement type!")
            return False

        if replacement_type == "subject" and not replacement_subject:
            print("Please provide the replacement subject!")
            return False

        # STEP 4: Create a backup before modifying anything
        original_scenario = self.current_scenario.copy(deep=True)

        try:

            original_class = matching_rows.iloc[0].copy()

            # STEP 5: Remove the original class
            self.current_scenario = self.current_scenario.drop(
                matching_rows.index
            )

            # STEP 6: Add the replacement if required
            if replacement_type != "free":

                new_row = original_class.copy()

                if replacement_type == "self_study":

                    new_row["entry"] = "SELF_STUDY"
                    new_row["subject"] = "Self Study"
                    new_row["faculty"] = "None"
                    new_row["entry_type"] = "self_study"

                elif replacement_type == "subject":

                    new_row["entry"] = replacement_subject
                    new_row["subject"] = replacement_subject
                    new_row["faculty"] = "To Be Assigned"
                    new_row["entry_type"] = "theory"

                elif replacement_type == "activity":

                    new_row["entry"] = "ACTIVITY"
                    new_row["subject"] = "Activity / Mentoring"
                    new_row["faculty"] = "To Be Assigned"
                    new_row["entry_type"] = "activity"

                self.current_scenario = pd.concat(
                    [
                        self.current_scenario,
                        pd.DataFrame([new_row])
                    ],
                    ignore_index=True
                )

            # STEP 7: Regenerate student assignments
            assignments = self.generate_scenario_assignments()

            # STEP 8: Perform all validations
            classroom_conflicts = check_classroom_conflicts(
                self.current_scenario
            )

            # Ignore unassigned faculty placeholders.
            # Actual faculty conflicts will be checked once
            # a faculty member is assigned.
            faculty_timetable = self.current_scenario[
                ~self.current_scenario["faculty"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.lower()
                .isin(["", "none", "nan", "to be assigned", "tba"])
            ]

            faculty_conflicts = check_faculty_conflicts(
                faculty_timetable
            )

            student_conflicts = check_student_conflicts(
                assignments
            )

            practical_conflicts = check_practical_sessions(
                self.current_scenario
            )

            print("\n========== CANCELLATION VALIDATION ==========")
            print("Classroom conflicts:", len(classroom_conflicts))
            print("Faculty conflicts:", len(faculty_conflicts))
            print("Student conflicts:", len(student_conflicts))
            print("Practical conflicts:", len(practical_conflicts))

            # STEP 9: Reject modification if any conflict exists
            if (
                len(classroom_conflicts) > 0
                or len(faculty_conflicts) > 0
                or len(student_conflicts) > 0
                or len(practical_conflicts) > 0
            ):

                self.current_scenario = original_scenario

                print("\nCANCELLATION REJECTED!")
                print("Conflicts detected in modified timetable.")
                print("Original scenario has been restored.")

                return False

            # STEP 10: Accept modification
            print("\nCLASS CANCELLATION ACCEPTED!")

            if replacement_type == "free":
                print("The time slot is now free.")

            elif replacement_type == "self_study":
                print("Class replaced with Self Study.")

            elif replacement_type == "subject":
                print("Class replaced with:", replacement_subject)

            elif replacement_type == "activity":
                print("Class replaced with Activity / Mentoring.")

            return True

        except Exception as error:

            # Restore original data if something goes wrong
            self.current_scenario = original_scenario

            print("\nCANCELLATION FAILED!")
            print("Error:", error)
            print("Original scenario has been restored.")

            return False

    # --------------------------------------------------
    # NORMALIZE TIME SLOT
    # --------------------------------------------------

    def normalize_time(self, time_slot):

        return re.sub(
            r"\s*-\s*",
            " - ",
            str(time_slot).strip()
        )

    # --------------------------------------------------
    # FIND BOTH PERIODS OF A LAB
    # --------------------------------------------------

    def find_lab_session(
        self, year, division, day, subject, batch
    ):

        matching_rows = self.current_scenario[
            (self.current_scenario["year"] == year) &
            (self.current_scenario["division"] == division) &
            (self.current_scenario["day"] == day) &
            (self.current_scenario["subject"] == subject) &
            (self.current_scenario["batch"] == batch) &
            (self.current_scenario["entry_type"] == "practical")
        ].copy()

        if len(matching_rows) != 2:
            print(
                "Lab session not found or does not contain "
                "exactly two periods."
            )
            return None

        def get_time_order(slot):

            normalized_slot = self.normalize_time(slot)

            for i, standard_slot in enumerate(self.TIME_SLOTS):

                if self.normalize_time(standard_slot) == normalized_slot:
                    return i

            raise ValueError(f"Unknown time slot: {slot}")

        try:
            matching_rows["_time_order"] = (
                matching_rows["time_slot"].apply(get_time_order)
            )

        except ValueError as error:
            print(error)
            return None

        matching_rows = matching_rows.sort_values("_time_order")

        first_period = matching_rows.iloc[0]["_time_order"]
        second_period = matching_rows.iloc[1]["_time_order"]

        if second_period != first_period + 1:
            print("The two lab periods are not consecutive!")
            return None

        return matching_rows.drop(columns=["_time_order"])

    # --------------------------------------------------
    # MOVE BOTH PERIODS OF A LAB SAFELY
    # --------------------------------------------------

    def move_lab_session(
        self,
        year,
        division,
        day,
        subject,
        batch,
        new_first_time_slot
    ):

        matching_rows = self.find_lab_session(
            year, division, day, subject, batch
        )

        if matching_rows is None:
            return False

        normalized_new_time = self.normalize_time(
            new_first_time_slot
        )

        matching_slot_index = next(
            (
                i for i, slot in enumerate(self.TIME_SLOTS)
                if self.normalize_time(slot) == normalized_new_time
            ),
            None
        )

        if matching_slot_index is None:
            print("Invalid new time slot!")
            return False

        if matching_slot_index + 1 >= len(self.TIME_SLOTS):
            print("There is no consecutive period after this time!")
            return False

        first_slot = self.TIME_SLOTS[matching_slot_index]
        second_slot = self.TIME_SLOTS[matching_slot_index + 1]

        original_times = self.current_scenario.loc[
            matching_rows.index, "time_slot"
        ].copy()

        sorted_rows = matching_rows.copy()

        sorted_rows["_order"] = sorted_rows["time_slot"].apply(
            lambda slot: next(
                i for i, standard_slot in enumerate(self.TIME_SLOTS)
                if self.normalize_time(standard_slot)
                == self.normalize_time(slot)
            )
        )

        sorted_rows = sorted_rows.sort_values("_order")

        self.current_scenario.loc[
            sorted_rows.index[0], "time_slot"
        ] = first_slot

        self.current_scenario.loc[
            sorted_rows.index[1], "time_slot"
        ] = second_slot

        assignments = self.generate_scenario_assignments()

        classroom_conflicts = check_classroom_conflicts(
            self.current_scenario
        )

        faculty_conflicts = check_faculty_conflicts(
            self.current_scenario
        )

        student_conflicts = check_student_conflicts(
            assignments
        )

        practical_conflicts = check_practical_sessions(
            self.current_scenario
        )

        if (
            len(classroom_conflicts) > 0
            or len(faculty_conflicts) > 0
            or len(student_conflicts) > 0
            or len(practical_conflicts) > 0
        ):

            self.current_scenario.loc[
                matching_rows.index, "time_slot"
            ] = original_times

            print("\nLAB MOVEMENT REJECTED!")
            print("Classroom conflicts:", len(classroom_conflicts))
            print("Faculty conflicts:", len(faculty_conflicts))
            print("Student conflicts:", len(student_conflicts))
            print("Practical conflicts:", len(practical_conflicts))
            print("Original lab timings have been restored.")

            return False

        print("\nComplete lab session moved successfully!")
        print("New periods:", first_slot, "and", second_slot)

        return True

    # --------------------------------------------------
    # CHANGE CLASSROOM FOR BOTH LAB PERIODS SAFELY
    # --------------------------------------------------

    def change_lab_room(
        self, year, division, day, subject, batch, new_room
    ):

        matching_rows = self.find_lab_session(
            year, division, day, subject, batch
        )

        if matching_rows is None:
            print("LAB ROOM CHANGE REJECTED!")
            return False

        original_rooms = self.current_scenario.loc[
            matching_rows.index, "classroom"
        ].copy()

        original_entries = self.current_scenario.loc[
            matching_rows.index, "entry"
        ].copy()

        # Temporarily update both practical periods.
        self.current_scenario.loc[
            matching_rows.index, "classroom"
        ] = new_room

        # Update room suffix in the entry where applicable.
        for index in matching_rows.index:

            old_room = str(original_rooms.loc[index]).strip()
            current_entry = str(original_entries.loc[index]).strip()

            if old_room and old_room.lower() != "nan":

                pattern = rf"(?<!\w){re.escape(old_room)}$"

                self.current_scenario.loc[index, "entry"] = re.sub(
                    pattern,
                    new_room,
                    current_entry,
                    flags=re.IGNORECASE
                )

        assignments = self.generate_scenario_assignments()

        classroom_conflicts = check_classroom_conflicts(
            self.current_scenario
        )

        student_conflicts = check_student_conflicts(
            assignments
        )

        practical_conflicts = check_practical_sessions(
            self.current_scenario
        )

        if (
            len(classroom_conflicts) > 0
            or len(student_conflicts) > 0
            or len(practical_conflicts) > 0
        ):

            self.current_scenario.loc[
                matching_rows.index, "classroom"
            ] = original_rooms

            self.current_scenario.loc[
                matching_rows.index, "entry"
            ] = original_entries

            print("\nLAB ROOM CHANGE REJECTED!")
            print("Classroom conflicts:", len(classroom_conflicts))
            print("Student conflicts:", len(student_conflicts))
            print("Practical conflicts:", len(practical_conflicts))
            print("Original lab rooms have been restored.")

            return False

        print("\nLAB ROOM CHANGE ACCEPTED!")
        print("Both practical periods moved to:", new_room)

        return True

    # --------------------------------------------------
    # CANCEL BOTH LAB PERIODS
    # --------------------------------------------------

    
    def cancel_lab_session(
        self, year, division, day, subject, batch
    ):

        matching_rows = self.find_lab_session(
            year, division, day, subject, batch
        )

        if matching_rows is None:
            print("Lab session not found!")
            return False

        # Keep a backup for rollback
        backup = self.current_scenario.copy(deep=True)

        try:
            # Remove both practical periods
            self.current_scenario = self.current_scenario.drop(
                matching_rows.index
            )

            # Regenerate student assignments
            assignments = self.generate_scenario_assignments()

            # Validate the updated scenario
            validation = self.validate_scenario(assignments)

            if not validation["is_valid"]:
                print("LAB CANCELLATION REJECTED!")
                print("Conflicts detected. Restoring original lab.")

                self.current_scenario = backup
                return False

            print("Complete lab session cancelled successfully!")
            return True

        except Exception as e:
            self.current_scenario = backup
            print("Lab cancellation failed:", e)
            print("Original lab session restored.")
            return False


    # --------------------------------------------------
    # GENERATE STUDENT ASSIGNMENTS
    # --------------------------------------------------

    def generate_scenario_assignments(self):

        students = pd.read_csv(self.students_path)

        assignments = generate_student_assignments(
            students,
            self.current_scenario
        )

        print("\nScenario student assignments generated!")
        print("Total assignments:", len(assignments))
        print("Unique students:", assignments["student_id"].nunique())

        return assignments

    # --------------------------------------------------
    # VALIDATE COMPLETE SCENARIO
    # --------------------------------------------------

    def validate_scenario(self, assignments=None):

        print("\n========== SCENARIO VALIDATION ==========")

        if assignments is None:
            assignments = self.generate_scenario_assignments()

        classroom_conflicts = check_classroom_conflicts(
            self.current_scenario
        )

        faculty_conflicts = check_faculty_conflicts(
            self.current_scenario
        )

        student_conflicts = check_student_conflicts(
            assignments
        )

        practical_conflicts = check_practical_sessions(
            self.current_scenario
        )

        results = {
            "classroom": classroom_conflicts,
            "faculty": faculty_conflicts,
            "student": student_conflicts,
            "practical": practical_conflicts
        }

        for validation_name, conflicts in results.items():

            if len(conflicts) > 0:
                print(
                    f"\n{validation_name.upper()} CONFLICTS:",
                    len(conflicts)
                )
            else:
                print(
                    f"\n{validation_name.upper()}: No conflicts found!"
                )

        is_valid = all(
            len(conflicts) == 0 for conflicts in results.values()
        )

        if is_valid:
            print("\nSCENARIO VALIDATION PASSED!")
        else:
            print("\nSCENARIO VALIDATION FAILED!")
            print("Please correct the conflicts before saving.")

        return {
            "is_valid": is_valid,
            "results": results
        }

    # --------------------------------------------------
    # SAVE VALIDATED SCENARIO AND STUDENT ASSIGNMENTS
    # --------------------------------------------------
    
    def save_scenario(self, scenario_name):

        output_folder = "scenario_engine/scenarios"
        os.makedirs(output_folder, exist_ok=True)

        # Validate scenario name
        if not scenario_name or not scenario_name.strip():
            print("Please provide a valid scenario name!")
            return None

        if scenario_name != scenario_name.strip() or any(
            char in scenario_name for char in r'\/:*?"<>|'
        ):
            print("Invalid scenario name!")
            return None

        # Define output paths
        timetable_path = os.path.join(
            output_folder,
            scenario_name + ".csv"
        )

        assignments_path = os.path.join(
            output_folder,
            scenario_name + "_student_assignments.csv"
        )

        # Prevent accidental overwriting
        if os.path.exists(timetable_path) or os.path.exists(assignments_path):
            print("A scenario with this name already exists!")
            print("Please choose another name.")
            return None

        # Generate assignments
        assignments = self.generate_scenario_assignments()

        # Validate scenario
        validation = self.validate_scenario(assignments)

        if not validation["is_valid"]:
            print("\nSCENARIO NOT SAVED!")
            print("Please fix the validation errors first.")
            return None

        # Save both files using temporary paths
        temp_timetable = timetable_path + ".tmp"
        temp_assignments = assignments_path + ".tmp"

        try:
            self.current_scenario.to_csv(
                temp_timetable,
                index=False
            )

            save_student_assignments(
                assignments,
                temp_assignments
            )

            os.replace(temp_timetable, timetable_path)
            os.replace(temp_assignments, assignments_path)

        except Exception as e:

            # Remove incomplete files
            for path in [
                temp_timetable,
                temp_assignments,
                timetable_path,
                assignments_path
            ]:
                if os.path.exists(path):
                    os.remove(path)

            print("Scenario saving failed:", e)
            return None

        print("\nSCENARIO SAVED SUCCESSFULLY!")
        print("Timetable:", timetable_path)
        print("Student assignments:", assignments_path)

        return timetable_path, assignments_path
