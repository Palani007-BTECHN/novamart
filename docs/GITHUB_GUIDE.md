# GitHub collaboration guide
Each file belongs to one member (see README), so pull requests do not overwrite each other.
Run Git from a **new empty clone**, and copy only your own files from the extracted ZIP into it.
Commit from your own computer with your own name and email.

```powershell
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

## Step 1: Member 3 (repository owner) creates main with shared files
Create an empty GitHub repository (no README), add the other three as collaborators, then:
```powershell
git clone https://github.com/OWNER/NovaMart_ETL_Hackathon.git
cd NovaMart_ETL_Hackathon
# copy in: README.md .gitignore .env.example requirements.txt config/ src/__init__.py src/common/ tests/conftest.py
git add README.md .gitignore .env.example requirements.txt config src/__init__.py src/common tests/conftest.py
git commit -m "Add project skeleton and shared configuration"
git branch -M main
git push -u origin main
```

## Step 2: every member works on a branch
Branch names: `feature/memberN-topic`. Start with `git clone <url>`, `cd` into it, copy your files, then:

### Member 1
```powershell
git switch -c feature/member1-extraction
git add src/member1_extraction data/source sql/member1_source_audit.sql tests/test_member1.py docs/contributions/member1.md
git commit -m "Member 1: extraction, profiling and datasets"
git push -u origin feature/member1-extraction
```
### Member 2
```powershell
git switch -c feature/member2-transformation
git add src/member2_transformation sql/member2_quality_checks.sql tests/test_member2.py docs/contributions/member2.md
git commit -m "Member 2: validation, quarantine and transformation"
git push -u origin feature/member2-transformation
```
### Member 3
```powershell
git switch -c feature/member3-loading
git add src/member3_loading run_pipeline.py sql/member3_schema.sql sql/member3_run_control.sql tests/test_member3.py docs/contributions/member3.md
git commit -m "Member 3: warehouse, loading and recovery"
git push -u origin feature/member3-loading
```
### Member 4
```powershell
git switch -c feature/member4-reporting
git add src/member4_reporting dashboard .streamlit scripts sql/member4_business_reports.sql sql/member4_verification.sql tests/test_member4.py docs/INCIDENT_GUIDE.md docs/EVIDENCE_GUIDE.md docs/PRESENTATION_GUIDE.md docs/GITHUB_GUIDE.md docs/REQUIREMENTS_TRACEABILITY.md docs/architecture.png docs/contributions/member4.md
git commit -m "Member 4: reconciliation, reports and dashboard"
git push -u origin feature/member4-reporting
```

## Step 3: pull requests
On GitHub choose **Compare & pull request** (base `main`). State what changed and how you tested it.
Another member reviews, then merges. Merge order: 1, 2, 3, 4. The full pipeline runs only after all
four are merged, because the orchestrator imports every module. Then everyone runs:
```powershell
git switch main
git pull
```
Later changes: branch again from the updated main. Never use `git push --force`, and never commit `.env`.

## Evidence for submission (after all merges)
Run the pipeline yourselves, then on a branch: `git add -f reports logs data/processed data/rejected`,
commit, push and open a pull request.
