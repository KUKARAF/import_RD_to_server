#!/usr/bin/env python3

import os
import requests
from dotenv import load_dotenv
from rdapi import RD

# Load environment variables from .env file
load_dotenv()
SLEEP=100 # Delay (ms) between requests - optional, default recommended
LONG_SLEEP=5000 # Long delay (ms) every 500 requests - optional, default recommended

# Fail-fast: Check for API token immediately after loading .env
if not os.getenv('READL_DEBRID_API_TOKEN'):
    raise EnvironmentError("READL_DEBRID_API_TOKEN environment variable is not set")

class RealDebridDownloads:
    def __init__(self):
        """Initialize with API token from .env"""
        api_token = os.getenv('READL_DEBRID_API_TOKEN')
        
        os.environ['RD_APITOKEN'] = api_token
        self.rd = RD()
        self.downloads = []
        self.fetch_all_downloads()
    
    def fetch_all_downloads(self):
        """Fetch all downloads from account"""
        page = 1
        while True:
            response = self.rd.downloads.get(limit=100, page=page)
            
            # Check if the response is successful
            if not response or not response.json():
                break
            
            data = response.json()
            if not data:
                break
                
            self.downloads.extend(data)
            page += 1
    
    def get_file_names(self):
        """Get list of all file names"""
        return [download['filename'] for download in self.downloads]
    
    def get_files(self):
        """Get full file info (name, link, id, etc)"""
        return [{
            'id': d['id'],
            'filename': d['filename'],
            'download_link': d['download'],
            'filesize': d.get('filesize', 0),
            'host': d.get('host', 'Unknown')
        } for d in self.downloads]
    
    def download_file(self, file_id, save_path='.', new_filename=None):
        """Download a file by its ID to specified path with optional new filename"""
        file_info = next((d for d in self.downloads if d['id'] == file_id), None)
        
        if not file_info:
            print(f"File ID {file_id} not found")
            return False
        
        download_url = file_info['download']
        filename = new_filename if new_filename else file_info['filename']
        filepath = os.path.join(save_path, filename)
        
        # Create directory if it doesn't exist
        os.makedirs(save_path, exist_ok=True)
        
        print(f"Downloading {filename} to {save_path}...")
        response = requests.get(download_url, stream=True)
        
        if response.status_code == 200:
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            print(f"Downloaded to {filepath}")
            return True
        else:
            print(f"Download failed: {response.status_code}")
            return False
    
    def delete_file(self, file_id):
        """Delete a file from Real-Debrid"""
        response = self.rd.downloads.delete(file_id)
        if response.status_code == 204:
            print(f"Deleted file {file_id}")
            # Remove from local list
            self.downloads = [d for d in self.downloads if d['id'] != file_id]
            return True
        else:
            print(f"Delete failed: {response.status_code}")
            return False


# Example usage
if __name__ == "__main__":
    # Initialize without passing token - it will be read from .env
    manager = RealDebridDownloads()
    
    # Get all file names
    print("Files in account:")
    for name in manager.get_file_names():
        print(f"  - {name}")
    
    # Get detailed file info
    print("\nDetailed file info:")
    for file in manager.get_files():
        print(f"  ID: {file['id']}")
        print(f"  Name: {file['filename']}")
        print(f"  Size: {file['filesize']} bytes")
        print(f"  Host: {file['host']}")
        print()
    
    # Download a file (uncomment and replace with actual ID)
    # manager.download_file('file_id_here', save_path='/path/to/save')
    
    # Delete a file (uncomment and replace with actual ID)
    # manager.delete_file('file_id_here')
