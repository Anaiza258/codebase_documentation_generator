from flask import Flask, render_template, request, jsonify, send_file
import os
import requests
import shutil
import zipfile
import tempfile
from werkzeug.utils import secure_filename
from llms  import process_code_with_openai, process_code_with_gemini, process_code_with_deepseek


# initialize app
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# home page route
@app.route('/')
def index():
    return render_template('index.html')

# upload folder or paste github repo link
@app.route('/upload', methods=['POST'])
def upload_file():
    """ handling of zip folder or github repository link"""
    if 'file' not in request.files and 'github_url' not in request.form:
        return jsonify({'error': 'No file or Github URL provided'}), 400
    
    # read inputs from the request 
    model = request.form.get('model', 'openai').lower()
    api_key = request.form.get('api_key', '') 
    temp_dir = tempfile.mkdtemp()  # temporary directory for processing code base

    if not api_key:
        return jsonify({'error': f'{model.capitalize()} API key is required'}), 400
    
    try:
        #  zip file upload
        if 'file' in request.files and request.files['file'].filename != '':
            file = request.files['file'] 
            if not file.filename.endswith('.zip'):
                return jsonify({'error': 'Only Zip files are allowed'}), 400
            
            # create and save secure file path
            zip_path = os.path.join(temp_dir, secure_filename(file.filename))
            file.save(zip_path)

            # extract zip file
            try:
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall(temp_dir)
            except zipfile.BadZipFile:
                return jsonify({'error': 'Uploaded file is not a valid ZIP archive'}), 400
            
            # # Remove the ZIP file after extraction
            # os.remove(zip_path)


        # Github URL handling
        elif 'github_url' in request.form:
            github_url = request.form['github_url']
            if not download_github_repo(github_url, temp_dir):
                return jsonify({'error': 'Failed to download github repository'}), 400
            
        # process the code base with selected LLM
        if model == 'openai':
            docs = process_code_with_openai(temp_dir, api_key)
        elif model == 'gemini':
            docs = process_code_with_gemini(temp_dir, api_key)
        elif model == 'deepseek':
            docs = process_code_with_deepseek(temp_dir, api_key)
        else:
            return jsonify({'error': ' Invalid model selected'}), 400
        
        # saved the generated documentation to a file
        doc_path = os.path.join(app.config['UPLOAD_FOLDER'], 'documentation.md')
        with open(doc_path, 'w',  encoding='utf-8') as f:
            f.write(docs)

        # return success response with download link
        return jsonify({
            'success': True,
            'message': 'Documentation generated successfully',
            'download_url': '/download'
        })

    except Exception as e:  
        return jsonify({'error': str(e)}), 500  
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)  

# download github url 
def download_github_repo(github_url, temp_dir):
    """ Download github repository as zip file and extract it."""
    try:
        # convert github url into an API zip url
        if 'github.com' in github_url:
            parts = github_url.split('github.com/')
            owner, repo = parts[1].split('/')[:2]  
            zip_url = f"https://api.github.com/repos/{owner}/{repo}/zipball/main"  
            
            # download zip file from the url 
            response = requests.get(zip_url, stream=True)
            if response.status_code != 200:
                return False
            
            zip_path = os.path.join(temp_dir, 'repo.zip')
            with open(zip_path, 'wb') as f:   
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk) 

            # extract download zip file
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:  
                zip_ref.extractall(temp_dir)

            return True # return success when repo download and extract correctly
        
        return False # return false when there is any error
    except Exception:
        return False
    

# download generated document
@app.route('/download')
def download():
    doc_path = os.path.join(app.config['UPLOAD_FOLDER'], 'documentation.md') 
    if os.path.exists(doc_path): 
        return send_file(doc_path, as_attachment=True) 
    return jsonify({'error': 'Documentation not found'}), 404 

if __name__ == '__main__':
    app.run(debug=True)
            


