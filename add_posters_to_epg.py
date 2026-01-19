import xml.etree.ElementTree as ET
import sqlite3
from pathlib import Path
import json

# Load configuration
with open('config.json', 'r') as f:
    config = json.load(f)

db_file = config['database']['file']
epg_file = config['epg']['file']

# Load database
conn = sqlite3.connect(db_file)
cursor = conn.cursor()

# Create a dictionary of programme titles to poster URLs
cursor.execute('SELECT title, POSTER_URL FROM programmes WHERE POSTER_URL IS NOT NULL')
poster_map = {row[0]: row[1] for row in cursor.fetchall()}
conn.close()

print(f"Loaded {len(poster_map)} programmes with poster URLs from database")

# Parse EPG XML
print(f"\nProcessing {epg_file}...")

try:
    tree = ET.parse(epg_file)
    root = tree.getroot()
except Exception as e:
    print(f"Error parsing EPG: {e}")
    exit(1)

# Build a map of channel IDs to their icon URLs
channel_icons = {}
for channel in root.findall('channel'):
    channel_id = channel.get('id')
    icon_elem = channel.find('icon')
    if icon_elem is not None and icon_elem.get('src'):
        channel_icons[channel_id] = icon_elem.get('src')

print(f"Found {len(channel_icons)} channels with icon URLs")

# Traverse programmes and add poster URLs
updated = 0
from_db = 0
from_channel = 0
not_found = 0

for programme in root.findall('programme'):
    title_elem = programme.find('title')
    channel_id = programme.get('channel')
    
    if title_elem is not None and title_elem.text:
        title = title_elem.text
        poster_url = None
        
        # First, check if programme is in database with poster URL
        if title in poster_map:
            poster_url = poster_map[title]
            from_db += 1
        # Otherwise, try to use channel's icon URL
        elif channel_id in channel_icons:
            poster_url = channel_icons[channel_id]
            from_channel += 1
        else:
            not_found += 1
        
        if poster_url:
            # Remove existing icon element if it exists
            existing_icon = programme.find('icon')
            if existing_icon is not None:
                programme.remove(existing_icon)
            
            # Add new icon element following XMLTV standard
            icon_elem = ET.Element('icon')
            icon_elem.set('src', poster_url)
            
            # Insert icon after title
            title_index = list(programme).index(title_elem)
            programme.insert(title_index + 1, icon_elem)
            
            updated += 1
            if poster_url in poster_map.values():
                print(f"  ✓ {title}: Added poster URL from database")
            else:
                print(f"  ✓ {title}: Added icon URL from channel")

# Save modified EPG back to original file with proper indentation
try:
    # Register namespace to preserve prefixes
    ET.register_namespace('', 'http://www.w3.org/2001/XMLSchema')
    
    # Add indentation for proper formatting
    def indent(elem, level=0):
        i = "\n" + level * "  "
        if len(elem):
            if not elem.text or not elem.text.strip():
                elem.text = i + "  "
            if not elem.tail or not elem.tail.strip():
                elem.tail = i
            for child in elem:
                indent(child, level + 1)
            if not child.tail or not child.tail.strip():
                child.tail = i
        else:
            if level and (not elem.tail or not elem.tail.strip()):
                elem.tail = i
    
    indent(root)
    tree.write(epg_file, encoding='utf-8', xml_declaration=True)
    print(f"\nSuccessfully updated {epg_file}")
except Exception as e:
    print(f"Error saving EPG: {e}")
    exit(1)

print(f"\nPoster Addition Summary:")
print(f"Programmes updated from database: {from_db}")
print(f"Programmes updated from channel icon: {from_channel}")
print(f"Total programmes updated: {updated}")
print(f"Programmes not found in database or channel: {not_found}")
