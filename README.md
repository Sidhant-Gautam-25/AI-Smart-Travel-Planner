# AI Smart Travel Planner

An intelligent, full-stack travel planning application built using Python, SQLite, Knowledge-Based AI, graph-search algorithms, and an interactive web-based map.

The AI Smart Travel Planner helps users explore destinations, discover suitable routes, estimate travel budgets, generate day-wise itineraries, and interact with a travel assistant through a conversational interface.

The project combines Artificial Intelligence concepts, algorithmic problem-solving, backend development, database management, and frontend technologies in one integrated application.

live website :- https://ai-smart-travel-planner-9pmu.onrender.com
---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Problem Statement](#problem-statement)
3. [Project Objectives](#project-objectives)
4. [Key Features](#key-features)
5. [Technology Stack](#technology-stack)
6. [Project Architecture](#project-architecture)
7. [Algorithms Used](#algorithms-used)
8. [Project Structure](#project-structure)
9. [Application Workflow](#application-workflow)
10. [API Documentation](#api-documentation)
11. [Database](#database)
12. [Installation and Setup](#installation-and-setup)
13. [Environment Configuration](#environment-configuration)
14. [Running the Application](#running-the-application)
15. [Security Considerations](#security-considerations)
16. [Future Enhancements](#future-enhancements)
17. [Learning Outcomes](#learning-outcomes)
18. [Author](#author)

---

## Project Overview

Planning a trip involves multiple decisions, including selecting destinations, finding routes, managing expenses, organizing activities, and deciding how much time to spend at each location.

The AI Smart Travel Planner is designed to simplify this process through an integrated intelligent travel planning system.

The application uses a knowledge-based recommendation engine and graph-search algorithms to support travel planning decisions. It also includes a budget estimation module, itinerary generation system, conversational travel assistant, and interactive geographical map.

The backend is developed in Python using its standard library, while SQLite provides persistent data storage. The frontend uses HTML, CSS, JavaScript, Leaflet.js, and OpenStreetMap.

## Problem Statement

Traditional travel planning often requires users to visit multiple platforms to research destinations, compare routes, estimate expenses, and organize activities.

This can make the process time-consuming and difficult to manage.

The objective of this project is to develop a centralized travel planning application that combines intelligent recommendations, route-search techniques, budget estimation, and itinerary generation into a single system.

## Project Objectives

- Develop an intelligent travel planning application.
- Implement knowledge-based destination recommendations.
- Apply BFS and DFS graph-search algorithms.
- Implement Uniform-Cost Search for cost-based route selection.
- Generate organized day-wise travel itineraries.
- Estimate travel, accommodation, food, and activity expenses.
- Integrate geographical information and interactive maps.
- Develop a conversational travel assistant.
- Store and retrieve trip information using SQLite.
- Provide an interactive and user-friendly web interface.

## Key Features

### 1. Intelligent Destination Recommendations

The application uses a knowledge-based recommendation engine to suggest destinations based on available travel information and user interests.

The recommendation logic is implemented in:

- `knowledge_base.py`
- `rules_engine.py`
- `travel_rules.pl`

The rule engine also includes an optional SWI-Prolog integration.

### 2. Route Search Algorithms

The application supports multiple graph-search techniques:

**Breadth-First Search (BFS)**

Explores a graph level by level and finds a route with the minimum number of edges in an unweighted graph.

**Depth-First Search (DFS)**

Explores possible routes by following one branch before backtracking.

**Uniform-Cost Search (UCS)**

Finds a minimum-total-cost route by considering the cumulative edge costs.

Implementation: `route_search.py`

### 3. Day-Wise Itinerary Generation

The itinerary planner organizes selected destinations and activities into a structured travel schedule.

Implementation: `itinerary_planner.py`

### 4. Travel Budget Estimation

The budget estimator calculates estimated travel expenses using categories such as:

- Transportation
- Accommodation
- Food
- Activities

Implementation: `budget_estimator.py`

### 5. Conversational Travel Assistant

The application includes a knowledge-grounded chatbot that responds to travel-related questions using the available travel knowledge base.

Implementation: `chatbot.py`

### 6. Interactive Travel Map

The frontend includes an interactive map powered by Leaflet.js and OpenStreetMap.

Map-related functionality includes:

- City markers
- Route polylines
- Geographical visualization
- City geocoding
- BFS/DFS algorithm graph visualization

### 7. Geographical Services

The geographical service module provides:

- City geocoding using OpenStreetMap Nominatim
- Local geographical lookup
- Haversine distance calculation

Implementation: `geo_service.py`

### 8. Trip Storage

SQLite is used to persist application and trip-related information.

The storage module handles database operations, while the application exposes trip-related API endpoints.

Implementation: `storage.py`

### 9. Authentication and Session Management

The project includes an authentication module for handling application authentication and session-related functionality.

Implementation: `auth.py`

---

## Technology Stack

| Category | Technologies |
|---|---|
| Backend | Python 3 |
| Frontend | HTML5, CSS3, JavaScript |
| Database | SQLite |
| AI Approach | Knowledge-Based AI, Rule-Based Reasoning |
| Search Algorithms | BFS, DFS, Uniform-Cost Search |
| Mapping | Leaflet.js, OpenStreetMap |
| Geocoding | OpenStreetMap Nominatim |
| Backend Server | Python ThreadingHTTPServer |
| Database Language | SQL |
| Optional Rule Engine | SWI-Prolog |

---

## Project Architecture

The application follows a modular architecture.

```text
                 USER
                   |
                   v
          WEB FRONTEND
       HTML / CSS / JavaScript
                   |
                   v
            PYTHON SERVER
           (app.py)
                   |
       +-----------+-----------+
       |           |           |
       v           v           v
  KNOWLEDGE     ROUTE       CHATBOT
    BASE       SEARCH
       |           |
       v           v
  RULE ENGINE   BFS / DFS
       |        / UCS
       |
       +-----------+-----------+
                   |
                   v
           ITINERARY PLANNER
                   |
                   v
           BUDGET ESTIMATOR
                   |
                   v
             SQLITE DB
                   |
                   v
          PERSISTENT STORAGE
```

### Architecture Components

- **Presentation Layer:** Provides the interactive browser-based interface.
- **Application Layer:** Handles HTTP requests and application workflows.
- **Intelligence Layer:** Performs rule-based recommendations and route searches.
- **Planning Layer:** Generates itineraries and budget estimates.
- **Data Layer:** Stores and retrieves trip information using SQLite.
- **Geographical Layer:** Supports location lookup and map-related services.

---

## Algorithms Used

### Breadth-First Search

BFS explores neighboring nodes in a graph before moving to the next level.

**Applications:**
- Unweighted route exploration.
- Minimum-edge route discovery.

### Depth-First Search

DFS explores one branch deeply before backtracking.

**Applications:**
- Exploring alternative routes.
- Graph traversal and route exploration.

### Uniform-Cost Search

Uniform-Cost Search prioritizes the path with the lowest accumulated cost.

**Applications:**
- Cost-based route optimization.
- Finding economical routes using weighted graph edges.

These algorithms demonstrate the practical application of graph theory and Artificial Intelligence search techniques in travel planning.

---

## Project Structure

```text
AI-Smart-Travel-Planner/
│
├── app.py
├── auth.py
├── budget_estimator.py
├── chatbot.py
├── geo_service.py
├── itinerary_planner.py
├── knowledge_base.py
├── route_search.py
├── rules_engine.py
├── storage.py
├── travel_rules.pl
│
├── schema.sql
│
├── static/
│   ├── index.html
│   ├── styles.css
│   └── app.js
│
├── saved_trips/
│
├── .env.example
├── .gitignore
└── README.md
```

**Note:** The `saved_trips/` directory is excluded from public Git tracking to avoid publishing potentially private trip information.

---

## Application Workflow

1. The user opens the web application.
2. The frontend communicates with the Python backend through HTTP API requests.
3. Available travel information is retrieved from the knowledge base.
4. The recommendation engine evaluates travel preferences and applicable rules.
5. Route-search algorithms explore available geographical connections.
6. The itinerary planner organizes the selected travel destinations.
7. The budget estimator calculates approximate travel expenses.
8. The geographical services provide location information for map visualization.
9. The user can interact with the travel assistant.
10. Trip-related information can be stored and retrieved through SQLite.

---

## API Documentation

The Python backend exposes REST-style HTTP endpoints.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/metadata` | Retrieves starting cities, destinations, interests, and route graph information. |
| GET | `/api/geocode?city=<name>` | Retrieves geographical information for a city. |
| POST | `/api/plan` | Generates travel recommendations, routes, itineraries, and budget estimates. |
| POST | `/api/routes` | Performs BFS, DFS, and lowest-cost route searches. |
| POST | `/api/chat` | Processes travel-related chatbot questions. |
| GET | `/api/trips` | Retrieves stored trips. |
| POST | `/api/trips` | Creates and stores a trip. |
| GET | `/api/trips/<id>` | Retrieves a specific trip. |
| DELETE | `/api/trips/<id>` | Deletes a stored trip. |

---

## Database

The project uses SQLite for persistent data storage.

Main database-related files:

- `storage.py` – Database operations and persistence logic.
- `schema.sql` – SQL database schema.
- `travel_planner.db` – Local database file generated or used by the application.

The database file is excluded from the public repository to prevent accidental publication of private or user-specific information.

The database can be initialized or managed through the application's storage functionality.

---

## Installation and Setup

### Prerequisites

Make sure the following are installed:

- Python 3
- Git
- A modern web browser

Optional:

- SWI-Prolog, if using the Prolog integration.

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/AI-Smart-Travel-Planner.git
```

### 2. Navigate to the Project

```bash
cd AI-Smart-Travel-Planner
```

### 3. Create a Virtual Environment

macOS / Linux:

```bash
python3 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

Windows:

```bash
python -m venv .venv
```

```bash
.venv\Scripts\activate
```

### 4. Install Dependencies

The backend modules currently use Python standard-library imports. No third-party Python backend package installation is required based on the current import inspection.

The frontend loads its mapping libraries through its HTML configuration.

### 5. Configure Environment Variables

Create a local environment file:

```bash
cp .env.example .env
```

Update the values in `.env` according to your local configuration.

Never publish actual secrets or credentials.

---

## Environment Configuration

The `.env.example` file documents the following configuration variables:

| Variable | Purpose |
|---|---|
| `APP_ENV` | Application environment |
| `APP_SECRET` | Application secret |
| `HOST` | Server host |
| `PORT` | Server port |
| `FORCE_HTTPS` | HTTPS enforcement configuration |
| `SECURE_COOKIES` | Secure cookie configuration |
| `SESSION_TTL_HOURS` | Session lifetime configuration |

Refer to `.env.example` for the configuration template.

---

## Running the Application

Start the application:

```bash
python3 app.py
```

The application is configured to run on:

```text
http://127.0.0.1:8080
```

Open the URL in your browser if it does not open automatically.

---

## Security Considerations

The project includes authentication and session-management functionality.

Important repository security practices:

- Never commit `.env` files.
- Never publish API keys or application secrets.
- Keep local database files out of public repositories.
- Avoid committing private trip information.
- Use `.env.example` as a configuration template.
- Review files before every Git commit.
- Use HTTPS in production deployments.
- Configure secure cookies appropriately for production.

This project is intended as an educational and demonstration application. A production deployment requires additional security testing and configuration.

---

## Future Enhancements

Potential improvements include:

- Integration with live flight and hotel booking services.
- Real-time weather information.
- More advanced AI-based recommendations.
- Personalized travel recommendations.
- Additional route optimization algorithms.
- Multi-user trip collaboration.
- Improved mobile responsiveness.
- Enhanced travel analytics and visualizations.
- Deployment to a cloud hosting platform.
- Automated testing and continuous integration.

---

## Learning Outcomes

This project demonstrates the practical application of several computer science and Artificial Intelligence concepts:

- Knowledge-Based Artificial Intelligence.
- Rule-Based Reasoning.
- Graph Theory and Search Algorithms.
- Breadth-First Search.
- Depth-First Search.
- Uniform-Cost Search.
- Python Backend Development.
- REST API Design.
- SQLite Database Management.
- Frontend Development.
- Geographical Information Systems.
- Modular Software Architecture.

---

## Author

**Developed by: Siddhant Gautam**

AI Smart Travel Planner – An academic project demonstrating the integration of Artificial Intelligence concepts, graph algorithms, backend programming, database systems, and interactive web technologies.

---

## Acknowledgements

- Python Software Foundation
- OpenStreetMap Contributors
- Leaflet.js Community
- SQLite
- Open-source developer community

---

**If you find this project interesting, consider giving the repository a star!**
