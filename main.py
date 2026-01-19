import requests
import xml.etree.ElementTree as ET
import sqlite3
from pathlib import Path
import tmdbsimple as tmdb
import time
import json
import subprocess
import sys

# Load configuration
with open('config.json', 'r') as f:
    config = json.load(f)

# Set TMDB API key
tmdb.API_KEY = config['tmdb']['api_key']
tmdb.REQUESTS_TIMEOUT = config['tmdb']['timeout']

# Get EPG settings
epg_url = config['epg']['url']
epg_file = config['epg']['file']
db_file = config['database']['file']

# Remove existing EPG file if it exists
if Path(epg_file).exists():
    Path(epg_file).unlink()
    print(f"Removed existing {epg_file}")

print("Downloading EPG...")
try:
    response = requests.get(epg_url, timeout=10)
    response.raise_for_status()
    
    with open(epg_file, 'w', encoding='utf-8') as f:
        f.write(response.text)
    print(f"EPG saved to {epg_file}")
except Exception as e:
    print(f"Error downloading EPG: {e}")
    exit(1)

# Parse XMLTV and extract programme titles
print("Parsing EPG...")
try:
    tree = ET.parse(epg_file)
    root = tree.getroot()
    programmes = []
    
    for programme in root.findall('programme'):
        title_elem = programme.find('title')
        if title_elem is not None and title_elem.text:
            programmes.append(title_elem.text)
    
    print(f"Found {len(programmes)} programme entries")
except Exception as e:
    print(f"Error parsing EPG: {e}")
    exit(1)

# Create database and store unique titles
conn = sqlite3.connect(db_file)
cursor = conn.cursor()

# Create table
cursor.execute('''
    CREATE TABLE IF NOT EXISTS programmes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT UNIQUE NOT NULL,
        POSTER_URL TEXT,
        Processed INTEGER DEFAULT 0
    )
''')

# Insert unique programme titles
inserted = 0
duplicates = 0

for title in programmes:
    try:
        cursor.execute('INSERT INTO programmes (title) VALUES (?)', (title,))
        inserted += 1
    except sqlite3.IntegrityError:
        duplicates += 1

conn.commit()

# Display summary
cursor.execute('SELECT COUNT(*) FROM programmes')
total_unique = cursor.fetchone()[0]

print(f"\nDatabase Summary:")
print(f"Total programmes processed: {len(programmes)}")
print(f"Unique titles inserted: {inserted}")
print(f"Duplicates skipped: {duplicates}")
print(f"Total unique in database: {total_unique}")

# Display first 10 programmes
print(f"\nFirst 10 programmes in database:")
cursor.execute('SELECT title FROM programmes LIMIT 10')
for row in cursor.fetchall():
    print(f"  - {row[0]}")

conn.close()
print(f"\nDatabase saved to {db_file}")

# Fetch poster URLs from TMDB and update database
print("\nFetching poster URLs from TMDB...")
conn = sqlite3.connect(db_file)
cursor = conn.cursor()

cursor.execute('SELECT id, title, Processed FROM programmes')
programmes_to_update = cursor.fetchall()

updated = 0
failed = 0
base_url = "https://image.tmdb.org/t/p/w500"
request_delay = 0.25  # Base delay between requests (4 requests per second = TMDB limit)
backoff_multiplier = 2
max_retries = 3

for index, (prog_id, title, processed) in enumerate(programmes_to_update):
    # Skip if already processed
    if processed == 1:
        print(f"  ⊘ {title}: Already processed, skipping")
        continue
    
    retry_count = 0
    current_delay = request_delay
    success = False
    cursor.execute('UPDATE programmes SET Processed = 1 WHERE id = ?', (prog_id,))
    while retry_count < max_retries and not success:
        try:
            # Search for the programme on TMDB
            search = tmdb.Search()
            response = search.tv(query=title)
            
            if response.get('results') and len(response['results']) > 0:
                # Get the first result and extract poster path
                first_result = response['results'][0]
                poster_path = first_result.get('poster_path')
                
                if poster_path:
                    poster_url = base_url + poster_path
                    cursor.execute('UPDATE programmes SET POSTER_URL = ? WHERE id = ?', 
                                 (poster_url, prog_id))
                    updated += 1
                    print(f"  ✓ {title}: {poster_url}")
                else:
                    print(f"  ✗ {title}: No poster found")
                    failed += 1
            else:
                print(f"  ✗ {title}: Not found on TMDB")
                failed += 1
                
            success = True
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:  # Rate limited
                retry_count += 1
                if retry_count < max_retries:
                    print(f"  ⏳ Rate limited. Backing off for {current_delay}s...")
                    time.sleep(current_delay)
                    current_delay *= backoff_multiplier
                else:
                    print(f"  ✗ {title}: Rate limited (max retries exceeded)")
                    failed += 1
                    success = True
            else:
                print(f"  ✗ {title}: HTTP Error {e.response.status_code}")
                failed += 1
                success = True
                
        except Exception as e:
            print(f"  ✗ {title}: Error - {e}")
            failed += 1
            success = True
    
    # Add delay between requests (be respectful to the API)
    if index < len(programmes_to_update) - 1:
        cursor.execute('UPDATE programmes SET Processed = 1 WHERE id = ?', (prog_id,))
        conn.commit()
        time.sleep(request_delay)

conn.commit()
conn.close()

print(f"\nPoster Update Summary:")
print(f"Successfully updated: {updated}")
print(f"Failed to find: {failed}")

# Automatically add posters to EPG
print("\n" + "="*60)
print("Adding posters to EPG file...")
print("="*60)

try:
    result = subprocess.run([sys.executable, 'add_posters_to_epg.py'], 
                          capture_output=False, text=True, check=True)
    print("\nSuccessfully added posters to EPG!")
except subprocess.CalledProcessError as e:
    print(f"\nError adding posters to EPG: {e}")
except Exception as e:
    print(f"\nFailed to run add_posters_to_epg.py: {e}")