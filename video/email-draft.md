# Email drafts — 60s video delivery

Send **after** `git add -A && git commit && git push`. Otherwise the repo line is false.

Attachment: `video/out/k12-observatory-email.mp4` — 4.76 MB, 1280×720, 60 s.
Do **not** attach `k12-observatory-FINAL.mp4` (27.16 MB) — it exceeds Gmail's 25 MB limit.

---

## Subject

`K-12 District ROI Observatory — 60s demo video + repo updates`

Alternates: `Observatory walkthrough (60s) + Math vs ELA fix` ·
`Demo video for the K-12 Observatory`

---

## Body

Hi all,

Attached is a 60-second walkthrough of the K-12 District ROI Observatory — the
FastAPI + Three.js app that ties per-pupil instructional spending to math and ELA
proficiency across 16,790 U.S. school districts.

It runs in four parts:

1. **The question** — does spending more actually raise test scores?
2. **The data layer** — a 3NF Postgres schema, three tables joined on a 7-digit
   LEAID, plus the window functions (NTILE quartiles, DENSE_RANK state rankings)
   that drive the analysis.
3. **The live app** — California selected: 841 districts, $9,760 per-pupil
   instructional spend, 52.2% of budgets in the classroom, 39.0% combined
   proficiency. Then the 3D ROI scatter cube.
4. **The Math vs. ELA drawer** and the takeaway: how a district allocates its
   budget tracks outcomes more closely than the size of the budget itself.

**One fix worth flagging.** The Math vs. ELA drawer was returning a single state
and a single subject — it sorted by state FIPS first, so the first page was
always Alabama, ELA only. It now pairs each district's math and ELA rows
back-to-back so the comparison is actually visible, and scopes the table to
whatever state is focused on the map. Changes are in `queries_subjects.sql`,
`server.py`, and `static/index.html`.

All district figures use the app's own default filter (districts with 500+
students) so they match what the KPI ribbon shows.

Repo: github.com/Reuelbelizaire/k12-district
The video project is in `video/` — `npm run dev` previews, `npm run render`
rebuilds. The 1080p master isn't in the repo (28 MB); happy to share a Drive link
if anyone wants it for a portfolio upload.

Comments and criticism welcome — especially on whether the "key finding" framing
overstates what the data supports.

Thanks,
[Your name]

---

## Short version (group chat)

> Uploaded a 60s walkthrough of the K-12 ROI Observatory — attached (4.8 MB).
> Covers the 3NF schema, the California numbers (841 districts / $9,760 per
> pupil / 52.2% classroom share / 39.0% proficiency), and the Math vs ELA
> drawer.
>
> Also fixed a real bug while making it: that drawer was only ever showing
> Alabama ELA, because it sorted by state first. It now pairs each district's
> math and ELA rows and follows the state you've focused on the map.
> Repo's updated — `video/` has the whole Remotion project.

---

## Notes on wording

- Says "tracks outcomes more closely," not "causes" — the analysis is
  correlational. Don't upgrade this in a hurry; it is the claim the data supports.
- Flags the 500-student filter so numbers reconcile with the dashboard.
- The closing line invites critique of the framing. For a class project that
  reads better than overclaiming, and it keeps you honest if someone checks.
