from dataclasses import dataclass


@dataclass(frozen=True)
class SkillDefinition:
    name: str
    category: str
    aliases: tuple[str, ...] = ()


SKILL_TAXONOMY: tuple[SkillDefinition, ...] = (
    SkillDefinition("Python", "Programming Languages"),
    SkillDefinition("Java", "Programming Languages"),
    SkillDefinition("C", "Programming Languages"),
    SkillDefinition("C++", "Programming Languages", ("CPP", "C plus plus")),
    SkillDefinition("C#", "Programming Languages", ("C sharp", "CSharp")),
    SkillDefinition(
        ".NET",
        "Programming Languages",
        (".NET Framework", "ASP.NET", "dotnet"),
    ),
    SkillDefinition("JavaScript", "Programming Languages"),
    SkillDefinition("TypeScript", "Programming Languages"),
    SkillDefinition("R", "Programming Languages", ("RStudio",)),
    SkillDefinition("Go", "Programming Languages", ("Golang",)),
    SkillDefinition("Machine Learning", "AI and Machine Learning", ("ML",)),
    SkillDefinition("Deep Learning", "AI and Machine Learning"),
    SkillDefinition("Artificial Intelligence", "AI and Machine Learning", ("AI",)),
    SkillDefinition("Natural Language Processing", "AI and Machine Learning", ("NLP",)),
    SkillDefinition("Computer Vision", "AI and Machine Learning"),
    SkillDefinition("Generative AI", "AI and Machine Learning", ("GenAI",)),
    SkillDefinition(
        "Large Language Models",
        "AI and Machine Learning",
        ("LLM", "LLMs"),
    ),
    SkillDefinition("Reinforcement Learning", "AI and Machine Learning"),
    SkillDefinition("NumPy", "Python and Data Science Libraries"),
    SkillDefinition("Pandas", "Python and Data Science Libraries"),
    SkillDefinition("Matplotlib", "Python and Data Science Libraries"),
    SkillDefinition("Seaborn", "Python and Data Science Libraries"),
    SkillDefinition(
        "Scikit-learn",
        "Python and Data Science Libraries",
        ("scikit learn", "sklearn"),
    ),
    SkillDefinition("TensorFlow", "Python and Data Science Libraries"),
    SkillDefinition("PyTorch", "Python and Data Science Libraries"),
    SkillDefinition("OpenCV", "Python and Data Science Libraries"),
    SkillDefinition("spaCy", "Python and Data Science Libraries"),
    SkillDefinition("HTML", "Web Development"),
    SkillDefinition("CSS", "Web Development"),
    SkillDefinition("React", "Web Development", ("React.js",)),
    SkillDefinition("Angular", "Web Development"),
    SkillDefinition("Vue.js", "Web Development", ("Vue",)),
    SkillDefinition("Node.js", "Web Development", ("Node",)),
    SkillDefinition("Express.js", "Web Development", ("Express",)),
    SkillDefinition("FastAPI", "Web Development"),
    SkillDefinition("Flask", "Web Development"),
    SkillDefinition("Django", "Web Development"),
    SkillDefinition("MySQL", "Databases"),
    SkillDefinition("PostgreSQL", "Databases", ("Postgres",)),
    SkillDefinition("SQLite", "Databases"),
    SkillDefinition("MongoDB", "Databases", ("Mongo",)),
    SkillDefinition("Redis", "Databases"),
    SkillDefinition("SQL", "Databases", ("Structured Query Language",)),
    SkillDefinition("NoSQL", "Databases", ("No SQL",)),
    SkillDefinition("AWS", "Cloud and DevOps", ("Amazon Web Services",)),
    SkillDefinition("Microsoft Azure", "Cloud and DevOps", ("Azure",)),
    SkillDefinition(
        "Google Cloud",
        "Cloud and DevOps",
        ("Google Cloud Platform", "GCP"),
    ),
    SkillDefinition("Docker", "Cloud and DevOps"),
    SkillDefinition("Kubernetes", "Cloud and DevOps", ("K8s",)),
    SkillDefinition("Git", "Cloud and DevOps"),
    SkillDefinition("GitHub", "Cloud and DevOps"),
    SkillDefinition(
        "CI/CD",
        "Cloud and DevOps",
        ("CI CD", "continuous integration/continuous delivery"),
    ),
    SkillDefinition("Linux", "Cloud and DevOps"),
    SkillDefinition("Data Structures", "Core Computer Science"),
    SkillDefinition("Algorithms", "Core Computer Science"),
    SkillDefinition(
        "Object-Oriented Programming",
        "Core Computer Science",
        ("object oriented programming", "OOP"),
    ),
    SkillDefinition("Operating Systems", "Core Computer Science"),
    SkillDefinition("Computer Networks", "Core Computer Science"),
    SkillDefinition(
        "Database Management Systems",
        "Core Computer Science",
        ("DBMS",),
    ),
)
