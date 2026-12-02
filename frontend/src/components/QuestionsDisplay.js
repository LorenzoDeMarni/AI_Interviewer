import React from "react";

function QuestionsDisplay({ questions, demo }) {
    if (!questions || questions.length === 0) return null;

    return (
        <section className="questions-container">
            <h2>Your Interview Questions</h2>
            {demo && (
                <p className="demo-note">
                    Demo mode: sample questions from templates, using your résumé and the job. Add an OpenAI API key for GPT-written ones.
                </p>
            )}
            <ol className="questions-list">
                {questions.map((question, index) => (
                    <li key={index}>{question}</li>
                ))}
            </ol>
        </section>
    );
}

export default QuestionsDisplay;
