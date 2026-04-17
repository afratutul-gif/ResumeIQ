import PyPDF2
import docx
import os

def parse_resume(file_path):
    text = ""
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == '.pdf':
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text()
    
    elif ext == '.docx':
        doc = docx.Document(file_path)
        for para in doc.paragraphs:
            text += para.text + "\n"
    
    return text


def extract_skills(text):
    skills_list = [
        'python', 'java', 'javascript', 'c++', 'c#', 'php',
        'html', 'css', 'react', 'angular', 'nodejs', 'flask', 'django',
        'sql', 'mysql', 'postgresql', 'mongodb', 'sqlite',
        'git', 'docker', 'linux', 'rest apis', 'machine learning',
        'data analysis', 'tensorflow', 'pandas', 'numpy'
    ]
    
    text_lower = text.lower()
    found_skills = []
    for skill in skills_list:
        if skill in text_lower:
            found_skills.append(skill)
    
    return found_skills