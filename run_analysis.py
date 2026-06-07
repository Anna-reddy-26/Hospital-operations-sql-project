import os
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# Set premium plotting styles
try:
    import seaborn as sns
    sns.set_theme(style="whitegrid", palette="muted")
except ImportError:
    # Fallback to matplotlib styling if seaborn is not available
    plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')

DB_PATH = "healthcare.db"
QUERIES_PATH = "queries.sql"
PLOTS_DIR = "plots"

def load_queries(filename):
    """Parses SQL queries from a file using '-- @name' annotations."""
    if not os.path.exists(filename):
        raise FileNotFoundError(f"Queries file not found at {filename}")
        
    with open(filename, 'r') as f:
        content = f.read()
        
    # Split statements by semicolon
    statements = content.split(';')
    queries = {}
    
    for stmt in statements:
        stmt = stmt.strip()
        if not stmt:
            continue
        
        # Parse @name annotation
        name = None
        for line in stmt.split('\n'):
            if '@name' in line:
                name = line.split('@name')[1].strip()
                break
                
        if name:
            queries[name] = stmt + ";"
            
    return queries

def execute_and_display(conn, name, query):
    """Executes a query and displays the results in a clean table format."""
    print("\n" + "="*80)
    print(f" RUNNING QUERY: {name.replace('_', ' ').upper()}")
    print("="*80)
    
    # Executing using pandas to format table output
    df = pd.read_sql_query(query, conn)
    
    # Format floating numbers for readable output in terminal
    for col in df.select_dtypes(include=[np.number]).columns:
        if df[col].dtype == float:
            df[col] = df[col].round(2)
            
    print(df.to_string(index=False))
    print("="*80 + "\n")
    return df

def generate_doctor_workload_plot(df):
    """Generates a premium bar chart showing Doctor Cases and Revenue by Specialty."""
    fig, ax1 = plt.subplots(figsize=(12, 7))
    
    # Sort doctors by specialty and revenue
    df_sorted = df.sort_values(by=['specialty', 'total_revenue'], ascending=[True, False])
    
    # Unique labels for doctors
    doc_labels = [f"{row['doctor_name']} ({row['specialty']})" for _, row in df_sorted.iterrows()]
    x = np.arange(len(doc_labels))
    width = 0.35
    
    # Plot revenue (Left axis)
    color_rev = '#1f77b4' # Sleek blue
    rects1 = ax1.bar(x - width/2, df_sorted['total_revenue'], width, label='Total Revenue ($)', color=color_rev, alpha=0.85)
    ax1.set_ylabel('Total Revenue ($)', color=color_rev, fontweight='bold', fontsize=12)
    ax1.tick_params(axis='y', labelcolor=color_rev)
    ax1.yaxis.set_major_formatter('${x:,.0f}')
    
    # Plot cases (Right axis)
    ax2 = ax1.twinx()
    color_cases = '#ff7f0e' # Sleek orange
    rects2 = ax2.bar(x + width/2, df_sorted['total_cases'], width, label='Total Cases', color=color_cases, alpha=0.85)
    ax2.set_ylabel('Total Cases', color=color_cases, fontweight='bold', fontsize=12)
    ax2.tick_params(axis='y', labelcolor=color_cases)
    
    # Align labels
    ax1.set_xticks(x)
    ax1.set_xticklabels(doc_labels, rotation=45, ha='right', fontsize=10)
    ax1.set_title('Doctor Performance: Revenue and Workload by Specialty', fontsize=14, fontweight='bold', pad=15)
    
    # Combine legends
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines + lines2, labels + labels2, loc='upper left', frameon=True)
    
    plt.tight_layout()
    plot_path = os.path.join(PLOTS_DIR, 'doctor_performance.png')
    plt.savefig(plot_path, dpi=300)
    plt.close()
    print(f"Saved plot: {plot_path}")

def generate_monthly_revenue_plot(df):
    """Generates a premium line plot showing Monthly Revenue Trends and Rolling Averages."""
    plt.figure(figsize=(12, 6))
    
    x = df['billing_month']
    
    # Plot raw monthly revenue
    plt.plot(x, df['total_revenue'], marker='o', linewidth=2, color='#1abc9c', label='Monthly Revenue ($)', alpha=0.8)
    
    # Plot 3-month rolling average
    plt.plot(x, df['rolling_3_month_avg_revenue'], marker='s', linestyle='--', linewidth=3, color='#e74c3c', label='3-Month Rolling Average ($)')
    
    plt.title('Monthly Revenue Trend and 3-Month Rolling Average', fontsize=14, fontweight='bold', pad=15)
    plt.xlabel('Billing Month (2025)', fontsize=12, labelpad=10)
    plt.ylabel('Revenue ($)', fontsize=12)
    plt.gca().yaxis.set_major_formatter('${x:,.0f}')
    plt.xticks(rotation=0)
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.legend(loc='upper right', frameon=True, fontsize=11)
    
    plt.tight_layout()
    plot_path = os.path.join(PLOTS_DIR, 'monthly_revenue_trend.png')
    plt.savefig(plot_path, dpi=300)
    plt.close()
    print(f"Saved plot: {plot_path}")

def generate_severity_insights_plot(df):
    """Generates a grouped bar chart of Average Revenue and LOS by Case Type and Severity."""
    # Grouped data preparation
    case_types = df['case_type'].unique()
    severities = ['Mild', 'Moderate', 'Severe']
    
    # Initialize subplots (2 rows: Row 1 for Avg Revenue, Row 2 for Avg LOS)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
    
    # Define width and indices
    x = np.arange(len(case_types))
    width = 0.25
    colors = ['#2ecc71', '#f1c40f', '#e74c3c'] # Green, Yellow, Red
    
    for i, severity in enumerate(severities):
        # Filter for severity level
        level_df = df[df['severity_label'] == severity]
        
        # Align rows with case_types
        rev_vals = [level_df[level_df['case_type'] == ct]['avg_revenue'].values[0] if len(level_df[level_df['case_type'] == ct]) > 0 else 0 for ct in case_types]
        los_vals = [level_df[level_df['case_type'] == ct]['avg_los'].values[0] if len(level_df[level_df['case_type'] == ct]) > 0 else 0 for ct in case_types]
        
        # Plot Revenue
        ax1.bar(x + (i - 1) * width, rev_vals, width, label=severity, color=colors[i], alpha=0.85)
        # Plot LOS
        ax2.bar(x + (i - 1) * width, los_vals, width, label=severity, color=colors[i], alpha=0.85)
        
    # Formatting Revenue plot
    ax1.set_title('Average Billing Revenue by Case Type and Severity Level', fontsize=13, fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels(case_types)
    ax1.set_ylabel('Avg Revenue ($)', fontweight='bold')
    ax1.yaxis.set_major_formatter('${x:,.0f}')
    ax1.legend(title='Severity', loc='upper left')
    
    # Formatting LOS plot
    ax2.set_title('Average Length of Stay (LOS) by Case Type and Severity Level', fontsize=13, fontweight='bold')
    ax2.set_xticks(x)
    ax2.set_xticklabels(case_types)
    ax2.set_ylabel('Avg LOS (Days)', fontweight='bold')
    ax2.legend(title='Severity', loc='upper left')
    
    plt.suptitle('Clinical & Financial Severity Analysis', fontsize=16, fontweight='bold', y=0.98)
    plt.tight_layout()
    plot_path = os.path.join(PLOTS_DIR, 'severity_insights.png')
    plt.savefig(plot_path, dpi=300)
    plt.close()
    print(f"Saved plot: {plot_path}")

def main():
    print("--- Running Healthcare Operations SQL Analysis ---")
    
    # 1. Ensure plots directory exists
    if not os.path.exists(PLOTS_DIR):
        os.makedirs(PLOTS_DIR)
        print(f"Created directory: {PLOTS_DIR}")
        
    # 2. Parse queries
    try:
        queries = load_queries(QUERIES_PATH)
        print(f"Successfully loaded {len(queries)} queries from queries.sql.")
    except Exception as e:
        print(f"Error loading queries: {e}")
        return
        
    # 3. Connect to database and execute queries
    if not os.path.exists(DB_PATH):
        print(f"Error: Database file '{DB_PATH}' not found. Please run load_data.py first.")
        return
        
    conn = sqlite3.connect(DB_PATH)
    
    results = {}
    for name, query in queries.items():
        try:
            df = execute_and_display(conn, name, query)
            results[name] = df
        except Exception as e:
            print(f"Error executing query '{name}': {e}")
            
    conn.close()
    
    # 4. Generate visual plots
    print("Generating analysis charts...")
    if 'doctor_workload_and_performance' in results:
        generate_doctor_workload_plot(results['doctor_workload_and_performance'])
        
    if 'monthly_revenue_and_rolling_avg' in results:
        generate_monthly_revenue_plot(results['monthly_revenue_and_rolling_avg'])
        
    if 'case_severity_billing_insights' in results:
        generate_severity_insights_plot(results['case_severity_billing_insights'])
        
    print("\n--- Analysis completed successfully! ---")
    print(f"Query outputs printed to terminal and charts exported to the '{PLOTS_DIR}/' folder.")

if __name__ == "__main__":
    main()
