import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

# ==========================================
# 1. CORE ALGORITHMS
# ==========================================

def calculate_metrics(processes):
    total_tat = 0
    total_wt = 0
    for p in processes:
        p['turnaround_time'] = p['completion_time'] - p['arrival']
        p['waiting_time'] = p['turnaround_time'] - p['burst']
        if p['waiting_time'] < 0: p['waiting_time'] = 0
        total_tat += p['turnaround_time']
        total_wt += p['waiting_time']
    
    avg_tat = total_tat / len(processes)
    avg_wt = total_wt / len(processes)
    return processes, avg_tat, avg_wt

def solve_fcfs(processes):
    queue = sorted(processes, key=lambda x: x['arrival'])
    current_time = 0
    schedule = []
    
    for p in queue:
        if current_time < p['arrival']:
            current_time = p['arrival']
        start = current_time
        end = current_time + p['burst']
        p['completion_time'] = end
        schedule.append((p['id'], start, p['burst']))
        current_time = end
        
    return calculate_metrics(queue), schedule

def solve_sjf(processes):
    n = len(processes)
    completed = 0
    current_time = 0
    schedule = []
    is_completed = [False] * n
    # Sort primarily by arrival
    procs = sorted(processes, key=lambda x: x['arrival'])
    
    while completed != n:
        idx = -1
        min_burst = float('inf')
        for i in range(n):
            if procs[i]['arrival'] <= current_time and not is_completed[i]:
                if procs[i]['burst'] < min_burst:
                    min_burst = procs[i]['burst']
                    idx = i
        if idx != -1:
            start = current_time
            end = current_time + procs[idx]['burst']
            procs[idx]['completion_time'] = end
            schedule.append((procs[idx]['id'], start, procs[idx]['burst']))
            is_completed[idx] = True
            completed += 1
            current_time = end
        else:
            current_time += 1
            
    return calculate_metrics(procs), schedule

def solve_priority(processes):
    n = len(processes)
    completed = 0
    current_time = 0
    schedule = []
    is_completed = [False] * n
    procs = sorted(processes, key=lambda x: x['arrival'])
    
    while completed != n:
        idx = -1
        highest_priority = float('inf') # Lower number = Higher priority
        for i in range(n):
            if procs[i]['arrival'] <= current_time and not is_completed[i]:
                if procs[i]['priority'] < highest_priority:
                    highest_priority = procs[i]['priority']
                    idx = i
        if idx != -1:
            start = current_time
            end = current_time + procs[idx]['burst']
            procs[idx]['completion_time'] = end
            schedule.append((procs[idx]['id'], start, procs[idx]['burst']))
            is_completed[idx] = True
            completed += 1
            current_time = end
        else:
            current_time += 1
            
    return calculate_metrics(procs), schedule

def solve_rr(processes, quantum):
    # Deep copy to protect original data structure
    procs = [p.copy() for p in processes]
    procs.sort(key=lambda x: x['arrival'])
    
    current_time = 0
    queue = []
    schedule = []
    completed = 0
    n = len(procs)
    
    # Init queue
    queue_index = 0
    while queue_index < n and procs[queue_index]['arrival'] <= current_time:
        queue.append(procs[queue_index])
        queue_index += 1
        
    while queue or queue_index < n:
        if not queue:
            current_time += 1
            while queue_index < n and procs[queue_index]['arrival'] <= current_time:
                queue.append(procs[queue_index])
                queue_index += 1
            continue

        p = queue.pop(0)
        start = current_time
        exec_time = min(p['remaining_time'] if 'remaining_time' in p else p['burst'], quantum)
        
        # Initialize remaining time if not present
        if 'remaining_time' not in p:
            p['remaining_time'] = p['burst']
            
        p['remaining_time'] -= exec_time
        current_time += exec_time
        schedule.append((p['id'], start, exec_time))
        
        # Add new arrivals
        while queue_index < n and procs[queue_index]['arrival'] <= current_time:
            queue.append(procs[queue_index])
            queue_index += 1
            
        if p['remaining_time'] > 0:
            queue.append(p)
        else:
            # Update the original process object in the main list to store completion time
            for orig in processes:
                if orig['id'] == p['id']:
                    orig['completion_time'] = current_time
                    break
    
    return calculate_metrics(processes), schedule

# ==========================================
# 2. UI & PLOTTING
# ==========================================

st.set_page_config(page_title="CPU Scheduler", layout="wide")

st.title("CPU Scheduling Visualizer")
st.markdown("Configure your processes on the left, select an algorithm, and view the schedule.")

# --- SIDEBAR: INPUTS ---
with st.sidebar:
    st.header("Configuration")
    
    algo_choice = st.selectbox(
        "Select Algorithm",
        ("FCFS", "SJF (Non-Preemptive)", "Priority (Non-Preemptive)", "Round Robin")
    )

    quantum = 2
    if algo_choice == "Round Robin":
        quantum = st.number_input("Time Quantum", min_value=1, value=2)

    st.subheader("Process List")
    st.info("Edit the table below to add/remove processes.")
    
    # Default Data
    default_data = pd.DataFrame([
        {"Process ID": "P1", "Arrival Time": 0, "Burst Time": 8, "Priority": 3},
        {"Process ID": "P2", "Arrival Time": 1, "Burst Time": 4, "Priority": 1},
        {"Process ID": "P3", "Arrival Time": 2, "Burst Time": 9, "Priority": 2},
        {"Process ID": "P4", "Arrival Time": 3, "Burst Time": 5, "Priority": 4},
    ])
    
    user_df = st.data_editor(default_data, num_rows="dynamic")

    run_btn = st.button("Generate Schedule", type="primary")

# --- MAIN PAGE: LOGIC & OUTPUT ---
if run_btn:
    # 1. Prepare Data
    process_list = []
    for index, row in user_df.iterrows():
        process_list.append({
            'id': str(row['Process ID']),
            'arrival': int(row['Arrival Time']),
            'burst': int(row['Burst Time']),
            'priority': int(row['Priority'])
        })

    # 2. Run Selected Algorithm
    if algo_choice == "FCFS":
        (results, avg_tat, avg_wt), schedule = solve_fcfs(process_list)
    elif "SJF" in algo_choice:
        (results, avg_tat, avg_wt), schedule = solve_sjf(process_list)
    elif "Priority" in algo_choice:
        (results, avg_tat, avg_wt), schedule = solve_priority(process_list)
    elif "Round Robin" in algo_choice:
        (results, avg_tat, avg_wt), schedule = solve_rr(process_list, quantum)

    # 3. Display Metrics
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Average Turnaround Time", f"{avg_tat:.2f} ms")
    with col2:
        st.metric("Average Waiting Time", f"{avg_wt:.2f} ms")

    # 4. Gantt Chart Visualization
    st.subheader("Gantt Chart")
    
    fig, ax = plt.subplots(figsize=(10, 3))
    
    # Generate colors
    unique_ids = sorted(list(set(p['id'] for p in process_list)))
    colors = plt.cm.tab10(range(len(unique_ids)))
    color_map = {uid: colors[i] for i, uid in enumerate(unique_ids)}

    # Plot bars
    for p_id, start, duration in schedule:
        ax.barh(p_id, duration, left=start, color=color_map[p_id], edgecolor='black', alpha=0.9)
        # Label duration in center of bar
        ax.text(start + duration/2, p_id, str(duration), ha='center', va='center', color='white', fontweight='bold', fontsize=9)
        # Label start time
        ax.text(start, -0.6, str(start), fontsize=8, color='gray')

    # Label end time of last process
    last_end = schedule[-1][1] + schedule[-1][2]
    ax.text(last_end, -0.6, str(last_end), fontsize=8, color='gray')

    ax.set_xlabel("Time Units")
    ax.set_yticks(unique_ids)
    ax.grid(axis='x', linestyle='--', alpha=0.5)
    
    # Hide top and right spines
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    st.pyplot(fig)

    # 5. Detailed Table
    st.subheader("Detailed Metrics")
    result_df = pd.DataFrame(results)
    display_cols = ['id', 'arrival', 'burst', 'priority', 'completion_time', 'turnaround_time', 'waiting_time']
    
    # Rename columns for display
    rename_map = {
        'id': 'Process ID', 'arrival': 'Arrival', 'burst': 'Burst', 
        'priority': 'Priority', 'completion_time': 'Completion', 
        'turnaround_time': 'Turnaround (TAT)', 'waiting_time': 'Waiting (WT)'
    }
    
    st.dataframe(result_df[display_cols].rename(columns=rename_map), use_container_width=True)

else:
    st.info("Adjust the inputs in the sidebar and click 'Generate Schedule' to begin.")