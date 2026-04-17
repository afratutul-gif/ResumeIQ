from utils.scorer import calculate_match_score, find_missing_skills

def match_jobs(student_skills, jobs):
    results = []
    
    for job in jobs:
        job_skills = job['required_skills'].split(',')
        job_skills = [s.strip() for s in job_skills]
        
        score = calculate_match_score(student_skills, job_skills)
        missing = find_missing_skills(student_skills, job_skills)
        suggestions = [f"Learn {skill} to improve your match score" for skill in missing]
        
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