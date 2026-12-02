import json
import os
import re
import tempfile

import docx
import PyPDF2
from dotenv import load_dotenv
from openai import AsyncOpenAI
from quart import Quart, jsonify, request
from quart_cors import cors

import demo

load_dotenv()  # Load environment variables from .env file

# Demo mode runs the whole app without an OpenAI key, using sample output (see demo.py).
API_KEY = os.getenv("OPENAI_API_KEY")
DEMO_MODE = os.getenv("DEMO_MODE") == "1" or not API_KEY
MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
FRONTEND_ORIGINS = os.getenv("FRONTEND_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")

app = Quart(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB résumé limit
app = cors(app, allow_origin=FRONTEND_ORIGINS)

aclient = None if DEMO_MODE else AsyncOpenAI(api_key=API_KEY)


def extract_text_from_pdf(file_path):
    """Extract text from a PDF file."""
    with open(file_path, "rb") as file:
        reader = PyPDF2.PdfReader(file)
        return "\n".join(page.extract_text() or "" for page in reader.pages)


def extract_text_from_docx(file_path):
    """Extract text from a DOCX file."""
    document = docx.Document(file_path)
    return "\n".join(paragraph.text for paragraph in document.paragraphs)


def clean_questions(text):
    """Turn the model's reply into a list of questions, one per line, without numbering."""
    lines = (re.sub(r"^\s*(?:\d+[.)]|[-*•])\s*", "", line).strip() for line in text.splitlines())
    return [line for line in lines if line]


async def analyze_resume_with_ai(resume_text):
    """Use GPT to turn the résumé text into structured data."""
    system_prompt = (
        "You are a highly intelligent AI trained to parse resumes. Extract the following details:\n"
        "1. Full Name\n"
        "2. Contact Information (Email, Phone, LinkedIn)\n"
        "3. Summary/Objective\n"
        "4. Skills\n"
        "5. Education (Degree, School, Graduation Date)\n"
        "6. Work Experience (Job Titles, Companies, Dates, Key Achievements)\n"
        "7. Projects and Extracurriculars\n"
        "Provide the output as a structured JSON object."
    )
    response = await aclient.chat.completions.create(
        model=MODEL,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": resume_text},
        ],
    )
    return json.loads(response.choices[0].message.content)


async def generate_interview_questions(parsed_data, position, company, job_description):
    """Use GPT to write interview questions from the parsed résumé and the job details."""
    system_prompt = (
        "You are an AI specialized in creating interview questions. Using the following data:\n"
        "1. Parsed Resume Data\n"
        "2. Job Position\n"
        "3. Company Name\n"
        "4. Job Description (if provided)\n\n"
        "Generate a list of interview questions tailored to the candidate's resume and the specific job role. "
        "Write one question per line, with no headings and no extra text."
    )
    user_input = {
        "Parsed Resume Data": parsed_data,
        "Job Position": position,
        "Company Name": company,
        "Job Description": job_description,
    }
    response = await aclient.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_input, indent=2)},
        ],
    )
    return clean_questions(response.choices[0].message.content)


@app.route("/upload-resume", methods=["POST"])
async def upload_resume():
    files = await request.files
    form = await request.form
    file = files.get("file")
    position = form.get("position", "").strip()
    company = form.get("company", "").strip()
    job_description = form.get("job_description", "").strip()

    if not file or not file.filename:
        return jsonify({"error": "Please upload a résumé."}), 400
    if not position or not company:
        return jsonify({"error": "Please enter the job position and the company."}), 400

    extension = os.path.splitext(file.filename)[1].lower()
    if extension not in (".pdf", ".docx"):
        return jsonify({"error": "Please upload a PDF or Word (.docx) file."}), 400

    # Save the upload to a private temporary file, read it, then delete it.
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "resume" + extension)
        await file.save(path)
        try:
            resume_text = extract_text_from_pdf(path) if extension == ".pdf" else extract_text_from_docx(path)
        except Exception as e:
            return jsonify({"error": f"Couldn't read that file: {e}"}), 400

    if not resume_text.strip():
        return jsonify({"error": "No text found in the résumé. Is it a scanned image?"}), 400

    try:
        if DEMO_MODE:
            parsed_data = demo.parse_resume(resume_text)
            questions = demo.generate_questions(parsed_data, position, company, job_description)
        else:
            combined_text = (
                f"Resume:\n{resume_text}\n\nPosition: {position}\n\nCompany: {company}\n\n"
                f"Job Description: {job_description}"
            )
            parsed_data = await analyze_resume_with_ai(combined_text)
            questions = await generate_interview_questions(parsed_data, position, company, job_description)
    except Exception as e:
        app.logger.exception("Question generation failed")
        return jsonify({"error": f"Couldn't generate questions: {e}"}), 500

    return jsonify({
        "message": "Resume uploaded and processed successfully.",
        "demo": DEMO_MODE,
        "parsed_data": parsed_data,
        "interview_questions": questions,
    }), 200


if __name__ == "__main__":
    if DEMO_MODE:
        print("Demo mode: no OPENAI_API_KEY set, so the app returns sample questions.")
    app.run(port=int(os.getenv("PORT", "5000")), debug=os.getenv("DEBUG") == "1")
