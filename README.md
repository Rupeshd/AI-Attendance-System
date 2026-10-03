SmartAttend
AI-Based Facial Recognition Attendance System
SmartAttend is a Capstone Design project at Kyungsung University, Global IT Engineering. It is a web-based student attendance management application that uses camera-based face recognition to support attendance recording and administrative reporting.
> **Project status:** Working project draft. Confirm the exact setup commands, database engine, recognition algorithm, and supported deployment environment against the current source before publishing this README.
---
Table of Contents
Project Overview
Problem Statement
Objectives
Features
Technology Stack
System Workflow
Project Structure
Getting Started
Running the Application
Testing
Privacy and Responsible Use
Known Limitations
Project Team
Academic Information
---
Project Overview
SmartAttend brings student management, face enrollment, camera-based recognition, attendance records, reports, and dashboard summaries into one application. Authorized staff can manage student records, conduct attendance sessions, review attendance information, and export records.
The system is intended as a university capstone prototype. It should not be treated as a production biometric system without additional security, privacy, reliability, and performance evaluation.
Problem Statement
Manual roll calls and paper sign-in require class time and later data consolidation. Credential-based check-ins can also allow a person to check in on behalf of someone else. SmartAttend explores facial recognition as a way to associate a detected face with an enrolled student record and support a digital attendance workflow.
Objectives
Reduce time spent on classroom attendance recording.
Use facial identity matching to reduce opportunities for proxy attendance.
Maintain consistent, accessible digital attendance records.
Provide authorized instructors and administrators with attendance reports and summaries.
Build a prototype that can be extended after further validation.
Features
The current project includes the following capabilities:
Authentication for application users.
Admin and staff access controls.
Student registration and management.
Facial image enrollment for registered students.
Camera-based face detection and recognition.
Attendance session recording and attendance status handling.
Student archive, restore, and controlled permanent deletion.
Attendance reports and spreadsheet export.
Dashboard analytics.
User-facing success and error notifications.
Feature details and permissions should be verified against the current application before release.
Technology Stack
Area	Technology
Language	Python
Web framework	Flask
Computer vision	OpenCV
Templates / interface	HTML, CSS, JavaScript, Jinja
Data storage	Project database layer (confirm database engine)
Automated tests	pytest
The project has used a Python virtual environment and dependency versions recorded in `requirements.txt`. Consult that file for the environment's current pinned packages.
System Workflow
An authorized user signs in.
Student records are created and facial reference images are enrolled.
Staff starts an attendance session.
The camera captures frames and the recognition component processes detected faces.
Accepted identity matches are associated with student records.
Attendance is stored according to the application's session rules.
Staff reviews attendance, reports, and dashboard summaries or exports records.
Recognition can be affected by lighting, camera placement, face angle, occlusion, and enrollment image quality. Uncertain or disputed attendance should be reviewed by authorized staff.
Project Structure
The repository has included modules similar to the following. Use the actual current folder tree as the source of truth; filenames may change as development continues.
```text
attendance-system/
├── app.py
├── requirements.txt
├── README.md
├── auth/
├── camera/
├── database/
├── recognition/
├── attendance/
├── templates/
├── static/
└── tests/
```
Main areas
`app.py` — Flask application and route registration.
`auth/` — authentication-related logic.
`camera/` — camera capture and image processing.
`database/` — database operations.
`recognition/` — face enrollment, model training, and recognition.
`attendance/` — attendance workflow components, if present in the current checkout.
`templates/` and `static/` — web pages and frontend assets.
`tests/` — automated tests, if present.
Getting Started
Prerequisites
Windows or another environment supported by the current project dependencies.
Python version compatible with the packages in `requirements.txt`.
A webcam for live attendance.
Git, if cloning the repository.
1. Clone the repository
```bash
git clone <YOUR_REPOSITORY_URL>
cd attendance-system
```
Replace `<YOUR_REPOSITORY_URL>` with the repository URL if the project is hosted in Git.
2. Create and activate a virtual environment
Windows PowerShell
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
If PowerShell blocks activation, use the Python executable inside the virtual environment directly or follow your system's approved execution-policy guidance.
3. Install dependencies
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```
4. Configure the application
Before running, review the project's configuration and database initialization instructions. Do not commit passwords, secret keys, private student information, facial images, or local database files to a public repository.
Running the Application
From the project root, with the virtual environment active:
```powershell
python app.py
```
If the current application uses a different startup command, replace this command with the verified entry point. Open the local address printed by Flask in the terminal.
For a local development environment, use Flask's development server only. Do not expose it publicly as a production server.
Testing
Run the project's automated tests from the project root:
```powershell
python -m pytest
```
If camera-dependent tests require physical camera access, run them only in the configured environment and follow the test suite's documented instructions.
For final project evaluation, record actual test cases and observed outcomes. Do not publish unmeasured recognition accuracy, processing speed, or time-saving claims.
Privacy and Responsible Use
Facial images are sensitive biometric data. For project demonstrations and any real use:
Obtain appropriate consent and follow university requirements.
Restrict access to facial data and attendance records.
Use anonymized or consented screenshots in reports and posters.
Define retention and deletion practices.
Provide a process for staff to review and correct disputed attendance.
Keep secrets and personal data out of source control.
Known Limitations
Recognition performance depends on lighting, camera quality, face pose, occlusion, and enrollment quality.
Quantitative performance should be reported only after controlled testing.
Multi-classroom deployment and integration with university systems require additional validation.
Facial recognition should support, not replace, appropriate human review of uncertain results.
Project Team
Role	Name	Student ID
Team Leader	Rupesh Dahal	
Member	Sujan Dhungana	
Member	Saurav Khadka	
Member	Saugat Subedi	
Member	Samiksha Adhikari	
Member	Abishek Ghimire	
Academic Information
Institution: Kyungsung University
Department: Global IT Engineering
Course: Capstone Design

Project: SmartAttend – An AI-Based Attendance System Using Facial Recognition
---
SmartAttend is developed for academic Capstone Design purposes. Verify project configuration, deployment instructions, and evaluation results before external publication.