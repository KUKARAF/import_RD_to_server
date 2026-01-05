#!/usr/bin/env python3

import os
import json
from dotenv import load_dotenv
from groq import Groq
from RealDebridDownloads import RealDebridDownloads

# Load environment variables
load_dotenv()

# Check for Groq API key
if not os.getenv('GROQ_API_KEY'):
    raise EnvironmentError("GROQ_API_KEY environment variable is not set")

def read_conventions():
    """Read and combine all CONVENTIONS.md files"""
    conventions_paths = [
        './mnt/raid/CONVENTIONS.md',
        './mnt/raid/Movies/CONVENTIONS.md',
        './mnt/raid/TvShows/CONVENTIONS.md'
    ]
    
    combined_conventions = ""
    for path in conventions_paths:
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
                combined_conventions += f"\n\n--- {path} ---\n\n{content}"
    
    return combined_conventions.strip()

def get_llm_suggestion(filename, conventions):
    """Get filename correction suggestion from Groq LLM"""
    client = Groq(api_key=os.getenv('GROQ_API_KEY'))
    
    # Available Groq models:
    # - openai/gpt-oss-120b
    # - gpt-oss-20b
    # - qwen3-32b
    # - kimi-k2-instruct-0905
    # - llama-3.3-70b-versatile
    
    prompt = f"""You are a file organization assistant. The following are the naming conventions for media files:

{conventions}

The current file is: {filename}

Please analyze this filename and suggest:
1. A corrected filename following the conventions
2. The appropriate directory path (Movies, TvShows, or root) where it should be placed

IMPORTANT: Do NOT make up any values. If you are unsure about information like IMDb IDs, release years, or quality tags, it's better to omit them than to guess incorrectly. Never invent an IMDb ID.

Do not include quality tags like [1080p], [720p], etc. in the filename.

Respond with the path and filename on separate lines. First line: the full path. Second line: the filename.

Example response:
./mnt/raid/Movies
Movie Name (2021).mkv

If the file is already correctly named and in the right location, return the same path and filename."""
    
    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        model="llama-3.3-70b-versatile",
        temperature=0.1,
        max_tokens=500,
    )
    
    response_content = chat_completion.choices[0].message.content.strip()
    
    # Debug: Print the raw response
    print(f"DEBUG: LLM raw response: '{response_content}'")
    
    # Check for empty response
    if not response_content:
        raise ValueError("LLM returned an empty response")
    
    # Parse two-line response
    lines = [line.strip() for line in response_content.split('\n') if line.strip()]
    if len(lines) < 2:
        raise ValueError(f"LLM response does not contain two lines: {response_content}")
    
    return {
        "new_path": lines[0],
        "new_filename": lines[1]
    }

def process_single_file(file_id, rd_manager, conventions, auto_delete=False):
    """Process a single file with LLM suggestion and download"""
    file_info = next((f for f in rd_manager.get_files() if f['id'] == file_id), None)
    if not file_info:
        raise ValueError(f"File ID {file_id} not found")

    current_filename = file_info['filename']
    suggestion = get_llm_suggestion(current_filename, conventions)
    new_filename = suggestion.get('new_filename', current_filename)
    new_path = suggestion.get('new_path', '/mnt/raid')

    if new_filename == current_filename and new_path == '/mnt/raid':
        return "No changes needed"

    # Download the file
    success = rd_manager.download_file(file_id, save_path=new_path, new_filename=new_filename)
    if not success:
        raise RuntimeError("Download failed")

    # Delete from Real-Debrid if auto_delete is True
    if auto_delete:
        rd_manager.delete_file(file_id)
        return f"Downloaded to {new_path}/{new_filename} and deleted from RD"
    else:
        return f"Downloaded to {new_path}/{new_filename}"

def main():
    """Main function to organize downloads"""
    # Initialize RealDebridDownloads
    rd_manager = RealDebridDownloads()
    
    # Read conventions
    conventions = read_conventions()
    
    # Get list of files
    files = rd_manager.get_files()
    print(f"Found {len(files)} files to process")
    
    # Process each file
    for file_info in files:
        current_filename = file_info['filename']
        file_id = file_info['id']
        
        print(f"\nProcessing: {current_filename}")
        
        # Get LLM suggestion
        suggestion = get_llm_suggestion(current_filename, conventions)
        new_filename = suggestion.get('new_filename', current_filename)
        new_path = suggestion.get('new_path', '/mnt/raid')
        
        # Check if changes are needed
        if new_filename == current_filename and new_path == '/mnt/raid':
            print(f"  No changes needed")
            continue
        
        print(f"  Suggested filename: {new_filename}")
        print(f"  Suggested path: {new_path}")
        
        # Confirm before downloading
        response = input("  Proceed with download? (y/n): ").lower().strip()
        if response != 'y':
            print(f"  Skipping")
            continue
        
        # Download with new filename and path
        success = rd_manager.download_file(file_id, save_path=new_path, new_filename=new_filename)
        
        if success:
            # Optionally delete from Real-Debrid after successful download
            delete_response = input("  Delete from Real-Debrid after download? (y/n): ").lower().strip()
            if delete_response == 'y':
                rd_manager.delete_file(file_id)

if __name__ == "__main__":
    main()
