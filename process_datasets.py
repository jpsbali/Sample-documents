import os
import shutil
import pandas as pd
import re

# Define mappings
dataset_codes = {
    'SDC': 'SDC',
    'ENRON': 'ENRON',
    'DESSI': 'DESSI'
}

label_short = {
    'restricted': 'R',
    'confidential': 'C',
    'public': 'P',
    'unclassified': 'UC',
    'internal': 'C'  # Map internal to confidential
}

# Dataset folder paths (adjust if necessary)
dataset_folders = {
    'ENRON': 'enron',
    'DESSI': 'dessi'
}

# SDC has multiple subfolders
sdc_folders = [
    'mouhamet/dataset/dataset_i/test',
    'mouhamet/dataset/dataset_ii/test',
    'mouhamet/dataset/dataset_iii/test',
    'mouhamet/dataset/dataset_i/train',
    'mouhamet/dataset/dataset_ii/train',
    'mouhamet/dataset/dataset_iii/train'
]

# Create master_dataset folder
master_folder = 'master_dataset'
if not os.path.exists(master_folder):
    os.makedirs(master_folder)

# Initialize counters
counters = {code: 1 for code in dataset_codes.values()}

# Metadata list
metadata = []

def extract_label_sdc(filename):
    parts = filename.split('_')
    if len(parts) >= 3:
        return parts[2]
    return 'unclassified'  # default

def extract_label_dessi(filename):
    # Assume filename starts with label, e.g., restricted_001.txt
    parts = filename.split('_')
    if parts:
        return parts[0]
    return 'unclassified'

def process_enron_content(content):
    # Remove headers: everything before the first blank line
    lines = content.split('\n')
    body_start = 0
    for i, line in enumerate(lines):
        if line.strip() == '':
            body_start = i + 1
            break
    return '\n'.join(lines[body_start:])

def process_file(src_path, dataset_code, original_label, new_filename):
    dst_path = os.path.join(master_folder, new_filename)
    if dataset_code == 'ENRON':
        with open(src_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        content = process_enron_content(content)
        with open(dst_path, 'w', encoding='utf-8') as f:
            f.write(content)
    else:
        shutil.copy2(src_path, dst_path)

# Process each dataset
for dataset_key in ['SDC', 'ENRON', 'DESSI']:
    dataset_code = dataset_codes[dataset_key]
    folders_to_process = []
    if dataset_key == 'SDC':
        folders_to_process = sdc_folders
    else:
        folder = dataset_folders.get(dataset_key)
        if folder:
            folders_to_process = [folder]
    
    for folder in folders_to_process:
        if not os.path.exists(folder):
            print(f"Folder {folder} does not exist, skipping")
            continue
        for filename in os.listdir(folder):
            if dataset_key == 'DESSI':
                if not filename.endswith('.csv'):
                    continue
            elif dataset_key == 'ENRON':
                if not filename.endswith('.csv'):
                    continue
            else:
                if not filename.endswith('.txt'):
                    continue
            src_path = os.path.join(folder, filename)
            if dataset_key == 'DESSI':
                # Process CSV
                df_csv = pd.read_csv(src_path)
                for idx, row in df_csv.iterrows():
                    original_label = row['customer']
                    text = '\n'.join([f"{col}: {row[col]}" for col in df_csv.columns])
                    short_label = 'R'  # Always classify DESSI as restricted
                    counter = counters[dataset_code]
                    new_filename = f"{short_label}_{dataset_code}_{counter:03d}.txt"
                    counters[dataset_code] += 1
                    
                    dst_path = os.path.join(master_folder, new_filename)
                    with open(dst_path, 'w', encoding='utf-8') as f:
                        f.write(str(text))
                    
                    metadata.append({
                        'new_filename': new_filename,
                        'original_filename': f"{filename}_row_{idx}",
                        'original_label': original_label,
                        'source': dataset_code
                    })
            elif dataset_key == 'ENRON':
                # Process ENRON CSV
                df_enron = pd.read_csv(src_path)
                for idx, row in df_enron.iterrows():
                    original_label = 'unclassified'
                    text = row['message']  # Extract message content
                    short_label = label_short.get(original_label, 'UC')
                    counter = counters[dataset_code]
                    new_filename = f"{short_label}_{dataset_code}_{counter:03d}.txt"
                    counters[dataset_code] += 1
                    
                    dst_path = os.path.join(master_folder, new_filename)
                    with open(dst_path, 'w', encoding='utf-8') as f:
                        f.write(str(text))
                    
                    metadata.append({
                        'new_filename': new_filename,
                        'original_filename': row['file'],  # Use 'file' column as original filename
                        'original_label': original_label,
                        'source': dataset_code
                    })
            else:
                # Process TXT files (SDC)
                if dataset_key == 'SDC':
                    parts = filename.split('_')
                    if len(parts) < 2 or parts[1] != 'en':
                        continue  # Skip non-English files
                    original_label = extract_label_sdc(filename)
                else:
                    original_label = 'unclassified'
                
                short_label = label_short.get(original_label, 'UC')
                counter = counters[dataset_code]
                new_filename = f"{short_label}_{dataset_code}_{counter:03d}.txt"
                counters[dataset_code] += 1
                
                process_file(src_path, dataset_code, original_label, new_filename)
                
                metadata.append({
                    'new_filename': new_filename,
                    'original_filename': filename,
                    'original_label': original_label,
                    'source': dataset_code
                })

# Save metadata to CSV
df = pd.DataFrame(metadata)
df.to_csv('metadata.csv', index=False)

print("Processing complete.")
