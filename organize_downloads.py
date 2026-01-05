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
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    combined_conventions += f"\n\n--- {path} ---\n\n{content}"
            except Exception as e:
                print(f"Warning: Could not read {path}: {e}")
    
    return combined_conventions.strip()

def get_llm_suggestion(filename, conventions):
    """Get filename correction suggestion from Groq LLM"""
    client = Groq(api_key=os.getenv('GROQ_API_KEY'))
    
    prompt = f"""You are a file organization assistant. The following are the naming conventions for media files:

{conventions}

The current file is: {filename}

Please analyze this filename and suggest:
1. A corrected filename following the conventions
2. The appropriate directory path (Movies, TvShows, or root) where it should be placed

Respond in JSON format with keys:
- "new_filename": the corrected filename
- "new_path": the full path where it should be saved (e.g., "/mnt/raid/Movies", "/mnt/raid/TvShows", or "/mnt/raid")

Example response:
{{
  "new_filename": "Movie Name (2021) [1080p].mkv",
  "new_path": "/mnt/raid/Movies"
}}

If the file is already correctly named and in the right location, return the same filename and the current path."""
    
    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            model="openai/gpt-oss-20b",
            temperature=0.1,
            max_tokens=200,
        )
        
        response_content = chat_completion.choices[0].message.content
        
        # Extract JSON from response (in case there's extra text)
        try:
            # Try to find JSON in the response
            start = response_content.find('{')
            end = response_content.rfind('}') + 1
            if start != -1 and end != -1:
                json_str = response_content[start:end]
                return json.loads(json_str)
            else:
                print(f"Warning: Could not parse JSON from LLM response: {response_content}")
                return None
        except json.JSONDecodeError as e:
            print(f"Warning: Invalid JSON from LLM: {e}")
            print(f"Raw response: {response_content}")
            return None
            
    except Exception as e:
        print(f"Error calling Groq API: {e}")
        return None

def process_single_file(file_id, rd_manager, conventions, auto_delete=False):
    """Process a single file with LLM suggestion and download"""
    file_info = next((f for f in rd_manager.get_files() if f['id'] == file_id), None)
    if not file_info:
        return False, "File not found"

    current_filename = file_info['filename']
    suggestion = get_llm_suggestion(current_filename, conventions)
    if not suggestion:
        return False, "Failed to get LLM suggestion"

    new_filename = suggestion.get('new_filename', current_filename)
    new_path = suggestion.get('new_path', '/mnt/raid')

    if new_filename == current_filename and new_path == '/mnt/raid':
        return True, "No changes needed"

    # Download the file
    success = rd_manager.download_file(file_id, save_path=new_path, new_filename=new_filename)
    if not success:
        return False, "Download failed"

    # Delete from Real-Debrid if auto_delete is True
    if auto_delete:
        rd_manager.delete_file(file_id)
        return True, f"Downloaded to {new_path}/{new_filename} and deleted from RD"
    else:
        return True, f"Downloaded to {new_path}/{new_filename}"

def main():
    """Main function to organize downloads"""
    # Initialize RealDebridDownloads
    try:
        rd_manager = RealDebridDownloads()
    except Exception as e:
        print(f"Failed to initialize RealDebridDownloads: {e}")
        return
    
    # Read conventions
    print("Reading conventions files...")
    conventions = read_conventions()
    if not conventions:
        print("Warning: No conventions files found or they are empty")
        return
    
    # Get list of files
    files = rd_manager.get_files()
    if not files:
        print("No files found in Real-Debrid account")
        return
    
    print(f"Found {len(files)} files to process")
    
    # Process each file
    for file_info in files:
        current_filename = file_info['filename']
        file_id = file_info['id']
        
        print(f"\nProcessing: {current_filename}")
        
        # Get LLM suggestion
        suggestion = get_llm_suggestion(current_filename, conventions)
        
        if not suggestion:
            print(f"  Skipping due to LLM error")
            continue
        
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
