import os
import requests  
import google.generativeai as genai  
from openai import OpenAI  


# reading all source code files from project folder
def get_file_content(directory):
    """Recursively get content of all code files in the directory."""
    code_files = []
    ignored_dirs = ['.git', 'node_modules', 'venv', '__pycache__', '.idea', '.vscode']
    ignored_extensions = ['.pyc', '.git', '.png', '.jpg', '.jpeg', '.svg', '.ico', '.woff', '.woff2', '.ttf', '.eot']
    
    for root, dirs, files in os.walk(directory): 
        # Skip ignored directories
        dirs[:] = [d for d in dirs if d not in ignored_dirs]
        
        for file in files:
            # skip ignored file extensions
            if any(file.endswith(ext) for ext in ignored_extensions):
                continue
            
            file_path = os.path.join(root, file)
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                relative_path = os.path.relpath(file_path, directory)
                code_files.append({
                    'path': relative_path,
                    'content': content
                })
            except Exception as e:
                print(f"Error reading file {file_path}: {str(e)}")
    
    return code_files


# generate docs prompt - llms
def generate_prompt(directory):
    """Generate a unified prompt for all LLMs."""
    code_files = get_file_content(directory)  
    prompt = """
    Please analyze the following codebase and generate comprehensive documentation in Markdown format.

    The documentation should include:
    For User Centric
    1. Project Overview - What the application does
    2. Features of web or app (with respect to the project)
    3. How user will use those features.

    For developer centric
    1. An overview of the project.
    2. Key Features - Main functionalities of the application
    3. Architecture - The main components and how they interact
    4. Code Structure - Brief guide of key files and their purpose
    5. External APIs (LLMs APIs) - Guide about the particular platform
    6. Dependencies - List of external libraries and tools
    7. Setup Instructions - How to install and run the application

    For each section, Make it concise, professional and easy to understand with each clear section. Make clear segregation for both user centric and developer centric. Add only relevant detail that would be in the code base. keep in mind about the good documentation.

    Here is the code:
    """  #  prompt structure
    for file in code_files:  
        prompt += f"\n\n### File: {file['path']}\n```\n{file['content']}\n```"  
    
    return prompt  

# OPENAI 
def process_code_with_openai(directory, api_key):
    """Process code using OpenAI's API."""
    if not api_key:  
        raise ValueError("OpenAI API key is required.")
    prompt = generate_prompt(directory)  
    client = OpenAI(api_key=api_key)  
    response = client.chat.completions.create(  
        model="gpt-4o-mini",  
        messages=[
            {"role": "system", "content": "You are a documentation expert who analyzes code and creates comprehensive documentation."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.2,  
        max_tokens=2000 
    )
    return response.choices[0].message.content 

# GEMINI
def process_code_with_gemini(directory, api_key):
    """Process code using Google's Gemini API."""
    if not api_key: 
        raise ValueError("Gemini API key is required.")
    genai.configure(api_key=api_key) 
    prompt = generate_prompt(directory)  
    model = genai.GenerativeModel('gemini-2.5-flash-preview-04-17')  
    response = model.generate_content(prompt)  
    return response.text  

# DEEPSEEK
def process_code_with_deepseek(directory, api_key):
    """Process code using DeepSeek's API."""
    if not api_key: 
        raise ValueError("DeepSeek API key is required.")
    prompt = generate_prompt(directory)  
    headers = {
        "Content-Type": "application/json", 
        "Authorization": f"Bearer {api_key}"  
    }
    payload = {
        "model": "deepseek-coder",  
        "messages": [
            {"role": "system", "content": "You are a documentation expert who analyzes code and creates comprehensive documentation."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.2,  
        "max_tokens": 2000  
    }
    response = requests.post(  
        "https://api.deepseek.com/v1/chat/completions",  
        headers=headers, 
        json=payload  
    )
    if response.status_code == 200: 
        return response.json()["choices"][0]["message"]["content"] 
    else:  
        raise Exception(f"DeepSeek API error: {response.text}") 