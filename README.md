# 🚀 RouteSync — GenAI Logistics Optimizer

A premium, full-stack logistics platform for **vehicle route optimization**, powered by **Google OR-Tools** (VRP solver) and **Google Gemini AI** (natural-language intent parsing & driver briefings). Built with a modern enterprise SaaS aesthetic.

---

## ✨ Features

- **Natural-Language Commands** — Describe your delivery scenario in plain English; Gemini AI parses vehicle count, constraints, and locations automatically.
- **VRP Solver** — Google OR-Tools solves the Vehicle Routing Problem with configurable vehicle counts and time limits.
- **AI Driver Briefing** — Gemini generates a concise, human-readable briefing summarizing road conditions and traffic.
- **Smart Routing Insights** — Automatically detects idle/unused vehicles and surfaces optimization recommendations.
- **Real Traffic Data** — Loads and samples real UK traffic count points from Parquet datasets.
- **Interactive Map** — Leaflet-based map with auto-centering, color-coded vehicle routes, and numbered stop markers.
- **Traffic Data Panel** — Displays road names and traffic volumes sourced from CSV/Parquet data.
- **Premium UI** — Zinc-based dark theme inspired by Linear/Vercel with subtle glass borders and clean typography.

---

## 📁 Project Structure

```
genai-logistics/
├── backend/
│   ├── main.py              # FastAPI app — endpoints & CORS setup
│   ├── solver.py            # OR-Tools VRP solver
│   ├── ai_agent.py          # Gemini AI intent parsing & briefing
│   ├── data_loader.py       # Parquet traffic data loader & sampler
│   ├── convert_to_parquet.py# CSV → Parquet converter utility
│   ├── data/                # Traffic datasets (Parquet)
│   ├── .env.example         # Environment variable template
│   └── requirements.txt
├── frontend/
│   ├── app/
│   │   ├── page.tsx         # Main dashboard (sidebar + map)
│   │   ├── layout.tsx       # Root layout
│   │   └── globals.css      # Global styles
│   ├── components/
│   │   ├── Map.tsx           # Leaflet map with route rendering
│   │   └── DynamicMap.tsx    # SSR-safe dynamic import wrapper
│   ├── tailwind.config.ts
│   ├── next.config.ts
│   └── package.json
└── README.md
```

---

## 🛠 Tech Stack

| Layer    | Technology                                       |
| -------- | ------------------------------------------------ |
| Frontend | Next.js 15, React 19, Tailwind CSS, Leaflet      |
| Backend  | Python, FastAPI, Uvicorn                          |
| AI / ML  | Google OR-Tools (VRP), Google Gemini AI           |
| Data     | Pandas, PyArrow, Parquet                          |

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.10+**
- **Node.js 18+** & npm
- A **Google AI API key** (for Gemini)

### Backend

```bash
cd backend
python -m venv venv
.\venv\Scripts\activate        # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
cp .env.example .env           # Add your GOOGLE_API_KEY
uvicorn main:app --reload
```

The API will be available at **http://localhost:8000**.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The app will be available at **http://localhost:3000**.

---

## 🔑 Environment Variables

Create a `.env` file inside `backend/` with:

| Variable         | Description                          |
| ---------------- | ------------------------------------ |
| `GOOGLE_API_KEY` | Google AI (Gemini) API key           |

---

## 📡 API Endpoints

| Method | Endpoint            | Description                                   |
| ------ | ------------------- | --------------------------------------------- |
| GET    | `/`                 | Health check — confirms API is running         |
| GET    | `/health`           | Returns `{ "status": "healthy" }`             |
| GET    | `/delivery-points`  | Lists all available traffic data points        |
| POST   | `/optimize-route`   | Accepts a prompt/locations, returns optimized routes |

---

## 🖥 UI Overview

The dashboard is split into two panels:

**Left Sidebar**
1. **Operational Command** — textarea for natural-language prompts
2. **AI Parsed Intent** — shows extracted vehicle count, constraints, and locations
3. **Optimization Results** — status, total distance, per-vehicle route details
4. **Smart Routing Insight** — flags idle vehicles when present
5. **AI Driver Briefing** — Gemini-generated summary of road conditions
6. **Traffic Data (CSV)** — tabular traffic volumes from the dataset

**Right Panel**
- Interactive Leaflet map with color-coded polyline routes and numbered markers

---

## 📄 License

MIT
