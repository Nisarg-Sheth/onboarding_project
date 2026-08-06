# onboarding_project
Monash IE onboarding project for TP41

## How to develop!

We follow a standard Feature Branch workflow. Please ensure all new development happens on a dedicated branch and is reviewed before merging into the `main` branch.

### 1. Create a New Branch
Always branch off the latest `main`. Name your branch based on the specific task, feature, or bug you are working on (e.g., `feature/user-login`, `bugfix/header-alignment`).

```bash
git checkout main
git pull origin main
git checkout -b feature/your-task-name
```

### 2. Develop and Commit
Make your changes locally and commit them with clear, descriptive messages explaining what was changed.

```bash
git add .
git commit -m "Add descriptive commit message here"
```

### 3. Raise a Pull Request (PR)
Push your branch to the remote repository and open a Pull Request targeting the main branch.

```Bash
git push origin feature/your-task-name
```

### 4. Review and Merge
* Request a code review from at least one team member.
* Address any feedback or requested changes.
* Once approved and all automated checks pass, merge the PR into main.
* Delete your feature branch after merging to keep the repository clean.
