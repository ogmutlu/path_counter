import pandas as pd
import matplotlib.pyplot as plt
"""
Plot performance comparison between different C/C++-based solvers.

This script loads benchmark results from CSV files for four solvers 
(TLDC, Nstella, Graphillion, Native Simpath), and generates a bar chart comparing
their performance across instances with varying pathwidth. Performance is measured
using the configured time column (either total time or time without preprocessing).
"""

#TIME_COLUMN = 'time' # total time
TIME_COLUMN = 'time_wout_prep' # time without preprocessing

# Solver configuration: label and file names
solver_info = {
    'TLDC': 'tldc_results.csv',
    'N-Stella': 'nstella_results.csv',
    'Graphillion': 'graphillion_results.csv',
    'Native SimPath': 'native_results.csv',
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
    # Set TIME_COLUMN to None where result is empty, blank, NaN, or "0"
    solvers[label].loc[solvers[label]['result'].apply(lambda x: pd.isna(x) or str(x).strip() == "" or str(x) == "0"), TIME_COLUMN] = None

    #Set TIME_COLUMN to None where in a line the result is different than TLDC's respective result for that line
    if label != 'TLDC':
        tldc_results = solvers['TLDC']['result'].fillna('').astype(str)
        current_results = solvers[label]['result'].fillna('').apply(
            lambda x: str(int(float(x))) if label == "Graphillion" and x != "" else str(x)
        )
        solvers[label].loc[current_results != tldc_results, TIME_COLUMN] = None
        # Print instances where results differ
        differing_indices = (current_results != tldc_results)
        if differing_indices.any():
            print(f"\nDiffering results for {label} vs TLDC:")
            for idx in differing_indices[differing_indices].index:
                print(f"  Instance {idx}: {label}={current_results[idx]}, TLDC={tldc_results[idx]}")
        
    

# Create a valid_instances mask: at least one solver succeeded (non-NA TIME_COLUMN)
valid_instances = ~(
    solvers['TLDC'][TIME_COLUMN].isna() &
    solvers['N-Stella'][TIME_COLUMN].isna() &
    solvers['Graphillion'][TIME_COLUMN].isna() &
    solvers['Native SimPath'][TIME_COLUMN].isna()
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

# Calculate average performance per pathwidth for each solver
avg_performance = {}
for label in solvers:
    avg_performance[label] = solvers[label].groupby('pathwidth')[TIME_COLUMN].mean()

# Get common pathwidths across all solvers
common_pathwidths = sorted(set(avg_performance['TLDC'].index) & 
                           set(avg_performance['N-Stella'].index) &
                           set(avg_performance['Graphillion'].index) &
                           set(avg_performance['Native SimPath'].index))
common_pathwidths = [pw for pw in common_pathwidths if pw != 1]

# Create bar plot
plt.figure(figsize=(14, 8))
bar_width = 0.15  # Reduced from 0.25 to make bars narrower
x_pos = range(len(common_pathwidths))

for i, label in enumerate(solver_info.keys()):
    plt.bar([x + i * bar_width for x in x_pos],
            avg_performance[label].loc[common_pathwidths],
            bar_width,
            label=f'{label}: {solved_counts[label]} instances',
            alpha=0.8)

plt.xlabel('Pathwidth of the instance', fontsize=22)
plt.ylabel('Average Time (seconds)', fontsize=22)
plt.title('Average Solver Performance by Pathwidth', fontsize=25, pad=20)
plt.yscale('log')
plt.grid(True, which="both", ls="-", alpha=0.2)

# Format y-axis ticks
plt.gca().yaxis.set_major_formatter(plt.ScalarFormatter())
plt.gca().yaxis.set_ticks([1, 10, 100])

plt.legend(loc='upper left', fontsize=25)

# Adjust x-tick positions for the narrower bars
plt.xticks([x + bar_width * 1.5 for x in x_pos],  # Adjusted to center ticks
            common_pathwidths, fontsize=25)
plt.yticks(fontsize=22)

plt.tight_layout()
plt.show()
