"""Demo mode: sample output without an OpenAI API key.

The real app sends the résumé and the job to GPT. In demo mode the app still reads the uploaded
résumé, but builds the parsed data and the questions from simple rules and templates. That lets
anyone run the full app (upload, parse, display) without an API key or any cost.
"""
import re

KNOWN_SKILLS = [
    "Python", "C++", "C", "Java", "JavaScript", "TypeScript", "React", "Node.js", "SQL",
    "ROS 2", "ROS", "OpenCV", "PyTorch", "TensorFlow", "YOLO", "TensorRT", "Docker", "AWS",
    "Linux", "Git", "MATLAB", "SOLIDWORKS", "Arduino", "Raspberry Pi", "Gazebo", "LiDAR",
    "Machine learning", "Computer vision", "Embedded systems", "CAD",
]

GENERIC = {"Python", "C", "C++", "Java", "JavaScript", "Git", "Linux", "SQL"}

SECTION_NAMES = {
    "skills": ("skills", "technical skills"),
    "education": ("education",),
    "experience": ("experience", "work experience", "employment"),
    "projects": ("projects", "personal projects", "extracurriculars"),
}


def _has(text, skill):
    """True if the skill appears as a whole word (so "C" doesn't match "C++")."""
    return re.search(r"(?<![\w+])" + re.escape(skill.lower()) + r"(?![\w+])", text.lower()) is not None


def _specific_first(skills):
    """Put specific skills (ROS 2, OpenCV) before generic ones (Python, Git)."""
    return [s for s in skills if s not in GENERIC] + [s for s in skills if s in GENERIC]


def _as_noun(name):
    """'Line-following robot' -> 'line-following robot', but keep acronyms like 'ROS'."""
    return name[0].lower() + name[1:] if len(name) > 1 and name[1].islower() else name


def _a(word):
    return "an" if word[:1].lower() in "aeiou" else "a"


def _sections(text):
    """Split résumé text into sections keyed by heading (skills, education, ...)."""
    sections, current = {}, "header"
    for raw in text.splitlines():
        line = raw.strip(" •-\t")
        if not line:
            continue
        heading = line.rstrip(":").lower()
        key = next((k for k, names in SECTION_NAMES.items() if heading in names), None)
        if key:
            current = key
            continue
        sections.setdefault(current, []).append(line)
    return sections


def parse_resume(text):
    """Pull the main fields out of résumé text with simple rules."""
    sections = _sections(text)
    header = sections.get("header", [])
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
    skills = [s for s in KNOWN_SKILLS if _has(text, s)]
    if "ROS 2" in skills and "ROS" in skills:
        skills.remove("ROS")
    skills.sort(key=lambda s: text.lower().find(s.lower()))  # order of appearance: Skills section first
    # A project or job line usually looks like "Name: what it does" or "Name — what it does".
    projects = [re.split(r"\s[—–-]\s|:", p, maxsplit=1)[0].strip() for p in sections.get("projects", [])]
    experience = [re.split(r"\s[—–-]\s|:", e, maxsplit=1)[0].strip() for e in sections.get("experience", [])]
    return {
        "Full Name": header[0] if header else "Candidate",
        "Contact Information": {"Email": email.group(0) if email else ""},
        "Skills": skills,
        "Education": sections.get("education", [])[:2],
        "Work Experience": [e for e in experience if e][:3],
        "Projects": [p for p in projects if p][:3],
    }


def generate_questions(parsed, position, company, job_description):
    """Build interview questions from the parsed résumé and the job details."""
    role = position or "candidate"
    org = company or "the company"
    skills = _specific_first(parsed.get("Skills") or [])
    projects = parsed.get("Projects") or []
    jobs = parsed.get("Work Experience") or []
    wanted = [s for s in KNOWN_SKILLS if job_description and _has(job_description, s)]
    if "ROS 2" in wanted and "ROS" in wanted:
        wanted.remove("ROS")
    overlap = _specific_first([s for s in wanted if s in skills])
    gap = _specific_first([s for s in wanted if s not in skills])
    shown = [s for s in skills if s not in overlap[:1]]

    questions = []
    if projects:
        questions.append(f"Walk me through your {_as_noun(projects[0])}. What problem did it solve, and what was your part in it?")
    if shown:
        questions.append(f"Your résumé lists {shown[0]}. Tell me about the hardest bug you've fixed using it.")
    if overlap:
        questions.append(f"The role calls for {overlap[0]}. How have you used it, and what would you do differently now?")
    if len(projects) > 1:
        questions.append(f"In your {_as_noun(projects[1])}, what trade-offs did you make, and how did you test that it worked?")
    if jobs:
        questions.append(f"What from your experience as {_a(jobs[0])} {jobs[0]} would help you as {_a(role)} {role} at {org}?")
    if gap:
        questions.append(f"The posting mentions {gap[0]}, which isn't on your résumé. How would you get up to speed in your first month?")
    questions += [
        f"Why do you want to be {_a(role)} {role} at {org} specifically?",
        "Tell me about a time a teammate disagreed with your technical approach. How did you resolve it?",
        f"If you joined {org} tomorrow, what would you want to learn in your first 90 days?",
    ]
    return questions
