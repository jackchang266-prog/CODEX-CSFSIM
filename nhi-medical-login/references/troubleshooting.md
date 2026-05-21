# Troubleshooting Reference

Use this file when turning symptoms into a concrete support checklist.

## Symptom Matrix

| Symptom | Likely Layer | Checks |
| --- | --- | --- |
| Portal cannot open | Network/VPN/DNS | Confirm Internet vs VPN portal, VPN connection, firewall/proxy, TLS interception, and official domain. |
| Card reader not detected | Local component/driver | Confirm reader driver, NHI card component or ServiSign component, browser permission prompts, and whether another card app is holding the reader. |
| Card detected but PIN fails | Card/PIN | Confirm correct card tab, card activation, expiry, lock state, and official PIN unlock/change process. Never ask for the PIN. |
| Login succeeds but service missing | Authorization | Check service application, institution user maintenance, and user authorization management. |
| Service opens but query/submission denied | Service scope | Check whether the user, role, and institution have that specific service item and whether patient/card prerequisites apply. |
| HIS works on one workstation but not another | Workstation config | Compare component versions, browser, reader driver, Windows user permissions, firewall, certificates, and local HIS config. |
| HIS fails for every workstation | Account/service/backend | Verify portal login manually, service authorization, NHI system announcement, endpoint changes, and vendor-side integration logs. |

## Minimum Case Template

Collect this without secrets:

```text
Portal/service:
Login method/card:
Actor role:
OS/browser:
Reader/card component:
Exact visible error:
Stage: before page / before PIN / after PIN / after login / inside service
Works on another machine or account:
Recent changes:
```

## Safe Remote-Support Rules

- Let the user type PIN/password/OTP/captcha; do not view or record them.
- Do not ask for screenshots that show patient data, full ID numbers, OTPs, cookies, or certificate private-key material.
- Do not instruct users to disable antivirus, TLS validation, browser security, or production firewall rules globally.
- Prefer official component installers and manuals from NHI/HCA/MOICA.
- If testing requires real production login, keep it manual and reversible; document observations, not credentials.

## Escalation Routing

- NHI support: portal availability, NHI component downloads, service authorization, service item access, official system messages.
- HCA/MOHW: 醫事人員卡 or 醫事機構卡 issuance, activation, expiry, PIN unlock/change, certificate state.
- MOICA: 自然人憑證 issuance, PIN unlock/change, certificate state.
- Clinic administrator: 機構管理者, 機構使用者, 使用者授權管理作業, staff role changes.
- HIS vendor: local integration logs, return codes, component invocation, workstation-specific configuration, endpoint/service mapping.

## Clinic-Facing Response Shape

Write in Traditional Chinese and separate:

1. 目前判斷
2. 請先確認
3. 安全操作步驟
4. 若仍失敗，應交給誰處理

Keep each step short enough for clinic staff to perform during a phone call.
