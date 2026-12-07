# lpuapi 🎓🕵️

> I just wanted my attendance in the terminal. I ended up reverse-engineering the whole university.

An **unofficial, personal-use** Python client for the APIs behind the **LPU Touch**
app — so you can read *your own* attendance, marks, timetable, profile and fees
without tapping through a WebView that was clearly designed by someone who is
paid per loading spinner.

```bash
$ python -m lpuapi attendance
# [{ "CourseCode": "CSE202", "CourseName": "OBJECT ORIENTED PROGRAMMING",
#    "Attended": "...", "Total": "...", "Faculty": "..." }, ... ]
```

Yes, it actually works. No, it is not magic. It is 240 bytes of AES and a man
with too much free time.

## How I got here (the short version)

1. Pulled the app off my phone with `adb`. 🫳
2. Discovered LPU Touch is a **web app in a trench coat** (Capacitor + Angular),
   so every API call was just... sitting there in the JavaScript. 🧥
3. Noticed there's **no certificate pinning**, patched the app to trust my proxy
   (`apk-mitm`), and watched it talk. 👀
4. Learned it uses **two** backends with **two** different auth schemes, because
   why would an enterprise app be consistent. 🙃
5. One backend hands out bearer tokens like candy. The other one hides your
   session GUID behind AES with the key `"milkyway"` 🌌 buried in obfuscated JS.
   I decided reusing a login was faster than fighting a decoder for sport.
6. Wrote this. Got my attendance in the terminal. Worth it. ✅

The full, grown-up write-up — with the manifest, the endpoints, the auth dance,
and the bit where `"milkyway"` refused to decrypt anything — lives in
**[`docs/REVERSE_ENGINEERING.md`](docs/REVERSE_ENGINEERING.md)**. 276 endpoints
found statically, 37 confirmed live, all returning `200`.

## Install

```bash
git clone <this repo>
cd lpu-api
python -m pip install -e .        # pure stdlib; the install is basically ceremonial
```

## Use

You need a **session** first. The main data service authenticates with a
per-device GUID, so you grab it **once** from a real app login (capture
instructions in the report), then drop it in `config.json`:

```bash
cp config.example.json config.json
# fill in user_id, access_token (GUID), device_id
```

Then:

```bash
python -m lpuapi attendance
python -m lpuapi attendance_detail CSE202
python -m lpuapi timetable
python -m lpuapi profile
python -m lpuapi account_statement 2026-2027
```

Or from Python:

```python
from lpuapi import LPUClient, Session
c = LPUClient(Session.from_file("config.json"))
print(c.attendance())
c.login("REGNO", "password")      # standalone login for the mobileapi backend
print(c.marks())
```

## The fine print (please read, it's short) ⚖️

- This talks to **your own account only**. Don't point it at anyone else.
- It is **not affiliated with, endorsed by, or blessed by** Lovely Professional
  University. "LPU Touch" and friends belong to them.
- No LPU server was stressed, fuzzed, or harmed — just normal requests, same as
  the app makes.
- This repo ships **no credentials, no tokens, and nobody's data**. The example
  config is zeros. Keep your real `config.json` to yourself (it's gitignored).
- If you find an actual security hole: tell LPU privately. Don't be a goblin. 👺
- Provided "as is", for learning and personal convenience. If LPU changes
  anything, this will break, and that's between you and the void.

## Status

Works today via session-reuse. A fully standalone login (defeating the
`"milkyway"` AES) is left as an exercise for a future, more caffeinated me. ☕

---

*Made because the official app took four taps and a progress bar to tell me I
had 81% attendance.*
