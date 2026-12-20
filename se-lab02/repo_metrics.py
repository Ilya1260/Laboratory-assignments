"""repo_metrics.py: метрики репозиторію git для лабораторної 2 з програмної інженерії.

Запуск у папці клону:  python repo_metrics.py шлях/до/репозиторію
Створює в поточній папці commits.csv, tags.csv, ownership.csv, evidence.csv.
Імена й адреси авторів замінюються на author_N; тексти повідомлень комітів не зберігаються,
зберігається лише категорія, визначена за ключовими словами першого рядка.
"""
import csv, re, subprocess, sys
from collections import Counter, defaultdict

REPO = sys.argv[1] if len(sys.argv) > 1 else '.'

def git(*args):
    return subprocess.run(['git', '-C', REPO, *args], capture_output=True, text=True,
                          encoding='utf-8', errors='replace', check=True).stdout

# порядок важливий: перша категорія, ключове слово якої знайдено, перемагає
CATEGORIES = [
    ('службові', r'^(merge|release|bump version|version \d|prepare|start version)'),
    ('документація', r'\b(doc|docs|documentation|readme|changelog|changes\.rst|typo|docstring)\b'),
    ('тести', r'\b(test|tests|testing|pytest|tox|coverage)\b'),
    ('виправлення', r'\b(fix|fixes|fixed|bug|bugs|error|crash|regression|issue|wrong|incorrect)\b'),
    ('адаптація', r'\b(python ?3\.\d+|drop support|support for python|deprecat\w*|compat\w*|upgrade|update (deps|dependencies|requirements)|pin|bump|ci|workflow|actions)\b'),
    ('рефакторинг', r'\b(refactor\w*|clean\w*|simplif\w*|rename|remove unused|lint|format\w*|style|type hints?|typing|mypy)\b'),
    ('удосконалення', r'\b(add|adds|added|new|feature|support|allow|improve\w*|implement\w*|enable)\b'),
]

def category(subject):
    s = subject.lower()
    for name, pattern in CATEGORIES:
        if re.search(pattern, s):
            return name
    return 'інше'

ids = {}
def author_id(email, name):
    key = (email or name).strip().lower()
    if key not in ids:
        ids[key] = f'author_{len(ids) + 1}'
    return ids[key]

def is_bot(email, name):
    return '[bot]' in name or 'bot@' in email or email.endswith('noreply.github.com') and 'bot' in name.lower()

# 1. коміти від найстаріших до найновіших
SEP = '\x1f'
raw = git('log', '--reverse', '--date=short', f'--format=@@{SEP}%H{SEP}%ad{SEP}%aE{SEP}%aN{SEP}%P{SEP}%s', '--numstat')
commits, touched = [], defaultdict(Counter)
cur = None
for line in raw.splitlines():
    if line.startswith('@@' + SEP):
        _, h, d, email, name, parents, subject = line.split(SEP, 6)
        cur = dict(hash=h[:10], date=d, author=author_id(email, name), bot=int(is_bot(email, name)),
                   merge=int(len(parents.split()) > 1), files=0, insertions=0, deletions=0,
                   category=category(subject))
        commits.append(cur)
    elif line.strip() and cur is not None:
        a, d, path = line.split('\t', 2)
        cur['files'] += 1
        cur['insertions'] += int(a) if a.isdigit() else 0
        cur['deletions'] += int(d) if d.isdigit() else 0
        if not cur['merge']:
            touched[path][cur['author']] += 1

with open('commits.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(commits[0]))
    w.writeheader(); w.writerows(commits)

# 2. теги: дата й розмір дерева файлів
CODE = ('.py', '.js', '.mjs', '.cjs', '.ts', '.rs', '.go', '.java', '.kt', '.c', '.h', '.cpp', '.cs', '.rb', '.php', '.swift')
rows = []
for tag in git('tag', '--sort=creatordate').split():
    date = git('log', '-1', '--date=short', '--format=%ad', tag).strip()
    files = git('ls-tree', '-r', '--name-only', tag).split('\n')
    files = [p for p in files if p]
    rows.append(dict(tag=tag, date=date, files=len(files), code_files=sum(p.lower().endswith(CODE) for p in files)))
with open('tags.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['tag', 'date', 'files', 'code_files'])
    w.writeheader(); w.writerows(rows)

# 3. «власник» кожного файлу поточної версії: автор з найбільшою кількістю комітів у файл
head = [p for p in git('ls-tree', '-r', '--name-only', 'HEAD').split('\n') if p]
with open('ownership.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['file', 'owner', 'owner_commits', 'commits', 'authors'])
    for p in head:
        c = touched.get(p)
        if c:
            owner, n = c.most_common(1)[0]
            w.writerow([p, owner, n, sum(c.values()), len(c)])

# 4. сліди процесу: які службові файли є в поточній версії
EVIDENCE = {
    'README': r'^readme', 'LICENSE': r'^(license|licence|copying)', 'CHANGES': r'^(changes|changelog|history|news)',
    'CONTRIBUTING': r'(^|/)contributing', 'CODE_OF_CONDUCT': r'(^|/)code_of_conduct', 'SECURITY': r'(^|/)security\.md',
    'CI': r'^\.github/workflows/|^\.travis\.yml|^\.gitlab-ci\.yml|^azure-pipelines', 'tests': r'(^|/)tests?/',
    'docs': r'^docs?/', 'pre-commit': r'^\.pre-commit-config', 'issue templates': r'^\.github/issue_template',
    'dependabot': r'^\.github/dependabot', 'packaging': r'^(pyproject\.toml|setup\.py|package\.json|cargo\.toml|pom\.xml|build\.gradle)',
}
with open('evidence.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['evidence', 'present', 'example'])
    for k, pat in EVIDENCE.items():
        hit = next((p for p in head if re.search(pat, p.lower())), '')
        w.writerow([k, int(bool(hit)), hit])

print(f'комітів: {len(commits)}, авторів: {len(ids)}, тегів: {len(rows)}, файлів у HEAD: {len(head)}')
