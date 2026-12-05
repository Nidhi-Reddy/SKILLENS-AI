"""
SkillLens skill taxonomy.

Each entry: "Canonical Name|Category|alias1,alias2,..."
- Aliases are matched case-insensitively unless prefixed with '=' (exact case).
- Aliases prefixed with '~' only match when the token sits inside a delimited
  skills list (e.g. "Python, Go, Rust") to avoid false positives such as the
  English word "go" or the single letter "C".
"""
from typing import Dict, List, Tuple

_RAW = """
Python|Programming Languages|python3
Java|Programming Languages|=Java
JavaScript|Programming Languages|js,ecmascript,es6
TypeScript|Programming Languages|=TypeScript,=TS
C++|Programming Languages|cpp,c plus plus
C|Programming Languages|~=C
C#|Programming Languages|csharp,c sharp
Go|Programming Languages|golang,~=Go
Rust|Programming Languages|=Rust
Kotlin|Programming Languages|
Swift|Programming Languages|=Swift
Ruby|Programming Languages|
PHP|Programming Languages|
Scala|Programming Languages|
R|Programming Languages|~=R,r programming
MATLAB|Programming Languages|
Dart|Programming Languages|=Dart
Perl|Programming Languages|
Lua|Programming Languages|=Lua
Julia|Programming Languages|=Julia
Bash|Programming Languages|shell scripting,shell script
PowerShell|Programming Languages|
Objective-C|Programming Languages|objective c
Assembly|Programming Languages|assembly language,x86 assembly
HTML|Web Development|html5
CSS|Web Development|css3
Sass|Web Development|scss
Tailwind CSS|Web Development|tailwind,tailwindcss
Bootstrap|Web Development|=Bootstrap
React|Frontend Frameworks|react.js,reactjs
Next.js|Frontend Frameworks|nextjs
Vue.js|Frontend Frameworks|vue,vuejs
Nuxt.js|Frontend Frameworks|nuxt
Angular|Frontend Frameworks|angularjs
Svelte|Frontend Frameworks|sveltekit
Redux|Frontend Frameworks|=Redux
jQuery|Frontend Frameworks|
Webpack|Web Development|
Vite|Web Development|=Vite
Node.js|Backend Frameworks|nodejs,node js
Express.js|Backend Frameworks|expressjs,~=Express
NestJS|Backend Frameworks|nest.js
Django|Backend Frameworks|
Flask|Backend Frameworks|=Flask
FastAPI|Backend Frameworks|fast api
Spring Boot|Backend Frameworks|springboot,spring framework,~=Spring
ASP.NET|Backend Frameworks|asp.net core,.net core,dotnet,.net
Laravel|Backend Frameworks|
Ruby on Rails|Backend Frameworks|rails
GraphQL|API & Networking|
REST API|API & Networking|restful,rest apis,restful apis,rest
gRPC|API & Networking|
WebSockets|API & Networking|websocket
Microservices|Architecture|microservice
System Design|Architecture|distributed systems,software architecture
Design Patterns|Architecture|
Object-Oriented Programming|Architecture|oop,oops,object oriented
Data Structures|Computer Science|dsa,data structures and algorithms
Algorithms|Computer Science|
Operating Systems|Computer Science|
Computer Networks|Computer Science|networking
SQL|Databases|
MySQL|Databases|
PostgreSQL|Databases|postgres
SQLite|Databases|
Oracle Database|Databases|oracle db,pl/sql
SQL Server|Databases|mssql,t-sql
MongoDB|Databases|mongo
Redis|Databases|
Elasticsearch|Databases|elastic search
Cassandra|Databases|
DynamoDB|Databases|
Firebase|Databases|firestore
Neo4j|Databases|
Snowflake|Data Engineering|
Apache Kafka|Data Engineering|kafka
Apache Spark|Data Engineering|pyspark,=Spark
Apache Airflow|Data Engineering|airflow
Hadoop|Data Engineering|
ETL|Data Engineering|elt
Data Warehousing|Data Engineering|data warehouse
dbt|Data Engineering|=dbt
Pandas|Data Science|
NumPy|Data Science|
Matplotlib|Data Science|
Seaborn|Data Science|
Statistics|Data Science|statistical analysis
Data Analysis|Data Science|data analytics
Data Visualization|Data Science|
Power BI|Data Science|powerbi
Tableau|Data Science|
Excel|Data Science|ms excel,microsoft excel,advanced excel,=Excel
Machine Learning|Machine Learning|=ML
Deep Learning|Machine Learning|neural networks
scikit-learn|Machine Learning|sklearn,scikit learn
TensorFlow|Machine Learning|
Keras|Machine Learning|
PyTorch|Machine Learning|torch
XGBoost|Machine Learning|
Natural Language Processing|Machine Learning|nlp
Computer Vision|Machine Learning|
OpenCV|Machine Learning|
spaCy|Machine Learning|=spaCy,spacy
NLTK|Machine Learning|=NLTK
Streamlit|Data Science|
Hibernate|Backend Frameworks|
Spring Data|Backend Frameworks|
RabbitMQ|Data Engineering|
Celery|Backend Frameworks|
SQLAlchemy|Backend Frameworks|
Prisma|Backend Frameworks|
Transformers|Machine Learning|hugging face,huggingface
BERT|Machine Learning|=BERT
LLM|Machine Learning|large language models,large language model,llms,=LLM
Generative AI|Machine Learning|genai,gen ai
Prompt Engineering|Machine Learning|
LangChain|Machine Learning|
RAG|Machine Learning|retrieval augmented generation,retrieval-augmented generation
Reinforcement Learning|Machine Learning|
MLOps|Machine Learning|
Docker|DevOps & Cloud|containerization,containers
Kubernetes|DevOps & Cloud|k8s
AWS|DevOps & Cloud|amazon web services,ec2
Microsoft Azure|DevOps & Cloud|azure
Google Cloud|DevOps & Cloud|gcp,google cloud platform
Terraform|DevOps & Cloud|
Ansible|DevOps & Cloud|
Jenkins|DevOps & Cloud|
GitHub Actions|DevOps & Cloud|
CI/CD|DevOps & Cloud|ci cd,continuous integration,continuous delivery,continuous deployment
Linux|DevOps & Cloud|ubuntu,unix
Nginx|DevOps & Cloud|
Prometheus|DevOps & Cloud|
Grafana|DevOps & Cloud|
Serverless|DevOps & Cloud|
Git|Tools|github,gitlab,bitbucket,version control
Jira|Tools|
Postman|Tools|
Figma|Design|
UI/UX Design|Design|ui design,ux design,user experience,user interface design
Adobe Photoshop|Design|photoshop
Android|Mobile Development|android development,android studio
iOS|Mobile Development|ios development
React Native|Mobile Development|
Flutter|Mobile Development|
Unity|Game Development|unity3d
Unreal Engine|Game Development|
Jest|Testing|
Pytest|Testing|
Selenium|Testing|
Cypress|Testing|
JUnit|Testing|
Unit Testing|Testing|unit tests
Test Automation|Testing|automation testing,automated testing
Manual Testing|Testing|
Cybersecurity|Security|information security,infosec,network security
Penetration Testing|Security|pentesting,ethical hacking
OAuth|Security|oauth2
JWT|Security|json web token
Cryptography|Security|
Blockchain|Emerging Tech|
Solidity|Emerging Tech|
Internet of Things|Emerging Tech|iot
Embedded Systems|Emerging Tech|embedded c,arduino,raspberry pi
Agile|Professional Skills|scrum,kanban
Project Management|Professional Skills|
Product Management|Professional Skills|
Communication|Professional Skills|
Leadership|Professional Skills|team leadership
Problem Solving|Professional Skills|problem-solving
Teamwork|Professional Skills|collaboration
Public Speaking|Professional Skills|
Technical Writing|Professional Skills|
SEO|Marketing & Business|search engine optimization
Digital Marketing|Marketing & Business|
Content Writing|Marketing & Business|copywriting
Business Analysis|Marketing & Business|business analyst
Financial Analysis|Marketing & Business|financial modeling
Customer Service|Marketing & Business|
Sales|Marketing & Business|=Sales
Human Resources|Marketing & Business|recruitment,talent acquisition
Accounting|Marketing & Business|tally
"""

class SkillDef:
    __slots__ = ("name", "category", "aliases")
    def __init__(self, name: str, category: str, aliases: List[Tuple[str, bool, bool]]):
        self.name = name
        self.category = category
        self.aliases = aliases  # (text, case_sensitive, list_context_only)

def _parse() -> Dict[str, SkillDef]:
    out: Dict[str, SkillDef] = {}
    for line in _RAW.strip().splitlines():
        if not line.strip():
            continue
        name, cat, alias_s = (line.split("|") + ["", ""])[:3]
        aliases: List[Tuple[str, bool, bool]] = []
        # the canonical name itself (exact-case when it is a short/ambiguous token)
        raw_aliases = [a.strip() for a in alias_s.split(",") if a.strip()]
        name_pinned = any(a.lstrip("~").startswith("=") and a.lstrip("~=").lower() == name.lower() for a in raw_aliases)
        if not name_pinned:
            aliases.append((name, False, False))
        for a in raw_aliases:
            ctx = a.startswith("~")
            a = a.lstrip("~")
            cs = a.startswith("=")
            a = a.lstrip("=")
            aliases.append((a, cs, ctx))
        out[name] = SkillDef(name, cat, aliases)
    return out

TAXONOMY: Dict[str, SkillDef] = _parse()
CATEGORY_OF: Dict[str, str] = {k: v.category for k, v in TAXONOMY.items()}
CATEGORIES: List[str] = sorted({v.category for v in TAXONOMY.values()})

def category_for(skill: str) -> str:
    for k, c in CATEGORY_OF.items():
        if k.lower() == skill.lower():
            return c
    return "Technical Skills"

def canonical_name(skill: str) -> str:
    for k in TAXONOMY:
        if k.lower() == skill.lower():
            return k
    return skill
