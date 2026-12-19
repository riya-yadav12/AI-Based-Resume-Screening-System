"""
screener/job_predictor.py — Job Role Predictor Engine
-------------------------------------------------------
PURPOSE:
  A recruiter enters a candidate's skills, experience summary, or bio.
  This engine analyses that text and predicts the most suitable job roles
  for that candidate — ranked by match score.

HOW IT WORKS (same TF-IDF approach, different direction):
  Instead of comparing a resume TO a job description,
  we compare the candidate's skills TO a library of pre-defined
  job role descriptions. The role with the highest cosine similarity
  is the best fit.

WHY THIS IS DIFFERENT FROM SCREENING:
  Screening  → "Does this resume fit THIS job?"  (1 job, many resumes)
  Prediction → "What jobs fit THIS candidate?"   (1 candidate, many jobs)

TECH USED:
  - scikit-learn TfidfVectorizer (same as ml_engine.py)
  - cosine_similarity from sklearn
  - Pre-built job role knowledge base (no external API needed)
"""

import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import json


# ── JOB ROLE KNOWLEDGE BASE ──────────────────────────────────────────────────
# Each entry = one job role with a description of typical skills/responsibilities.
# The more detailed the description, the better the matching accuracy.
# You can add more roles to expand coverage.

JOB_ROLES = {
    "Python Developer": """
        python django flask fastapi rest api backend development object oriented programming
        sql postgresql mysql database orm git linux docker unit testing pytest
        data structures algorithms web development microservices celery redis
    """,

    "Data Scientist": """
        python machine learning deep learning tensorflow pytorch scikit-learn pandas numpy
        data analysis statistics regression classification clustering nlp computer vision
        jupyter matplotlib seaborn data visualization feature engineering model training
        data wrangling exploratory data analysis hypothesis testing sql big data
    """,

    "Machine Learning Engineer": """
        machine learning deep learning neural networks pytorch tensorflow model deployment
        mlops python scikit-learn feature engineering data pipeline model optimization
        computer vision nlp transformers bert gpt model serving kubernetes docker
        a/b testing production ml systems monitoring
    """,

    "Frontend Developer": """
        html css javascript typescript react angular vue nodejs responsive design
        bootstrap tailwind css figma ui ux design web accessibility rest api integration
        webpack git agile scrum component design state management redux
    """,

    "Full Stack Developer": """
        html css javascript react nodejs express python django rest api postgresql mysql
        mongodb git docker aws deployment frontend backend database design
        responsive design authentication authorization microservices
    """,

    "Data Analyst": """
        excel power bi tableau sql data analysis python pandas statistics
        business intelligence reporting dashboards data cleaning data visualization
        kpi metrics pivot tables vlookup data driven decision making google analytics
    """,

    "DevOps Engineer": """
        docker kubernetes aws azure gcp linux bash shell scripting ci/cd jenkins
        terraform ansible infrastructure as code monitoring logging prometheus grafana
        git networking security system administration cloud computing automation
    """,

    "Android Developer": """
        android java kotlin android studio mobile app development rest api integration
        sqlite room database material design mvvm architecture retrofit firebase
        google play store gradle testing junit espresso
    """,

    "iOS Developer": """
        swift objective c xcode ios development uikit swiftui core data rest api
        apple app store cocoapods spm mvvm mvc design patterns instruments
        push notifications authentication unit testing
    """,

    "Database Administrator": """
        sql mysql postgresql oracle microsoft sql server database design optimization
        indexing backup recovery performance tuning stored procedures triggers
        replication high availability security administration nosql mongodb
    """,

    "Cybersecurity Analyst": """
        network security penetration testing vulnerability assessment firewall
        intrusion detection siem security operations incident response
        ethical hacking python scripting linux compliance iso 27001 soc
        threat analysis malware forensics encryption
    """,

    "Cloud Architect": """
        aws azure gcp cloud architecture microservices serverless lambda
        infrastructure as code terraform kubernetes docker networking security
        cost optimization high availability disaster recovery devops
        solution design cloud migration
    """,

    "Project Manager": """
        project management agile scrum kanban stakeholder communication
        risk management budget planning resource allocation jira confluence
        leadership team management requirement gathering reporting
        pmp prince2 waterfall methodology
    """,

    "UI/UX Designer": """
        figma adobe xd sketch user interface user experience wireframing prototyping
        usability testing user research design thinking information architecture
        interaction design visual design typography color theory responsive design
        accessibility heuristic evaluation
    """,

    "Business Analyst": """
        requirements gathering business process analysis stakeholder management
        use cases user stories gap analysis sql data analysis excel power bi
        documentation communication presentation agile jira confluence
        process improvement roi cost benefit analysis
    """,

    "Software QA Engineer": """
        software testing manual testing automation testing selenium pytest python
        test cases test plans bug tracking jira api testing postman
        regression testing performance testing load testing agile scrum
        test automation framework ci/cd pipeline quality assurance
    """,

    "Network Engineer": """
        cisco networking tcp ip routing switching firewalls vpn lan wan
        network design troubleshooting ccna ccnp network monitoring
        linux windows server dns dhcp network security bgp ospf
    """,

    "Embedded Systems Engineer": """
        c c++ embedded systems microcontrollers rtos firmware development
        hardware debugging oscilloscope serial communication uart spi i2c
        arm cortex stm32 arduino raspberry pi real time systems iot
        assembly language low level programming
    """,

    "AI/NLP Engineer": """
        natural language processing nlp transformers bert gpt hugging face
        text classification sentiment analysis named entity recognition
        python pytorch tensorflow spacy nltk text preprocessing
        language models fine tuning information extraction
    """,

    "Product Manager": """
        product roadmap market research competitor analysis user stories
        product lifecycle go to market strategy kpi metrics agile sprints
        stakeholder alignment a/b testing customer feedback prioritization
        product vision cross functional team leadership data driven
    """,
}


def preprocess_text(text: str) -> str:
    """Clean and normalize input text for TF-IDF comparison."""
    text = text.lower()
    text = re.sub(r'[^a-z\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def predict_jobs(candidate_text: str, top_n: int = 5) -> list[dict]:
    """
    Main prediction function.

    Args:
        candidate_text: Skills, bio, or resume summary of the candidate
        top_n: How many job roles to return (default 5)

    Returns:
        List of dicts: [{'role': 'Python Developer', 'score': 78.4, 'label': 'Strong Fit'}, ...]

    HOW IT WORKS STEP BY STEP:
      1. Combine all job role descriptions into one corpus
      2. Add the candidate text to the corpus
      3. Fit TF-IDF on the full corpus (so IDF reflects all documents)
      4. Compare candidate vector against each job role vector
      5. Sort by similarity score, return top N
    """
    if not candidate_text or len(candidate_text.strip().split()) < 5:
        return []

    candidate_clean = preprocess_text(candidate_text)

    # Build corpus: all job descriptions + candidate text at the end
    role_names  = list(JOB_ROLES.keys())
    role_texts  = [preprocess_text(desc) for desc in JOB_ROLES.values()]
    corpus      = role_texts + [candidate_clean]

    # Fit TF-IDF on everything so IDF is computed globally
    vectorizer  = TfidfVectorizer(
        stop_words='english',
        ngram_range=(1, 2),
        max_features=8000,
        sublinear_tf=True,
    )
    tfidf_matrix = vectorizer.fit_transform(corpus)

    # Candidate is the last row in the matrix
    candidate_vec = tfidf_matrix[-1]
    role_matrix   = tfidf_matrix[:-1]

    # Compute cosine similarity between candidate and every role
    scores = cosine_similarity(candidate_vec, role_matrix)[0]

    # Build results list
    results = []
    for i, role in enumerate(role_names):
        score = round(float(scores[i]) * 100, 1)
        if score > 0:
            results.append({
                'role' : role,
                'score': score,
                'label': _fit_label(score),
                'color': _fit_color(score),
            })

    # Sort by score descending, return top N
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:top_n]


def _fit_label(score: float) -> str:
    if score >= 60: return 'Strong Fit'
    if score >= 40: return 'Good Fit'
    if score >= 20: return 'Possible Fit'
    return 'Weak Fit'


def _fit_color(score: float) -> str:
    if score >= 60: return 'strong'
    if score >= 40: return 'good'
    if score >= 20: return 'partial'
    return 'weak'


def extract_skills_from_text(text: str) -> list[str]:
    """
    Extract recognisable skill keywords from free-form text.
    Used to show a "Skills we detected" section after prediction.
    """
    SKILLS_DB = [
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go",
        "Ruby", "PHP", "Swift", "Kotlin", "R", "Scala", "MATLAB",
        "React", "Angular", "Vue", "Node.js", "Django", "Flask", "FastAPI",
        "HTML", "CSS", "REST API", "GraphQL", "Bootstrap", "Tailwind",
        "Machine Learning", "Deep Learning", "NLP", "TensorFlow", "PyTorch",
        "Pandas", "NumPy", "Scikit-learn", "SQL", "MongoDB", "PostgreSQL",
        "MySQL", "SQLite", "Redis", "Elasticsearch", "Power BI", "Tableau",
        "AWS", "Azure", "GCP", "Docker", "Kubernetes", "CI/CD", "Git",
        "Linux", "Agile", "Scrum", "Figma", "Android", "iOS", "Flutter",
        "Data Analysis", "Data Science", "Computer Vision", "Cybersecurity",
        "Networking", "Embedded Systems", "Arduino", "Raspberry Pi",
        "Selenium", "Pytest", "Jenkins", "Terraform", "Ansible",
    ]
    text_lower = text.lower()
    return [s for s in SKILLS_DB if s.lower() in text_lower]