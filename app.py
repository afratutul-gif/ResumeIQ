import os
import PyPDF2
import docx
from flask import Flask, request, jsonify, session, send_file
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///resumeiq.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'resumeiq-secret-key'
app.config['UPLOAD_FOLDER'] = 'Upload'

db = SQLAlchemy(app)

# ===== DATABASE TABLES =====

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class Resume(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    file_path = db.Column(db.String(200), nullable=False)
    parsed_text = db.Column(db.Text, nullable=True)

class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    company = db.Column(db.String(200), nullable=False)
    required_skills = db.Column(db.Text, nullable=False)

class Recommendation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'), nullable=False)
    job_score = db.Column(db.Float, nullable=False)
    missing_skills = db.Column(db.Text, nullable=True)
    suggestions = db.Column(db.Text, nullable=True)

# ===== HELPER FUNCTIONS =====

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

def calculate_match_score(student_skills, job_skills):
    if not job_skills:
        return 0
    student_lower = [s.lower() for s in student_skills]
    job_lower = [s.lower() for s in job_skills]
    matched = sum(1 for skill in job_lower if skill in student_lower)
    return round((matched / len(job_lower)) * 100, 2)

def find_missing_skills(student_skills, job_skills):
    student_lower = [s.lower() for s in student_skills]
    job_lower = [s.lower() for s in job_skills]
    return [skill for skill in job_lower if skill not in student_lower]

def match_jobs(student_skills, jobs):
    results = []
    for job in jobs:
        job_skills = [s.strip() for s in job['required_skills'].split(',')]
        score = calculate_match_score(student_skills, job_skills)
        missing = find_missing_skills(student_skills, job_skills)
        suggestions = [f"Learn {skill} to improve your score" for skill in missing]
        results.append({
            'job_id': job['id'],
            'title': job['title'],
            'company': job['company'],
            'score': score,
            'missing_skills': missing,
            'suggestions': suggestions
        })
    results.sort(key=lambda x: x['score'], reverse=True)
    return results

# ===== ROUTES =====

@app.route('/')
def home():
   return send_file(os.path.join(os.path.dirname(__file__), 'Template', 'index.html'))
@app.route('/login.html')
def login_page():
    return send_file(os.path.join(os.path.dirname(__file__), 'Template', 'login.html'))

@app.route('/register.html')
def register_page():
    return send_file(os.path.join(os.path.dirname(__file__), 'Template', 'register.html'))

@app.route('/upload.html')
def upload_page():
    return send_file(os.path.join(os.path.dirname(__file__), 'Template', 'upload.html'))

@app.route('/results.html')
def results_page():
    return send_file(os.path.join(os.path.dirname(__file__), 'Template', 'result.html'))

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    existing = Student.query.filter_by(email=data['email']).first()
    if existing:
        return jsonify({'error': 'Email already registered'}), 400
    new_student = Student(name=data['name'], email=data['email'], password=data['password'])
    db.session.add(new_student)
    db.session.commit()
    return jsonify({'message': 'Registration successful!'}), 201

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    student = Student.query.filter_by(email=data['email'], password=data['password']).first()
    if not student:
        return jsonify({'error': 'Invalid email or password'}), 401
    session['student_id'] = student.id
    return jsonify({'message': 'Login successful!', 'student_id': student.id, 'name': student.name}), 200

@app.route('/upload', methods=['POST'])
def upload_resume():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    file = request.files['file']
    student_id = request.form.get('student_id')
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(file_path)
    text = parse_resume(file_path)
    skills = extract_skills(text)
    resume = Resume(student_id=student_id, file_path=file_path, parsed_text=text)
    db.session.add(resume)
    db.session.commit()
    jobs = Job.query.all()
    jobs_list = [{'id': j.id, 'title': j.title, 'company': j.company, 'required_skills': j.required_skills} for j in jobs]
    matches = match_jobs(skills, jobs_list)
    for match in matches:
        rec = Recommendation(
            student_id=student_id,
            job_id=match['job_id'],
            job_score=match['score'],
            missing_skills=', '.join(match['missing_skills']),
            suggestions=', '.join(match['suggestions'])
        )
        db.session.add(rec)
    db.session.commit()
    return jsonify({'skills_found': skills, 'matches': matches}), 200

@app.route('/add-sample-jobs', methods=['GET'])
def add_sample_jobs():
    sample_jobs = [
        Job(title='Python Developer', company='TechCorp BD', required_skills='python, flask, sql, git'),
        Job(title='Frontend Developer', company='SoftLab BD', required_skills='html, css, javascript, react'),
        Job(title='Data Analyst', company='DataBD', required_skills='python, pandas, numpy, sql, data analysis'),
        Job(title='Backend Developer', company='DevHouse', required_skills='python, django, rest apis, postgresql, docker'),
        Job(title='Full Stack Developer', company='WebAgency BD', required_skills='html, css, javascript, python, flask, sql'),
    ]
    for job in sample_jobs:
        db.session.add(job)
    db.session.commit()
    return jsonify({'message': '5 sample jobs added!'}), 200

with app.app_context():
    db.create_all()
    print("Database tables created!")

if __name__ == '__main__':
    app.run(debug=True)