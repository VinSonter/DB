import os
import sqlite3
import csv
import time
import matplotlib.pyplot as plt


def load_csv_to_db(csv_file):
    """
    Load data from CSV into an SQLite database.
    """
    db_name = 'salary_tracker.db'
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    # Create table if not exists
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS salary_tracker (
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

    # Delete any existing data
    cursor.execute("DELETE FROM salary_tracker")

    # Insert data from CSV
    with open(csv_file, 'r') as f:
        reader = csv.reader(f)
        next(reader)  # Skip header
        cursor.executemany("""
            INSERT INTO salary_tracker (
                PersonID, PersonName, SchoolID, SchoolName, SchoolCampus,
                DepartmentName, DepartmentID, BirthDate, StillWorking,
                JobID, JobTitle, Earnings, EarningsYear
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, reader)

    conn.commit()
    return conn


def run_queries(conn, query_file):
    """
    Execute all queries from a query file and measure their execution times.
    """
    with open(query_file, 'r') as f:
        queries = f.readlines()

    execution_times = []
    for query in queries:
        start_time = time.time()
        conn.execute(query).fetchall()
        end_time = time.time()
        execution_times.append(end_time - start_time)
    return execution_times


def save_query_performance_plots(file_sizes, all_times, output_dir, queries):
    """
    Save performance plots for query execution times.
    """
    os.makedirs(output_dir, exist_ok=True)
    for i, times in enumerate(all_times):
        plt.figure()
        plt.plot(file_sizes, times, marker='o', label=f'Query {i+1}')
        plt.title(f"Execution Time for Query {i+1}: {queries[i].strip()}")
        plt.xlabel("File Size (MB)")
        plt.ylabel("Execution Time (seconds)")
        plt.legend()
        plt.grid(True)
        plt.savefig(os.path.join(output_dir, f"query_{i+1}_execution_time.png"))
        plt.close()


if __name__ == '__main__':
    # Define dataset files relative to the script's location
    base_dir = os.path.dirname(os.path.abspath(__file__))
    datasets = [
        os.path.join(base_dir, 'datasets', 'salary_tracker_1MB.csv'),
        os.path.join(base_dir, 'datasets', 'salary_tracker_10MB.csv'),
        os.path.join(base_dir, 'datasets', 'salary_tracker_100MB.csv')
    ]
    file_sizes = [1, 10, 100]  # File sizes in MB

    query_file = os.path.join(base_dir, 'queries.txt')  # File with SQL queries
    all_times = [[] for _ in range(len(open(query_file).readlines()))]  # List to hold times for each query

    # Directory to save the plots
    image_dir = os.path.join(base_dir, 'plots')

    # Check if datasets exist
    for dataset in datasets:
        if not os.path.exists(dataset):
            print(f"Error: Dataset file {dataset} does not exist.")
            exit(1)  # Exit if any dataset is missing

    # Loop through datasets, load them, run queries, and collect execution times
    queries = open(query_file).readlines()  # Read queries to use for titles
    for dataset in datasets:
        print(f"Processing {dataset}...")
        conn = load_csv_to_db(dataset)  # Load data into SQLite database
        execution_times = run_queries(conn, query_file)  # Run queries and collect times

        for i, execution_time in enumerate(execution_times):
            all_times[i].append(execution_time)  # Append time for this dataset to the corresponding query

        conn.close()  # Close the database connection to avoid caching issues

    # Save the result plots for each query
    save_query_performance_plots(file_sizes, all_times, image_dir, queries)
    print(f"Plots saved in directory: {image_dir}")

