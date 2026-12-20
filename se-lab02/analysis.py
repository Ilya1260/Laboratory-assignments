"""Лабораторна 2. Аналіз репозиторію. Варіант 2: pallets/click."""
import re
import pandas as pd
import matplotlib.pyplot as plt

# ---- параметри (змінюються на захисті) ----
PERIODS = [2009, 2017, 2020, 2026]   # межі періодів для категорій
TRUCK_THRESHOLDS = [0.3, 0.5, 0.7]
BIG_COMMIT = 1000                     # змінених рядків
EXCLUDE_BOTS = True
SEED = 2026

commits = pd.read_csv('commits.csv', parse_dates=['date'])
tags = pd.read_csv('tags.csv', parse_dates=['date'])
ownership = pd.read_csv('ownership.csv')
evidence = pd.read_csv('evidence.csv')

human_commits = commits[commits['bot'] == 0].copy() if EXCLUDE_BOTS else commits.copy()
human_commits['year'] = human_commits['date'].dt.year
commits['year'] = commits['date'].dt.year

# ---- R1. Продукт і якість ----
print("=== R1. СЛІДИ ПРОЦЕСУ ТА ЯКОСТІ ===")
print(evidence.to_string(index=False))
print(f"Всього комітів: {len(commits)}, ботів: {int(commits['bot'].sum())}, "
      f"період: {commits['date'].min().date()} .. {commits['date'].max().date()}")

# ---- R2. Релізи ----
print("\n=== R2. РЕЛІЗИ Й SEMVER ===")
SEMVER_RE = re.compile(r'^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+([0-9A-Za-z.-]+))?$')
tags_sorted = tags.sort_values('date').reset_index(drop=True)

parsed = []
non_semver = []
for _, row in tags_sorted.iterrows():
    t = str(row['tag'])
    m = SEMVER_RE.match(t)
    if m:
        maj, min_, pat, pre, build = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4), m.group(5)
        parsed.append((t, row['date'], maj, min_, pat, pre))
    else:
        non_semver.append(t)

n_tags = len(tags_sorted)
n_semver = len(parsed)
print(f"Тегів всього: {n_tags}, за SemVer: {n_semver} ({n_semver / n_tags * 100:.1f}%), не-SemVer ({len(non_semver)}): {non_semver}")

stable = [p for p in parsed if p[5] is None]
stable_by_ver = sorted(stable, key=lambda x: (x[2], x[3], x[4]))
maj_tr = min_tr = pat_tr = 0
for prev, curr in zip(stable_by_ver, stable_by_ver[1:]):
    if curr[2] > prev[2]:
        maj_tr += 1
    elif curr[3] > prev[3]:
        min_tr += 1
    elif curr[4] > prev[4]:
        pat_tr += 1
print(f"Стабільних SemVer-тегів: {len(stable)} (pre-release: {n_semver - len(stable)})")
print(f"Переходи за версійною шкалою (серед SemVer-тегів): major={maj_tr}, minor={min_tr}, patch={pat_tr}")

diffs = tags_sorted['date'].diff().dropna().dt.days
idx_max = diffs.idxmax()
print(f"Медіана паузи між релізами: {diffs.median():.1f} дн.")
print(f"Найдовша пауза: {int(diffs.max())} дн. ({tags_sorted.loc[idx_max - 1, 'tag']} [{tags_sorted.loc[idx_max - 1, 'date'].date()}] -> "
      f"{tags_sorted.loc[idx_max, 'tag']} [{tags_sorted.loc[idx_max, 'date'].date()}])")

# ---- R3. Еволюція ----
print("\n=== R3. ЕВОЛЮЦІЯ ===")
print(f"Перший тег {tags_sorted.iloc[0]['tag']}: files={tags_sorted.iloc[0]['files']}, code_files={tags_sorted.iloc[0]['code_files']}")
print(f"Останній тег {tags_sorted.iloc[-1]['tag']}: files={tags_sorted.iloc[-1]['files']}, code_files={tags_sorted.iloc[-1]['code_files']}")

commits_per_year = human_commits.groupby('year').size()
print("Коміти людей за роками:")
print(commits_per_year.to_string())

plt.figure(figsize=(10, 5))
plt.plot(tags_sorted['date'], tags_sorted['files'], label='Усі файли (files)', color='#2563eb', linewidth=1.8)
plt.plot(tags_sorted['date'], tags_sorted['code_files'], label='Файли коду (code_files)', color='#16a34a', linewidth=1.8)
plt.title('Еволюція розміру репозиторію pallets/click за релізами')
plt.xlabel('Дата релізу')
plt.ylabel('Кількість файлів')
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('evolution_releases.png', dpi=150)
plt.close()

plt.figure(figsize=(10, 5))
commits_per_year.plot(kind='bar', color='#0284c7', edgecolor='black', alpha=0.85)
plt.title('Кількість комітів людей за роками (pallets/click)')
plt.xlabel('Рік')
plt.ylabel('Кількість комітів')
plt.grid(True, axis='y', alpha=0.3)
plt.tight_layout()
plt.savefig('evolution_commits.png', dpi=150)
plt.close()

# ---- R4. Люди і фактор автобуса ----
print("\n=== R4. ЛЮДИ Й ФАКТОР АВТОБУСА ===")
author_counts = human_commits['author'].value_counts()
total_human = int(author_counts.sum())
top3_share = author_counts.iloc[:3].sum() / total_human * 100
cum_share = author_counts.cumsum() / total_human
half_authors = int((cum_share < 0.5).sum() + 1)

print(f"Унікальних людських ідентифікаторів: {len(author_counts)} (комітів: {total_human})")
print(f"Частка топ-3 найактивніших: {top3_share:.1f}% ({author_counts.iloc[:3].sum()} / {total_human})")
print(f"Ідентифікаторів для >=50% комітів: {half_authors}")

print("Спрощений фактор автобуса (за комітами):")
for th in TRUCK_THRESHOLDS:
    bf = int((cum_share < th).sum() + 1)
    print(f"  поріг {int(th*100)}%: {bf} авторів")

owner_counts = ownership['owner'].value_counts()
total_owned = int(owner_counts.sum())
owner_cum = owner_counts.cumsum() / total_owned
print("Спрощений фактор автобуса (за володінням файлами HEAD):")
for th in TRUCK_THRESHOLDS:
    bf = int((owner_cum < th).sum() + 1)
    print(f"  поріг {int(th*100)}%: {bf} власників (з {total_owned} файлів)")

# ---- R5. Процес і зміни ----
print("\n=== R5. ПРОЦЕС І ЗМІНИ ===")
merge_by_year = commits.groupby('year').agg(total=('merge', 'size'), merges=('merge', 'sum'))
merge_by_year['merge_pct'] = (merge_by_year['merges'] / merge_by_year['total'] * 100).round(1)
print("Частка злиттів за роками:")
print(merge_by_year.to_string())

big_count = int(((commits['insertions'] + commits['deletions']) > BIG_COMMIT).sum())
print(f"Великих комітів (> {BIG_COMMIT} змінених рядків): {big_count} ({big_count / len(commits) * 100:.1f}%)")

def assign_period(y):
    for a, b in zip(PERIODS, PERIODS[1:]):
        if a <= y < b:
            return f"{a}-{b-1}"
    return f"{PERIODS[-1]}+"

non_merge = commits[commits['merge'] == 0].copy()
non_merge['period'] = non_merge['year'].apply(assign_period)
cat_table = pd.crosstab(non_merge['period'], non_merge['category'], normalize='index') * 100
print("\nКатегорії змін за періодами (%, без злиттів):")
print(cat_table.round(1).to_string())

print("\n=== ВИБІРКА 30 КОМІТІВ (SEED=2026) ===")
sample = commits[commits['merge'] == 0].sample(30, random_state=SEED)
print(sample[['hash', 'date', 'category']].to_string(index=False))
