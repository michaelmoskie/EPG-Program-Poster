# EPG Program Poster

A Python utility that downloads XMLTV EPG data, fetches program poster URLs from TMDB, stores them in a database, and enriches the EPG XML with poster images for use with Jellyfin and other media centers.

## Features

- **Download EPG**: Fetches XMLTV EPG data from a configured URL
- **Database Storage**: Stores unique program titles with associated poster URLs
- **TMDB Integration**: Automatically searches TMDB for program posters
- **Smart Fallback**: Uses channel icons for programs not found in TMDB
- **Rate Limiting**: Implements exponential backoff to respect API rate limits
- **Resume Capability**: Tracks processed programs to allow resuming interrupted runs
- **XML Enrichment**: Adds poster icons to the EPG XML following XMLTV standards
- **Proper Formatting**: Maintains consistent XML indentation and structure

## Prerequisites

- Python 3.7+
- Internet connection
- TMDB API key (free from [https://www.themoviedb.org/api](https://www.themoviedb.org/api))

## Installation

1. Clone or download the project
2. Create a virtual environment:
   ```bash
   python -m venv .venv
   ```

3. Activate the virtual environment:
   - **Windows (PowerShell)**: `.\.venv\Scripts\Activate.ps1`
   - **Windows (CMD)**: `.venv\Scripts\activate.bat`
   - **Linux/Mac**: `source .venv/bin/activate`

4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

Edit `config.json` with your settings:

```json
{
  "tmdb": {
    "api_key": "YOUR_TMDB_API_KEY",
    "timeout": 5
  },
  "epg": {
    "url": "http://your-epg-source",
    "file": "epg.xml"
  },
  "database": {
    "file": "programmes.db"
  }
}
```

### Required Settings

- `tmdb.api_key`: Your TMDB API key (get it free from https://www.themoviedb.org/api)
- `epg.url`: URL to your XMLTV EPG source
- `epg.file`: Path where EPG XML will be saved (default: `epg.xml`)
- `database.file`: Path for the SQLite database (default: `programmes.db`)

## Usage

Run the main script to execute the complete workflow:

```bash
python main.py
```

This will:
1. Delete any existing EPG file
2. Download a fresh EPG from the configured URL
3. Parse and store unique program titles in the database
4. Search TMDB for poster URLs for each program (with rate limiting)
5. Automatically enrich the EPG XML with poster icons
6. Save the updated EPG to `epg.xml`

### Individual Scripts

If you need to run components separately:

- **Process EPG only** (skip TMDB search):
  ```bash
  python add_posters_to_epg.py
  ```

## Database Schema

The `programmes.db` SQLite database stores:

| Column | Type | Purpose |
|--------|------|---------|
| id | INTEGER | Primary key |
| title | TEXT | Program title (unique) |
| POSTER_URL | TEXT | Full URL to poster image |
| Processed | INTEGER | 0 = not searched, 1 = already searched |

## How It Works

1. **EPG Download**: Fetches the XMLTV file from your configured source
2. **Program Extraction**: Parses programs and extracts unique titles
3. **Database Storage**: Stores titles with a `Processed` flag set to 0
4. **TMDB Search**: For unprocessed programs, searches TMDB and updates `Processed` to 1
5. **Fallback Icons**: If a program isn't found in TMDB, uses the corresponding channel's icon
6. **XML Enrichment**: Adds `<icon src="..."/>` elements to programs in the EPG XML
7. **Output**: Saves the enriched EPG back to `epg.xml`

## Rate Limiting

The script respects TMDB API rate limits:
- **Default delay**: 0.25 seconds between requests (4 requests/second)
- **On rate limit (HTTP 429)**:
  - Backs off exponentially (0.25s → 0.5s → 1s)
  - Retries up to 3 times before giving up

## Error Handling

- **Network errors**: Logged with details, processing continues
- **TMDB not found**: Program marked as processed, uses channel icon if available
- **Missing icon**: Program skipped but noted in output summary
- **Rate limit exceeded**: Program marked as processed, can be resumed later

## Output

After running `main.py`:

- **epg.xml**: Updated EPG with poster icons
- **programmes.db**: Database of programs and their poster URLs
- **Console output**: Summary statistics and progress

## Security

⚠️ **Important**: The `config.json` file contains your TMDB API key. 

**Never commit this to version control!** The `.gitignore` file is configured to exclude it. To share the project:

1. Create `config.json.example` as a template
2. Use environment variables or a secrets manager for production
3. Document the required configuration in this README

## Project Structure

```
EPG-Program-Poster/
├── main.py                    # Main script - downloads EPG and processes posters
├── add_posters_to_epg.py     # Enriches EPG XML with poster icons
├── config.json               # Configuration (DO NOT COMMIT)
├── config.json.example       # Configuration template
├── requirements.txt          # Python dependencies
├── .gitignore               # Git ignore rules
├── README.md                # This file
├── programmes.db            # SQLite database (generated)
└── epg.xml                  # Downloaded EPG (generated)
```

## Troubleshooting

### "config.json not found"
- Make sure `config.json` exists in the project root
- Use `config.json` as a template to create your own

### "Invalid EPG XML" error in Jellyfin
- Ensure the EPG URL is correct and accessible
- Check that the EPG format is valid XMLTV
- Verify the enriched XML is well-formed

### TMDB API key not working
- Verify your API key is correct
- Check that your account isn't rate-limited
- Ensure the key has read permissions enabled

### Slow performance on first run
- Initial TMDB searches take time due to rate limiting
- Subsequent runs only process unprocessed programs
- Use the `Processed` flag to resume interrupted runs

## License

This project is provided as-is for personal use.

## Contributing

Feel free to modify and improve this project for your needs!

![Repo views](https://views.michaelmoskie.com/repo/EPG-Program-Poster.svg)
