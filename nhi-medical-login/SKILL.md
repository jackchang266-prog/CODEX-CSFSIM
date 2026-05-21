---
name: nhi-medical-login
description: Diagnose, document, and guide Taiwan NHI medical institution or medical staff login workflows for 健保資訊網服務系統 Internet/VPN, 醫事人員卡, 醫事機構卡, 健保卡, 自然人憑證, 健保OTP, card reader components, ServiSign/健保讀卡元件 setup, authorization setup, and clinic HIS login integration. Use when Codex needs to troubleshoot NHI login failures, prepare setup checklists, explain certificate/card prerequisites, map roles such as 機構代表/機構管理者/機構使用者, or safely guide a clinic through official NHI access without bypassing authentication.
---

# NHI Medical Login

## Purpose

Help clinics and developers resolve Taiwan NHI medical-login issues by separating identity, environment, portal, authorization, and service-specific causes.

Keep the work compliant: never request, store, print, hard-code, transmit, or bypass card PINs, passwords, OTPs, captchas, private keys, patient data, or production credentials. Ask the user to perform sensitive entry locally.

## Quick Triage

Start every case with these facts:

1. Identify the portal: `med.nhi.gov.tw` Internet, `medvpn.nhi.gov.tw` VPN, 健保醫療資訊雲端查詢系統, 醫事人員溝通平台, 電子轉診, or another NHI service.
2. Identify the login method: 醫事人員卡, 醫事機構卡, 健保卡註冊密碼, 自然人憑證, 健保OTP, 雲端安全模組, or HIS-to-NHI flow.
3. Identify the actor: 機構代表, 機構管理者, 機構使用者, physician/pharmacist, clinic IT, or HIS vendor.
4. Capture exact non-secret symptoms: page URL, visible error text, OS/browser, card reader model, card type, whether component detection works, and the service item being accessed.
5. Decide whether the failure is before login, during card/PIN validation, after login but before service access, or inside a specific NHI service.

If the user gives screenshots or logs, redact IDs, card numbers, patient identifiers, OTPs, PINs, tokens, and cookies before discussing or saving them.

## Decision Tree

Use this sequence; stop when a clear cause is found.

### 1. Portal and Network

- For VPN services, confirm the user is on the required NHI VPN path and using `https://medvpn.nhi.gov.tw/`.
- For Internet services, confirm they are on the NHI `med.nhi.gov.tw` or `cloudicweb.nhi.gov.tw` domain, not a copied internal IP or stale bookmark.
- If the page does not load, check DNS/proxy/firewall/VPN first before touching card middleware.

### 2. Local Environment

- Confirm OS and browser are supported by the current NHI download page or manual.
- Confirm the correct component is installed for the chosen card path: 健保卡讀卡元件, 多憑證/ServiSign 元件, or service-specific component.
- Confirm only one active card is inserted unless the service explicitly supports multiple certificates.
- Ask the user to test whether the official NHI component page can detect the reader/card.

### 3. Card and PIN State

- Confirm the card type matches the login tab.
- Confirm the card is activated and not expired, locked, revoked, or pending issuance.
- For PIN failures, guide the user to official unlock/change-PIN pages or the relevant card authority. Do not ask the user to reveal the PIN.
- For 健保OTP, remind that generated codes are time-limited and should be entered by the user directly.

### 4. Institution Authorization

- If login succeeds but services are missing, suspect authorization instead of middleware.
- For medical institution services, verify the 機構代表 and 機構管理者 setup, then check 健保服務申請作業, 機構使用者維護作業, and 使用者授權管理作業.
- When the issue is a service like electronic referral, verify the exact service item was requested and granted for the user.

### 5. HIS Integration

- Distinguish web login problems from HIS integration problems.
- For HIS calls, collect local integration logs, NHI component version, endpoint/service name, and exact return code.
- Do not alter production submission or query behavior until the login identity and authorization path are verified manually through the official portal.

## References

- Read `references/official-sources.md` when current official links, domains, or manual anchors matter.
- Read `references/troubleshooting.md` when building a step-by-step checklist, support script, clinic handoff note, or vendor-facing diagnosis.

## Output Patterns

For troubleshooting, return:

- Probable layer: network, component, card/PIN, portal account, authorization, or service workflow.
- Evidence from the user's symptom.
- Next check the user can perform safely.
- What to escalate to NHI, HCA/MOICA, clinic admin, or HIS vendor.

For documentation, produce concise clinic-facing steps in Traditional Chinese. Keep credential handling instructions explicit and safe.
