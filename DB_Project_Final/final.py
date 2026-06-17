import sqlite3
import csv
import time
import os
import matplotlib.pyplot as plt

# Configuration settings
CONFIG = {
    "datasets": ["salary_tracker_1MB.csv", "salary_tracker_10MB.csv", "salary_tracker_100MB.csv"],
    "db_name": "normalized_salary_tracker.db",
    "query_file": "queries.txt"
}

def create_normalized_schema(db_name):
    with sqlite3.connect(db_name) as conn:
        cursor = conn.cursor()

        # Create tables
        cursor.execute("DROP TABLE IF EXISTS Persons")
        cursor.execute("DROP TABLE IF EXISTS Schools")
        cursor.execute("DROP TABLE IF EXISTS Departments")
        cursor.execute("DROP TABLE IF EXISTS Jobs")
        cursor.execute("DROP TABLE IF EXISTS Earnings")

        cursor.execute("""
            CREATE TABLE Persons (
                PersonID INTEGER PRIMARY KEY,
                PersonName TEXT,
                BirthDate TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE Schools (
                SchoolID TEXT PRIMARY KEY,
                SchoolName TEXT,
                SchoolCampus TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE Departments (
                DepartmentID TEXT PRIMARY KEY,
                DepartmentName TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE Jobs (
                JobID TEXT PRIMARY KEY,
                JobTitle TEXT,
                DepartmentID TEXT,
                StillWorking TEXT,
                FOREIGN KEY (DepartmentID) REFERENCES Departments (DepartmentID)
            )
        """)

        cursor.execute("""
            CREATE TABLE Earnings (
                EarningsID INTEGER PRIMARY KEY AUTOINCREMENT,
                PersonID INTEGER,
                JobID TEXT,
                Earnings REAL,
                EarningsYear INTEGER,
                FOREIGN KEY (PersonID) REFERENCES Persons (PersonID),
                FOREIGN KEY (JobID) REFERENCES Jobs (JobID)
            )
        """)
        print(f"Normalized schema created in {db_name}")

def load_normalized_data(csv_file, db_name):
    if not os.path.exists(csv_file):
        raise FileNotFoundError(f"The file '{csv_file}' does not exist.")

    with sqlite3.connect(db_name) as conn:
        cursor = conn.cursor()

        # Load data from CSV
        with open(csv_file, 'r') as f:
            reader = csv.reader(f)
            next(reader)  # Skip header row

            person_map, school_map, department_map, job_map = {}, {}, {}, {}
            earnings_batch = []

            for row in reader:
                person_id, person_name, school_id, school_name, school_campus, department_name, department_id, \
                    birth_date, still_working, job_id, job_title, earnings, earnings_year = row

                # Insert into Persons table
                if person_id not in person_map:
                    cursor.execute(
                        "INSERT OR IGNORE INTO Persons (PersonID, PersonName, BirthDate) VALUES (?, ?, ?)",
                        (person_id, person_name, birth_date)
                    )
                    person_map[person_id] = True

                # Insert into Schools table
                if school_id not in school_map:
                    cursor.execute(
                        "INSERT OR IGNORE INTO Schools (SchoolID, SchoolName, SchoolCampus) VALUES (?, ?, ?)",
                        (school_id, school_name, school_campus)
                    )
                    school_map[school_id] = True

                # Insert into Departments table
                if department_id not in department_map:
                    cursor.execute(
                        "INSERT OR IGNORE INTO Departments (DepartmentID, DepartmentName) VALUES (?, ?)",
                        (department_id, department_name)
                    )
                    department_map[department_id] = True

                # Insert into Jobs table
                if job_id not in job_map:
                    cursor.execute(
                        "INSERT OR IGNORE INTO Jobs (JobID, JobTitle, DepartmentID, StillWorking) VALUES (?, ?, ?, ?)",
                        (job_id, job_title, department_id, still_working)
                    )
                    job_map[job_id] = True

                # Prepare batch insert for Earnings table
                earnings_batch.append((person_id, job_id, float(earnings), int(earnings_year)))

            # Batch insert for Earnings table
            cursor.executemany(
                "INSERT INTO Earnings (PersonID, JobID, Earnings, EarningsYear) VALUES (?, ?, ?, ?)",
                earnings_batch
            )
        print(f"Data from {csv_file} loaded into normalized schema.")

def execute_queries_from_file(db_name, query_file):
    with sqlite3.connect(db_name) as conn:
        with open(query_file, 'r') as file:
            queries = file.readlines()

        times = []
        for query in queries:
            query = query.strip()
            # Rewrite queries to align with normalized schema
            query = query.replace("FROM salary_tracker", """
FROM Persons
JOIN Earnings ON Persons.PersonID = Earnings.PersonID
JOIN Jobs ON Jobs.JobID = Earnings.JobID
JOIN Departments ON Jobs.DepartmentID = Departments.DepartmentID
JOIN Schools ON Schools.SchoolID = Departments.DepartmentID
""")
            query = query.replace("PersonName", "Persons.PersonName")
            query = query.replace("JobTitle", "Jobs.JobTitle")
            query = query.replace("DepartmentName", "Departments.DepartmentName")
            query = query.replace("SchoolName", "Schools.SchoolName")
            query = query.replace("StillWorking", "Jobs.StillWorking")

            start_time = time.time()
            conn.execute(query).fetchall()
            end_time = time.time()
            times.append(end_time - start_time)
            print(f"Query executed: {query[:50]}... | Time: {end_time - start_time:.4f} seconds")
        return times

def save_individual_and_combined_query_performance(file_sizes, query_times, output_folder):
    """
    Save individual query performance plots and a combined performance plot.
    """
    # Create and save individual query plots
    for i, times in enumerate(zip(*query_times)):
        plt.figure()
        plt.plot(file_sizes, times, label=f"Query {i + 1}", marker='o')
        plt.title(f"Query {i + 1} Performance")
        plt.xlabel("File Size (MB)")
        plt.ylabel("Execution Time (s)")
        plt.legend()
        plt.grid(True)
        individual_path = os.path.join(output_folder, f"query_{i + 1}_performance.png")
        plt.savefig(individual_path)
        plt.close()
        print(f"Query {i + 1} performance plot saved to {individual_path}")

    # Create and save combined performance plot
    plt.figure()
    for i, times in enumerate(zip(*query_times)):
        plt.plot(file_sizes, times, label=f"Query {i + 1}", marker='o')
    plt.title("Combined Query Performance")
    plt.xlabel("File Size (MB)")
    plt.ylabel("Execution Time (s)")
    plt.legend()
    plt.grid(True)
    combined_path = os.path.join(output_folder, "combined_query_performance.png")
    plt.savefig(combined_path)
    plt.close()
    print(f"Combined query performance plot saved to {combined_path}")

if __name__ == "__main__":
    # Ensure output folder exists
    output_folder = "output_plots"
    os.makedirs(output_folder, exist_ok=True)

    create_normalized_schema(CONFIG["db_name"])

    query_times = []
    file_sizes = [1, 10, 100]  # File sizes in MB

    for dataset in CONFIG["datasets"]:
        print(f"Processing dataset: {dataset}")
        load_normalized_data(dataset, CONFIG["db_name"])
        times = execute_queries_from_file(CONFIG["db_name"], CONFIG["query_file"])
        query_times.append(times)

    # Save both individual and combined query performance plots
    save_individual_and_combined_query_performance(file_sizes, query_times, output_folder)
if __name__ == "__main__":
    # Ensure output folder exists
    output_folder = "output_plots"
    os.makedirs(output_folder, exist_ok=True)

    create_normalized_schema(CONFIG["db_name"])

    query_times = []
    file_sizes = [1, 10, 100]  # File sizes in MB

    for dataset in CONFIG["datasets"]:
        print(f"Processing dataset: {dataset}")
        load_normalized_data(dataset, CONFIG["db_name"])
        times = execute_queries_from_file(CONFIG["db_name"], CONFIG["query_file"])
        query_times.append(times)

    # Save both individual and combined query performance plots
    save_individual_and_combined_query_performance(file_sizes, query_times, output_folder)
