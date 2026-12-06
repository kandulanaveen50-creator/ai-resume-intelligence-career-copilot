from dataclasses import dataclass


@dataclass(frozen=True)
class CareerRoleDefinition:
    title: str
    required_skills: tuple[str, ...]
    preferred_skills: tuple[str, ...]
    project_keywords: tuple[str, ...]


CAREER_ROLES: tuple[CareerRoleDefinition, ...] = (
    CareerRoleDefinition(
        "Junior AI/ML Engineer",
        ("Python", "Machine Learning", "Git"),
        ("Scikit-learn", "Data Structures", "Algorithms", "SQL"),
        ("machine learning", "artificial intelligence", "model", "python"),
    ),
    CareerRoleDefinition(
        "Machine Learning Engineer",
        ("Python", "Machine Learning", "Scikit-learn", "Git"),
        ("Deep Learning", "TensorFlow", "PyTorch", "Docker", "SQL"),
        ("machine learning", "model", "training", "prediction", "deployment"),
    ),
    CareerRoleDefinition(
        "Python Developer",
        ("Python", "Git"),
        ("FastAPI", "Flask", "Django", "SQL", "PostgreSQL", "Docker"),
        ("python", "api", "backend", "service", "application"),
    ),
    CareerRoleDefinition(
        "Data Analyst",
        ("Python", "SQL"),
        ("Pandas", "NumPy", "Matplotlib", "Seaborn", "Excel"),
        ("analysis", "dashboard", "data", "visualization", "report"),
    ),
    CareerRoleDefinition(
        "Data Scientist",
        ("Python", "SQL", "Machine Learning"),
        ("Pandas", "NumPy", "Scikit-learn", "Matplotlib", "Data Structures"),
        ("data science", "analysis", "model", "prediction", "machine learning"),
    ),
    CareerRoleDefinition(
        "NLP Engineer",
        ("Python", "Natural Language Processing", "Machine Learning"),
        ("spaCy", "Deep Learning", "PyTorch", "TensorFlow", "Pandas"),
        ("nlp", "natural language", "text", "language model", "classification"),
    ),
    CareerRoleDefinition(
        "Computer Vision Engineer",
        ("Python", "Computer Vision", "Machine Learning"),
        ("OpenCV", "Deep Learning", "PyTorch", "TensorFlow", "NumPy"),
        ("computer vision", "image", "opencv", "object detection", "segmentation"),
    ),
    CareerRoleDefinition(
        "Junior Software Engineer",
        ("Python", "Git", "Data Structures"),
        ("Algorithms", "Object-Oriented Programming", "SQL", "Java", "JavaScript"),
        ("software", "application", "project", "algorithm", "service"),
    ),
    CareerRoleDefinition(
        "Backend Python Developer",
        ("Python", "Git"),
        ("FastAPI", "Django", "Flask", "PostgreSQL", "SQL", "Docker"),
        ("backend", "api", "rest", "service", "database"),
    ),
)
