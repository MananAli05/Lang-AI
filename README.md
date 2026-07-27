# 🚀 LangAI - Intelligent AI-Powered Text Processing Platform

![LangAI Dashboard Preview](assets/dashboard.png)

**LangAI** is a comprehensive, AI-driven Django web application designed for intelligent document editing, language analysis, translation, plagiarism detection, and summarization. It offers a sleek dashboard and modern workflow with both **online API integration** and **offline fallback processing**.

---

## ✨ Features

- 📝 **Grammar & Spell Checker**
  - Real-time syntax and spelling error detection.
  - Contextual replacement suggestions.
  - Dual execution modes: **Online LanguageTool API** and **Offline Local Engine**.

- 🌐 **Multi-Language Translation**
  - Translates text across 17+ major languages (Urdu, Arabic, French, Spanish, German, Chinese, Japanese, etc.).
  - Smart transliteration for names and specialized sentence patterns.
  - Seamless fallback to offline translation using **Argos Translate**.

- 🛡️ **Plagiarism & AI Content Detection**
  - **TF-IDF & Cosine Similarity**: Compares documents against local database entries to detect matching content.
  - **AI Writing Analysis**: Evaluates sentence variance, transition word density, and vocabulary patterns to estimate AI generation probability.
  - Web content matching for comprehensive original content verification.

- 📑 **Automated Text Summarization**
  - Extractive summarization powered by **LSA (Latent Semantic Analysis)** and **Luhn algorithms**.
  - Summarizes long-form text while maintaining core contextual meaning.

- 🎙️ **Speech-to-Text & Document Management**
  - Speech input capabilities.
  - User document saving, historical activity tracking, and visual operation breakdown charts.

---

## 🛠️ Tech Stack

- **Backend Framework:** [Django 6.0](https://www.djangoproject.com/)
- **Programming Language:** Python 3.10+
- **Machine Learning & NLP:** `scikit-learn`, `nltk`, `sumy`, `language_tool_python`
- **Translation Services:** `deep-translator`, `argostranslate`
- **Database:** SQLite3 / PostgreSQL
- **Frontend:** HTML5, Modern Vanilla CSS, JavaScript, Chart analytics

---

## 🚀 Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/MananAli05/Lang-AI.git
cd Lang-AI
```

### 2. Create and Activate Virtual Environment
```bash
# On Windows
python -m venv env
.\env\Scripts\activate

# On macOS/Linux
python3 -m venv env
source env/bin/activate
```

### 3. Install Dependencies
```bash
cd langai
pip install -r requirements.txt
```

### 4. Run Database Migrations
```bash
python manage.py migrate
```

### 5. Start the Development Server
```bash
python manage.py runserver
```
Visit `http://127.0.0.1:8000/` in your browser to access the LangAI dashboard.

---

## 📄 License
Distributed under the MIT License. See `LICENSE` for more information.
