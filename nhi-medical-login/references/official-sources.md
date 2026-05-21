# Official Sources

Use official sources first because NHI portals, components, browser support, and service manuals change.

## Core NHI Entry Points

- 健保資訊網服務系統 Internet 醫事機構專區: `https://med.nhi.gov.tw/iwse5000/IWSE5040S05.aspx`
- 健保資訊服務網系統 VPN: `https://medvpn.nhi.gov.tw/`
- 健保資訊網服務系統下載專區: `https://med.nhi.gov.tw/iwse5000/iwse5050s02.aspx`
- 健保卡網路服務註冊: `https://cloudicweb.nhi.gov.tw/cloudic/system/Login.aspx`
- 健保署全球資訊網: `https://www.nhi.gov.tw/`

## Login and Authorization Facts to Verify

- 醫事機構專區 uses an institution permission model: 機構代表, 機構管理者, 機構使用者.
- A first-time institution setup may require the representative to log in with institution/government/organization credentials and maintain 機構管理者.
- A manager can use supported personal credentials such as 自然人憑證, 健保卡, or 醫事人員卡 to apply for services, maintain users, and grant users access.
- The medical staff card login tab expects 醫事人員卡 PIN entry with the card inserted.
- 健保OTP login uses 健保快易通 APP to generate a short-lived OTP; the official page states the OTP is valid for 3 minutes.

## Card Authorities and Support

- 醫事人員憑證/HCA card application, activation, PIN change, and unlock are handled through official HCA/MOHW channels linked from the NHI page.
- 自然人憑證/MOICA problems such as application, PIN change, and unlock should be sent to MOICA.
- NHI component, portal, and institution authorization problems should be sent to NHI support or the relevant NHI regional/support window.

## Source Hygiene

- Prefer current official pages over screenshots, old PDFs, or third-party clinic blog posts.
- When a user cites a manual, check its revision date and service scope before applying it to another NHI service.
- If a portal link is an internal `10.x.x.x` address, treat it as VPN-only context and avoid giving it as a public Internet URL.
