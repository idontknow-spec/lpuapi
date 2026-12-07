# LPU Touch API — observed spec (from live capture)

Secrets redacted. Placeholders: {userId}=reg no, {accessToken}=session GUID, {deviceId}=device id.


## mobileapi.lpu.in

- `GET /api/FeeExt/GetFeeDateExtensionPopup` → 200
- `POST /api/Parent/GetTurnstileLogs` → 200
    - body keys: ['startDate', 'endDate']
    - resp keys: ['item1']
- `GET /api/Student/GetStudentMarks` → 200
    - resp keys: ['item1']
- `GET /api/Student/GetStudentResult` → 200
- `GET /api/Student/GetYourDost` → 200
    - resp keys: ['url', 'data']
- `GET /api/Student/Holidays` → 200
    - resp keys: ['item1']
- `GET /api/Student/PinExists` → 200
    - resp keys: ['item1']
- `GET /api/Student/PlacementUnderTaking` → 200
    - resp keys: ['item1']
- `GET /api/Student/RPLResult` → 200
- `GET /api/Student/SeatingPlan` → 200
- `GET /api/Vendor/GetLaundryItem` → 200
    - resp keys: ['item1']
- `GET /api/Vendor/StudentLaundryList` → 200
    - resp keys: ['item1']
- `POST /security/createToken` → 200
    - body keys: ['userName', 'password']
    - resp keys: ['message', 'status', 'token', 'tokenParam', 'userType', 'accessToken']

## ums.lpu.in

- `POST /umswebservice/umswebservice.svc/CheckPIN` → 200
    - body keys: ['UserId', 'DeviceId', 'PIN', 'PlayerId', 'DeviceType', 'AccessToken']
    - resp keys: ['CheckPINResult']
- `GET /umswebservice/umswebservice.svc/GetAnnouncementsForServiceNew/{userId}/{accessToken}/{deviceId}/S` → 200
- `GET /umswebservice/umswebservice.svc/GetFinYearReceipt/{accessToken}/{deviceId}/{userId}` → 200
    - resp keys: ['finYears', 'receiptNumbers']
- `GET /umswebservice/umswebservice.svc/GetPopUpMessage/{userId}/{accessToken}/{deviceId}` → 200
- `GET /umswebservice/umswebservice.svc/GetRMSViewResponseForService/{userId}/{accessToken}/{deviceId}` → 200
- `GET /umswebservice/umswebservice.svc/GetStudentAcademicTaskMarks/{accessToken}/{deviceId}/{userId}` → 200
- `GET /umswebservice/umswebservice.svc/GetTiles/{userId}/{accessToken}/{deviceId}` → 200
- `GET /umswebservice/umswebservice.svc/GetVersionControlSettings/{accessToken}/{deviceId}/{userId}` → 200
    - resp keys: ['AndroidForceEntry', 'AndroidUploadDate', 'AndroidVersion', 'Error', 'Features', 'iPhoneForceEntry', 'iPhoneUpdateDate', 'iPhoneVersion']
- `POST /umswebservice/umswebservice.svc/MenuList` → 200
    - body keys: ['AccessToken', 'deviceId', 'UserId', 'password', 'Identity']
    - resp keys: ['MenuListResult']
- `OPTIONS /umswebservice/umswebservice.svc/PVR` → 200
- `POST /umswebservice/umswebservice.svc/PVR` → 200
    - body keys: ['v', 'd']
    - resp keys: ['PVRResult']
- `GET /umswebservice/umswebservice.svc/Profile/{accessToken}/{deviceId}/{userId}` → 200
- `GET /umswebservice/umswebservice.svc/StudentAccountStatmentForServiceNew/{userId}/{accessToken}/{deviceId}/{session}` → 200
- `GET /umswebservice/umswebservice.svc/StudentAttendanceDetailForService/{userId}/{accessToken}/{deviceId}/{courseCode}` → 200
- `GET /umswebservice/umswebservice.svc/StudentAttendanceForServiceNew/{userId}/{accessToken}/{deviceId}` → 200
- `GET /umswebservice/umswebservice.svc/StudentBasicInfoForService/{userId}/{accessToken}/{deviceId}/null/null` → 200
- `GET /umswebservice/umswebservice.svc/StudentMyMessagesForService/{userId}/{accessToken}/{deviceId}` → 200
- `GET /umswebservice/umswebservice.svc/StudentTimeTableForService/{userId}/{accessToken}/{deviceId}` → 200
