def calculate_match_score(student_skills, job_skills):
    if not job_skills:
        return 0
    
    student_skills_lower = [s.lower() for s in student_skills]
    job_skills_lower = [s.lower() for s in job_skills]
    
    matched = 0
    for skill in job_skills_lower:
        if skill in student_skills_lower:
            matched += 1
    
    score = (matched / len(job_skills_lower)) * 100
    return round(score, 2)


def find_missing_skills(student_skills, job_skills):
    student_skills_lower = [s.lower() for s in student_skills]
    job_skills_lower = [s.lower() for s in job_skills]
    
    missing = []
    for skill in job_skills_lower:
        if skill not in student_skills_lower:
            missing.append(skill)
    
    return missing
