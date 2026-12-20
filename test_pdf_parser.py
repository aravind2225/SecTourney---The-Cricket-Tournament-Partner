
from app.services.pdf_parser import parse_pdf

pdf_path = r"C:\Users\aravi\OneDrive\Desktop\projects\SecTourney\uploads\59f29bc9363f41da8a8db6af93e76091_Scorecard_28696213.pdf"

data = parse_pdf(pdf_path)

print("\n========== FINAL SQUAD TEST ==========")

for team in [data["team1"], data["team2"]]:

    print(f"\n{team}")

    for player in data["squads"]:

        if player["team"] == team:
            print(" -", player["player"])

print("\n======================================")

# Verify Pradeep Singh's team.

pradeep = [
    p for p in data["squads"]
    if p["player"].casefold() == "pradeep singh"
]

assert len(pradeep) == 1

assert (
    pradeep[0]["team"].casefold()
    == "shimla strikers (phd)"
)

print("\nSUCCESS: Pradeep Singh belongs to Shimla Strikers!")
