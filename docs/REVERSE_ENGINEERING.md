# Reverse-engineering the LPU Touch app — full report

A complete write-up of how the LPU Touch Android app was taken apart to
understand its backend API, so that a small personal client could talk to the
same servers for one's **own** account.

> Scope & ethics: this was done on the author's own phone, own account, own
> data. No LPU server was fuzzed or stressed — only normal app actions were
> observed. No one else's data was ever touched. Nothing here contains
> credentials, tokens, or personal records. If you find a real security hole,
> report it to LPU privately; don't publish it and don't exploit it.

---

## 0. TL;DR

- LPU Touch is a **Capacitor app**: an **Angular** web app running inside a
  native Android WebView. All of its API logic ships as JavaScript inside the APK.
- There is **no certificate pinning**. A one-line "trust user certificates"
  patch (via `apk-mitm`) is enough to watch all of its HTTPS traffic.
- The app uses **two backends**:
  - `mobileapi.lpu.in/api` — plain **bearer-token REST**. You can log in from
    scratch (`POST /security/createToken {userName, password}` → token).
  - `ums.lpu.in/umswebservice/umswebservice.svc` — the main data service
    (attendance, timetable, profile, fees, marks). Auth is a **per-device
    session GUID** ("AccessToken") + a DeviceId, placed directly in the URL path.
- That session GUID is minted by an **encrypted** login call (`PVR`, AES with a
  key hidden behind JavaScript obfuscation), so the simplest robust client just
  **reuses a session captured once from a real app login**.
- **276** endpoints were found statically in the JS bundle; **37** were observed
  live (all returned `200`). A standalone Python client reproduces the calls.

---

## 1. Target

| | |
|---|---|
| App | LPU Touch (University Management System) |
| Package | `ums.lovely.university` |
| Version | 23.52 (versionCode 247) |
| Min / target SDK | 22 / 36 |
| Framework | Capacitor + Cordova plugins; Angular web build in `assets/public/` |

## 2. Getting the app off the phone

With USB debugging on, the installed APK set is just pulled with `adb`:

```bash
adb shell pm path ums.lovely.university          # lists base + split APKs
adb pull <path>/base.apk
```

LPU Touch is a **split APK** (a `base.apk` plus `split_config.*` resource
splits for languages and screen density). There is **no native-architecture
split**, which is already a strong hint that the networking is ordinary web
code rather than custom native TLS.

## 3. Static analysis of the APK

Decoding `AndroidManifest.xml` (jadx / apktool) shows:

- Components from `com.capacitorjs.*` and `org.apache.cordova.*` → **it's a
  WebView app**. The real app is the Angular bundle under `assets/public/`.
- `android:usesCleartextTraffic="true"`.
- **No `networkSecurityConfig`** and **no pinning library** → user-added CAs are
  the only obstacle, and that obstacle is removable (see §4).
- Permissions are unremarkable for a campus app (internet, camera for QR,
  location, biometric, notifications).

Because it's a web app, **every endpoint is sitting in the JavaScript**. Grepping
the webpack chunks for URLs and call sites yields the whole API surface without
running anything:

```bash
# hosts the app talks to
grep -rhoE "https?://[a-z0-9.-]*lpu[a-z0-9.-]*" assets/public | sort -u
# endpoint paths built as `${this.URL}/Controller/Action`
grep -rhoE 'postDataWithToken\(`\$\{this\.URL\}/[A-Za-z]+/[A-Za-z]+' assets/public
```

### Backends found in the bundle

| Host | Role |
|---|---|
| `mobileapi.lpu.in` | main mobile REST API (base `…/api`), bearer auth |
| `ums.lpu.in/umswebservice/umswebservice.svc` | legacy WCF data service (the rich data) |
| `ums.lpu.in/obpapi/api/…` | staff "OBP" module |
| `apps.lpuonline.com/webapi/api/…` | online-degree fees |
| `projectsapi.lpu.in/api/FaceRecognition/…` | face-match |
| `happenings.lpu.in/wp-json/…` | WordPress news feed |

### Endpoint inventory

**276** distinct `…/api/<Controller>/<Action>` endpoints appear in the bundle.
By controller (top entries): Student 68, Staff 22, EduRev 19, RMSTouch 15,
Parent 15, HL (hostel leave) 15, StudentReportCard 13, LE (lab equipment) 13,
Vendor 10, RMS 10, BackToBasics 10, Gamification 8, FeeExt 8, Admission 7, …
(full list: [`endpoints.txt`](endpoints.txt)).

## 4. Watching live traffic

Non-rooted phone, so a user-installed CA won't be trusted by the app by default
(Android 7+). Since there's no pinning, one patch fixes that:

1. Patch the app to trust user CAs and re-sign it (handles the split set):
   ```bash
   zip -j app.apks base.apk split_config.en.apk split_config.xxhdpi.apk
   npx apk-mitm app.apks            # -> app-patched.apks, re-signed
   ```
2. Reinstall the patched set (a different signature, so remove the store build first):
   ```bash
   adb uninstall ums.lovely.university
   adb install-multiple base.apk split_config.en.apk split_config.xxhdpi.apk
   ```
3. Route the phone through a proxy over USB (no Wi-Fi config needed):
   ```bash
   adb reverse tcp:8080 tcp:8080
   adb shell settings put global http_proxy 127.0.0.1:8080
   ```
4. Install mitmproxy's CA on the phone as a user certificate, start
   `mitmdump`, log in once, and tap through the app.

Tooling used here lives in [`../tools/`](../tools): `start_capture.sh`,
`stop_capture.sh`, a mitmproxy addon `record.py` that logs each LPU call to JSON
**with passwords/tokens redacted**, and `build_catalog.py` which turns a capture
into the spec in [`API_SPEC.md`](API_SPEC.md).

**Result:** 42 calls / **37 distinct endpoints**, every one `200 OK`, zero TLS
errors — confirming no pinning and a clean capture.

## 5. Authentication (the interesting part)

### 5a. mobileapi.lpu.in — bearer token (fully reproducible)

```
POST https://mobileapi.lpu.in/security/createToken
     {"userName": "<reg no>", "password": "<password>"}
  -> {"status": true, "token": "<jwt-ish token>", "tokenParam": "<base64>"}
```

Then every authenticated call sends `Authorization: Bearer <token>`. A client
can do this end-to-end with nothing but a username and password. (Variants:
`/security/createappToken`, `/security/createodlToken`, `/security/Validate`.)

### 5b. ums.svc — session GUID in the URL (reused, not reproduced)

The WCF service doesn't use a header; it puts credentials in the **path**:

```
GET …/umswebservice.svc/StudentAttendanceForServiceNew/<userId>/<accessToken>/<deviceId>
GET …/umswebservice.svc/Profile/<accessToken>/<deviceId>/<userId>
```

- `userId` = registration number
- `accessToken` = a session **GUID** (e.g. `xxxxxxxx-xxxx-…`)
- `deviceId` = a 16-hex device id
- Argument **order varies per endpoint** (sometimes userId first, sometimes the
  GUID first) — the client hard-codes the observed order for each.

Where does the GUID come from? The login call:

```
POST …/umswebservice.svc/PVR    body: {"v": "<base64>", "d": "<base64>"}
  -> PVRResult: [... menu ...]  with  "AccessToken": "<the session GUID>"
```

Both `v` (16 bytes) and `d` (240 bytes in the sample) are exact AES block
multiples → **AES**. In the Angular code the body is built by:

```js
this.JF.psJsonFormat(payload, "milkyway", "post", this.BuildInfo)
    .then(r => ({ v: r.FormatBase, d: r.FormatedString }))
```

So the key seed is the string **`"milkyway"`** and the implementation is
`FormatJSONPS.psJsonFormat`. That function lives in `assets/theme.js`, which is
**string-array obfuscated** (`_0x3c85('0x..','key')` indirection). Standard
`milkyway`-derived keys (MD5/SHA/pad, ECB and CBC with the obvious IVs) were
tried against the captured ciphertext and **none decrypted it**, so the real key
derivation is inside the obfuscated decoder and was left unsolved.

**Design decision:** reproducing `PVR` isn't necessary for a working client. The
session GUID is per-device and reused by the app across calls, so the client
**captures one real app login and reuses the GUID + DeviceId**. When it expires,
capture again. (A fully standalone login remains possible future work:
de-obfuscate `theme.js` and lift the AES key.)

## 6. Getting a session (for the client)

Run the capture (§4) and read one `PVR` / `CheckPIN` / `MenuList` call — they all
carry the same values:

- `UserId` / registration number
- `AccessToken` (the GUID)
- `DeviceId`

Put them in `config.json` (see `config.example.json`). The client's
`login(username, password)` additionally fetches the mobileapi bearer token on
its own.

## 7. Observed endpoints (live)

See [`API_SPEC.md`](API_SPEC.md) for the machine-built spec (method, path
template, request-body keys, response top-level keys). Highlights that returned
real data for the author's own account:

- `StudentAttendanceForServiceNew` — attendance summary (per course: attended,
  total, duty leave, faculty, course type)
- `StudentAttendanceDetailForService/<courseCode>` — per-class detail
- `StudentTimeTableForService` — timetable
- `Profile`, `StudentBasicInfoForService` — profile
- `StudentAccountStatmentForServiceNew/<session>` — fee statement
- `GetStudentAcademicTaskMarks` — CA / task marks
- `mobileapi …/Student/GetStudentMarks`, `GetStudentResult` — marks & results

## 8. Notes / weaknesses observed (not exploited)

- No certificate pinning on either backend.
- `ums.svc` auth lives in the URL path (so it lands in proxy/server logs more
  readily than a header would).
- A Google Maps JavaScript API key is shipped in the web bundle (normal for
  Maps, but client-visible). Not reproduced here.

None of these were weaponised; they're recorded because a good RE write-up says
what it saw.

## 9. Tooling summary

| File | What it does |
|---|---|
| `tools/start_capture.sh` | adb reverse + phone proxy + `mitmdump` with the addon |
| `tools/stop_capture.sh` | restores the phone's proxy |
| `tools/record.py` | mitmproxy addon: logs LPU calls to JSON, redacts secrets |
| `tools/build_catalog.py` | turns a capture into `API_SPEC.md` + a JSON catalog |
| `lpuapi/` | the Python client (library + `python -m lpuapi` CLI) |
