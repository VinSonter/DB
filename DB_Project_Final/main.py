import os
import sqlite3
import csv
import time as time_module
import matplotlib.pyplot as plt

# Configuration settings
CONFIG = {
    "datasets": [
        "/Users/vinayaksonter/Desktop/DB Design/DB_Project_Final/datasets/salary_tracker_1MB.csv",
        "/Users/vinayaksonter/Desktop/DB Design/DB_Project_Final/datasets/salary_tracker_10MB.csv",
        "/Users/vinayaksonter/Desktop/DB Design/DB_Project_Final/datasets/salary_tracker_100MB.csv"
    ],
    "db_name": "normalized_salary_tracker.db",
    "query_file": "/Users/vinayaksonter/Desktop/DB Design/DB_Project_Final/queries.txt"
}

# MID-TERM CODE STARTS HERE
def load_csv_to_db(csv_file, db_name='salary_tracker.db'):
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS salary_tracker")

    cursor.execute("""
    CREATE TABLE salary_tracker (
        PersonID INTEGER,
        PersonName TEXT,
        SchoolID TEXT,
        SchoolName TEXT,
        SchoolCampus TEXT,
        DepartmentName TEXT,
        DepartmentID TEXT,
        BirthDate TEXT,
        StillWorking TEXT,
        JobID TEXT,
        JobTitle TEXT,
        Earnings REAL,
        EarningsYear INTEGER
    )
    """)

    with open(csv_file, 'r') as f:
        next(f)  # Skip the header row
        cursor.executemany("""
        INSERT INTO salary_tracker VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (line.strip().split(',') for line in f))

    conn.commit()
    print(f"Loaded {csv_file} into database {db_name}")
    return conn

def execute_query(conn, query, num_runs=5):
    execution_times = []
    for _ in range(num_runs):
        start_time = time_module.time()
        conn.execute(query).fetchall()
        end_time = time_module.time()
        execution_times.append(end_time - start_time)
    return sum(execution_times) / num_runs

def run_queries_midterm(conn, query_file, num_runs=5):
    with open(query_file, 'r') as file:
        queries = file.readlines()

    times = []
    for query in queries:
        query = query.strip()
        execution_time = execute_query(conn, query, num_runs=num_runs)
        times.append(execution_time)
        print(f"Query: {query}\nAverage Execution Time: {execution_time:.4f} seconds\n")

    return times

def save_query_performance_plots_midterm(file_sizes, all_times, save_dir, queries):
    os.makedirs(save_dir, exist_ok=True)

    for i, query_times in enumerate(all_times):
        plt.figure()
        plt.plot(file_sizes, query_times, marker='o', label='Average Execution Time')
        plt.xlabel('File Size (MB)')
        plt.ylabel('Execution Time (seconds)')
        plt.title(f'Execution Time for Query {i + 1}: {queries[i][:50]}...')
        plt.xticks(file_sizes)
        plt.grid(True)
        plt.legend()

        image_path = os.path.join(save_dir, f'query_{i + 1}_execution_time_midterm.png')
        plt.savefig(image_path)
        plt.close()

        print(f"Plot for Query {i + 1} saved to {image_path}")
# MID-TERM CODE ENDS HERE

# FINAL PROJECT CODE STARTS HERE
def create_normalized_schema(db_name):
    with sqlite3.connect(db_name) as conn:
        cursor = conn.cursor()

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

        with open(csv_file, 'r') as f:
            reader = csv.reader(f)
            next(reader)

            person_map, school_map, department_map, job_map = {}, {}, {}, {}
            earnings_batch = []

            for row in reader:
                person_id, person_name, school_id, school_name, school_campus, department_name, department_id, \
                    birth_date, still_working, job_id, job_title, earnings, earnings_year = row

                if person_id not in person_map:
                    cursor.execute(
                        "INSERT OR IGNORE INTO Persons (PersonID, PersonName, BirthDate) VALUES (?, ?, ?)",
                        (person_id, person_name, birth_date)
                    )
                    person_map[person_id] = True

                if school_id not in school_map:
                    cursor.execute(
                        "INSERT OR IGNORE INTO Schools (SchoolID, SchoolName, SchoolCampus) VALUES (?, ?, ?)",
                        (school_id, school_name, school_campus)
                    )
                    school_map[school_id] = True

                if department_id not in department_map:
                    cursor.execute(
                        "INSERT OR IGNORE INTO Departments (DepartmentID, DepartmentName) VALUES (?, ?)",
                        (department_id, department_name)
                    )
                    department_map[department_id] = True

                if job_id not in job_map:
                    cursor.execute(
                        "INSERT OR IGNORE INTO Jobs (JobID, JobTitle, DepartmentID, StillWorking) VALUES (?, ?, ?, ?)",
                        (job_id, job_title, department_id, still_working)
                    )
                    job_map[job_id] = True

                earnings_batch.append((person_id, job_id, float(earnings), int(earnings_year)))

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

            start_time = time_module.time()
            conn.execute(query).fetchall()
            end_time = time_module.time()
            times.append(end_time - start_time)
            print(f"Query executed: {query[:50]}... | Time: {end_time - start_time:.4f} seconds")
        return times

def save_individual_and_combined_query_performance(file_sizes, query_times, output_folder):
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

if __name__ == '__main__':
    # MID-TERM EXECUTION
    print("Executing Mid-term Project...")
    midterm_times = [[] for _ in range(len(open(CONFIG["query_file"]).readlines()))]
    midterm_image_dir = os.path.join("plots_midterm")
    queries = open(CONFIG["query_file"]).readlines()

    for dataset in CONFIG["datasets"]:
        conn = load_csv_to_db(dataset)
        execution_times = run_queries_midterm(conn, CONFIG["query_file"])
        for i, time in enumerate(execution_times):
            midterm_times[i].append(time)
        conn.close()

    save_query_performance_plots_midterm([1, 10, 100], midterm_times, midterm_image_dir, queries)

    # FINAL PROJECT EXECUTION
    print("\nExecuting Final Project...")
    output_folder = "output_plots_final"
    os.makedirs(output_folder, exist_ok=True)

    create_normalized_schema(CONFIG["db_name"])
    final_query_times = []

    for dataset in CONFIG["datasets"]:
        load_normalized_data(dataset, CONFIG["db_name"])
        times = execute_queries_from_file(CONFIG["db_name"], CONFIG["query_file"])
        final_query_times.append(times)

    save_individual_and_combined_query_performance([1, 10, 100], final_query_times, output_folder)
