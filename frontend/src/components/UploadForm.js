import React, { useState } from "react";

const API_URL = process.env.REACT_APP_API_URL || "http://127.0.0.1:5000";

function UploadForm({ onQuestionsGenerated }) {
    const [file, setFile] = useState(null);
    const [position, setPosition] = useState("");
    const [company, setCompany] = useState("");
    const [jobDescription, setJobDescription] = useState("");
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    const handleSubmit = async (e) => {
        e.preventDefault();
        if (!file || !position || !company) {
            setError("Please fill in the position and company, and upload your résumé.");
            return;
        }

        const formData = new FormData();
        formData.append("file", file);
        formData.append("position", position);
        formData.append("company", company);
        formData.append("job_description", jobDescription);

        setLoading(true);
        setError("");
        try {
            const res = await fetch(`${API_URL}/upload-resume`, {
                method: "POST",
                body: formData,
            });
            const data = await res.json().catch(() => ({}));
            if (res.ok) {
                onQuestionsGenerated({ questions: data.interview_questions || [], demo: Boolean(data.demo) });
            } else {
                setError(data.error || "Couldn't generate questions. Please try again.");
            }
        } catch (err) {
            console.error("Error:", err);
            setError("Couldn't reach the server. Is the backend running?");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="form-container">
            <form id="upload-form" onSubmit={handleSubmit}>
                <div className="mb-3">
                    <label htmlFor="job-position" className="form-label">
                        Job Position
                    </label>
                    <input
                        type="text"
                        id="job-position"
                        className="form-control"
                        placeholder="e.g. Robotics Software Intern"
                        value={position}
                        onChange={(e) => setPosition(e.target.value)}
                        required
                    />
                </div>
                <div className="mb-3">
                    <label htmlFor="company-name" className="form-label">
                        Company Name
                    </label>
                    <input
                        type="text"
                        id="company-name"
                        className="form-control"
                        placeholder="e.g. Acme Robotics"
                        value={company}
                        onChange={(e) => setCompany(e.target.value)}
                        required
                    />
                </div>
                <div className="mb-3">
                    <label htmlFor="job-description" className="form-label">
                        Job Description <span className="text-muted">(optional)</span>
                    </label>
                    <textarea
                        id="job-description"
                        className="form-control"
                        rows="4"
                        placeholder="Paste the job posting for more tailored questions"
                        value={jobDescription}
                        onChange={(e) => setJobDescription(e.target.value)}
                    />
                </div>
                <div className="mb-3">
                    <label htmlFor="resume-upload" className="form-label">
                        Résumé <span className="text-muted">(PDF or Word)</span>
                    </label>
                    <input
                        type="file"
                        id="resume-upload"
                        className="form-control"
                        accept=".pdf,.docx"
                        onChange={(e) => setFile(e.target.files[0])}
                        required
                    />
                </div>
                {error && (
                    <div className="alert alert-danger py-2" role="alert">
                        {error}
                    </div>
                )}
                <button type="submit" className="btn btn-custom w-100" disabled={loading}>
                    {loading ? (
                        <>
                            <span className="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
                            Generating questions…
                        </>
                    ) : (
                        "Generate Interview Questions"
                    )}
                </button>
            </form>
        </div>
    );
}

export default UploadForm;
