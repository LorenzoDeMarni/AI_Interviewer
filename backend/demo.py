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
    "CUDA", "Isaac Sim", "MuJoCo", "Jetson", "Bazel", "Kubernetes",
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


# Two technical questions per kind of role, picked from words in the job title and posting.
# Based on common interview topics for each field (e.g. robotics interviews often cover
# open- vs closed-loop control and sim-to-real; software interviews cover fundamentals).
ROLE_QUESTIONS = [
    (("robot", "autonom", "perception", "ros", "drone", "rover"), [
        "What's the difference between open-loop and closed-loop control? Give an example from a robot or system you've worked on.",
        "A robot works in simulation but fails on the real hardware. How would you track down why?",
    ]),
    (("machine learning", " ml ", " ai ", "vision", "model"), [
        "How would you tell whether a model is overfitting, and what would you do about it?",
        "How would you decide whether a model is good enough to deploy?",
    ]),
    (("data", "analyst", "analytics", "sql", "dashboard"), [
        "How would you check that the numbers in a report or dashboard are correct?",
        "Tell me about a time data changed your mind about a decision.",
    ]),
    (("electrical", "hardware", "embedded", "firmware", "circuit"), [
        "What's the difference between polling and interrupts, and when would you use each?",
        "How would you track down an intermittent fault on a circuit board?",
    ]),
    (("mechanical", "cad", "design engineer", "manufactur"), [
        "How do you check that a design will work before it's built?",
        "Tell me about a design you had to change after testing. What did you learn?",
    ]),
    (("software", "developer", "programmer", "engineer"), [
        "What's the difference between concurrency and parallelism, and when would you use threads?",
        "How is a string stored in memory in C compared with Python?",
    ]),
]
DEFAULT_ROLE_QUESTIONS = [
    "What would you want to accomplish in your first three months in this role?",
    "How do you prioritize when several tasks are due at the same time?",
]


def generate_questions(parsed, position, company, job_description):
    """A realistic interview: common opening and behavioural questions, two about the résumé,
    and technical questions about the role."""
    org = company or "our company"
    job_text = f" {position} {job_description} ".lower()
    skills = _specific_first(parsed.get("Skills") or [])
    projects = parsed.get("Projects") or []
    jobs = parsed.get("Work Experience") or []
    wanted = _specific_first([s for s in KNOWN_SKILLS if job_description and _has(job_description, s)])
    if "ROS 2" in wanted and "ROS" in wanted:
        wanted.remove("ROS")
    # Ask about a skill the posting wants, preferring one the résumé doesn't show yet.
    missing = [s for s in wanted if s not in skills]
    posting_skill = (missing or wanted or [None])[0]

    about_resume = []
    if projects:
        about_resume.append(f"Walk me through your {_as_noun(projects[0])}. What was your role, and what would you change if you built it again?")
    if jobs:
        about_resume.append(f"Tell me about your work as {_a(jobs[0])} {jobs[0]}. What's one result you're proud of?")
    if len(about_resume) < 2 and skills:
        about_resume.append(f"You list {skills[0]} on your résumé. How have you used it on a real project?")

    technical = next((qs for words, qs in ROLE_QUESTIONS if any(w in job_text for w in words)), DEFAULT_ROLE_QUESTIONS)

    questions = [
        "Tell me about yourself.",
        f"Why do you want to work at {org}, and what draws you to this role?",
        *about_resume,
        *technical,
    ]
    if posting_skill:
        questions.append(f"The role uses {posting_skill}. How have you used it, or how would you get up to speed?")
    questions += [
        "Tell me about the biggest challenge you've faced on a project. What did you do, and what was the result?",
        "Describe a time you disagreed with a teammate. How did you handle it?",
        "What's one weakness you're working on, and how?",
        "Do you have any questions for us?",
    ]
    return questions
