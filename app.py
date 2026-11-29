import io
import json
import zipfile

import pandas as pd
from flask import Flask, render_template, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100 MB upload limit

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MOODS = ["Morning Energy", "Focus / Day", "Evening Chill", "Late Night"]


def read_files(uploaded_files):
    """Accepts a zip or JSON files, returns one combined DataFrame."""
    frames = []
    for f in uploaded_files:
        data = f.read()
        name = f.filename.lower()
        if name.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for member in z.namelist():
                    m = member.lower()
                    if m.endswith(".json") and "streaming_history" in m and "video" not in m:
                        frames.append(pd.DataFrame(json.loads(z.read(member))))
        elif name.endswith(".json"):
            frames.append(pd.DataFrame(json.loads(data)))
    if not frames:
        raise ValueError("No Spotify streaming history files found.")
    return pd.concat(frames, ignore_index=True)


def mood_of(h):
    if 5 <= h < 11:
        return "Morning Energy"
    if 11 <= h < 17:
        return "Focus / Day"
    if 17 <= h < 22:
        return "Evening Chill"
    return "Late Night"


def clean(df, tz):
    """Handles both the extended export and the older basic export."""
    if "endTime" in df.columns:  # older basic export format
        df = df.rename(columns={"endTime": "ts", "artistName": "artist",
                                "trackName": "track", "msPlayed": "ms_played"})
        df["skipped"] = False
    else:  # extended export format
        df = df.rename(columns={
            "master_metadata_track_name": "track",
            "master_metadata_album_artist_name": "artist"})
        if "skipped" not in df.columns:
            df["skipped"] = False
        df["skipped"] = df["skipped"].fillna(False).astype(bool)

    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    df = df.dropna(subset=["track", "artist"])
    df = df[df["ms_played"] >= 30000].copy()  # count plays of 30s or more
    df["ts"] = df["ts"].dt.tz_convert(tz)
    df["minutes"] = df["ms_played"] / 60000
    df["date"] = df["ts"].dt.date
    df["year"] = df["ts"].dt.year
    df["month"] = df["ts"].dt.strftime("%Y-%m")
    df["hour"] = df["ts"].dt.hour
    df["weekday"] = df["ts"].dt.day_name()
    df["mood"] = df["hour"].apply(mood_of)
    df["first_month"] = df.groupby("artist")["ts"].transform("min").dt.strftime("%Y-%m")
    return df
def deep(d):
    # 1. Longest streak of consecutive days with music
    days = pd.to_datetime(pd.Series(sorted(d["date"].unique())))
    group = days.diff().dt.days.ne(1).cumsum()
    runs = days.groupby(group).agg(["min", "max", "count"])
    best = runs.loc[runs["count"].idxmax()]

    # 2. Obsession months: one artist took over the month
    mm = d.groupby(["month", "artist"])["minutes"].sum().reset_index()
    mm["total"] = mm.groupby("month")["minutes"].transform("sum")
    mm["share"] = mm["minutes"] / mm["total"] * 100
    obs = (mm[mm["total"] >= 120].sort_values("minutes", ascending=False)
           .drop_duplicates("month").sort_values("share", ascending=False).head(6))

    # 3. Discovery timeline: when you first heard your top artists
    top_a = (d.groupby("artist")["minutes"].sum() / 60).nlargest(10)
    first = d.groupby("artist")["first_month"].first()

    # 4. Comfort songs: replayed across the most different months
    cs = (d.groupby(["track", "artist"])
           .agg(months=("month", "nunique"), plays=("track", "size"))
           .reset_index().sort_values(["months", "plays"], ascending=False).head(8))

    # 5. Most skipped artists (at least 20 plays)
    sk = d.groupby("artist").agg(plays=("track", "size"), rate=("skipped", "mean")).reset_index()
    sk = sk[sk["plays"] >= 20].sort_values("rate", ascending=False).head(8)

    return {
        "streak": {"days": int(best["count"]), "start": str(best["min"].date()),
                   "end": str(best["max"].date())},
        "obsessions": [{"month": r.month, "artist": str(r.artist), "share": int(round(r.share)),
                        "hours": round(float(r.minutes / 60), 1)} for r in obs.itertuples()],
        "discovery": [{"artist": str(a), "first": str(first[a]), "hours": round(float(h), 1)}
                      for a, h in top_a.items()],
        "comfort": [{"track": str(r.track), "artist": str(r.artist), "months": int(r.months),
                     "plays": int(r.plays)} for r in cs.itertuples()],
        "skippers": [{"artist": str(r.artist), "plays": int(r.plays),
                      "rate": round(float(r.rate * 100), 1)} for r in sk.itertuples()],
    }


def block(d):
    """All numbers the dashboard needs for one slice of data (a year or all time)."""
    art = (d.groupby("artist")["minutes"].sum() / 60).nlargest(15).round(1)
    trk = d.groupby(["track", "artist"]).size().nlargest(15)
    mon = (d.groupby("month")["minutes"].sum() / 60).round(1)
    hr = (d.groupby("hour")["minutes"].sum() / 60).reindex(range(24), fill_value=0).round(2)
    wd = (d.groupby("weekday")["minutes"].sum() / 60).reindex(DAYS, fill_value=0).round(1)
    heat = (d.pivot_table(index="weekday", columns="hour", values="minutes",
                          aggfunc="sum", fill_value=0)
            .reindex(index=DAYS, columns=range(24), fill_value=0) / 60).round(2)
    moods = (d.groupby("mood")["minutes"].sum() / 60).reindex(MOODS, fill_value=0).round(1)
    mood_top = (d.groupby(["mood", "artist"])["minutes"].sum().reset_index()
                .sort_values("minutes", ascending=False)
                .drop_duplicates("mood").set_index("mood")["artist"])
    daily = d.groupby("date")["minutes"].sum()

    return {
        "stats": {
            "hours": round(float(d["minutes"].sum() / 60), 1),
            "plays": int(len(d)),
            "artists": int(d["artist"].nunique()),
            "tracks": int(d["track"].nunique()),
            "top_artist": str(art.index[0]),
            "skip_rate": round(float(d["skipped"].mean() * 100), 1),
            "busiest_day": str(daily.idxmax()),
            "busiest_day_hours": round(float(daily.max() / 60), 1),
            "night_owl": round(float(d["hour"].between(0, 4).mean() * 100), 1),
            "days_active": int(d["date"].nunique()),
            "avg_minutes": int(round(float(daily.mean()))),
            "start": str(d["ts"].min().date()),
            "end": str(d["ts"].max().date()),
        },
        "artists": {"names": art.index.tolist(), "hours": art.tolist()},
        "tracks": {"names": [f"{t} - {a}" for (t, a) in trk.index], "plays": trk.tolist()},
        "months": {"labels": mon.index.tolist(), "hours": mon.tolist()},
        "hours": hr.tolist(),
        "weekdays": {"hours": wd.tolist()},
        "heat": heat.values.tolist(),
        "deep": deep(d),
        "moods": {"names": MOODS, "hours": moods.tolist(),
                  "top": [str(mood_top.get(m, "-")) for m in MOODS]},
                          
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze_route():
    files = request.files.getlist("files")
    tz = request.form.get("tz", "Asia/Kolkata")
    try:
        df = clean(read_files(files), tz)
        if df.empty:
            raise ValueError("No music plays found in these files.")
        payload = {"All": block(df)}
        for y in sorted(df["year"].unique()):
            payload[str(y)] = block(df[df["year"] == y])
    except Exception as e:
        return render_template("index.html", error=str(e)), 400
    return render_template("dashboard.html", payload=payload)


if __name__ == "__main__":
    app.run(debug=True)
