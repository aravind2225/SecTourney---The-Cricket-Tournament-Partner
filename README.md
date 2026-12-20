# 🏏 SecTourney

### Cricket Tournament Management Platform

**Manage Tournaments. Automate Scorecards. Track Performance. Celebrate Victories.**

<p align="center">
  <strong>A centralized cricket tournament management platform built with Python, Flask, and PostgreSQL.</strong>
</p>

---

## 📌 Overview

**SecTourney** is a web-based cricket tournament management platform designed to simplify tournament administration, match management, team tracking, and player performance analytics.

Managing a cricket tournament involves maintaining teams, recording match results, calculating points tables, tracking player performances, and identifying leading players. Traditionally, these activities require considerable manual effort using spreadsheets and separate records.

SecTourney brings these operations together into a centralized application.

Tournament organizers can register, create their own tournaments, upload Cricheroes match scorecard PDFs, review extracted match information, and monitor tournament progress through automatically updated leaderboards and dashboards.

The platform also supports multiple independent users, with tournament ownership and access control ensuring that each organizer manages their own tournaments.

### Project Objectives

- Digitize cricket tournament administration.
- Minimize manual scorecard data entry.
- Automate match statistics and points table calculations.
- Maintain structured team and player records.
- Provide comprehensive batting and bowling analytics.
- Support multiple tournament organizers.
- Maintain secure, user-specific tournament access.
- Deliver an intuitive and responsive interface.

---

## 🚀 Features

### 1. User Authentication and Account Management

SecTourney provides individual accounts for tournament organizers.

- User registration.
- Secure login and logout.
- Password hashing using Werkzeug.
- Session-based authentication.
- User-specific tournament management.
- Ownership-based tournament access control.
- CSRF protection for POST requests.

### 2. Tournament Management

Create and manage multiple cricket tournaments.

- Create tournaments with custom names.
- Configure tournament format.
- Set match overs.
- Configure winning points.
- Configure tie points.
- Configure no-result points.
- View all tournaments associated with the logged-in account.
- Access individual tournament dashboards.

### 3. Automated Scorecard PDF Upload

SecTourney simplifies match data entry through PDF-based scorecard processing.

- Upload Cricheroes match scorecard PDFs.
- Extract match information from uploaded scorecards.
- Process innings and team information.
- Extract batting performances.
- Extract bowling performances.
- Review extracted information before saving.
- Store processed match information in PostgreSQL.

**Workflow:** Upload PDF → Extract Information → Review Data → Save Match.

### 4. Match Management

Maintain match records within individual tournaments.

- Record participating teams.
- Store innings information.
- Maintain match results.
- Track match metadata.
- Store player of the match information when available.
- View individual match scorecards.
- Maintain batting and bowling performance records.

### 5. Dynamic Points Table

Automatically calculate team standings using recorded match results.

| Parameter | Description |
|---|---|
| P | Matches played |
| W | Matches won |
| L | Matches lost |
| T | Matches tied |
| NR | No-result matches |
| Pts | Total tournament points |
| NRR | Net Run Rate |

Points are calculated using the tournament's configured win, tie, and no-result rules.

Net Run Rate is calculated using aggregate runs scored and conceded, together with legal-ball calculations. All-out innings use the configured full-overs quota for NRR calculations.

### 6. Player Statistics and Leaderboards

SecTourney provides dedicated leaderboards for batting and bowling performances.

#### Batting Leaderboards

| Leaderboard | Description |
|---|---|
| Most Runs | Highest aggregate tournament runs |
| Most Fours | Highest total number of fours |
| Most Sixes | Highest total number of sixes |
| Most 50s | Number of innings with scores from 50 to 99 |

#### Bowling Leaderboards

| Leaderboard | Description |
|---|---|
| Most Wickets | Highest aggregate wickets |
| Most 3-Fers | Number of innings with at least three wickets |
| Most Dot Balls Bowled | Highest aggregate dot balls across innings |
| Best Economy | Lowest aggregate economy, subject to minimum six overs |

#### Advanced Batting Statistics

- Batting average.
- Batting strike rate.
- Total runs.
- Total batting innings.

### 7. Best Economy Calculation

The Best Economy leaderboard uses tournament-wide bowling figures rather than individual innings economy.

**Qualification:** Minimum 6 overs (36 legal balls) across all tournament innings.

Formula:

\[
Economy = \frac{Total\ Runs\ Conceded \times 6}{Total\ Legal\ Balls\ Bowled}
\]

Example:

| Match | Overs | Runs Conceded |
|---|---:|---:|
| Match 1 | 3.0 | 18 |
| Match 2 | 4.0 | 20 |
| Match 3 | 2.0 | 12 |
| **Total** | **9.0** | **50** |

\[
Economy = \frac{50 \times 6}{54} = 5.56
\]

Only bowlers meeting the six-over qualification are included.

### 8. Most Dot Balls Bowled

The leaderboard calculates the total number of dot balls bowled by each player across all innings and matches in a tournament.

\[
Total\ Dot\ Balls = \sum Dot\ Balls\ Across\ All\ Innings
\]

The leaderboard ranks players in descending order of cumulative dot balls.

### 9. Orange Cap

Automatically identifies the tournament's leading run scorer.

- Calculates aggregate runs across all matches.
- Identifies the player or players with the highest run total.
- Updates as new match performances are recorded.
- Supports tied leaders.

### 10. Purple Cap

Automatically identifies the tournament's leading wicket-taker.

- Calculates aggregate wickets across all matches.
- Identifies the player or players with the highest wicket total.
- Updates as new match performances are recorded.
- Supports tied leaders.

### 11. Team Squad Management

Maintain structured team and player information.

- View tournament teams.
- View team squads.
- Maintain player records.
- Identify team captains.
- Identify wicketkeepers.
- Associate players with their respective teams.
- Enforce player-team consistency within a tournament.

### 12. User Interface and Navigation

SecTourney uses a dark-themed interface with emerald accents.

- Public landing page.
- User authentication pages.
- Tournament dashboard.
- Sidebar navigation.
- Dedicated points table.
- Player statistics navigation.
- Team squad interface.
- Match scorecard pages.
- Responsive layouts.
- Floating Scroll-to-Top button on the statistics page.

---

## 🧰 Technology Stack

### Backend

| Technology | Purpose |
|---|---|
| Python | Core application language |
| Flask | Web application framework |
| Psycopg 3 | PostgreSQL database connectivity |
| Werkzeug | Password hashing and security utilities |
| Jinja2 | Server-side template rendering |

### Frontend

| Technology | Purpose |
|---|---|
| HTML5 | Page structure |
| CSS3 | Styling and responsive design |
| JavaScript | Client-side interactions |
| Jinja2 Templates | Dynamic HTML rendering |

### Database

| Technology | Purpose |
|---|---|
| PostgreSQL | Relational database |
| SQL | Database operations |
| JSONB | Structured parsed match data |

### Development Environment

- Visual Studio Code
- Python Virtual Environment
- PostgreSQL
- pgAdmin
- Git
- GitHub

---

## 🏗 System Architecture

SecTourney follows a modular Flask application architecture that separates routing, business logic, database operations, and presentation.

```text
                         USER
                           |
                           v
                  FRONTEND INTERFACE
                   HTML / CSS / JS
                           |
                           v
                   FLASK APPLICATION
                           |
        +------------------+------------------+
        |                  |                  |
        v                  v                  v
   AUTH ROUTES       TOURNAMENT ROUTES    MATCH ROUTES
        |                  |                  |
        |                  |                  |
        +------------------+------------------+
                           |
             +-------------+-------------+
             |             |             |
             v             v             v
        SQUAD ROUTES   STATS ROUTES   POINTS ROUTES
             |             |             |
             +-------------+-------------+
                           |
                           v
                    SERVICE LAYER
                           |
       +-------------------+-------------------+
       |                   |                   |
       v                   v                   v
  AUTH SERVICE        MATCH SERVICE       STATS SERVICE
                           |
                           v
                       PDF PARSER
                           |
                           v
                     DATABASE LAYER
                        PSYCOPG
                           |
                           v
                       POSTGRESQL
```

### Architectural Principles

**Separation of Concerns**

Routes, services, database operations, and templates are organized separately.

**Modularity**

Individual modules can be maintained and extended without unnecessarily modifying unrelated application components.

**Data Consistency**

Relational constraints and foreign keys maintain relationships between tournaments, teams, players, matches, and performance records.

**Security**

Authentication, session management, CSRF protection, and tournament ownership validation help protect application resources.

**Scalability**

The modular structure provides a foundation for adding additional tournament formats, analytics, and integrations.

---

## 📁 Project Structure

The following represents the intended modular application organization:

```text
SecTourney/
│
├── app/
│   │
│   ├── __init__.py
│   │
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth_routes.py
│   │   ├── tournament_routes.py
│   │   ├── match_routes.py
│   │   ├── squad_routes.py
│   │   └── stats_routes.py
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py
│   │   ├── pdf_parser.py
│   │   ├── match_service.py
│   │   ├── player_service.py
│   │   ├── points_service.py
│   │   └── stats_service.py
│   │
│   ├── templates/
│   │   ├── base.html
│   │   ├── landing.html
│   │   ├── index.html
│   │   ├── dashboard.html
│   │   ├── upload.html
│   │   ├── review.html
│   │   ├── match_detail.html
│   │   ├── points.html
│   │   ├── statistics.html
│   │   ├── squads.html
│   │   │
│   │   └── auth/
│   │       ├── login.html
│   │       └── register.html
│   │
│   └── static/
│       ├── css/
│       │   └── style.css
│       │
│       └── js/
│           └── app.js
│
├── database/
│   ├── schema.sql
│   └── auth_migration.sql
│
├── uploads/
│
├── config.py
├── db.py
├── run.py
├── requirements.txt
├── .env
├── .env.example
├── .gitignore
└── README.md
```

*Note: The structure above documents the modular organization and may be adjusted to match the actual files present in your repository.*

---

## 🗄 Database Design

SecTourney uses PostgreSQL as its primary relational database.

The database maintains relationships between user accounts, tournaments, teams, players, matches, innings, and individual player performances.

### Core Database Tables

| Table | Responsibility |
|---|---|
| users | Stores registered user accounts |
| tournaments | Stores tournament information and ownership |
| teams | Stores participating teams |
| players | Stores player information |
| player_aliases | Maintains player name aliases |
| matches | Stores tournament match records |
| innings | Stores innings information |
| batting_performances | Stores individual batting statistics |
| bowling_performances | Stores individual bowling statistics |
| match_officials | Stores match official information |

### Important Relationships

```text
USERS
  |
  | 1:N
  v
TOURNAMENTS
  |
  | 1:N
  v
TEAMS
  |
  | 1:N
  v
PLAYERS

TOURNAMENTS
  |
  | 1:N
  v
MATCHES
  |
  | 1:N
  v
INNINGS
  |
  +-----------------------+
  |                       |
  v                       v
BATTING_PERFORMANCES  BOWLING_PERFORMANCES
  |                       |
  +-----------+-----------+
              |
              v
           PLAYERS
```

### Database Design Highlights

- Primary keys uniquely identify database records.
- Foreign keys maintain referential integrity.
- Cascading relationships support dependent record cleanup.
- Unique constraints prevent duplicate records in defined contexts.
- Composite relationships help maintain tournament and team consistency.
- JSONB supports structured storage of parsed match information.

### Bowling Performance Fields

The bowling performance table includes:

- Overs.
- Maidens.
- Runs conceded.
- Wickets.
- Dot balls.
- Fours.
- Sixes.
- Wides.
- No-balls.
- Economy.

These records support the bowling leaderboards and aggregate economy calculations.

---

## ⚙️ Installation and Setup

Follow the steps below to run SecTourney locally.

### Prerequisites

Install the following software:

1. Python 3.12 or a compatible version supported by the project's dependencies.
2. PostgreSQL.
3. pgAdmin (optional, for database administration).
4. Visual Studio Code.
5. Git (optional).

### Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/SecTourney.git
```

Navigate into the project directory:

```bash
cd SecTourney
```

Replace `YOUR_USERNAME` with the appropriate GitHub username or repository owner.

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment.

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

**Windows Command Prompt:**

```cmd
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
source .venv/bin/activate
```

### Step 3: Install Dependencies

Upgrade pip:

```bash
python -m pip install --upgrade pip
```

Install project dependencies:

```bash
pip install -r requirements.txt
```

### Step 4: Create the PostgreSQL Database

Open pgAdmin or PostgreSQL command-line tools.

Create a database named:

```sql
CREATE DATABASE sectourney;
```

### Step 5: Configure Environment Variables

Create a `.env` file in the project root.

Example:

```env
# Flask Configuration
SECRET_KEY=replace-with-a-secure-random-secret

# PostgreSQL Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=sectourney
DB_USER=postgres
DB_PASSWORD=your_postgresql_password

# Upload Configuration
UPLOAD_FOLDER=uploads
MAX_CONTENT_LENGTH=16777216
```

Replace the database credentials with your local PostgreSQL configuration.

Do not commit your actual `.env` file to GitHub.

### Step 6: Initialize the Database Schema

Open pgAdmin.

1. Select the `sectourney` database.
2. Open the Query Tool.
3. Load `database/schema.sql`.
4. Execute the SQL script.
5. Verify that the required tables have been created.

If your project uses the separate authentication migration instead of an already updated main schema, execute `database/auth_migration.sql` after the original schema has been created.

**Important:** Do not execute the authentication migration again if the `users` table and `tournaments.user_id` relationship are already present.

### Step 7: Run the Application

From the project root, execute:

```bash
python run.py
```

Open your browser:

```text
http://127.0.0.1:5000
```

You should see the SecTourney public landing page.

---

## 🔄 Application Workflow

The typical workflow of SecTourney is:

```text
            START
              |
              v
       Open SecTourney
              |
              v
       Register / Login
              |
              v
       Create Tournament
              |
              v
       Configure Tournament
              |
              v
       Upload Match Scorecard
              |
              v
       Extract PDF Information
              |
              v
       Review Extracted Data
              |
              v
       Save Match Information
              |
              v
       Update Tournament Records
              |
       +------+------+
       |      |      |
       v      v      v
     Points Stats  Squads
     Table         |
       |           |
       +-----+-----+
             |
             v
       Monitor Tournament
             |
             v
            END
```

### Detailed Workflow

**1. Account Creation**

The organizer registers and logs into the application.

**2. Tournament Creation**

The organizer creates a tournament and configures its rules.

**3. Match Scorecard Upload**

A Cricheroes scorecard PDF is uploaded.

**4. Data Extraction**

The PDF processing module extracts match, innings, batting, and bowling information.

**5. Review and Validation**

The organizer reviews the extracted information before saving.

**6. Database Storage**

Validated match information is stored in PostgreSQL.

**7. Statistical Processing**

The application calculates points tables, player statistics, and cap leaders using stored tournament records.

**8. Tournament Monitoring**

The organizer monitors standings, squads, match results, and player performances through the dashboard.

---

## 🔐 Security Implementation

SecTourney incorporates several security measures.

| Security Mechanism | Implementation |
|---|---|
| Password Security | Werkzeug password hashing |
| Authentication | Session-based authentication |
| Authorization | Login-required route protection |
| Tournament Isolation | Owner-based access validation |
| CSRF Protection | Token validation for POST requests |
| Database Safety | Parameterized SQL queries |
| Session Security | HTTP-only and SameSite cookie settings |
| Configuration Security | Environment variables for sensitive settings |

### Multi-User Access Control

Every tournament is associated with a user account.

When a user attempts to access a tournament, the application validates ownership before displaying or modifying tournament information.

This prevents users from accessing tournaments belonging to other accounts through unauthorized tournament IDs.

### Production Deployment Recommendations

Before deploying SecTourney publicly:

- Use a strong, randomly generated Flask secret key.
- Enable secure session cookies behind HTTPS.
- Disable Flask debug mode.
- Use a production WSGI server.
- Configure database credentials securely.
- Restrict uploaded file types and validate file contents.
- Implement upload storage controls and retention policies.
- Configure database backups.
- Use appropriate database permissions.
- Review application logs and error handling.

---

## 📊 Statistical Calculation Reference

| Statistic | Calculation / Rule |
|---|---|
| Total Runs | Sum of batting runs |
| Total Fours | Sum of batting fours |
| Total Sixes | Sum of batting sixes |
| Total Wickets | Sum of bowling wickets |
| Most 50s | Count of innings scoring 50–99 |
| Most 3-Fers | Count of bowling innings with 3 or more wickets |
| Dot Balls | Sum of bowling dot balls |
| Batting Average | Total runs / dismissals |
| Strike Rate | Total runs / total batting balls × 100 |
| Bowling Economy | Total runs conceded × 6 / legal balls bowled |
| Best Economy Qualification | Minimum 36 legal balls |
| Net Run Rate | Aggregate scoring rate − aggregate conceding rate |

Cricket overs are converted into legal balls before aggregate calculations. For example, 4.3 overs represents 27 legal balls.

---

## 🧪 Testing and Validation

The following areas should be validated during development and before deployment.

### Authentication

- User registration.
- Duplicate email handling.
- Login with valid credentials.
- Rejection of invalid credentials.
- Logout and session invalidation.
- Unauthorized access protection.

### Tournament Management

- Tournament creation.
- Tournament configuration.
- Tournament ownership.
- Access restrictions between different accounts.

### Match Management

- PDF upload.
- PDF extraction.
- Extracted data review.
- Duplicate match prevention.
- Match result validation.
- Match scorecard display.

### Statistics

- Most Runs.
- Most Fours.
- Most Sixes.
- Most Wickets.
- Most 3-Fers.
- Most 50s.
- Most Dot Balls Bowled.
- Best Economy with minimum six-over qualification.
- Orange Cap.
- Purple Cap.

### Points Table

- Match wins.
- Match losses.
- Ties.
- No-result matches.
- Points allocation.
- NRR calculation.

---

## 🔮 Future Enhancements

Potential future development directions include:

- Live match score updates.
- Ball-by-ball score entry.
- Automatic tournament fixtures generation.
- Playoff and knockout bracket management.
- Player profile pages.
- Advanced batting and bowling analytics.
- Tournament comparison dashboards.
- Export points tables and statistics to PDF and Excel.
- Team performance visualizations.
- Tournament-specific public sharing.
- Notifications for match updates.
- Mobile application integration.
- Cloud-based scorecard storage.
- Role-based organizer and administrator permissions.

---

## 🤝 Contributing

Contributions, suggestions, and improvements are welcome.

To contribute:

1. Fork the repository.
2. Create a feature branch.

```bash
git checkout -b feature/your-feature-name
```

3. Implement your changes.
4. Test the affected modules.
5. Commit your changes.

```bash
git add .
git commit -m "Add: describe your feature"
```

6. Push your branch.

```bash
git push origin feature/your-feature-name
```

7. Open a Pull Request describing your changes.

Please maintain the existing modular architecture and avoid introducing breaking changes to database relationships or existing tournament functionality.

---

## 📄 License

This project is currently maintained as a software development project.

A formal open-source license should be added to the repository before permitting redistribution or reuse under specific license terms.

---

## 👨‍💻 Project Information

**Project Name:** SecTourney

**Project Category:** Web-Based Cricket Tournament Management System

**Backend:** Python and Flask

**Frontend:** HTML, CSS, JavaScript, and Jinja2

**Database:** PostgreSQL

**Primary Objective:** Simplifying cricket tournament administration through automated scorecard processing and player performance analytics.

---

<p align="center">

### 🏏 SecTourney

**Every Match. Every Run. Every Victory.**

*Making Cricket Tournament Management Smarter.*

</p>