"""Demo companies, jobs and candidate resumes (no database imports so the benchmark can reuse them)."""
from ml.extraction.skill_taxonomy import category_for

DEMO_COMPANIES = [
    {"id": "comp_techcorp", "name": "Northwind Labs", "industry": "AI & Software", "description": "Applied AI products for enterprise teams."},
    {"id": "comp_cyberdyne", "name": "Helios Robotics", "industry": "Robotics & Computer Vision", "description": "Autonomous systems and perception research."},
    {"id": "comp_cloudnative", "name": "Stratus Cloud", "industry": "Cloud Infrastructure", "description": "Kubernetes and multi-cloud platform services."},
]

def R(name, imp, minp, req=True):
    return {"name": name, "importance": imp, "minimum_proficiency": minp, "is_required": req, "category": category_for(name)}

DEMO_JOBS = [
    {
        "id": "job_senior_ml_eng",
        "company_id": "comp_techcorp",
        "title": "Senior Machine Learning & AI Architect",
        "department": "AI Research & Development",
        "location": "Remote / San Francisco",
        "employment_type": "Full-time",
        "salary_range": "$180,000 - $240,000",
        "raw_description": "We are seeking a Senior ML & AI Architect to lead generative AI, deep learning models, and high-throughput production ML pipelines. Required: Python, PyTorch, Transformers, System Design, Docker, PostgreSQL.",
        "required_skills": [
            {"name": "Python", "importance": 1.0, "minimum_proficiency": 0.85, "is_required": True, "category": "Programming Languages"},
            {"name": "PyTorch", "importance": 0.95, "minimum_proficiency": 0.80, "is_required": True, "category": "Machine Learning"},
            {"name": "Transformers", "importance": 0.90, "minimum_proficiency": 0.75, "is_required": True, "category": "Machine Learning"},
            {"name": "System Design", "importance": 0.85, "minimum_proficiency": 0.70, "is_required": True, "category": "Architecture"},
            {"name": "Docker", "importance": 0.80, "minimum_proficiency": 0.65, "is_required": False, "category": "DevOps & Cloud"},
            {"name": "PostgreSQL", "importance": 0.75, "minimum_proficiency": 0.60, "is_required": False, "category": "Databases"}
        ]
    },
    {
        "id": "job_fullstack_lead",
        "company_id": "comp_techcorp",
        "title": "Lead Full Stack Engineer",
        "department": "Core Product Engineering",
        "location": "New York, NY",
        "employment_type": "Full-time",
        "salary_range": "$160,000 - $210,000",
        "raw_description": "Looking for a Lead Full Stack Engineer to craft responsive React frontends and scalable FastAPI backend services. Required: React, TypeScript, Python, FastAPI, PostgreSQL, Docker.",
        "required_skills": [
            {"name": "React", "importance": 0.95, "minimum_proficiency": 0.85, "is_required": True, "category": "Frontend Frameworks"},
            {"name": "TypeScript", "importance": 0.90, "minimum_proficiency": 0.80, "is_required": True, "category": "Programming Languages"},
            {"name": "Python", "importance": 0.90, "minimum_proficiency": 0.75, "is_required": True, "category": "Programming Languages"},
            {"name": "FastAPI", "importance": 0.85, "minimum_proficiency": 0.75, "is_required": True, "category": "Backend Frameworks"},
            {"name": "PostgreSQL", "importance": 0.80, "minimum_proficiency": 0.70, "is_required": True, "category": "Databases"},
            {"name": "Docker", "importance": 0.75, "minimum_proficiency": 0.65, "is_required": False, "category": "DevOps & Cloud"}
        ]
    },
    {
        "id": "job_cloud_devops_eng",
        "company_id": "comp_cloudnative",
        "title": "Principal Cloud Infrastructure & DevOps Engineer",
        "department": "Infrastructure & Cloud Ops",
        "location": "Austin, TX / Remote",
        "employment_type": "Full-time",
        "salary_range": "$170,000 - $220,000",
        "raw_description": "We need a Principal Cloud DevOps Engineer to scale Kubernetes clusters, AWS cloud infrastructure, CI/CD pipelines, and microservices. Required: Docker, Kubernetes, AWS, CI/CD, System Design, Python.",
        "required_skills": [
            {"name": "Docker", "importance": 1.0, "minimum_proficiency": 0.90, "is_required": True, "category": "DevOps & Cloud"},
            {"name": "Kubernetes", "importance": 0.95, "minimum_proficiency": 0.85, "is_required": True, "category": "DevOps & Cloud"},
            {"name": "AWS", "importance": 0.90, "minimum_proficiency": 0.80, "is_required": True, "category": "DevOps & Cloud"},
            {"name": "CI/CD", "importance": 0.85, "minimum_proficiency": 0.75, "is_required": True, "category": "DevOps & Cloud"},
            {"name": "System Design", "importance": 0.85, "minimum_proficiency": 0.70, "is_required": True, "category": "Architecture"},
            {"name": "Python", "importance": 0.70, "minimum_proficiency": 0.60, "is_required": False, "category": "Programming Languages"}
        ]
    }
]

EXTRA_JOBS = [
    {"id": "job_frontend_eng", "company_id": "comp_techcorp", "title": "Frontend Engineer", "department": "Product Engineering", "location": "Bengaluru, India (Hybrid)", "employment_type": "Full-time", "salary_range": "INR 18L - 28L",
     "raw_description": "Build accessible, high-performance interfaces with React and TypeScript. Required: JavaScript, TypeScript, React, HTML, CSS, Git. Nice to have: Next.js, Jest.",
     "required_skills": [R("JavaScript", 1.0, 0.7), R("TypeScript", 0.9, 0.65), R("React", 1.0, 0.7), R("HTML", 0.7, 0.6), R("CSS", 0.7, 0.6), R("Git", 0.6, 0.5), R("Next.js", 0.5, 0.45, False), R("Jest", 0.4, 0.4, False)]},
    {"id": "job_data_analyst", "company_id": "comp_techcorp", "title": "Data Analyst", "department": "Analytics", "location": "Remote (India)", "employment_type": "Full-time", "salary_range": "INR 10L - 16L",
     "raw_description": "Turn business questions into SQL analyses and dashboards. Required: SQL, Python, Pandas, Data Visualization, Statistics. Nice to have: Power BI, Tableau.",
     "required_skills": [R("SQL", 1.0, 0.7), R("Python", 0.85, 0.6), R("Pandas", 0.8, 0.6), R("Data Visualization", 0.7, 0.55), R("Statistics", 0.7, 0.55), R("Power BI", 0.5, 0.45, False), R("Tableau", 0.4, 0.4, False)]},
    {"id": "job_java_backend", "company_id": "comp_cloudnative", "title": "Java Backend Developer", "department": "Platform Services", "location": "Chennai, India", "employment_type": "Full-time", "salary_range": "INR 14L - 24L",
     "raw_description": "Design and run Spring Boot microservices. Required: Java, Spring Boot, SQL, REST API, Microservices, Git. Nice to have: Docker, Apache Kafka.",
     "required_skills": [R("Java", 1.0, 0.75), R("Spring Boot", 0.95, 0.7), R("SQL", 0.8, 0.6), R("REST API", 0.8, 0.6), R("Microservices", 0.7, 0.55), R("Git", 0.5, 0.5), R("Docker", 0.5, 0.45, False), R("Apache Kafka", 0.4, 0.4, False)]},
    {"id": "job_qa_automation", "company_id": "comp_cyberdyne", "title": "QA Automation Engineer", "department": "Quality Engineering", "location": "Hyderabad, India", "employment_type": "Full-time", "salary_range": "INR 9L - 15L",
     "raw_description": "Own end-to-end test automation. Required: Python, Selenium, Test Automation, Git, CI/CD. Nice to have: Pytest, Jenkins.",
     "required_skills": [R("Python", 0.8, 0.6), R("Selenium", 1.0, 0.7), R("Test Automation", 0.9, 0.65), R("Git", 0.5, 0.5), R("CI/CD", 0.6, 0.5), R("Pytest", 0.5, 0.45, False), R("Jenkins", 0.4, 0.4, False)]},
    {"id": "job_ml_engineer_jr", "company_id": "comp_techcorp", "title": "Machine Learning Engineer (Early Career)", "department": "AI Research & Development", "location": "Remote", "employment_type": "Full-time", "salary_range": "INR 12L - 20L",
     "raw_description": "Train and ship ML models. Required: Python, Machine Learning, scikit-learn, Pandas, NumPy, SQL, Git. Nice to have: PyTorch, Docker.",
     "required_skills": [R("Python", 1.0, 0.7), R("Machine Learning", 0.95, 0.65), R("scikit-learn", 0.8, 0.6), R("Pandas", 0.7, 0.55), R("NumPy", 0.6, 0.5), R("SQL", 0.6, 0.5), R("Git", 0.4, 0.4), R("PyTorch", 0.5, 0.45, False), R("Docker", 0.4, 0.4, False)]},
]

DEMO_CANDIDATES = [
    {"id": "cand_01_alex", "user_id": "user_cand_alex", "name": "Alex Rivera", "email": "alex.rivera@example.com", "verified": ["Python"],
     "text": """Alex Rivera
alex.rivera@example.com | +1 415 555 0142 | github.com/arivera
SUMMARY
Machine learning engineer with 4 years building NLP and recommendation systems.
TECHNICAL SKILLS
Languages: Python, SQL, Java
Libraries: PyTorch, scikit-learn, Pandas, NumPy
Tools: Docker, Git, AWS
WORK EXPERIENCE
Machine Learning Engineer, Northwind Analytics  Jun 2022 - Present
Built a Transformers based ticket classifier in Python and PyTorch that cut manual triage by 40%.
Deployed model services with Docker on AWS and monitored drift with scheduled jobs.
Data Scientist Intern, Lumen Retail  Jan 2021 - May 2021
Developed demand forecasting notebooks using Pandas and scikit-learn.
PROJECTS
Resume Ranking Engine
Built a TF-IDF and sentence-embedding ranker using Python, scikit-learn and PostgreSQL.
EDUCATION
M.S. in Computer Science
University of Washington, 2019 - 2021
CERTIFICATIONS
AWS Certified Cloud Practitioner"""},
    {"id": "cand_02_sophia", "user_id": "user_cand_sophia", "name": "Sophia Chen", "email": "sophia.chen@example.com", "verified": [],
     "text": """Sophia Chen
sophia.chen@example.com | linkedin.com/in/sophiachen
SUMMARY
Full stack developer focused on accessible product UIs.
SKILLS
Languages: JavaScript, TypeScript, Python, HTML, CSS
Frameworks: React, Next.js, Node.js, FastAPI
Databases: PostgreSQL, MongoDB
EXPERIENCE
Full Stack Developer, Brightpath  Mar 2020 - Present
Built a React and TypeScript design system used by 6 product teams.
Developed FastAPI services backed by PostgreSQL and deployed with Docker.
Implemented GraphQL APIs and Jest unit tests for critical flows.
EDUCATION
B.Sc in Computer Science
Taylor University, 2016 - 2020"""},
    {"id": "cand_03_marcus", "user_id": "user_cand_marcus", "name": "Marcus Vance", "email": "marcus.vance@example.com", "verified": [],
     "text": """Marcus Vance
marcus.vance@example.com
SKILLS
Docker, Kubernetes, AWS, Terraform, Linux, CI/CD, Python, Bash
EXPERIENCE
DevOps Engineer, CloudNine Systems  Feb 2019 - Present
Migrated 40 services to Kubernetes on AWS and automated delivery with Jenkins CI/CD pipelines.
Wrote Terraform modules and Python tooling to cut provisioning time from days to minutes.
Set up Prometheus and Grafana dashboards for on-call teams.
EDUCATION
B.E. in Information Technology
Anna University, 2014 - 2018"""},
    {"id": "cand_04_priya", "user_id": None, "name": "Priya Nair", "email": "priya.nair@example.com", "verified": [],
     "text": """Priya Nair
priya.nair@example.com | +91 98765 43210
SKILLS
Java, Spring Boot, SQL, MySQL, REST API, Microservices, Git, Docker
EXPERIENCE
Java Developer, Zoho Corp  Jul 2021 - Present
Developed Spring Boot microservices and REST APIs handling 2M requests per day.
Optimised MySQL queries and added Apache Kafka consumers for order events.
EDUCATION
B.Tech in Computer Science
NIT Trichy, 2017 - 2021"""},
    {"id": "cand_05_rahul", "user_id": None, "name": "Rahul Mehta", "email": "rahul.mehta@example.com", "verified": [],
     "text": """Rahul Mehta
rahul.mehta@example.com
SKILLS
SQL, Python, Pandas, Power BI, Tableau, Excel, Statistics, Data Visualization
EXPERIENCE
Data Analyst, Flipkart  Aug 2020 - Present
Built Power BI dashboards for supply-chain KPIs and automated weekly reports with Python and Pandas.
Analysed A/B tests using Statistics and SQL to guide pricing decisions.
EDUCATION
B.Sc in Statistics
Delhi University, 2017 - 2020"""},
    {"id": "cand_06_ananya", "user_id": None, "name": "Ananya Iyer", "email": "ananya.iyer@example.com", "verified": [],
     "text": """Ananya Iyer
ananya.iyer@example.com
SKILLS
React, JavaScript, HTML, CSS, Git
PROJECTS
Weather Dashboard
Built a React app using JavaScript and CSS that consumes a public weather API.
Portfolio Website
Designed a responsive site with HTML and CSS.
EDUCATION
B.Tech in Computer Science
SRM Institute, 2020 - 2024"""},
    {"id": "cand_07_david", "user_id": None, "name": "David Okafor", "email": "david.okafor@example.com", "verified": [],
     "text": """David Okafor
david.okafor@example.com
SKILLS
Python, Selenium, Pytest, Test Automation, Jenkins, Git, CI/CD, SQL
EXPERIENCE
QA Automation Engineer, Paystack  Jan 2019 - Present
Built a Selenium and Pytest framework running 1,200 regression tests in Jenkins CI/CD pipelines.
Reduced flaky tests by 60% by introducing retries and test isolation in Python.
EDUCATION
B.Sc in Computer Engineering
University of Lagos, 2014 - 2018"""},
    {"id": "cand_08_meera", "user_id": None, "name": "Meera Krishnan", "email": "meera.k@example.com", "verified": [],
     "text": """Meera Krishnan
meera.k@example.com
SKILLS
Python, Machine Learning, scikit-learn, TensorFlow, Pandas, NumPy, Statistics, SQL
PROJECTS
Customer Churn Predictor
Built a gradient boosting model with XGBoost and scikit-learn reaching 0.87 AUC on telecom data.
Plant Disease Classifier
Trained a TensorFlow CNN on 20k leaf images using Python and NumPy.
EDUCATION
M.Tech in Data Science
IIT Madras, 2022 - 2024"""},
    {"id": "cand_09_tom", "user_id": None, "name": "Tom Becker", "email": "tom.becker@example.com", "verified": [],
     "text": """Tom Becker
tom.becker@example.com
SKILLS
C++, C, Linux, Embedded Systems, Python, Git, Data Structures
EXPERIENCE
Embedded Software Engineer, Bosch  Apr 2018 - Present
Developed firmware in C and C++ for automotive controllers and wrote Python test harnesses.
EDUCATION
B.E. in Electronics
RWTH Aachen, 2013 - 2017"""},
    {"id": "cand_10_fatima", "user_id": None, "name": "Fatima Khan", "email": "fatima.khan@example.com", "verified": [],
     "text": """Fatima Khan
fatima.khan@example.com
SKILLS
JavaScript, TypeScript, React, Node.js, Express.js, MongoDB, Git, Docker, AWS
EXPERIENCE
Software Engineer, Swiggy  Sep 2021 - Present
Built order-tracking features in React and TypeScript and Node.js APIs backed by MongoDB.
Containerised services with Docker and deployed them on AWS.
EDUCATION
B.Tech in Information Technology
VIT Vellore, 2017 - 2021"""},
]

PREREQS = [
    ("HTML", "CSS"), ("CSS", "JavaScript"), ("JavaScript", "TypeScript"), ("JavaScript", "React"), ("TypeScript", "React"), ("React", "Next.js"),
    ("JavaScript", "Node.js"), ("Node.js", "Express.js"), ("Python", "FastAPI"), ("Python", "Django"), ("Python", "Flask"), ("Python", "Pandas"),
    ("Python", "NumPy"), ("Pandas", "scikit-learn"), ("NumPy", "scikit-learn"), ("Statistics", "Machine Learning"), ("Python", "Machine Learning"),
    ("Machine Learning", "Deep Learning"), ("Deep Learning", "PyTorch"), ("Deep Learning", "TensorFlow"), ("PyTorch", "Transformers"),
    ("Transformers", "LLM"), ("Java", "Spring Boot"), ("SQL", "PostgreSQL"), ("SQL", "MySQL"), ("Linux", "Docker"), ("Docker", "Kubernetes"),
    ("Git", "GitHub Actions"), ("Git", "CI/CD"), ("Docker", "CI/CD"), ("AWS", "Kubernetes"), ("Python", "Pytest"), ("Python", "Selenium"),
    ("Selenium", "Test Automation"), ("C", "C++"), ("Data Structures", "Algorithms"), ("REST API", "Microservices"), ("Microservices", "System Design"),
    ("Apache Kafka", "Apache Spark"), ("SQL", "Data Analysis"), ("Data Analysis", "Data Visualization"),
]
RELATED = [("PostgreSQL", "FastAPI"), ("AWS", "Microsoft Azure"), ("AWS", "Google Cloud"), ("React", "Vue.js"), ("React", "Angular"), ("PyTorch", "TensorFlow"),
           ("Power BI", "Tableau"), ("MySQL", "PostgreSQL"), ("Java", "C#"), ("Jenkins", "GitHub Actions"), ("Selenium", "Cypress"), ("Pandas", "Data Analysis")]


