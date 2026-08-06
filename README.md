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


### SereneStep: Melbourne Routing Application

SereneStep is routing application that calculates optimal paths through Melbourne, integrating real-time sensor data to estimate pedestrian crowd density.

The project is split into two parts:
1. **Frontend**: A Vue.js SPA handling the UI and Mapbox rendering.
2. **Backend**: A Python service handling spatial calculations, sensor matching, and data extrapolation.

---

## 1. Setting up the Backend

The Python backend connects to the API, calculates which pedestrian sensors fall along the drawn route, and extrapolates crowd levels based on the past 20 minutes of data. This is a basic implementation that is locally runable. 

### Requirements
- Python 3.8+

### Setup Instructions
1. Open a terminal and navigate to the `backend_local` folder:
   ```bash
   cd backend_local
   ```
2. Create a new virtual environment:
   ```bash
   python -m venv venv
   ```
3. Activate the virtual environment:
   - **Windows (PowerShell)**: `.\venv\Scripts\activate`
   - **Mac/Linux**: `source venv/bin/activate`
4. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```
5. Run the Flask server:
   ```bash
   python app.py
   ```
   *The server should now be running on `http://127.0.0.1:8000`.*

---

## 2. Setting up the Frontend

The Vue.js frontend interacts directly with Mapbox to draw the map, and requests processed sensor data from your local Python backend. This is a basic implementation that is locally runable. The sensor data can also be directly run in the map

### Requirements
- Node.js
- npm

### Setup Instructions
1. Open a new terminal and navigate to the `serenestep_app` folder:
   ```bash
   cd serenestep_app
   ```
2. Install the necessary Node packages:
   ```bash
   npm install
   ```
3. Configure your Mapbox API Key:
   Change the .env file if needed. 
   I have already added the token as this is not shared, do not make this repository publicly available please as it has my api key token.
   - Add your token like this:
     ```env
     VITE_MAPBOX_API_KEY=your_mapbox_api_key_here
     ```
4. Start the Vue development server:
   ```bash
   npm run dev
   ```
   *You can now open the provided local URL (typically `http://localhost:5173`) in your browser to use the app!*

---

## Logic Documentation
For an in-depth breakdown of how the spatial geometry works to map sensors to routes, and how we handle directional aggregation and extrapolation, please read `backend/logic_documentation.txt`. This has some AI assitance, to break down my logic into a mock backend. 

## Notes

* For the final implementation the backend logic will be different as we are deploying it. The current logic is a placeholder for the UI
* The favicon.svg is AI generated, please suggest a better one or generate a better icon, also we'd like an Icon in the application as well, Adobe provides free png to svg converters.

