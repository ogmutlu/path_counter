import pandas as pd
import matplotlib.pyplot as plt
"""
Plot performance comparison between different Python-based solvers.

This script loads benchmark results from CSV files for three solvers (Frontier, DP, DFS),
and generates a bar chart comparing
their performance across instances with varying pathwidth. Performance is measured
using the configured time column (either total time or time without preprocessing).
"""

#TIME_COLUMN = 'time' # total time
TIME_COLUMN = 'time_wout_prep' # time without preprocessing

# Solver configuration: label and file names
solver_info = {
    'Frontier': 'dict-frontier_results.csv',
    'DP': 'dp-on-td_results.csv',
    'DFS': 'dfs_results.csv'
}

base_directory = '~/Desktop/path_counter/benchmark_data/'

# Read CSV files into a dictionary
solvers = {}
for label, filename in solver_info.items():
    solvers[label] = pd.read_csv(base_directory + filename)

# Determine maximum number of rows across dataframes
max_rows = max(len(df) for df in solvers.values())

# Helper function to pad a dataframe to max_rows
def pad_dataframe(df, max_rows):
    if len(df) < max_rows:
        extra = max_rows - len(df)
        padding = pd.DataFrame({
            TIME_COLUMN: [None] * extra,
            'result': [""] * extra,
            'pathwidth': [None] * extra
        }, index=range(len(df), max_rows))
        return pd.concat([df, padding])
    return df

for label in solvers:
    solvers[label] = pad_dataframe(solvers[label], max_rows)
    # Replace timeout and error with None and convert to numeric
    solvers[label][TIME_COLUMN] = pd.to_numeric(
        solvers[label][TIME_COLUMN].replace({'timeout': None, 'error': None})
    )
    # Set TIME_COLUMN to None where result is empty or "0"
    solvers[label].loc[solvers[label]['result'].apply(lambda x: x == "" or x == "0"), TIME_COLUMN] = None

# Create a valid_instances mask: at least one solver succeeded (non-NA TIME_COLUMN)
valid_instances = ~(
    solvers['Frontier'][TIME_COLUMN].isna() &
    solvers['DP'][TIME_COLUMN].isna() &
    solvers['DFS'][TIME_COLUMN].isna()
)

# Filter each solver's dataframe and create a success DataFrame
solver_success = {}
for label in solvers:
    solvers[label] = solvers[label][valid_instances]
    solver_success[label] = ~solvers[label][TIME_COLUMN].isna()

solver_success_df = pd.DataFrame(solver_success)
print("\nSolver success by instance:")
for idx, row in solver_success_df.iterrows():
    successful = row[row].index.tolist()
    print(f"Instance {idx}: Solved by {', '.join(successful)}")

# Count solved instances for each solver
solved_counts = {label: (~df[TIME_COLUMN].isna()).sum() for label, df in solvers.items()}

# Create bar plot
plt.figure(figsize=(14, 8))
instances = range(len(solvers['Frontier']))
bar_width = 0.25

for i, label in enumerate(solver_info.keys()):
    plt.bar([x + i * bar_width for x in instances],
            solvers[label][TIME_COLUMN],
            bar_width,
            label=f'{label}: {solved_counts[label]} instances',
            alpha=0.8)

plt.xlabel('Pathwidth of the instance', fontsize=22)
plt.ylabel('Time (seconds)', fontsize=22)
plt.title('Solver Performance in Python Across Challenge Instances', fontsize=25, pad=20)
plt.yscale('log')
plt.grid(True, which="both", ls="-", alpha=0.2)

# Format y-axis ticks
plt.gca().yaxis.set_major_formatter(plt.ScalarFormatter())
plt.gca().yaxis.set_ticks([1, 10, 100])

plt.legend(loc='upper left', fontsize=25)

# Use pathwidth values for x-tick labels
plt.xticks([x + bar_width for x in instances],
           solvers['Frontier']['pathwidth'], fontsize=25)
plt.yticks(fontsize=22)

plt.tight_layout()
plt.show()
