import React, { useState } from "react";
import UploadForm from "./components/UploadForm";
import QuestionsDisplay from "./components/QuestionsDisplay";
import Header from "./components/Header";
import Footer from "./components/Footer";

function App() {
    const [result, setResult] = useState({ questions: [], demo: false });

    return (
        <div>
            <Header />
            <main className="container">
                <UploadForm onQuestionsGenerated={setResult} />
                <QuestionsDisplay questions={result.questions} demo={result.demo} />
            </main>
            <Footer />
        </div>
    );
}

export default App;
