#!/usr/bin/env python3

import os
from flask import Flask, render_template_string, request, redirect, url_for, flash
from RealDebridDownloads import RealDebridDownloads
from organize_downloads import read_conventions, process_single_file

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'default-secret-key-change-this')

# Initialize RealDebridDownloads and conventions at startup
try:
    rd_manager = RealDebridDownloads()
except Exception as e:
    print(f"Failed to initialize RealDebridDownloads: {e}")
    rd_manager = None

conventions = read_conventions()

@app.route('/')
def index():
    if rd_manager is None:
        return "Error: RealDebridDownloads not initialized. Check your API token.", 500

    files = rd_manager.get_files()
    return render_template_string('''
    <!doctype html>
    <html>
    <head>
        <title>Real-Debrid Organizer</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; }
            table { border-collapse: collapse; width: 100%; }
            th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
            th { background-color: #4CAF50; color: white; }
            tr:nth-child(even) { background-color: #f2f2f2; }
            button { background-color: #008CBA; color: white; padding: 5px 10px; border: none; cursor: pointer; }
            button:hover { background-color: #005f73; }
            .flash { padding: 10px; margin-bottom: 10px; border-radius: 5px; }
            .flash.success { background-color: #d4edda; color: #155724; }
            .flash.error { background-color: #f8d7da; color: #721c24; }
        </style>
    </head>
    <body>
        <h1>Real-Debrid Files</h1>
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="flash {{ category }}">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        <table>
            <tr>
                <th>Filename</th>
                <th>Size (bytes)</th>
                <th>Host</th>
                <th>Action</th>
            </tr>
            {% for file in files %}
            <tr>
                <td>{{ file.filename }}</td>
                <td>{{ "{:,}".format(file.filesize) }}</td>
                <td>{{ file.host }}</td>
                <td>
                    <form action="{{ url_for('import_file', file_id=file.id) }}" method="post" style="display: inline;">
                        <button type="submit">Import</button>
                    </form>
                </td>
            </tr>
            {% endfor %}
        </table>
    </body>
    </html>
    ''', files=files)

@app.route('/import/<file_id>', methods=['POST'])
def import_file(file_id):
    if rd_manager is None:
        flash("RealDebridDownloads not initialized", "error")
        return redirect(url_for('index'))

    success, message = process_single_file(file_id, rd_manager, conventions, auto_delete=False)
    if success:
        flash(f"Success: {message}", "success")
    else:
        flash(f"Error: {message}", "error")

    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
