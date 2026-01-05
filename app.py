#!/usr/bin/env python3

import os
from flask import Flask, render_template, request, redirect, url_for, flash
from RealDebridDownloads import RealDebridDownloads
from organize_downloads import read_conventions, process_single_file

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'default-secret-key-change-this')

# Initialize RealDebridDownloads and conventions at startup
try:
    rd_manager = RealDebridDownloads()
    conventions = read_conventions()
except EnvironmentError as e:
    print(f"Error initializing RealDebridDownloads: {e}")
    rd_manager = None
    conventions = None
except Exception as e:
    print(f"Unexpected error during initialization: {e}")
    rd_manager = None
    conventions = None

@app.route('/')
def index():
    if not rd_manager or not conventions:
        flash("Error: RealDebridDownloads not initialized properly. Check your API token.", "error")
        files = []
    else:
        files = rd_manager.get_files()
    
    return render_template('index.html', files=files)

@app.route('/import/<file_id>', methods=['POST'])
def import_file(file_id):
    if not rd_manager or not conventions:
        flash("Error: RealDebridDownloads not initialized properly.", "error")
    else:
        try:
            message = process_single_file(file_id, rd_manager, conventions, auto_delete=False)
            flash(f"Success: {message}", "success")
        except Exception as e:
            flash(f"Error: {str(e)}", "error")

    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
