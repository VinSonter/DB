import sqlite3
import csv
import time
import os
import logging
import matplotlib.pyplot as plt

# Configuration settings
CONFIG = {
    "datasets": ["salary_tracker_1MB.csv", "salary_tracker_10MB.csv", "salary_tracker_100MB.csv"],
    "db_name": "normalized_salary_tracker.db"
}

# Set up logging
logging.basicConfig(filename='performance.log', level=logging.INFO, format='%(asctime)s - %(message)s')

def create_normalized_schema(db_name):
    """
    Creates a normalized schema in the SQLite database.
    """
    with sqlite3.connect(db_name) as conn:
        cursor = conn.cursor()

        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Persons (
                PersonID INTEGER PRIMARY KEY,
                PersonName TEXT,
                BirthDate TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Schools (
                SchoolID TEXT PRIMARY KEY,
                SchoolName TEXT,
                SchoolCampus TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Departments (
                DepartmentID TEXT PRIMARY KEY,
                DepartmentName TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Jobs (
                JobID TEXT PRIMARY KEY,
                JobTitle TEXT,
                DepartmentID TEXT,
                StillWorking TEXT,
                FOREIGN KEY (DepartmentID) REFERENCES Departments (DepartmentID)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Earnings (
                EarningsID INTEGER PRIMARY KEY AUTOINCREMENT,
                PersonID INTEGER,
                JobID TEXT,
                Earnings REAL,
                EarningsYear INTEGER,
                FOREIGN KEY (PersonID) REFERENCES Persons (PersonID),
                FOREIGN KEY (JobID) REFERENCES Jobs (JobID)
            )
        """)

        # Add indexes for query optimization
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_earnings_year ON Earnings(EarningsYear);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_person_id ON Earnings(PersonID);")

        logging.info(f"Normalized schema created in {db_name}")


def load_normalized_data(csv_file, db_name):
    """
    Load data from flat CSV file into normalized tables in SQLite.
    """
    if not os.path.exists(csv_file):
        raise FileNotFoundError(f"The file '{csv_file}' does not exist. Please check the file path.")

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

        logging.info(f"Data from {csv_file} loaded into normalized schema.")

def execute_queries_on_normalized(conn, queries):
    """
    Execute queries on the normalized schema and measure performance.
    """
    times = []
    for query in queries:
        start_time = time.time()
        conn.execute(query).fetchall()
        end_time = time.time()
        times.append(end_time - start_time)
        logging.info(f"Query executed in {end_time - start_time:.4f} seconds")
    return times

def save_performance_plots(file_sizes, normalized_times):
    """
    Save performance comparison plots for normalized schemas in the same directory.
    """
    for i, normalized in enumerate(normalized_times):
        plt.figure()
        plt.plot(file_sizes, normalized, label='Normalized Schema', marker='x')
        plt.title(f"Query {i+1} Performance")
        plt.xlabel("File Size (MB)")
        plt.ylabel("Execution Time (s)")
        plt.legend()
        plt.grid(True)
        plot_path = f"query_{i+1}_performance.png"
        plt.savefig(plot_path)
        plt.close()
        

if __name__ == "__main__":
    # Create normalized schema
    create_normalized_schema(CONFIG["db_name"])

    # Define queries for normalized schema
    normalized_queries = [
        "SELECT PersonName FROM Persons JOIN Earnings ON Persons.PersonID = Earnings.PersonID WHERE BirthDate < '1975-01-01' AND Earnings > 130000",
        "SELECT PersonName, SchoolName FROM Persons JOIN Earnings ON Persons.PersonID = Earnings.PersonID JOIN Jobs ON Jobs.JobID = Earnings.JobID JOIN Schools ON Schools.SchoolID = Jobs.DepartmentID WHERE Earnings > 400000 AND StillWorking = 'no'",
        # Add other queries here
    ]

    normalized_times = []

    for dataset in CONFIG["datasets"]:
        print(f"Processing dataset: {dataset}")
        try:
            # Load data into normalized schema
            load_normalized_data(dataset, CONFIG["db_name"])

            # Connect to the database
            with sqlite3.connect(CONFIG["db_name"]) as conn:
                # Execute queries and measure times
                normalized_execution_times = execute_queries_on_normalized(conn, normalized_queries)
                normalized_times.append(normalized_execution_times)
        except FileNotFoundError as e:
            logging.error(e)

    # Generate and save performance plots
    save_performance_plots([1, 10, 100], normalized_times)