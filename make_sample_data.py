"""Create 100 synthetic resumes (no real people). Seeded, so every run is identical."""
import random
from pathlib import Path

FIRST = ["John", "Jane", "Aarav", "Diya", "Rohan", "Meera", "Liam", "Sofia", "Chen", "Fatima"]
LAST = ["Sharma", "Smith", "Patel", "Garcia", "Wang", "Khan", "Iyer", "Brown", "Rao", "Müller"]
ROLES = {
    "Frontend Developer": ["React", "JavaScript", "TypeScript", "CSS", "HTML", "Redux", "Next.js", "GraphQL"],
    "Backend Developer": ["Python", "Django", "FastAPI", "PostgreSQL", "Docker", "AWS", "Java", "Redis"],
    "Full Stack Developer": ["React", "Node.js", "TypeScript", "MongoDB", "Docker", "AWS", "Python", "GraphQL"],
    "Data Scientist": ["Python", "SQL", "Machine Learning", "PyTorch", "Pandas", "AWS"],
    "DevOps Engineer": ["AWS", "Docker", "Kubernetes", "Terraform", "CI/CD", "Python"],
}

def main(out="data/resumes", n=100, seed=42):
    rng = random.Random(seed)
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    names = [f"{f} {l}" for f in FIRST for l in LAST]  # 100 unique names
    rng.shuffle(names)
    for i, name in enumerate(names[:n], 1):
        role = rng.choice(list(ROLES))
        skills = rng.sample(ROLES[role], rng.randint(3, len(ROLES[role])))
        years = rng.randint(0, 10)
        text = (f"Name: {name}\nTitle: {role}\nExperience: {years} years\n"
                f"Skills: {', '.join(skills)}\n\n"
                f"Summary: {role} who has delivered projects using {skills[0]} and {skills[1]}.\n")
        (folder / f"C{i:03d}.txt").write_text(text, encoding="utf-8")
    return n

if __name__ == "__main__":
    print(f"Wrote {main()} resumes to data/resumes")
