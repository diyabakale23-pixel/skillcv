"""Reference knowledge for the RULE-BASED analysis (ATS skill matching and the non-AI skill-gap mode).

This is a static reference catalogue, not user data: it says what the skill "Node.js" is called in
different spellings, and what a typical role usually asks for. It is NOT used to pretend a user has
a skill. Every result shown to a user is computed by comparing this reference with their own input.
Learning-resource links are well-known official documentation / tutorial home pages; they are
starting points and should be re-checked occasionally.
"""
import re

# canonical name -> (category, [aliases (lowercase)])
_T = {
    # languages
    "Python": ("language", ["python", "python3"]), "Java": ("language", ["java"]),
    "JavaScript": ("language", ["javascript", "js", "ecmascript", "es6"]), "TypeScript": ("language", ["typescript"]),
    "C++": ("language", ["c++", "cpp"]), "C#": ("language", ["c#", "csharp"]), "C": ("language", ["c programming", "c language"]),
    "Go": ("language", ["golang", "go language"]), "Rust": ("language", ["rust"]), "PHP": ("language", ["php"]),
    "Ruby": ("language", ["ruby"]), "Kotlin": ("language", ["kotlin"]), "Swift": ("language", ["swift"]),
    "R": ("language", ["r programming", "r language"]), "HTML": ("language", ["html", "html5"]), "CSS": ("language", ["css", "css3"]),
    "SQL": ("database", ["sql", "t-sql", "pl/sql", "plsql"]), "Bash": ("language", ["bash", "shell scripting", "shell script"]),
    # frontend
    "React": ("framework", ["react", "react.js", "reactjs"]), "Angular": ("framework", ["angular", "angularjs"]),
    "Vue.js": ("framework", ["vue", "vue.js", "vuejs"]), "Next.js": ("framework", ["next.js", "nextjs"]),
    "Tailwind CSS": ("framework", ["tailwind", "tailwindcss", "tailwind css"]), "Bootstrap": ("framework", ["bootstrap"]),
    "Redux": ("framework", ["redux"]), "Responsive Design": ("concept", ["responsive design", "responsive web design", "mobile-first"]),
    "Accessibility": ("concept", ["accessibility", "wcag", "a11y"]), "Webpack": ("tool", ["webpack", "vite"]),
    # backend
    "Node.js": ("framework", ["node.js", "nodejs", "node js"]), "Express.js": ("framework", ["express", "express.js", "expressjs"]),
    "Django": ("framework", ["django"]), "Flask": ("framework", ["flask"]), "FastAPI": ("framework", ["fastapi"]),
    "Spring Boot": ("framework", ["spring boot", "springboot", "spring framework"]), "Hibernate": ("framework", ["hibernate", "jpa"]),
    ".NET": ("framework", [".net", "dotnet", "asp.net"]), "Laravel": ("framework", ["laravel"]),
    "REST APIs": ("concept", ["restful", "rest api", "rest apis", "restful api", "restful apis", "web services"]),
    "GraphQL": ("concept", ["graphql"]), "Microservices": ("concept", ["microservices", "microservice"]),
    "Authentication": ("concept", ["authentication", "authorization", "oauth", "jwt", "oauth2"]),
    "System Design": ("concept", ["system design", "software architecture", "distributed systems"]),
    # databases
    "MySQL": ("database", ["mysql", "mariadb"]), "PostgreSQL": ("database", ["postgresql", "postgres"]),
    "MongoDB": ("database", ["mongodb", "mongo"]), "Redis": ("database", ["redis"]), "SQLite": ("database", ["sqlite"]),
    "Oracle": ("database", ["oracle db", "oracle database"]), "NoSQL": ("database", ["nosql"]),
    # devops / cloud / tools
    "Git": ("tool", ["git", "github", "gitlab", "version control"]), "Docker": ("tool", ["docker", "containers", "containerization"]),
    "Kubernetes": ("tool", ["kubernetes", "k8s"]), "CI/CD": ("tool", ["ci/cd", "cicd", "continuous integration", "github actions", "jenkins", "gitlab ci"]),
    "Linux": ("tool", ["linux", "unix", "ubuntu"]), "AWS": ("cloud", ["aws", "amazon web services", "ec2", "s3"]),
    "Azure": ("cloud", ["azure"]), "Google Cloud": ("cloud", ["gcp", "google cloud"]), "Maven": ("tool", ["maven", "gradle"]),
    "Postman": ("tool", ["postman"]), "Jira": ("tool", ["jira"]), "VS Code": ("tool", ["vs code", "vscode", "visual studio code"]),
    "Terraform": ("tool", ["terraform"]), "Agile": ("concept", ["agile", "scrum", "kanban"]),
    # testing
    "Testing": ("concept", ["testing", "unit testing", "unit tests", "test automation", "tdd", "pytest", "jest", "junit", "selenium", "cypress"]),
    "JUnit": ("tool", ["junit", "mockito"]), "Pytest": ("tool", ["pytest"]), "Jest": ("tool", ["jest", "react testing library"]),
    # cs fundamentals
    "Data Structures": ("concept", ["data structures", "data structure"]), "Algorithms": ("concept", ["algorithms", "algorithm", "dsa"]),
    "Object-Oriented Programming": ("concept", ["oop", "oops", "object-oriented", "object oriented", "object-oriented programming"]),
    "Design Patterns": ("concept", ["design patterns"]), "Operating Systems": ("concept", ["operating systems"]),
    "Computer Networks": ("concept", ["computer networks", "networking", "tcp/ip"]), "DBMS": ("concept", ["dbms", "database management", "database design", "normalization"]),
    # data / ml
    "Pandas": ("data", ["pandas"]), "NumPy": ("data", ["numpy"]), "Matplotlib": ("data", ["matplotlib", "seaborn"]),
    "scikit-learn": ("data", ["scikit-learn", "sklearn", "scikit learn"]), "TensorFlow": ("data", ["tensorflow", "keras"]),
    "PyTorch": ("data", ["pytorch", "torch"]), "Machine Learning": ("data", ["machine learning", "ml"]),
    "Deep Learning": ("data", ["deep learning", "neural networks", "cnn", "rnn", "lstm"]),
    "NLP": ("data", ["nlp", "natural language processing", "transformers", "llm", "llms"]), "Computer Vision": ("data", ["computer vision", "opencv", "image processing"]),
    "Statistics": ("data", ["statistics", "statistical analysis", "hypothesis testing", "probability", "regression analysis"]),
    "Data Analysis": ("data", ["data analysis", "data analytics", "exploratory data analysis", "eda"]),
    "Data Cleaning": ("data", ["data cleaning", "data wrangling", "data preprocessing", "data cleansing"]),
    "Data Visualization": ("data", ["data visualization", "data visualisation", "dashboards", "dashboarding"]),
    "Feature Engineering": ("data", ["feature engineering"]), "MLOps": ("data", ["mlops", "model deployment", "model serving"]),
    "Excel": ("tool", ["excel", "microsoft excel", "spreadsheets", "pivot tables", "vlookup"]), "Power BI": ("tool", ["power bi", "powerbi"]),
    "Tableau": ("tool", ["tableau"]), "Jupyter": ("tool", ["jupyter", "jupyter notebook", "colab"]),
    "ETL": ("data", ["etl", "data pipelines", "data pipeline"]), "Big Data": ("data", ["spark", "pyspark", "hadoop", "big data", "kafka"]),
    # design
    "Figma": ("design", ["figma"]), "Sketch": ("design", ["sketch app"]), "Adobe XD": ("design", ["adobe xd"]),
    "Wireframing": ("design", ["wireframing", "wireframes", "wireframe"]), "Prototyping": ("design", ["prototyping", "prototypes", "prototype"]),
    "User Research": ("design", ["user research", "user interviews", "ux research"]), "Usability Testing": ("design", ["usability testing", "usability tests", "user testing"]),
    "Design Systems": ("design", ["design systems", "design system", "component library"]), "Information Architecture": ("design", ["information architecture", "user flows", "user journey", "user journeys"]),
    "Visual Design": ("design", ["visual design", "ui design", "typography", "interaction design", "ux design"]),
    "Adobe Photoshop": ("design", ["photoshop", "illustrator", "adobe creative suite"]),
    # soft
    "Communication": ("soft", ["communication", "communication skills", "verbal communication", "written communication", "presentation skills"]),
    "Teamwork": ("soft", ["teamwork", "collaboration", "team player", "collaborative", "cross-functional"]),
    "Leadership": ("soft", ["leadership", "team lead", "mentoring", "led a team"]), "Problem Solving": ("soft", ["problem solving", "problem-solving", "analytical thinking", "critical thinking"]),
    "Time Management": ("soft", ["time management", "prioritization"]), "Adaptability": ("soft", ["adaptability", "fast learner", "quick learner"]),
}

TAXONOMY: dict[str, dict] = {name: {"category": cat, "aliases": sorted({name.lower(), *al}, key=len, reverse=True)} for name, (cat, al) in _T.items()}
_ALIAS_TO_CANON: dict[str, str] = {}
for _n, _v in TAXONOMY.items():
    for _a in _v["aliases"]:
        _ALIAS_TO_CANON.setdefault(_a, _n)
# "jest"/"pytest" are specific tools that also imply the generic Testing skill; keep them as their own entries
_ALIAS_TO_CANON["jest"], _ALIAS_TO_CANON["pytest"] = "Jest", "Pytest"


def alias_pattern(alias: str) -> re.Pattern:
    """Whole-token match that also works for C++, C#, .NET, Node.js and CI/CD."""
    return re.compile(r"(?<![A-Za-z0-9+#.])" + re.escape(alias) + r"(?![A-Za-z0-9+#]|\.[A-Za-z0-9])", re.I)


_PATTERNS = {n: [alias_pattern(a) for a in v["aliases"]] for n, v in TAXONOMY.items()}


def canonical(skill: str) -> str:
    """Map a user-typed skill to its canonical name if we know it; otherwise keep the user's spelling."""
    key = skill.strip().lower()
    return _ALIAS_TO_CANON.get(key) or next((n for n in TAXONOMY if n.lower() == key), skill.strip())


def find_skills(text: str) -> dict[str, int]:
    """Canonical skill -> number of mentions in free text."""
    found: dict[str, int] = {}
    for name, pats in _PATTERNS.items():
        n = max(len(p.findall(text)) for p in pats)  # aliases overlap ("react" / "react.js"); don't double count
        if n:
            found[name] = n
    return found


def skill_category(name: str) -> str:
    return TAXONOMY.get(canonical(name), {}).get("category", "other")


# ---------------------------------------------------------------- role catalogue
# importance: critical | important | nice.  any_of = acceptable alternatives (one is enough).
def _s(name, importance, any_of=None, label=None):
    return {"skill": label or name, "importance": importance, "any_of": any_of or [name]}


_BACKEND_LANG = ["Python", "Java", "Node.js", "Go", "C#", "PHP", "Ruby", ".NET"]
_FE_FRAMEWORK = ["React", "Angular", "Vue.js", "Next.js"]
_BI = ["Power BI", "Tableau", "Excel"]
_DL = ["TensorFlow", "PyTorch"]
_CLOUD = ["AWS", "Azure", "Google Cloud"]
_DESIGN_TOOL = ["Figma", "Sketch", "Adobe XD"]

ROLE_CATALOG: dict[str, dict] = {
    "Python Developer": {"aliases": ["python dev", "python engineer", "python programmer"], "skills": [
        _s("Python", "critical"), _s("Object-Oriented Programming", "important"), _s("Data Structures", "important"), _s("Git", "critical"),
        _s("SQL", "important"), _s("REST APIs", "important"), _s("Django", "important", ["Django", "Flask", "FastAPI"], "A Python web framework (Django / Flask / FastAPI)"),
        _s("Testing", "important"), _s("Linux", "nice"), _s("Docker", "nice")]},
    "Java Developer": {"aliases": ["java dev", "java engineer", "j2ee developer"], "skills": [
        _s("Java", "critical"), _s("Object-Oriented Programming", "critical"), _s("Spring Boot", "critical"), _s("SQL", "important"),
        _s("Hibernate", "important"), _s("REST APIs", "important"), _s("Git", "important"), _s("JUnit", "important", ["JUnit", "Testing"]),
        _s("Maven", "nice"), _s("Microservices", "nice"), _s("Docker", "nice"), _s("Data Structures", "important")]},
    "Frontend Developer": {"aliases": ["front end developer", "front-end developer", "ui developer", "web developer"], "skills": [
        _s("HTML", "critical"), _s("CSS", "critical"), _s("JavaScript", "critical"), _s("React", "critical", _FE_FRAMEWORK, "A frontend framework (React / Angular / Vue.js)"),
        _s("TypeScript", "important"), _s("Responsive Design", "important"), _s("Git", "important"), _s("REST APIs", "important"),
        _s("Testing", "nice"), _s("Tailwind CSS", "nice", ["Tailwind CSS", "Bootstrap"], "A CSS framework (Tailwind CSS / Bootstrap)"), _s("Accessibility", "nice")]},
    "Backend Developer": {"aliases": ["back end developer", "back-end developer", "backend engineer", "server side developer"], "skills": [
        _s("Python", "critical", _BACKEND_LANG, "A backend language (Python / Java / Node.js / Go / C# / PHP …)"), _s("REST APIs", "critical"),
        _s("SQL", "critical"), _s("Git", "critical"), _s("Authentication", "important"), _s("Docker", "important"), _s("Linux", "important"),
        _s("PostgreSQL", "important", ["PostgreSQL", "MySQL", "MongoDB"], "A production database (PostgreSQL / MySQL / MongoDB)"), _s("Testing", "important"),
        _s("Redis", "nice"), _s("CI/CD", "nice"), _s("Microservices", "nice"), _s("System Design", "nice")]},
    "Full Stack Developer": {"aliases": ["full-stack developer", "fullstack developer", "full stack engineer"], "skills": [
        _s("HTML", "critical"), _s("CSS", "critical"), _s("JavaScript", "critical"), _s("React", "critical", _FE_FRAMEWORK, "A frontend framework (React / Angular / Vue.js)"),
        _s("Node.js", "critical", _BACKEND_LANG, "A backend language (Node.js / Python / Java / C# …)"), _s("SQL", "critical"), _s("REST APIs", "critical"),
        _s("Git", "critical"), _s("TypeScript", "important"), _s("Authentication", "important"), _s("Testing", "important"),
        _s("MongoDB", "nice"), _s("Docker", "nice"), _s("CI/CD", "nice")]},
    "Data Analyst": {"aliases": ["data analytics", "business analyst", "bi analyst", "business intelligence analyst"], "skills": [
        _s("SQL", "critical"), _s("Excel", "critical"), _s("Statistics", "critical"), _s("Data Visualization", "critical"),
        _s("Power BI", "important", ["Power BI", "Tableau"], "A BI tool (Power BI / Tableau)"), _s("Python", "important"), _s("Pandas", "important"),
        _s("Data Cleaning", "important"), _s("Communication", "important"), _s("Data Analysis", "important"), _s("Matplotlib", "nice"), _s("ETL", "nice")]},
    "Data Scientist": {"aliases": ["data science"], "skills": [
        _s("Python", "critical"), _s("Statistics", "critical"), _s("Machine Learning", "critical"), _s("Pandas", "critical"), _s("NumPy", "important"),
        _s("scikit-learn", "critical"), _s("SQL", "important"), _s("Data Visualization", "important"), _s("Feature Engineering", "important"),
        _s("Deep Learning", "nice"), _s("Jupyter", "nice"), _s("Git", "nice"), _s("Communication", "important")]},
    "Machine Learning Engineer": {"aliases": ["ml engineer", "ai engineer", "ai/ml engineer", "machine learning developer"], "skills": [
        _s("Python", "critical"), _s("Machine Learning", "critical"), _s("Deep Learning", "critical"), _s("TensorFlow", "critical", _DL, "A deep-learning framework (TensorFlow / PyTorch)"),
        _s("scikit-learn", "important"), _s("SQL", "important"), _s("Docker", "important"), _s("MLOps", "important"), _s("Git", "important"),
        _s("AWS", "important", _CLOUD, "A cloud platform (AWS / Azure / Google Cloud)"), _s("Data Structures", "important"), _s("NLP", "nice", ["NLP", "Computer Vision"], "NLP or Computer Vision")]},
    "Software Engineer": {"aliases": ["software developer", "sde", "software development engineer", "programmer"], "skills": [
        _s("Data Structures", "critical"), _s("Algorithms", "critical"), _s("Object-Oriented Programming", "critical"), _s("Git", "critical"),
        _s("Python", "critical", ["Python", "Java", "C++", "C#", "JavaScript", "Go"], "A general-purpose programming language"), _s("SQL", "important"),
        _s("Testing", "important"), _s("System Design", "important"), _s("REST APIs", "important"), _s("Agile", "nice"), _s("CI/CD", "nice"), _s("Linux", "nice"), _s("Docker", "nice")]},
    "UI/UX Designer": {"aliases": ["ux designer", "ui designer", "product designer", "ui ux designer", "ux/ui designer"], "skills": [
        _s("Figma", "critical", _DESIGN_TOOL, "A design tool (Figma / Sketch / Adobe XD)"), _s("User Research", "critical"), _s("Wireframing", "critical"),
        _s("Prototyping", "critical"), _s("Design Systems", "important"), _s("Usability Testing", "important"), _s("Information Architecture", "important"),
        _s("Visual Design", "important"), _s("Accessibility", "important"), _s("Communication", "important"), _s("HTML", "nice", ["HTML", "CSS"], "Basic HTML/CSS")]},
}
ROLE_SUGGESTIONS = list(ROLE_CATALOG)


def match_role(text: str) -> str | None:
    """Find a catalogue role for what the user typed (exact name, alias, or the same words)."""
    key = re.sub(r"[^a-z0-9+#/ ]", " ", text.lower())
    key = re.sub(r"\s+", " ", key).strip()
    if not key:
        return None
    for name, v in ROLE_CATALOG.items():
        names = [name.lower(), *v["aliases"]]
        if key in names or key.replace("-", " ") in names:
            return name
    return None


# ---------------------------------------------------------------- learning guides
def _L(why, topics, exercises, project, resources):
    return {"why": why, "topics": topics.split(";"), "exercises": exercises.split(";"), "project": project,
            "resources": [{"title": t, "url": u} for t, u in resources]}


LEARNING: dict[str, dict] = {
    "Python": _L("Python is the core language for this role; most employers expect fluent everyday use.", "Syntax and data types;Functions and modules;Lists, dicts, sets;File handling and exceptions;Virtual environments and pip", "Solve 20 beginner problems;Write a script that reads a CSV and prints a summary", "A command-line expense tracker that saves data to a file", [("Official Python tutorial", "https://docs.python.org/3/tutorial/")]),
    "SQL": _L("Almost every application stores data in a relational database, and SQL is how you query it.", "SELECT, WHERE, ORDER BY;JOINs;GROUP BY and aggregates;Subqueries;Indexes and normalization", "Complete an interactive SQL course;Write 10 queries joining three tables", "Design a small library-management schema and query it", [("SQLBolt interactive lessons", "https://sqlbolt.com/"), ("MySQL tutorial", "https://dev.mysql.com/doc/refman/8.0/en/tutorial.html")]),
    "Git": _L("Version control is a baseline expectation on every engineering team.", "init, add, commit;Branches and merging;Resolving conflicts;Pull requests;.gitignore and remotes", "Put one of your projects on GitHub;Create a branch, make changes and merge via a pull request", "Contribute a small documentation fix to an open-source repository", [("Pro Git book", "https://git-scm.com/book/en/v2")]),
    "JavaScript": _L("JavaScript runs every web front end and is widely used on servers too.", "Variables, functions, scope;Arrays and objects;DOM and events;Promises and async/await;Modules and fetch API", "Build a to-do list without a framework;Fetch data from a public API and render it", "An interactive quiz or calculator web app", [("MDN Learn Web Development", "https://developer.mozilla.org/en-US/docs/Learn_web_development")]),
    "TypeScript": _L("Static typing catches bugs early and is standard in larger JavaScript codebases.", "Basic types and interfaces;Generics;Union and narrowing;Typing React components;tsconfig", "Convert a small JavaScript project to TypeScript", "Type a REST API client for a public API", [("TypeScript documentation", "https://www.typescriptlang.org/docs/")]),
    "HTML": _L("HTML is the structure of every web page.", "Semantic elements;Forms and inputs;Links, images, tables;Metadata and SEO basics", "Rebuild a simple page using only semantic tags", "A personal portfolio page", [("MDN HTML guide", "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content")]),
    "CSS": _L("CSS controls layout and appearance and is essential for responsive interfaces.", "Box model;Flexbox and Grid;Media queries;Variables and transitions", "Recreate a landing page layout with Grid and Flexbox", "A responsive portfolio page that works on phone and desktop", [("MDN CSS guide", "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Styling_basics")]),
    "React": _L("React is the most requested front-end library in job listings.", "Components and props;State and hooks;Effects and data fetching;Routing;Forms and context", "Complete the official tutorial;Rebuild a to-do app with state and effects", "A weather or movie-search app using a public API", [("React: Learn", "https://react.dev/learn")]),
    "Node.js": _L("Node.js lets you write back-end services in JavaScript.", "Modules and npm;HTTP servers;Express routing;Async I/O;Connecting to a database", "Build a REST endpoint that returns JSON", "A notes API with create/read/update/delete", [("Node.js Learn", "https://nodejs.org/en/learn")]),
    "Django": _L("Django is a batteries-included Python web framework often named in Python job posts.", "Project and app structure;Models and migrations;Views and templates;Forms;Django REST framework basics", "Finish the official polls tutorial", "A blog with user accounts and comments", [("Django tutorial", "https://docs.djangoproject.com/en/stable/intro/tutorial01/")]),
    "Flask": _L("Flask is a lightweight Python web framework good for small APIs.", "Routing;Templates;Request/response;Blueprints;Database access", "Finish the official Flask tutorial", "A URL shortener", [("Flask tutorial", "https://flask.palletsprojects.com/en/stable/tutorial/")]),
    "FastAPI": _L("FastAPI is a modern, fast-growing Python framework for APIs.", "Path and query parameters;Pydantic models;Dependency injection;Auth;Async endpoints", "Follow the official tutorial end to end", "A task-management API with a database", [("FastAPI tutorial", "https://fastapi.tiangolo.com/tutorial/")]),
    "REST APIs": _L("Most modern applications communicate through HTTP APIs.", "HTTP methods and status codes;Resource design;JSON;Pagination and errors;Authentication", "Call a public API from code;Design endpoints for a small app on paper", "Build a CRUD API and test it with Postman", [("MDN: HTTP overview", "https://developer.mozilla.org/en-US/docs/Web/HTTP")]),
    "Docker": _L("Containers make applications reproducible and are the standard way to ship services.", "Images vs containers;Dockerfile;Volumes and networks;docker compose", "Containerise one of your own apps", "Run an API and its database together with docker compose", [("Docker Get Started", "https://docs.docker.com/get-started/")]),
    "Java": _L("Java is a mainstay of enterprise development.", "Syntax and types;Classes and interfaces;Collections;Exceptions;Streams and lambdas", "Solve 20 beginner problems;Model a bank account with classes", "A console-based library management system", [("Dev.java learning hub", "https://dev.java/learn/")]),
    "Spring Boot": _L("Spring Boot is the dominant Java framework for back-end services.", "Dependency injection;Controllers and REST;Spring Data JPA;Configuration;Security basics", "Build the 'Building a RESTful Web Service' guide", "A student-records REST API with a MySQL database", [("Spring guides", "https://spring.io/guides")]),
    "Hibernate": _L("Hibernate/JPA maps Java objects to database tables.", "Entities and mappings;Relationships;JPQL;Lazy vs eager loading", "Map two related tables to entities", "Add persistence to a console app", [("Hibernate ORM docs", "https://hibernate.org/orm/documentation/")]),
    "Pandas": _L("Pandas is the standard Python library for cleaning and analysing tabular data.", "Series and DataFrames;Filtering and sorting;GroupBy;Merging;Handling missing values", "Clean a messy public CSV;Answer five questions about a dataset", "An exploratory analysis of a dataset you find interesting", [("pandas getting started", "https://pandas.pydata.org/docs/getting_started/index.html")]),
    "NumPy": _L("NumPy underpins numeric computing and ML libraries in Python.", "Arrays and shapes;Broadcasting;Vectorised operations;Random numbers", "Rewrite a loop-based calculation with vectorisation", "Implement linear regression from scratch with NumPy", [("NumPy absolute beginners", "https://numpy.org/doc/stable/user/absolute_beginners.html")]),
    "Statistics": _L("Statistics lets you tell real patterns from noise and explain results.", "Descriptive statistics;Probability;Distributions;Hypothesis testing;Correlation vs causation", "Compute and interpret summary statistics for a dataset", "An A/B-test analysis on a public dataset", [("Khan Academy Statistics", "https://www.khanacademy.org/math/statistics-probability")]),
    "Machine Learning": _L("Machine learning is central to this role.", "Supervised vs unsupervised;Train/test split and validation;Regression and classification;Overfitting;Evaluation metrics", "Complete a crash course;Train a classifier on a public dataset", "A prediction model (e.g. house prices) with a short write-up", [("Google ML Crash Course", "https://developers.google.com/machine-learning/crash-course")]),
    "scikit-learn": _L("scikit-learn is the standard library for classical machine learning.", "Pipelines;Model selection;Cross-validation;Preprocessing;Metrics", "Build a pipeline with preprocessing and a model", "A customer-churn classifier", [("scikit-learn getting started", "https://scikit-learn.org/stable/getting_started.html")]),
    "Deep Learning": _L("Deep learning powers modern vision and language systems.", "Neural-network basics;Backpropagation;CNNs;Sequence models;Regularisation", "Train a small network on MNIST", "An image classifier trained on a small public dataset", [("Deep Learning book", "https://www.deeplearningbook.org/")]),
    "TensorFlow": _L("TensorFlow/Keras is a widely used framework for deep learning.", "Tensors;Keras layers;Training loops;Saving models", "Follow the beginner quickstart", "An image classifier with Keras", [("TensorFlow tutorials", "https://www.tensorflow.org/tutorials")]),
    "PyTorch": _L("PyTorch is the dominant research and production deep-learning framework.", "Tensors and autograd;nn.Module;Datasets and DataLoaders;Training loops", "Work through the 60-minute blitz", "A text or image classifier", [("PyTorch tutorials", "https://pytorch.org/tutorials/")]),
    "Data Visualization": _L("Visualisation turns analysis into something stakeholders understand.", "Choosing chart types;Matplotlib/Seaborn basics;Dashboard design;Telling a story with data", "Recreate three charts from a news article using a dataset", "A dashboard summarising a public dataset", [("Matplotlib tutorials", "https://matplotlib.org/stable/tutorials/")]),
    "Excel": _L("Excel remains the everyday analysis tool in most organisations.", "Formulas and functions;Pivot tables;Lookups;Charts;Data cleaning", "Build a monthly budget with formulas;Summarise a dataset with a pivot table", "A sales dashboard in Excel", [("Microsoft Excel support", "https://support.microsoft.com/en-us/excel")]),
    "Power BI": _L("Power BI is a common business-intelligence tool in analyst job posts.", "Importing data;Data modelling;DAX basics;Building dashboards", "Build a report from a public dataset", "A sales or student-performance dashboard", [("Power BI learning", "https://learn.microsoft.com/en-us/power-bi/")]),
    "Tableau": _L("Tableau is widely used for interactive dashboards.", "Connecting data;Calculated fields;Charts;Dashboards and filters", "Publish a workbook with Tableau Public", "A public-data dashboard", [("Tableau training", "https://www.tableau.com/learn/training")]),
    "Linux": _L("Most servers run Linux; command-line comfort speeds up all development.", "Navigation and permissions;Text tools (grep, sed);Processes;SSH;Shell scripts", "Do all your development tasks from the terminal for a week", "Write a backup script and schedule it with cron", [("Linux Journey", "https://linuxjourney.com/")]),
    "Testing": _L("Automated tests let teams change code without breaking it.", "Unit vs integration tests;Fixtures and mocks;Test-driven development;Coverage", "Add tests to one of your existing projects", "Reach 80% coverage on a small API", [("pytest getting started", "https://docs.pytest.org/en/stable/getting-started.html"), ("Jest getting started", "https://jestjs.io/docs/getting-started")]),
    "JUnit": _L("JUnit is the standard Java testing framework.", "Assertions;Lifecycle annotations;Parameterised tests;Mockito", "Write tests for a class you already wrote", "Add a test suite to a Spring Boot API", [("JUnit 5 user guide", "https://junit.org/junit5/docs/current/user-guide/")]),
    "Object-Oriented Programming": _L("OOP is how most production code is organised and a favourite interview topic.", "Classes and objects;Encapsulation;Inheritance;Polymorphism;SOLID basics", "Model a real-world system (e.g. a library) with classes", "A parking-lot or ATM simulator", [("Dev.java: classes and objects", "https://dev.java/learn/")]),
    "Data Structures": _L("Data structures and algorithms are the foundation of problem solving and interviews.", "Arrays and linked lists;Stacks and queues;Hash tables;Trees and graphs;Big-O", "Solve two problems per week", "Implement a hash map and a binary search tree yourself", [("GeeksforGeeks DSA", "https://www.geeksforgeeks.org/dsa-tutorial-learn-data-structures-and-algorithms/")]),
    "Algorithms": _L("Algorithmic thinking is tested in most technical interviews.", "Sorting and searching;Recursion;Dynamic programming;Graph traversal", "Solve 30 practice problems across these topics", "Visualise sorting algorithms", [("GeeksforGeeks DSA", "https://www.geeksforgeeks.org/dsa-tutorial-learn-data-structures-and-algorithms/")]),
    "System Design": _L("System design shows you can build things that scale.", "Load balancing;Caching;Databases and sharding;Queues;Trade-offs", "Sketch the design of a URL shortener", "Write a design document for a chat application", [("System Design Primer", "https://github.com/donnemartin/system-design-primer")]),
    "Authentication": _L("Almost every real application needs secure login and access control.", "Password hashing;Sessions vs tokens;JWT;OAuth basics;Common vulnerabilities", "Add login to a small app", "An app with registration, login and role-based access", [("OWASP Authentication Cheat Sheet", "https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html")]),
    "CI/CD": _L("Automated build and deploy pipelines are standard in professional teams.", "Pipelines and stages;Running tests automatically;Deployment strategies", "Add a workflow that runs your tests on every push", "Auto-deploy a small app when you merge to main", [("GitHub Actions docs", "https://docs.github.com/en/actions")]),
    "AWS": _L("Cloud skills are increasingly expected for back-end and ML roles.", "IAM;EC2 and S3;Databases (RDS);Networking basics;Cost awareness", "Host a static site on S3", "Deploy an API to a cloud VM", [("AWS Getting Started", "https://aws.amazon.com/getting-started/")]),
    "Kubernetes": _L("Kubernetes orchestrates containers in production.", "Pods and deployments;Services;ConfigMaps/Secrets;Scaling", "Run a sample app on a local cluster", "Deploy a two-service app", [("Kubernetes tutorials", "https://kubernetes.io/docs/tutorials/")]),
    "MongoDB": _L("MongoDB is a popular document database in JavaScript stacks.", "Documents and collections;CRUD;Indexes;Aggregation", "Model a blog's data as documents", "Add MongoDB persistence to a Node API", [("MongoDB University", "https://learn.mongodb.com/")]),
    "PostgreSQL": _L("PostgreSQL is a leading production relational database.", "Schema design;Indexes;Transactions;JSON columns", "Install it and build a schema with constraints", "Move a project from SQLite to PostgreSQL", [("PostgreSQL tutorial", "https://www.postgresql.org/docs/current/tutorial.html")]),
    "Redis": _L("Redis is used for caching and fast data access.", "Key-value basics;Expiry;Data structures;Caching patterns", "Cache an expensive API response", "A rate limiter", [("Redis docs", "https://redis.io/docs/latest/")]),
    "Microservices": _L("Many large systems are split into small independent services.", "Service boundaries;API communication;Data ownership;Observability", "Split a monolith diagram into services on paper", "Two small services communicating over HTTP", [("microservices.io patterns", "https://microservices.io/")]),
    "Responsive Design": _L("Interfaces must work on every screen size.", "Fluid layouts;Media queries;Mobile-first;Responsive images", "Make an existing page work from 320px up", "A fully responsive landing page", [("MDN responsive design", "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/CSS_layout/Responsive_Design")]),
    "Accessibility": _L("Accessible products reach more users and are often a legal requirement.", "Semantic HTML;Keyboard navigation;ARIA basics;Colour contrast", "Audit a page with a screen reader or browser tools", "Make one of your projects pass an accessibility audit", [("W3C accessibility intro", "https://www.w3.org/WAI/fundamentals/accessibility-intro/")]),
    "Tailwind CSS": _L("Tailwind speeds up building consistent interfaces.", "Utility classes;Responsive variants;Customising the theme", "Rebuild a page with Tailwind", "A dashboard UI", [("Tailwind docs", "https://tailwindcss.com/docs")]),
    "Angular": _L("Angular is a full front-end framework common in enterprise projects.", "Components;Services and DI;Routing;Forms;RxJS", "Follow the official tutorial", "A small admin dashboard", [("Angular tutorials", "https://angular.dev/tutorials")]),
    "Vue.js": _L("Vue is a popular, approachable front-end framework.", "Reactivity;Components;Routing;State management", "Follow the official guide", "A task manager", [("Vue guide", "https://vuejs.org/guide/")]),
    "MLOps": _L("MLOps gets models out of notebooks and into reliable production use.", "Experiment tracking;Model packaging;Serving APIs;Monitoring", "Wrap a trained model in an API", "Containerise and deploy a model", [("ml-ops.org", "https://ml-ops.org/")]),
    "Figma": _L("Figma is the most common collaborative design tool.", "Frames and auto layout;Components and variants;Prototyping;Handoff", "Redesign one screen of an app you use", "A clickable prototype for a mobile app idea", [("Figma Help Center", "https://help.figma.com/")]),
    "User Research": _L("Research ensures you design for real needs rather than assumptions.", "Interviews;Surveys;Personas;Synthesising findings", "Interview three people about a daily task and summarise insights", "A short research report for an app idea", [("Nielsen Norman Group articles", "https://www.nngroup.com/articles/")]),
    "Wireframing": _L("Wireframes explore structure before visual polish.", "Low vs high fidelity;Layout and hierarchy;User flows", "Wireframe the main screens of a service you use", "A complete wireframe set for a small app", [("Nielsen Norman Group articles", "https://www.nngroup.com/articles/")]),
    "Prototyping": _L("Prototypes let you test ideas before engineering time is spent.", "Clickable prototypes;Transitions;Testing with users", "Turn wireframes into a clickable prototype", "A tested prototype with notes from three users", [("Figma Help Center", "https://help.figma.com/")]),
    "Usability Testing": _L("Usability tests reveal problems you cannot see yourself.", "Test plans;Moderated sessions;Task success and issues log", "Run a five-person test on an existing site", "A usability report with prioritised fixes", [("Nielsen Norman Group articles", "https://www.nngroup.com/articles/")]),
    "Design Systems": _L("Design systems keep products consistent and speed up design.", "Tokens;Components;Documentation;Governance", "Build a small component library", "A design system for a portfolio project", [("Figma Help Center", "https://help.figma.com/")]),
    "Communication": _L("Clear communication is valued in every role.", "Writing clear updates;Presenting findings;Active listening", "Present one of your projects to friends and gather feedback", "Write a short blog post explaining a project", [("Toastmasters (practice speaking)", "https://www.toastmasters.org/")]),
    "Data Cleaning": _L("Real data is messy; cleaning it is most of an analyst's time.", "Missing values;Duplicates;Type conversion;Outliers", "Clean a messy public dataset and document your steps", "A before/after data-quality report", [("pandas getting started", "https://pandas.pydata.org/docs/getting_started/index.html")]),
    "Data Analysis": _L("Analysis turns raw data into decisions.", "Asking questions;Exploratory data analysis;Summarising;Communicating results", "Answer five business questions from one dataset", "An end-to-end analysis with conclusions", [("pandas getting started", "https://pandas.pydata.org/docs/getting_started/index.html")]),
    "Feature Engineering": _L("Good features often matter more than the model choice.", "Encoding;Scaling;Date and text features;Feature selection", "Improve a baseline model by adding features", "A competition-style notebook", [("scikit-learn preprocessing", "https://scikit-learn.org/stable/modules/preprocessing.html")]),
    "Agile": _L("Most teams work in short iterations with Agile/Scrum practices.", "Scrum roles and events;User stories;Sprint planning;Retrospectives", "Plan a personal project in two-week sprints", "Run a mock sprint on a team project", [("Agile Manifesto", "https://agilemanifesto.org/")]),
}


def learning_guide(skill: str) -> dict | None:
    return LEARNING.get(canonical(skill))
