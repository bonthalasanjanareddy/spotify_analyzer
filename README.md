# 🎧 TuneTrack — Spotify Listening Habit Analyzer

Go beyond Spotify Wrapped. Upload your own Spotify data export and explore **how and when** you listen, across your entire history, in an interactive dashboard.

**🔗 Live demo:** https://spotify-analyzer-vgl0.onrender.com

> Note: the free server sleeps when idle, so the first load can take up to a minute.

---

## ✨ Features

| Tab | What you get |
|---|---|
| **Overview** | Total hours, plays, unique artists and tracks, skip rate, monthly listening trend, auto-written insights |
| **Artists & Tracks** | Top 5 / 10 / 15 artists by hours, most played tracks |
| **Habits** | Weekday × hour heatmap, peak listening hour, busiest weekday |
| **Mood** | Listening split by time of day (Morning Energy, Focus / Day, Evening Chill, Late Night) with your top artist for each |
| **Deep Dive** | Longest listening streak, obsession months, artist discovery timeline, comfort songs, most skipped artists |

Everything updates instantly when you switch between **All time** and any single year.

## 🆚 How is this different from Spotify Wrapped?

- Works **any time of year**, not just December
- Covers your **whole history**, not only the last 12 months
- Shows **habits and patterns** (when you listen, streaks, obsessions), not just favorites
- Includes **skip behaviour** and **year-by-year switching**
- Needs **no Spotify login and no Spotify API**, so it avoids API restrictions entirely

## 📥 How to get your Spotify data

1. Open Spotify → **Account → Privacy settings → Download your data**
2. Tick **Extended streaming history** and confirm the email
3. Wait a few days, then download the `.zip` from the email
4. Upload the zip on the TuneTrack home page

## 🔒 Privacy

Your file is processed **in memory only** and is **never saved** on the server. Nothing is stored in a database.

## 🛠️ Tech stack

- **Backend:** Python, Flask, Pandas
- **Frontend:** HTML, CSS, JavaScript, Plotly.js
- **Deployment:** Render (Gunicorn)

## 📁 Project structure

```
spotify-analyzer/
├── app.py                 # Flask app: file upload, data cleaning, analysis
├── requirements.txt       # Python dependencies
├── templates/
│   ├── index.html         # Upload page
│   └── dashboard.html     # Interactive dashboard
└── README.md
```

## 🚀 Run it locally

```bash
# 1. Clone the repository
git clone https://github.com/bonthalasanjanareddy/spotify-analyzer.git
cd spotify-analyzer

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 3. Install dependencies
python -m pip install -r requirements.txt

# 4. Run the app
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

## ☁️ Deploy on Render

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn app:app --timeout 120 --workers 1` |
| Environment variable | `PYTHON_VERSION` = `3.11.9` |

## 🧠 How it works

1. **Load:** reads the `Streaming_History_Audio` JSON files from the uploaded zip
2. **Clean:** drops podcasts and blank rows, counts plays of 30 seconds or more, and converts timestamps to the selected timezone
3. **Engineer features:** year, month, hour, weekday, time-of-day mood, and first-heard month per artist
4. **Aggregate:** builds a summary for All time and for each year with Pandas
5. **Visualize:** sends the summaries to the browser, where Plotly.js draws the interactive charts

## ⚠️ Limitations

- **Mood is inferred from time of day**, not from the audio itself, because Spotify's audio-features endpoint is no longer available to new apps
- Plays shorter than 30 seconds are ignored, so **skip rates may read lower than reality**
- Skip data is only available in the **Extended** export, not the basic one
- Very large exports may be slow on the free hosting tier

## 🔮 Future improvements

- Year vs year comparison
- ML prediction of listening mood and skip probability
- Shareable summary card
- Power BI version of the dashboard

## 👩‍💻 Author

**Bonthala Sanjana Reddy**
GitHub: [@bonthalasanjanareddy](https://github.com/bonthalasanjanareddy)

---

*TuneTrack is an independent project and is not affiliated with or endorsed by Spotify.*
