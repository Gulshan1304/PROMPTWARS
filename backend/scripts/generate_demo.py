from csv import DictWriter
from datetime import date, timedelta
from pathlib import Path
import random

random.seed(23)
today = date(2026, 11, 15)
patterns = [
    ("Water supply", "Water Services", "Cedar Park", ["Low water pressure continues on Oak Street each morning", "Water supply interrupted again near Oak Street apartments", "Residents report recurring low pressure along Oak Street", "Pipe leak and weak water flow near Cedar Park on Oak Street"]),
    ("Roads", "Public Works", "North Market", ["Large pothole has returned on Market Road after the recent patch", "Road surface sinking again near North Market bus stop", "Repeated pavement damage on Market Road creating a hazard", "Deep potholes reappeared on the northbound Market Road lane"]),
    ("Street lighting", "Electrical Services", "Lakeview Ward", ["Street lights remain out along Lakeview Avenue after repair", "Several lamps failing again around the Lakeview park entrance", "Dark section of Lakeview Avenue with multiple lights out", "Streetlight circuit appears to fail repeatedly near Lakeview"]),
    ("Waste collection", "Sanitation", "Old Town", ["Missed waste collection again on the Old Town east route", "Bins overflowing after repeated delayed pickup in Old Town", "Garbage not collected on schedule near Old Town Square", "Waste truck missed the same Old Town block for a second week"]),
    ("Drainage", "Stormwater Management", "Riverside", ["Drain blocked again causing waterlogging on Riverside Lane", "Repeated flooding near Riverside School after moderate rain", "Storm drain remains clogged at Riverside Lane junction", "Water backs up each rain near the Riverside underpass"]),
]
rows=[]
for i in range(180):
    if i < 150:
        idx=(i * 7 + i // 3) % 5
        cat, dept, loc, examples=patterns[idx]
        # Oversample first two themes to demonstrate the ranked recurring issues.
        if i < 55: cat, dept, loc, examples=patterns[i % 2]
        elif i < 100: cat, dept, loc, examples=patterns[2 + i % 3]
        text=random.choice(examples)
        location=loc
        if random.random() < .23: text += random.choice(["; request inspection and lasting repair", ". Issue has affected nearby residents for weeks", ". Crew attended but the problem returned"])
    else:
        # One-off, varied cases make sure the demo also shows non-recurring reports.
        cat, dept, loc = "Other", "City Services", random.choice(["Civic Center", "East Gardens", "Hillcrest", "West Station", "Pine District"])
        one_off = [
            "Graffiti appeared on the retaining wall beside the public library",
            "A park bench is loose near the east playground entrance",
            "Request to repaint the pedestrian crossing by the museum",
            "Traffic signal timing seems too short at the Hillcrest junction",
            "A damaged sign is leaning beside the community garden",
            "Please add a public rubbish bin outside the neighborhood hall",
            "Tree branches are touching the fence along the walking path",
            "Requesting a handrail on the steps at the civic building entrance",
            "A public drinking fountain handle is difficult to turn",
            "The bus shelter information panel is faded and hard to read",
            "A loose paving stone was noticed by the west station plaza",
            "Please inspect the playground gate latch at the small park",
            "Paint is peeling on the community center exterior wall",
            "A bicycle rack would help visitors at the neighborhood clinic",
            "The public notice board glass is cracked near the square",
            "Request to trim shrubs that obscure the wayfinding sign",
            "A fallen branch was cleared from the walking path this morning",
            "The handwashing tap outside the sports pavilion is stiff",
            "Please review the crossing markings by the district market",
            "A loose fence panel was seen near the community garden",
            "The map display at the visitor kiosk needs a replacement sheet",
            "Request a second picnic table near the hillcrest overlook",
            "A tactile paving tile is missing beside the civic auditorium",
            "Please clean paint marks from the stone wall at the arts plaza",
            "The public phone charging point at the station is not labeled",
            "A tree guard is bent beside the east gardens footpath",
            "The drinking fountain basin has leaves after yesterday's wind",
            "Request for a mirror at the blind exit of the parking ramp",
            "A wayfinding arrow sticker is missing at the west station entrance",
            "The community notice case needs a fresh weather seal",
        ]
        text = one_off[i - 150] + f"; observed on visit {i - 149}"
    reported=today-timedelta(days=random.randint(0,250))
    status=random.choices(["Open","Resolved","In progress"],[.3,.55,.15])[0]
    rows.append({"complaint_id":f"CITY-{2026}-{i+1:04d}","complaint_text":text,"date":reported.isoformat(),"location":location,"department":dept,"category":cat,"status":status,"resolution_text":"Crew inspected and completed service work" if status=="Resolved" else "","priority":random.choice(["Low","Medium","Medium","High"])})
path=Path(__file__).resolve().parents[1]/"data"/"demo_complaints.csv"
path.parent.mkdir(parents=True,exist_ok=True)
with path.open("w",newline="",encoding="utf-8") as f:
    writer=DictWriter(f,fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
print(f"Wrote {len(rows)} synthetic demo complaints to {path}")
