import os
import sqlite3
import time
import matplotlib.pyplot as plt

# Load CSV into SQLite without using pandas
def load_csv_to_db(csv_file, db_name='salary_tracker.db'):
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS salary_tracker")  # Drop existing table if it exists

    # Use SQLite's CSV import capability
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

    # Read and insert data
    with open(csv_file, 'r') as f:
        next(f)  # Skip the header row
        cursor.executemany("""
        INSERT INTO salary_tracker VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (line.strip().split(',') for line in f))
    
    conn.commit()
    print(f"Loaded {csv_file} into database {db_name}")
    return conn

# Execute a single query and measure the average time taken
def execute_query(conn, query, num_runs=5):
    times = []
    for _ in range(num_runs):
        start_time = time.time()
        conn.execute(query).fetchall()
        end_time = time.time()
        times.append(end_time - start_time)
    return sum(times) / num_runs  # Return the average execution time

# Run all queries from a text file and record average execution times
def run_queries(conn, query_file, num_runs=5):
    with open(query_file, 'r') as file:
        queries = file.readlines()

    times = []
    for query in queries:
        query = query.strip()  # Remove any leading/trailing whitespace
        execution_time = execute_query(conn, query, num_runs=num_runs)
        times.append(execution_time)
        print(f"Query: {query}\nAverage Execution Time: {execution_time:.4f} seconds\n")
    
    return times

# Plot individual query execution times against file sizes and save as images
def save_query_performance_plots(file_sizes, all_times, save_dir, queries):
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
        
        # Save the plot to the specified file
        image_path = os.path.join(save_dir, f'query_{i + 1}_execution_time.png')
        plt.savefig(image_path)
        plt.close()
        
        print(f"Plot for Query {i + 1} saved to {image_path}")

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
